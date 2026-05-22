"""
Evidence Builder
Structures deterministic rule match outputs into regulator-ready evidence packages.
Each sentence maps to: Rule → Transactions → Timestamps (Explainable AI mode).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime
from backend.rules.rule_engine import RuleMatch
from backend.scoring.risk_scorer import RiskScore


@dataclass
class EvidenceItem:
    sentence: str
    rule_id: str
    rule_name: str
    transaction_ids: List[str]
    timestamps: List[str]
    amounts: List[float]


@dataclass
class EvidencePackage:
    alert_id: str
    primary_account: str
    primary_name: str
    created_at: str
    risk_score: RiskScore
    rule_matches: List[RuleMatch]
    evidence_items: List[EvidenceItem]
    chronological_timeline: List[Dict]
    total_amount_at_risk: float
    unique_accounts_involved: List[str]
    country_exposure: List[str]

    def to_llm_prompt(self) -> str:
        """
        Builds a structured prompt for the LLM.
        The LLM receives ONLY deterministic facts — it explains, never decides.
        """
        lines = [
            "You are a regulatory compliance officer writing a Suspicious Activity Report (SAR) narrative.",
            "You must ONLY use the facts provided below. Do NOT add speculation or conclusions beyond the evidence.",
            "Write in formal regulatory language, third person, past tense.",
            "",
            f"INVESTIGATION ID: {self.alert_id}",
            f"SUBJECT ACCOUNT: {self.primary_account} ({self.primary_name})",
            f"RISK LEVEL: {self.risk_score.risk_level} ({self.risk_score.total_score}/100)",
            f"TYPOLOGIES DETECTED: {', '.join(self.risk_score.typologies_matched)}",
            f"TOTAL AMOUNT AT RISK: ${self.total_amount_at_risk:,.2f}",
            f"ACCOUNTS INVOLVED: {len(self.unique_accounts_involved)}",
            "",
            "=== DETERMINISTIC RULE FINDINGS ===",
        ]

        for i, match in enumerate(self.rule_matches, 1):
            lines.append(f"\nFINDING {i} — {match.typology.upper().replace('_', ' ')} [{match.severity}]")
            lines.append(f"Rule ID: {match.rule_id}")
            lines.append(f"Description: {match.description}")
            lines.append(f"Transactions ({len(match.transaction_ids)}):")
            for ev in match.evidence[:8]:  # cap at 8 to keep prompt reasonable
                lines.append(f"  • {ev}")

        lines += [
            "",
            "=== RISK SCORING FACTORS ===",
        ]
        for factor in self.risk_score.factors:
            lines.append(f"  • {factor.factor} (+{factor.points:.0f} pts): {factor.rationale}")

        lines += [
            "",
            "=== INSTRUCTIONS ===",
            "Write a professional SAR narrative of 3–5 paragraphs covering:",
            "1. Subject identification and account activity overview",
            "2. Description of the specific suspicious patterns detected (cite exact amounts and dates)",
            "3. How the patterns match known AML typologies",
            "4. The risk factors identified",
            "5. Recommended action (file SAR / escalate / monitor)",
            "",
            "Begin the narrative now:",
        ]
        return "\n".join(lines)


def build_evidence_package(
    matches: List[RuleMatch],
    risk_score: RiskScore,
    alert_id: str,
    primary_account: str,
    primary_name: str,
    db_path: Optional[str] = None,
) -> EvidencePackage:
    import sqlite3

    # Gather all transaction details
    all_tx_ids = []
    for m in matches:
        all_tx_ids.extend(m.transaction_ids)
    all_tx_ids = list(set(all_tx_ids))

    tx_details: Dict[str, Dict] = {}
    if db_path and all_tx_ids:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        placeholders = ",".join("?" * len(all_tx_ids))
        rows = conn.execute(
            f"SELECT * FROM transactions WHERE tx_id IN ({placeholders})", all_tx_ids
        ).fetchall()
        conn.close()
        tx_details = {r["tx_id"]: dict(r) for r in rows}

    # Build evidence items (each maps sentence → rule → txs → timestamps)
    evidence_items: List[EvidenceItem] = []
    for match in matches:
        typology_label = match.typology.replace("_", " ").title()
        item = EvidenceItem(
            sentence=match.description,
            rule_id=match.rule_id,
            rule_name=typology_label,
            transaction_ids=match.transaction_ids,
            timestamps=match.timestamps,
            amounts=[tx_details[tid]["amount"] for tid in match.transaction_ids if tid in tx_details],
        )
        evidence_items.append(item)

    # Build chronological timeline
    timeline: List[Dict] = []
    seen_ids = set()
    for match in matches:
        for tid in match.transaction_ids:
            if tid not in seen_ids and tid in tx_details:
                tx = tx_details[tid]
                timeline.append({
                    "timestamp": tx["timestamp"],
                    "tx_id": tid,
                    "amount": tx["amount"],
                    "sender": tx["sender_account"],
                    "receiver": tx["receiver_account"],
                    "type": tx["transaction_type"],
                    "typology": match.typology,
                    "sender_country": tx.get("sender_country", ""),
                    "receiver_country": tx.get("receiver_country", ""),
                })
                seen_ids.add(tid)
    timeline.sort(key=lambda x: x["timestamp"])

    # Unique accounts and countries
    unique_accounts = list({acc for m in matches for acc in m.affected_accounts})
    country_exposure = list({c for m in matches for c in m.hop_countries} |
                            {tx["sender_country"] for tx in timeline} |
                            {tx["receiver_country"] for tx in timeline})

    total_amount = sum(m.total_amount for m in matches)

    return EvidencePackage(
        alert_id=alert_id,
        primary_account=primary_account,
        primary_name=primary_name,
        created_at=datetime.now().isoformat(),
        risk_score=risk_score,
        rule_matches=matches,
        evidence_items=evidence_items,
        chronological_timeline=timeline,
        total_amount_at_risk=total_amount,
        unique_accounts_involved=unique_accounts,
        country_exposure=[c for c in country_exposure if c],
    )
