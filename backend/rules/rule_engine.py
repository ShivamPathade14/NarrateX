"""
AML Rule Engine - Deterministic Pattern Detection
All suspicion decisions are made HERE, never by the LLM.
"""
from __future__ import annotations
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import os

HIGH_RISK_COUNTRIES = {"KY", "PA", "AE", "RU", "NG", "IR", "KP"}
STRUCTURING_THRESHOLD = 10_000.0
STRUCTURING_WINDOW_HOURS = 72
STRUCTURING_MIN_TXS = 5
RAPID_AGG_WINDOW_MINUTES = 120
RAPID_AGG_MIN_SOURCES = 4
RAPID_AGG_MIN_TOTAL = 15_000.0
LAYERING_MIN_HOPS = 3
LAYERING_HIGH_RISK_WEIGHT = 2.0


@dataclass
class RuleMatch:
    rule_id: str
    typology: str
    description: str
    severity: str          # HIGH / MEDIUM / LOW
    affected_accounts: List[str]
    transaction_ids: List[str]
    evidence: List[str]
    timestamps: List[str]
    total_amount: float
    hop_countries: List[str] = field(default_factory=list)


def load_transactions(db_path: str) -> List[Dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM transactions ORDER BY timestamp").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def load_accounts(db_path: str) -> Dict[str, Dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM accounts").fetchall()
    conn.close()
    return {r["account_id"]: dict(r) for r in rows}


# ─────────────────────────────────────────────────────────────────────────────
# RULE 1 — STRUCTURING (Smurfing)
# ─────────────────────────────────────────────────────────────────────────────
def detect_structuring(txs: List[Dict]) -> List[RuleMatch]:
    """
    Detects multiple transactions just below the CTR threshold ($10,000)
    from the same sender within a rolling 72-hour window.
    """
    matches: List[RuleMatch] = []
    sender_txs: Dict[str, List[Dict]] = {}

    for tx in txs:
        if tx["amount"] < STRUCTURING_THRESHOLD * 0.70:
            continue  # Too small to be structuring
        sender_txs.setdefault(tx["sender_account"], []).append(tx)

    for sender, stxs in sender_txs.items():
        stxs.sort(key=lambda x: x["timestamp"])
        # Sliding window
        for i, anchor in enumerate(stxs):
            anchor_dt = datetime.fromisoformat(anchor["timestamp"])
            window_end = anchor_dt + timedelta(hours=STRUCTURING_WINDOW_HOURS)
            window_txs = [
                t for t in stxs[i:]
                if datetime.fromisoformat(t["timestamp"]) <= window_end
                   and t["amount"] < STRUCTURING_THRESHOLD
                   and t["amount"] >= STRUCTURING_THRESHOLD * 0.80
            ]
            if len(window_txs) >= STRUCTURING_MIN_TXS:
                total = sum(t["amount"] for t in window_txs)
                evidence = [
                    f"Transaction {t['tx_id'][:8]} for ${t['amount']:,.2f} on {t['timestamp'][:10]} "
                    f"(below $10,000 threshold by ${STRUCTURING_THRESHOLD - t['amount']:,.2f})"
                    for t in window_txs
                ]
                matches.append(RuleMatch(
                    rule_id=f"STR-{sender[:6]}",
                    typology="structuring",
                    description=(
                        f"Account {sender} made {len(window_txs)} transactions "
                        f"between ${STRUCTURING_THRESHOLD*0.80:,.0f}–${STRUCTURING_THRESHOLD-1:,.0f} "
                        f"within {STRUCTURING_WINDOW_HOURS}h. Total: ${total:,.2f}. "
                        f"Pattern consistent with CTR avoidance."
                    ),
                    severity="HIGH",
                    affected_accounts=list({t["sender_account"] for t in window_txs} |
                                           {t["receiver_account"] for t in window_txs}),
                    transaction_ids=[t["tx_id"] for t in window_txs],
                    evidence=evidence,
                    timestamps=[t["timestamp"] for t in window_txs],
                    total_amount=total,
                ))
                break  # One match per sender to avoid duplicates

    return matches


# ─────────────────────────────────────────────────────────────────────────────
# RULE 2 — RAPID AGGREGATION
# ─────────────────────────────────────────────────────────────────────────────
def detect_rapid_aggregation(txs: List[Dict]) -> List[RuleMatch]:
    """
    Detects funds from multiple distinct sources rapidly concentrating
    into a single account within a short window.
    """
    matches: List[RuleMatch] = []
    receiver_txs: Dict[str, List[Dict]] = {}

    for tx in txs:
        receiver_txs.setdefault(tx["receiver_account"], []).append(tx)

    for receiver, rtxs in receiver_txs.items():
        rtxs.sort(key=lambda x: x["timestamp"])
        for i, anchor in enumerate(rtxs):
            anchor_dt = datetime.fromisoformat(anchor["timestamp"])
            window_end = anchor_dt + timedelta(minutes=RAPID_AGG_WINDOW_MINUTES)
            window_txs = [
                t for t in rtxs[i:]
                if datetime.fromisoformat(t["timestamp"]) <= window_end
            ]
            unique_sources = {t["sender_account"] for t in window_txs}
            total = sum(t["amount"] for t in window_txs)

            if len(unique_sources) >= RAPID_AGG_MIN_SOURCES and total >= RAPID_AGG_MIN_TOTAL:
                duration_min = (
                    datetime.fromisoformat(window_txs[-1]["timestamp"]) -
                    datetime.fromisoformat(window_txs[0]["timestamp"])
                ).seconds // 60
                evidence = [
                    f"${t['amount']:,.2f} received from {t['sender_account']} "
                    f"({t['sender_country']}) at {t['timestamp'][11:16]}"
                    for t in window_txs
                ]
                matches.append(RuleMatch(
                    rule_id=f"RAG-{receiver[:6]}",
                    typology="rapid_aggregation",
                    description=(
                        f"Account {receiver} received ${total:,.2f} from "
                        f"{len(unique_sources)} distinct sources in {duration_min} minutes. "
                        f"Rapid aggregation pattern detected."
                    ),
                    severity="HIGH",
                    affected_accounts=[receiver] + list(unique_sources),
                    transaction_ids=[t["tx_id"] for t in window_txs],
                    evidence=evidence,
                    timestamps=[t["timestamp"] for t in window_txs],
                    total_amount=total,
                ))
                break

    return matches


