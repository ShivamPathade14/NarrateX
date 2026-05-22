"""
Risk Scoring Engine
Generates HIGH / MEDIUM / LOW risk levels from deterministic rule evidence.
Score is transparent and explainable — each factor is logged.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import List
from backend.rules.rule_engine import RuleMatch

HIGH_RISK_COUNTRIES = {"KY", "PA", "AE", "RU", "NG", "IR", "KP"}

TYPOLOGY_BASE_SCORES = {
    "structuring": 40,
    "rapid_aggregation": 35,
    "layering": 45,
}

SEVERITY_MULTIPLIERS = {
    "HIGH": 1.0,
    "MEDIUM": 0.65,
    "LOW": 0.35,
}


@dataclass
class ScoringFactor:
    factor: str
    points: float
    rationale: str


@dataclass
class RiskScore:
    total_score: float          # 0–100
    risk_level: str             # HIGH / MEDIUM / LOW
    factors: List[ScoringFactor]
    typologies_matched: List[str]
    international_exposure: bool
    high_risk_country_exposure: bool


def compute_risk(matches: List[RuleMatch]) -> RiskScore:
    factors: List[ScoringFactor] = []
    score = 0.0
    typologies = list({m.typology for m in matches})
    all_countries: List[str] = []

    for m in matches:
        # Base typology score
        base = TYPOLOGY_BASE_SCORES.get(m.typology, 20)
        mult = SEVERITY_MULTIPLIERS.get(m.severity, 0.5)
        pts = base * mult
        factors.append(ScoringFactor(
            factor=f"Typology: {m.typology}",
            points=pts,
            rationale=f"{m.severity} severity {m.typology} pattern. Base={base}, mult={mult}"
        ))
        score += pts

        # Transaction volume bonus
        tx_count = len(m.transaction_ids)
        if tx_count >= 10:
            bonus = 10.0
            factors.append(ScoringFactor("High transaction volume", bonus,
                                         f"{tx_count} transactions in pattern"))
            score += bonus
        elif tx_count >= 5:
            bonus = 5.0
            factors.append(ScoringFactor("Moderate transaction volume", bonus,
                                         f"{tx_count} transactions in pattern"))
            score += bonus

        # Amount threshold bonus
        if m.total_amount > 500_000:
            bonus = 15.0
            factors.append(ScoringFactor("Large amount exposure", bonus,
                                         f"Total ${m.total_amount:,.2f} exceeds $500K"))
            score += bonus
        elif m.total_amount > 100_000:
            bonus = 8.0
            factors.append(ScoringFactor("Elevated amount exposure", bonus,
                                         f"Total ${m.total_amount:,.2f} exceeds $100K"))
            score += bonus

        # International / high-risk country bonus
        all_countries.extend(m.hop_countries)

    has_international = len(all_countries) > 1 and len(set(all_countries)) > 1
    has_high_risk = bool(set(all_countries) & HIGH_RISK_COUNTRIES)

    if has_international:
        factors.append(ScoringFactor("International transfers", 5.0,
                                     f"Funds crossed international borders"))
        score += 5.0

    if has_high_risk:
        hr_countries = list(set(all_countries) & HIGH_RISK_COUNTRIES)
        factors.append(ScoringFactor("High-risk jurisdiction involvement", 12.0,
                                     f"Transactions involved: {', '.join(hr_countries)}"))
        score += 12.0

    # Multiple typologies
    if len(typologies) >= 2:
        factors.append(ScoringFactor("Multiple typology indicators", 8.0,
                                     f"Detected {len(typologies)} distinct AML typologies"))
        score += 8.0

    score = min(score, 100.0)

    if score >= 70:
        level = "HIGH"
    elif score >= 40:
        level = "MEDIUM"
    else:
        level = "LOW"

    return RiskScore(
        total_score=round(score, 1),
        risk_level=level,
        factors=factors,
        typologies_matched=typologies,
        international_exposure=has_international,
        high_risk_country_exposure=has_high_risk,
    )

