"""
Support Knowledge Assistant (Simulated)
Grounded response engine constrained strictly to supplied reference data.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "do", "does", "did",
    "can", "could", "would", "should", "how", "what", "when", "where",
    "why", "which", "who", "to", "for", "of", "in", "on", "at", "by",
    "with", "about", "my", "me", "i", "you", "your", "it", "this", "that",
    "please", "help", "need", "want", "tell", "give",
}


def tokenize(text: str) -> set[str]:
    """Extract normalized content keywords from text."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {t for t in tokens if len(t) > 1 and t not in STOPWORDS}


def resolve_data_file(data_dir: Path, base_stem: str, suffix: str) -> Path | None:
    """Find a data file even if browser download suffixes like ' (1)' exist."""
    exact = data_dir / f"{base_stem}{suffix}"
    if exact.exists():
        return exact
    matches = sorted(data_dir.glob(f"{base_stem}*{suffix}"))
    return matches[0] if matches else None


@dataclass
class KnowledgeRecord:
    """Single grounded entry loaded from the supplied dataset."""
    record_id: str
    intent: str
    question: str
    answer: str
    keywords: set[str] = field(default_factory=set)
    raw: dict[str, Any] = field(default_factory=dict)


class SupportKnowledgeAssistant:
    """Retrieves and formats strictly grounded answers from supplied CSV/JSON files."""

    FALLBACK_RESPONSE = (
        "I cannot verify an answer to that request using the supplied support "
        "knowledge base. Please rephrase with more specific details or escalate "
        "to a human support agent."
    )

    def __init__(self, data_dir: str | Path = "data", min_score: float = 0.25) -> None:
        self.data_dir = Path(data_dir)
        self.min_score = min_score
        self.records: list[KnowledgeRecord] = []
        self.dictionary_fields: list[dict[str, str]] = []
        self._load_resources()

    def _load_resources(self) -> None:
        dict_path = resolve_data_file(self.data_dir, "data-dictionary", ".csv")
        if dict_path:
            with dict_path.open("r", encoding="utf-8-sig", newline="") as f:
                self.dictionary_fields = list(csv.DictReader(f))

        kb_path = resolve_data_file(self.data_dir, "practice-data", ".csv")
        if not kb_path:
            raise FileNotFoundError(
                f"Could not find practice-data.csv inside {self.data_dir.resolve()}"
            )

        with kb_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader, start=1):
                norm = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}

                record_id = (
                    norm.get("id")
                    or norm.get("record_id")
                    or norm.get("ticket_id")
                    or f"REC-{idx:03d}"
                )
                intent = (
                    norm.get("intent")
                    or norm.get("category")
                    or norm.get("topic")
                    or "general_support"
                )
                question = (
                    norm.get("question")
                    or norm.get("query")
                    or norm.get("utterance")
                    or norm.get("title")
                    or norm.get("issue")
                    or ""
                )
                answer = (
                    norm.get("answer")
                    or norm.get("response")
                    or norm.get("resolution")
                    or norm.get("solution")
                    or norm.get("content")
                    or ""
                )

                # Fallback: concatenate text values if standard column names differ
                if not answer:
                    answer = " | ".join(f"{k}: {v}" for k, v in norm.items() if v)

                searchable_text = " ".join(
                    filter(None, [intent.replace("_", " "), question, answer])
                )
                self.records.append(
                    KnowledgeRecord(
                        record_id=record_id,
                        intent=intent,
                        question=question,
                        answer=answer,
                        keywords=tokenize(searchable_text),
                        raw=norm,
                    )
                )

    def _score_record(self, query_tokens: set[str], record: KnowledgeRecord) -> float:
        """Compute keyword overlap precision/recall score between query and record."""
        if not query_tokens or not record.keywords:
            return 0.0
        overlap = query_tokens & record.keywords
        if not overlap:
            return 0.0

        # Prioritize query coverage plus question-specific keyword match
        query_coverage = len(overlap) / len(query_tokens)
        question_tokens = tokenize(record.question)
        question_bonus = (
            0.2 * (len(query_tokens & question_tokens) / len(query_tokens))
            if question_tokens
            else 0.0
        )
        return round(min(1.0, query_coverage + question_bonus), 4)

    def answer_query(self, query: str) -> dict[str, Any]:
        """Return a grounded response object with source traceability."""
        cleaned = (query or "").strip()
        if not cleaned:
            return {
                "query": query,
                "status": "rejected_empty",
                "intent": "out_of_scope",
                "confidence": 0.0,
                "grounded": True,
                "source_id": None,
                "response": self.FALLBACK_RESPONSE,
            }

        query_tokens = tokenize(cleaned)
        ranked = sorted(
            (
                (self._score_record(query_tokens, rec), rec)
                for rec in self.records
            ),
            key=lambda item: item[0],
            reverse=True,
        )

        best_score, best_record = ranked[0] if ranked else (0.0, None)

        if best_record is None or best_score < self.min_score:
            return {
                "query": cleaned,
                "status": "out_of_scope",
                "intent": "unsupported_query",
                "confidence": best_score,
                "grounded": True,
                "source_id": None,
                "response": self.FALLBACK_RESPONSE,
            }

        return {
            "query": cleaned,
            "status": "answered",
            "intent": best_record.intent,
            "confidence": best_score,
            "grounded": True,
            "source_id": best_record.record_id,
            "response": best_record.answer,
        }

    def run_mock_inputs(self) -> list[dict[str, Any]]:
        """Load mock-input.json and evaluate every entry."""
        mock_path = resolve_data_file(self.data_dir, "mock-input", ".json")
        if not mock_path:
            raise FileNotFoundError(
                f"Could not find mock-input.json inside {self.data_dir.resolve()}"
            )

        with mock_path.open("r", encoding="utf-8-sig") as f:
            payload = json.load(f)

        items = payload if isinstance(payload, list) else payload.get("inputs", [payload])
        results: list[dict[str, Any]] = []

        for idx, item in enumerate(items, start=1):
            if isinstance(item, str):
                query_text = item
                input_id = f"MOCK-{idx:03d}"
            elif isinstance(item, dict):
                input_id = str(item.get("id") or item.get("input_id") or f"MOCK-{idx:03d}")
                query_text = str(
                    item.get("query")
                    or item.get("question")
                    or item.get("input")
                    or item.get("prompt")
                    or item.get("text")
                    or ""
                )
            else:
                continue

            outcome = self.answer_query(query_text)
            outcome["input_id"] = input_id
            results.append(outcome)

        return results


if __name__ == "__main__":
    assistant = SupportKnowledgeAssistant(data_dir="data")
    outputs = assistant.run_mock_inputs()
    print(json.dumps(outputs, indent=2,
