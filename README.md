# SAR Narrative Reconstruction Engine
### Anti-Money Laundering Intelligence Platform

> **Deterministic-first AML investigation platform.** The rule engine decides suspicion. The LLM only narrates evidence.

---

## Architecture

```
sar_engine/
├── app.py                         # Streamlit dashboard (entry point)
├── requirements.txt
├── backend/
│   ├── orchestrator.py            # Main investigation coordinator
│   ├── rules/
│   │   └── rule_engine.py         # Deterministic AML typology detection
│   ├── scoring/
│   │   └── risk_scorer.py         # HIGH/MEDIUM/LOW risk scoring
│   ├── evidence/
│   │   └── evidence_builder.py    # Structured evidence packages
│   ├── audit/
│   │   └── audit_logger.py        # Immutable audit trail (SQLite)
│   └── llm/
│       └── sar_generator.py       # Ollama narrative generator + fallback
├── frontend/
│   └── network_graph.py           # Plotly transaction network visualisation
├── data/
│   └── generate_data.py           # Synthetic AML dataset generator
└── outputs/
    ├── aml.db                      # SQLite transaction database (auto-generated)
    └── audit.db                    # Audit log database (auto-generated)
```

---

## AML Typologies Implemented

| Typology | Rule | Threshold |
|---|---|---|
| **Structuring** | ≥5 transactions between $8,000–$9,999 within 72h from same sender | Below $10,000 CTR |
| **Rapid Aggregation** | ≥4 distinct sources → 1 account within 120 min, total ≥$15,000 | Speed + concentration |
| **Layering** | ≥3 international hops through ≥3 jurisdictions incl. ≥1 high-risk | Chain + jurisdiction |

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. (Optional) Start Ollama for AI-assisted narratives
```bash
# Install: https://ollama.com
ollama serve
ollama pull mistral   # or: llama3, phi3, gemma
```
> **If Ollama is not running**, the platform falls back to a deterministic template engine — fully functional, no LLM required.

### 3. Run the dashboard
```bash
streamlit run app.py
```

---

## Key Design Principles

### Deterministic-First
All AML suspicion decisions are made exclusively by the rule engine (`rule_engine.py`). The LLM receives only structured evidence and is explicitly instructed to explain — never to decide.

### Explainable AI (Regulator Mode)
Every sentence in the SAR narrative maps back to:
```
Sentence → Rule ID → Transaction IDs → Timestamps
```

### Risk Scoring Transparency
Each risk factor is logged with its point contribution and rationale:
- Typology base score × severity multiplier
- Transaction volume bonus
- Amount threshold bonus
- International / high-risk jurisdiction bonus
- Multiple typology co-occurrence bonus

### Audit Trail
All investigation events are logged immutably to `outputs/audit.db` with timestamp, event type, alert ID, severity, and metadata.

---

## Risk Levels

| Score | Level | Action |
|---|---|---|
| 70–100 | **HIGH** | Immediate SAR filing + account review |
| 40–69  | **MEDIUM** | 48h senior officer review + enhanced monitoring |
| 0–39   | **LOW** | 30-day enhanced monitoring |

---

## High-Risk Jurisdictions
`KY` (Cayman Islands) · `PA` (Panama) · `AE` (UAE) · `RU` (Russia) · `NG` (Nigeria) · `IR` (Iran) · `KP` (North Korea)

---

## Legal Notice
This platform is for **compliance research and educational purposes only**. Synthetic data only. Not for production AML use without qualified legal and compliance review.
