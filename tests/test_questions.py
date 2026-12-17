import pytest
import yaml

from rag.models import Evidence
from rag.questions import load_questions

QUOTE = "Hybrid search combines dense vectors with keyword matching scores"
PAPER_TEXT = {"2401.00001": f"Intro.\nHYBRID search combines\ndense vectors with keyword matching scores, we find."}


def question(**changes):
    base = {
        "id": "q01",
        "kind": "concept",
        "split": "dev",
        "text": {"es": "¿Qué combina la búsqueda híbrida?", "en": "What does hybrid search combine?"},
        "evidence": [{"paper_id": "2401.00001", "quote": QUOTE}],
        "reviewed": False,
    }
    return {**base, **changes}


def load(tmp_path, *entries):
    path = tmp_path / "questions.yaml"
    path.write_text(yaml.safe_dump(list(entries), allow_unicode=True), encoding="utf-8")
    return load_questions(path, PAPER_TEXT)


def test_loads_question_and_quote_check_ignores_case_and_line_breaks(tmp_path):
    [loaded] = load(tmp_path, question())
    assert loaded.text["es"] == "¿Qué combina la búsqueda híbrida?"
    assert loaded.evidence == [Evidence("2401.00001", QUOTE)]
    assert loaded.reviewed is False


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"evidence": [{"paper_id": "2401.00001", "quote": "These eight words are not in that paper"}]}, "2401.00001"),
        ({"evidence": [{"paper_id": "9999.99999", "quote": QUOTE}]}, "9999.99999"),
        ({"evidence": [{"paper_id": "2401.00001", "quote": "Hybrid search combines dense"}]}, "8 words"),
        ({"text": {"en": "Only English?"}}, "es"),
        ({"text": {"es": "¿Solo español?", "en": "  "}}, "en"),
        ({"evidence": []}, "evidence"),
        ({"split": "unanswerable"}, "unanswerable"),
        ({"kind": "unanswerable", "split": "unanswerable"}, "evidence"),
        ({"kind": "trivia"}, "kind"),
    ],
)
def test_rejects_invalid_question_naming_it(tmp_path, changes, reason):
    with pytest.raises(ValueError, match=rf"q01.*{reason}"):
        load(tmp_path, question(**changes))


def test_accepts_unanswerable_without_evidence(tmp_path):
    entry = question(kind="unanswerable", split="unanswerable", evidence=[])
    assert load(tmp_path, entry)[0].evidence == []


def test_rejects_duplicate_ids(tmp_path):
    with pytest.raises(ValueError, match="q01.*duplicate"):
        load(tmp_path, question(), question())


ALTERNATIVE = "dense vectors with keyword matching scores, we find"


def test_loads_alternative_quotes_for_the_same_evidence(tmp_path):
    evidence = [{"paper_id": "2401.00001", "quote": QUOTE}]
    evidence[0]["alternatives"] = [{"paper_id": "2401.00001", "quote": ALTERNATIVE}]
    [loaded] = load(tmp_path, question(evidence=evidence))
    assert loaded.evidence[0].quotes == [QUOTE, ALTERNATIVE]


def test_checks_alternative_quotes_too(tmp_path):
    evidence = [{"paper_id": "2401.00001", "quote": QUOTE}]
    evidence[0]["alternatives"] = [{"paper_id": "2401.00001", "quote": "eight words that nobody wrote in any paper"}]
    with pytest.raises(ValueError, match="q01.*not found"):
        load(tmp_path, question(evidence=evidence))
