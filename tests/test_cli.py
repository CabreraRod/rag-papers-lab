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