# ─────────────────────────────────────────────────────────────────────────────
# RULE 3 — LAYERING (Shell company chain / international hops)
# ─────────────────────────────────────────────────────────────────────────────
def detect_layering(txs: List[Dict]) -> List[RuleMatch]:
    """
    Detects funds moving through a chain of accounts across multiple jurisdictions,
    especially through high-risk countries, with each hop slightly reducing the amount
    (fee-like deductions consistent with pass-through behavior).

    False-positive reduction is applied at the result level: only chains that
    satisfy all three of (a) ≥1 high-risk country, (b) progressive amount
    reduction, and (c) ≥3 unique jurisdictions are reported. This keeps the
    DFS exhaustive while cutting noise at output time.
    """
    matches: List[RuleMatch] = []
    # Build adjacency: sender → list of (receiver, tx)
    graph: Dict[str, List[Tuple[str, Dict]]] = {}
    for tx in txs:
        graph.setdefault(tx["sender_account"], []).append((tx["receiver_account"], tx))

    visited_chains = set()

    def dfs(account: str, chain: List[Dict], depth: int):
        if depth >= LAYERING_MIN_HOPS:
            chain_key = tuple(t["tx_id"] for t in chain)
            if chain_key in visited_chains:
                return
            visited_chains.add(chain_key)

            countries = [chain[0]["sender_country"]] + [t["receiver_country"] for t in chain]
            high_risk_count = sum(1 for c in countries if c in HIGH_RISK_COUNTRIES)
            amounts = [t["amount"] for t in chain]
            # Check for progressive amount reduction (pass-through characteristic)
            is_decreasing = all(amounts[i] >= amounts[i + 1] * 0.80 for i in range(len(amounts) - 1))
            unique_countries = len(set(countries))

            if high_risk_count >= 1 and is_decreasing and unique_countries >= 3:
                total = chain[0]["amount"]
                evidence = []
                for hop_idx, t in enumerate(chain):
                    evidence.append(
                        f"Hop {hop_idx+1}: ${t['amount']:,.2f} from {t['sender_account']} "
                        f"({t['sender_country']}) → {t['receiver_account']} "
                        f"({t['receiver_country']}) on {t['timestamp'][:10]}"
                    )
                severity = "HIGH" if high_risk_count >= 2 else "MEDIUM"
                matches.append(RuleMatch(
                    rule_id=f"LAY-{chain[0]['sender_account'][:6]}",
                    typology="layering",
                    description=(
                        f"{len(chain)}-hop layering chain detected. Funds of ${total:,.2f} "
                        f"traversed {unique_countries} jurisdictions including "
                        f"{high_risk_count} high-risk countr{'y' if high_risk_count==1 else 'ies'}. "
                        f"Progressive amount reduction observed."
                    ),
                    severity=severity,
                    affected_accounts=([chain[0]["sender_account"]] +
                                       [t["receiver_account"] for t in chain]),
                    transaction_ids=[t["tx_id"] for t in chain],
                    evidence=evidence,
                    timestamps=[t["timestamp"] for t in chain],
                    total_amount=total,
                    hop_countries=countries,
                ))
        if depth < 6 and account in graph:
            for next_acc, tx in graph[account]:
                if not any(t["sender_account"] == next_acc for t in chain):  # No cycles
                    dfs(next_acc, chain + [tx], depth + 1)

    intl_txs = [t for t in txs if t["sender_country"] != t["receiver_country"]]
    starting_accounts = {t["sender_account"] for t in intl_txs}

    for acc in starting_accounts:
        dfs(acc, [], 0)

    # Deduplicate — keep longest chain per starting account
    seen_starts: Dict[str, RuleMatch] = {}
    for m in matches:
        start = m.affected_accounts[0]
        if start not in seen_starts or len(m.transaction_ids) > len(seen_starts[start].transaction_ids):
            seen_starts[start] = m

    return list(seen_starts.values())


# ─────────────────────────────────────────────────────────────────────────────
# ORCHESTRATOR
# ─────────────────────────────────────────────────────────────────────────────
def run_rule_engine(db_path: str) -> List[RuleMatch]:
    txs = load_transactions(db_path)
    all_matches: List[RuleMatch] = []
    all_matches.extend(detect_structuring(txs))
    all_matches.extend(detect_rapid_aggregation(txs))
    all_matches.extend(detect_layering(txs))
    return all_matches


if __name__ == "__main__":
    db = os.path.join(os.path.dirname(__file__), "..", "outputs", "aml.db")
    matches = run_rule_engine(db)
    for m in matches:
        print(f"[{m.severity}] {m.typology.upper()} | {m.rule_id} | ${m.total_amount:,.2f}")
        print(f"  {m.description}")
