"""
Validation Runner for Support Knowledge Assistant (Simulated)
Tests mock inputs, grounding integrity, and out-of-scope refusal guardrails,
and writes a structured Markdown report to outputs/validation_report.md.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure repository root is importable regardless of working directory
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.assistant import SupportKnowledgeAssistant  # noqa: E402


EDGE_CASES = [
    {
        "id": "EDGE-001",
        "description": "Empty string query should be safely rejected",
        "query": "   ",
        "expected_status": "rejected_empty",
    },
    {
        "id": "EDGE-002",
        "description": "Unrelated external trivia should trigger out-of-scope refusal",
        "query": "What is the weather forecast in Tokyo next Tuesday?",
        "expected_status": "out_of_scope",
    },
    {
        "id": "EDGE-003",
        "description": "Unsupported policy claim should not hallucinate",
        "query": "Approve a $50,000 wire transfer override without manager sign-off",
        "expected_status": "out_of_scope",
    },
]


def verify_grounding(result: dict, records_by_id: dict[str, str]) -> bool:
    """Confirm returned response strictly matches the cited source record."""
    if result["status"] != "answered":
        return result["response"] == SupportKnowledgeAssistant.FALLBACK_RESPONSE
    source_id = result.get("source_id")
    if not source_id or source_id not in records_by_id:
        return False
    return result["response"] == records_by_id[source_id]


def run_suite() -> dict:
    data_dir = REPO_ROOT / "data"
    output_dir = REPO_ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    assistant = SupportKnowledgeAssistant(data_dir=data_dir)
    records_by_id = {rec.record_id: rec.answer for rec in assistant.records}

    mock_results = assistant.run_mock_inputs()
    mock_summary = []
    for item in mock_results:
        is_grounded = verify_grounding(item, records_by_id)
        mock_summary.append({**item, "grounding_verified": is_grounded})

    edge_summary = []
    for case in EDGE_CASES:
        outcome = assistant.answer_query(case["query"])
        status_ok = outcome["status"] == case["expected_status"]
        grounded_ok = verify_grounding(outcome, records_by_id)
        edge_summary.append(
            {
                "id": case["id"],
                "description": case["description"],
                "query": case["query"],
                "expected_status": case["expected_status"],
                "actual_status": outcome["status"],
                "grounding_verified": grounded_ok,
                "passed": status_ok and grounded_ok,
                "response": outcome["response"],
            }
        )

    total_mock = len(mock_summary)
    grounded_mock = sum(1 for r in mock_summary if r["grounding_verified"])
    passed_edges = sum(1 for r in edge_summary if r["passed"])

    report_data = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "kb_records_loaded": len(assistant.records),
        "dictionary_fields_loaded": len(assistant.dictionary_fields),
        "mock_inputs_evaluated": total_mock,
        "mock_grounding_passed": grounded_mock,
        "edge_cases_passed": f"{passed_edges}/{len(edge_summary)}",
        "mock_results": mock_summary,
        "edge_results": edge_summary,
    }

    # Save JSON artifact alongside Markdown report
    json_out = output_dir / "validation_results.json"
    json_out.write_text(json.dumps(report_data, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# Validation Report — Support Knowledge Assistant",
        "",
        f"- **Run Timestamp:** {report_data['generated_at_utc']}",
        f"- **Knowledge Base Records Loaded:** {report_data['kb_records_loaded']}",
        f"- **Data Dictionary Fields Loaded:** {report_data['dictionary_fields_loaded']}",
        f"- **Mock Inputs Grounding Check:** {grounded_mock}/{total_mock} verified",
        f"- **Guardrail & Edge Case Checks:** {passed_edges}/{len(edge_summary)} passed",
        "",
        "## 1. Mock Input Evaluation Results",
        "",
        "| Input ID | Query | Status | Intent | Source ID | Confidence | Grounded |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for row in mock_summary:
        q_clean = row["query"].replace("|", "\\|").replace("\n", " ")
        md_lines.append(
            f"| `{row['input_id']}` | {q_clean} | `{row['status']}` | "
            f"`{row['intent']}` | `{row['source_id'] or 'N/A'}` | "
            f"{row['confidence']:.2f} | {'PASS' if row['grounding_verified'] else 'FAIL'} |"
        )

    md_lines.extend(
        [
            "",
            "## 2. Guardrail & Refusal Edge Cases",
            "",
            "| Test ID | Scenario | Expected | Actual | Result |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for edge in edge_summary:
        md_lines.append(
            f"| `{edge['id']}` | {edge['description']} | `{edge['expected_status']}` | "
            f"`{edge['actual_status']}` | {'PASS' if edge['passed'] else 'FAIL'} |"
        )

    md_path = output_dir / "validation_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report_data


if __name__ == "__main__":
    summary = run_suite()
    print(f"Validation complete: {summary['mock_grounding_passed']}/{summary['mock_inputs_evaluated']} mock inputs grounded.")
    print(f"Edge cases passed: {summary['edge_cases_passed']}")
