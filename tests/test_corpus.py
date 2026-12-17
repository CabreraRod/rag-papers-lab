import pytest
import yaml

from rag import corpus
from rag.cli import main
from rag.corpus import fetch_paper, is_open_license, load_papers
from rag.models import Paper

CC_BY = "http://creativecommons.org/licenses/by/4.0/"
CLOSED = "http://arxiv.org/licenses/nonexclusive-distrib/1.0/"


def entry(arxiv_id, license=CC_BY):
    return {
        "arxiv_id": arxiv_id,
        "version": 1,
        "title": "A title",
        "authors": ["Ana Pérez"],
        "license": license,
    }


def write_papers(path, *entries):
    path.write_text(yaml.safe_dump(list(entries), allow_unicode=True), encoding="utf-8")
    return path


def record(license):
    return f"""<?xml version="1.0"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><GetRecord><record><metadata>
<arXivRaw xmlns="http://arxiv.org/OAI/arXivRaw/">
  <id>2401.00001</id>
  <version version="v1"><size>1kb</size></version>
  <version version="v10"><size>1kb</size></version>
  <title>Chunking
    and Retrieval</title>
  <authors>Ana P\u00e9rez, Bo Li and Cy Young</authors>
  <license>{license}</license>
</arXivRaw></metadata></record></GetRecord></OAI-PMH>"""


@pytest.mark.parametrize(
    "uri,ok",
    [
        (CC_BY, True),
        ("https://creativecommons.org/licenses/by/4.0/", True),
        ("http://creativecommons.org/licenses/by-sa/4.0/", True),
        ("http://creativecommons.org/publicdomain/zero/1.0/", True),
        ("http://creativecommons.org/licenses/by-nc-nd/4.0/", False),
        ("http://creativecommons.org/licenses/by-nc-sa/4.0/", False),
        (CLOSED, False),
        ("", False),
    ],
)
def test_is_open_license(uri, ok):
    assert is_open_license(uri) is ok


def test_load_papers_returns_typed_papers(tmp_path):
    path = write_papers(tmp_path / "papers.yaml", entry("2401.00001"))
    assert load_papers(path) == [Paper("2401.00001", 1, "A title", ["Ana Pérez"], CC_BY)]


def test_load_papers_rejects_closed_license(tmp_path):
    path = write_papers(tmp_path / "papers.yaml", entry("2005.11401", CLOSED))
    with pytest.raises(ValueError, match="2005.11401"):
        load_papers(path)


def test_load_papers_rejects_duplicate_ids(tmp_path):
    path = write_papers(tmp_path / "papers.yaml", entry("2401.00001"), entry("2401.00001"))
    with pytest.raises(ValueError, match="duplicate"):
        load_papers(path)


def test_fetch_paper_reads_latest_version_and_license(monkeypatch):
    monkeypatch.setattr(corpus, "_get", lambda arxiv_id: record(CC_BY))
    assert fetch_paper("2401.00001") == Paper(
        "2401.00001", 10, "Chunking and Retrieval", ["Ana Pérez", "Bo Li", "Cy Young"], CC_BY
    )


def test_fetch_unknown_paper_names_the_id(monkeypatch):
    error = '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="idDoesNotExist"/></OAI-PMH>'
    monkeypatch.setattr(corpus, "_get", lambda arxiv_id: error)
    with pytest.raises(ValueError, match="9999.99999"):
        fetch_paper("9999.99999")


def test_add_paper_appends_to_the_list(tmp_path, monkeypatch):
    monkeypatch.setattr(corpus, "_get", lambda arxiv_id: record(CC_BY))
    path = write_papers(tmp_path / "papers.yaml", entry("2312.00001"))
    assert main(["add-paper", "2401.00001", "--papers", str(path)]) == 0
    assert [p.arxiv_id for p in load_papers(path)] == ["2312.00001", "2401.00001"]


def test_add_paper_refuses_closed_license_and_leaves_list_alone(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(corpus, "_get", lambda arxiv_id: record(CLOSED))
    path = write_papers(tmp_path / "papers.yaml", entry("2312.00001"))
    before = path.read_bytes()
    assert main(["add-paper", "2401.00001", "--papers", str(path)]) == 1
    assert path.read_bytes() == before
    assert "2401.00001" in capsys.readouterr().err
