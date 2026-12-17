import yaml

from rag import ingest
from rag.cli import main
from tests_support import ARTICLE, paper_entry


def test_download_reports_each_paper_and_fails_if_one_is_unreadable(tmp_path, monkeypatch, capsys):
    papers = tmp_path / "papers.yaml"
    papers.write_text(yaml.safe_dump([paper_entry("2401.00001"), paper_entry("2401.00002")]))
    pages = {"2401.00001v1": ARTICLE, "2401.00002v1": "<html><body>No HTML</body></html>"}
    monkeypatch.setattr(ingest, "_get", lambda url: pages[url.rsplit("/", 1)[1]])

    code = main(["download", "--papers", str(papers), "--cache", str(tmp_path / "html")])

    out = capsys.readouterr()
    assert code == 1
    assert "2401.00001  1 sections  4 words" in out.out
    assert "2401.00002" in out.err


def test_check_questions_counts_groups_and_pending_reviews(tmp_path, monkeypatch, capsys):
    papers = tmp_path / "papers.yaml"
    papers.write_text(yaml.safe_dump([paper_entry("2401.00001")]))
    monkeypatch.setattr(ingest, "_get", lambda url: ARTICLE)
    entry = {"id": "u1", "kind": "unanswerable", "split": "unanswerable", "evidence": []}
    entry |= {"text": {"es": "¿Cuánto cuesta?", "en": "How much is it?"}, "reviewed": False}
    questions = tmp_path / "questions.yaml"
    questions.write_text(yaml.safe_dump([entry]))

    args = ["--papers", str(papers), "--cache", str(tmp_path), "--questions", str(questions)]
    assert main(["check-questions", *args]) == 0
    assert "dev 0, test 0, unanswerable 1, pending review 1" in capsys.readouterr().out
