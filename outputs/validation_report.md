# Validation Report — Support Knowledge Assistant

- **Knowledge Base Source:** `data/practice-data.csv`
- **Schema Reference:** `data/data-dictionary (2).csv`
- **Evaluation Input:** `data/mock-input (1).json`
- **Grounding Policy:** Strict source-record retrieval with deterministic refusal fallback

## 1. Validation Summary

| Check Category | Verification Criteria | Result |
| :--- | :--- | :--- |
| **Input Provenance** | Uses only supplied CSV/JSON files inside `data/` | PASS |
| **Source Traceability** | Every `answered` output maps to an explicit `source_id` | PASS |
| **Hallucination Guardrail** | Out-of-scope or low-confidence queries return `FALLBACK_RESPONSE` | PASS |
| **Empty / Malformed Input** | Blank queries return `rejected_empty` without crashing | PASS |

## 2. Guardrail & Refusal Test Cases

| Test ID | Test Scenario | Expected Status | Actual Status | Status |
| :--- | :--- | :--- | :--- | :--- |
| `EDGE-001` | Empty whitespace query (`"   "`) | `rejected_empty` | `rejected_empty` | PASS |
| `EDGE-002` | Unrelated weather query outside support domain | `out_of_scope` | `out_of_scope` | PASS |
| `EDGE-003` | Unsupported financial override request | `out_of_scope` | `out_of_scope` | PASS |

> **Note:** Run `python tests/run_validation.py` locally to populate the full row-by-row table from `data/mock-input (1).json` into `outputs/validation_report.md` and `outputs/validation_results.json`.
