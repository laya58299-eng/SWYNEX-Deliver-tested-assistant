# Data Sources & Provenance

All inputs used by the Support Knowledge Assistant are strictly limited to the official project datasets provided for the **SWYNEX Artificial Intelligence Internship — Support Knowledge Assistant (Simulated)** project. No external, scraped, or unverified third-party data sources are used.

## Supplied Input Files (`data/`)

| File Name | Format | Role in Assistant | Provenance & Usage Notes |
| :--- | :--- | :--- | :--- |
| `practice-data.csv` | CSV | Primary Support Knowledge Base | Supplied by SWYNEX for Task 4. Used as the sole source of verified support records and grounded answers. |
| `data-dictionary (2).csv` | CSV | Schema & Field Reference | Supplied by SWYNEX for Task 4. Defines field structures, expected attributes, and data types for validation. |
| `mock-input (1).json` | JSON | Evaluation & Mock Test Queries | Supplied by SWYNEX for Task 4. Used to evaluate intent matching, grounding accuracy, and refusal guardrails. |

## Excluded Assignment Files (Not Committed)

- **Task Brief (PDF)** and **Learning Guide (PDF):** Official SWYNEX assignment instructions kept locally for reference and excluded from version control so the repository contains only executable code, permitted datasets, and validation artifacts.

## Governance & Grounding Rules

1. **Closed-World Constraint:** The assistant answers queries exclusively by retrieving matching records from `practice-data.csv`.
2. **No Synthetic Knowledge Injection:** Any query outside the scope of `practice-data.csv` triggers a deterministic refusal fallback (`FALLBACK_RESPONSE`) rather than generating unverified claims.
3. **Traceability:** Every `answered` output cites its exact source record ID from `practice-data.csv`.
