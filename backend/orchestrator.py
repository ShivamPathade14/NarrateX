"""
Investigation Orchestrator
Ties together rule engine → evidence builder → risk scorer → narrative generator.
"""
from __future__ import annotations
import sqlite3
from datetime import datetime
from typing import List, Optional, Dict
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.rules.rule_engine import run_rule_engine, RuleMatch, load_accounts
from backend.scoring.risk_scorer import compute_risk
from backend.evidence.evidence_builder import build_evidence_package, EvidencePackage
from backend.audit.audit_logger import AuditLogger
from backend.llm.sar_generator import generate_sar_narrative, check_ollama_status

DB_PATH  = os.path.join(os.path.dirname(__file__), "..", "outputs", "aml.db")
AUDIT_DB = os.path.join(os.path.dirname(__file__), "..", "outputs", "audit.db")


class InvestigationEngine:
    def __init__(self, db_path: str = DB_PATH, audit_db: str = AUDIT_DB):
        self.db_path  = os.path.abspath(db_path)
        self.audit_db = os.path.abspath(audit_db)
        os.makedirs(os.path.dirname(self.db_path),  exist_ok=True)
        os.makedirs(os.path.dirname(self.audit_db), exist_ok=True)
        self.logger = AuditLogger(self.audit_db)
        self._ensure_data()

    def _ensure_data(self):
        """Create DB with fresh data only if it does not exist yet."""
        if not os.path.exists(self.db_path):
            self._run_generate()

    def regenerate_data(self):
        """
        Wipe and regenerate the synthetic AML dataset.
        Called when the user explicitly requests new data from the UI.
        Safe to call at any time — drops and rebuilds the DB from scratch.
        """
        self._run_generate()
        # Clear any cached state that depends on the old dataset
        self.logger.log("DATA_REGEN", "Synthetic AML dataset wiped and regenerated")

    def _run_generate(self):
        """Internal: run the data generator."""
        from data.generate_data import generate_transactions
        generate_transactions(self.db_path)
        self.logger.log("DATA_INIT", "Synthetic AML dataset generated")

    # ── Public API ───────────────────────────────────────────────────────────

    def get_all_alerts(self) -> List[Dict]:
        """Run full rule engine and return sorted alert summaries."""
        self.logger.log("ENGINE_RUN", "Rule engine execution started")
        matches  = run_rule_engine(self.db_path)
        accounts = load_accounts(self.db_path)

        account_matches: Dict[str, List[RuleMatch]] = {}
        for m in matches:
            primary = m.affected_accounts[0] if m.affected_accounts else "UNKNOWN"
            account_matches.setdefault(primary, []).append(m)

        alerts = []
        for acc, acc_matches in account_matches.items():
            risk     = compute_risk(acc_matches)
            alert_id = f"ALT-{acc[:6]}-{datetime.now().strftime('%H%M%S')}"
            acc_info = accounts.get(acc, {})
            alerts.append({
                "alert_id":          alert_id,
                "primary_account":   acc,
                "primary_name":      acc_info.get("account_name", "Unknown"),
                "risk_level":        risk.risk_level,
                "risk_score":        risk.total_score,
                "typologies":        risk.typologies_matched,
                "total_amount":      sum(m.total_amount for m in acc_matches),
                "transaction_count": sum(len(m.transaction_ids) for m in acc_matches),
                "matches":           acc_matches,
                "risk_obj":          risk,
            })
            self.logger.log(
                "ALERT_CREATED",
                f"Alert {alert_id}: {risk.risk_level} risk | ${sum(m.total_amount for m in acc_matches):,.0f}",
                alert_id=alert_id,
                metadata={"risk_score": risk.total_score, "typologies": risk.typologies_matched},
                severity=risk.risk_level,
            )

        alerts.sort(key=lambda x: x["risk_score"], reverse=True)
        self.logger.log("ENGINE_RUN", f"Completed: {len(alerts)} alerts",
                        metadata={"alert_count": len(alerts)})
        return alerts

    def get_evidence_package(self, alert: Dict) -> EvidencePackage:
        self.logger.log("EVIDENCE_BUILD",
                        f"Building evidence for {alert['alert_id']}",
                        alert_id=alert["alert_id"])
        return build_evidence_package(
            matches=alert["matches"],
            risk_score=alert["risk_obj"],
            alert_id=alert["alert_id"],
            primary_account=alert["primary_account"],
            primary_name=alert["primary_name"],
            db_path=self.db_path,
        )

    def generate_sar(self, package: EvidencePackage,
                     model: Optional[str] = None) -> str:
        self.logger.log("SAR_GENERATION",
                        f"SAR initiated for {package.alert_id}",
                        alert_id=package.alert_id)
        narrative = generate_sar_narrative(package, model=model)
        self.logger.log("SAR_COMPLETE",
                        f"SAR generated ({len(narrative)} chars)",
                        alert_id=package.alert_id)
        return narrative

    def get_transactions(self, account: Optional[str] = None) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        if account:
            rows = conn.execute(
                "SELECT * FROM transactions "
                "WHERE sender_account=? OR receiver_account=? ORDER BY timestamp",
                (account, account),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM transactions ORDER BY timestamp"
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_db_stats(self) -> Dict:
        conn = sqlite3.connect(self.db_path)
        stats = {
            "total_transactions":   conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0],
            "flagged_transactions": conn.execute("SELECT COUNT(*) FROM transactions WHERE flagged=1").fetchone()[0],
            "total_accounts":       conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0],
            "total_volume":         conn.execute("SELECT COALESCE(SUM(amount),0) FROM transactions").fetchone()[0],
            "suspicious_volume":    conn.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE flagged=1").fetchone()[0],
            "typology_counts":      {},
        }
        rows = conn.execute(
            "SELECT typology, COUNT(*) FROM transactions "
            "WHERE typology IS NOT NULL GROUP BY typology"
        ).fetchall()
        stats["typology_counts"] = {r[0]: r[1] for r in rows}
        conn.close()
        return stats

    def get_ollama_status(self) -> Dict:
        return check_ollama_status()

    def get_audit_logs(self, alert_id: Optional[str] = None,
                       limit: int = 100) -> List[Dict]:
        return self.logger.get_logs(alert_id=alert_id, limit=limit)
