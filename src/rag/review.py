"""Finding correct passages the labels missed, and scoring a run again without searching."""

import random
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from rag.evaluate import Run, score
from rag.metrics import matches
from rag.models import Hit, Question
from rag.retrieval import SearchResult


@dataclass(frozen=True)
class Candidate:
    """A passage some variant ranked high. It deliberately does not say which one."""

    question_id: str
    chunk_id: str


def pool(run: Run, questions: list[Question], texts: dict[str, str], top: int = 5) -> list[Candidate]:
    """Top passages of every variant that no quote marks as correct yet, shuffled."""
    by_id = {question.id: question for question in questions}
    found: set[Candidate] = set()
    for record in run.records:
        question = by_id.get(record.question_id)
        if question is None:
            continue
        quotes = [quote for item in question.evidence for quote in item.quotes]
        for chunk_id in record.chunk_ids[:top]:
            if not any(matches(texts[chunk_id], quote) for quote in quotes):
                found.add(Candidate(question.id, chunk_id))
    ordered = sorted(found, key=lambda c: (c.question_id, c.chunk_id))
    random.Random(0).shuffle(ordered)
    return ordered


def rescore(run: Run, questions: list[Question], texts: dict[str, str]) -> Run:
    """Recompute every metric from the saved rankings with the current labels."""
    by_id = {question.id: question for question in questions}
    records = []
    for record in run.records:
        hits = [Hit(chunk_id, 0.0) for chunk_id in record.chunk_ids]
        result = SearchResult(hits, record.timings_ms)
        records.append(score(by_id[record.question_id], record.language, record.variant, result, texts))
    config = {**run.config, "rescored_from": run.created_at}
    return replace(run, created_at=datetime.now(UTC).isoformat(timespec="milliseconds"), config=config, records=records)


@dataclass(frozen=True)
class Verdict:
    """The author's judgment of one answer. None means not judged yet."""

    question_id: str
    faithful: bool | None  # says only what the passages say
    citations_support: bool | None  # every citation backs what it is attached to
    abstained: bool  # said the papers do not answer it


def summary(verdicts: list[Verdict], questions: list[Question]) -> str:
    """Answer quality, kept apart for questions the papers answer and for those they do not."""
    split = {question.id: question.split for question in questions}
    answerable = [v for v in verdicts if split.get(v.question_id) != "unanswerable"]
    unanswerable = [v for v in verdicts if split.get(v.question_id) == "unanswerable"]
    answered = [v for v in answerable if not v.abstained]
    lines = [
        f"Answerable: {len(answerable)} questions, {len(answered)} answered, "
        f"{len(answerable) - len(answered)} said not found",
        f"  {_judged('faithful', [v.faithful for v in answered])}, "
        f"{_judged('citations support the text', [v.citations_support for v in answered])}",
        f"Unanswerable: {len(unanswerable)} questions, "
        f"{sum(v.abstained for v in unanswerable)} said not found, "
        f"{sum(not v.abstained for v in unanswerable)} answered anyway",
    ]
    return "\n".join(lines)


def _judged(name: str, values: list[bool | None]) -> str:
    known = [value for value in values if value is not None]
    pending = len(values) - len(known)
    return f"{name} {sum(known)} of {len(known)} judged" + (f" ({pending} pending)" if pending else "")
