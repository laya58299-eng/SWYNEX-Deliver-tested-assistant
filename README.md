# SWYNEX-Deliver-tested-assistant
# Support Knowledge Assistant (Simulated) — Tested Deliverable

A grounded support knowledge assistant built using only the supplied project inputs (`data/practice-data.csv`, `data/data-dictionary (2).csv`, and `data/mock-input (1).json`). The assistant routes user queries to matching support records, cites the exact source record ID, and enforces a deterministic refusal fallback when a query falls outside the supplied knowledge base.

## Repository Structure

```text
SWYNEX-Deliver-tested-assistant/
├── data/
│   ├── SOURCES.md                 # Input file provenance and usage rules
│   ├── data-dictionary (2).csv    # Supplied field definitions
│   ├── mock-input (1).json        # Supplied test/mock support queries
│   └── practice-data.csv          # Supplied support knowledge base
├── src/
│   └── assistant.py               # Core intent matching & grounded response engine
├── tests/
│   └── run_validation.py          # Automated validation & grounding check suite
├── outputs/
│   └── validation_report.md       # Evidence of validation and guardrail checks
└── README.md
