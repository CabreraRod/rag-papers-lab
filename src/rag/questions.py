"""Load the evaluation questions and refuse any that could corrupt the metrics."""

from pathlib import Path
from typing import get_args

import yaml

from rag.metrics import normalize
from rag.models import Evidence, Kind, Question, Split

LANGUAGES = ("es", "en")
MIN_QUOTE_WORDS = 8  # half of a shorter quote would match by chance


def load_questions(path: Path, paper_text: dict[str, str]) -> list[Question]:
    entries = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    searchable = {paper: f" {' '.join(normalize(text))} " for paper, text in paper_text.items()}
    questions: list[Question] = []
    seen: set[str] = set()
    for entry in entries:
        evidence = [_evidence(item) for item in entry["evidence"]]
        question = Question(**{**entry, "evidence": evidence})
        problem = "duplicate id" if question.id in seen else _problem(question, searchable)
        if problem:
            raise ValueError(f"{question.id}: {problem}")
        seen.add(question.id)
        questions.append(question)
    return questions


def _evidence(item: dict) -> Evidence:
    alternatives = [Evidence(**other) for other in item.get("alternatives", [])]
    return Evidence(item["paper_id"], item["quote"], alternatives)


def _problem(question: Question, searchable: dict[str, str]) -> str | None:
    if question.kind not in get_args(Kind):
        return f"unknown kind {question.kind!r}"
    if question.split not in get_args(Split):
        return f"unknown split {question.split!r}"
    if (question.kind == "unanswerable") != (question.split == "unanswerable"):
        return "kind and split must both be unanswerable, or neither"
    for language in LANGUAGES:
        if not question.text.get(language, "").strip():
            return f"missing text in {language}"
    if (question.kind == "unanswerable") == bool(question.evidence):
        return "only answerable questions have evidence, and they need at least one"
    quoted = [item for main in question.evidence for item in (main, *main.alternatives)]
    for item in quoted:
        words = normalize(item.quote)
        if len(words) < MIN_QUOTE_WORDS:
            return f"quote needs at least {MIN_QUOTE_WORDS} words: {item.quote!r}"
        if f" {' '.join(words)} " not in searchable.get(item.paper_id, ""):
            return f"quote not found in {item.paper_id}: {item.quote!r}"
    return None
