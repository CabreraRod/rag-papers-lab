from dataclasses import replace
from http.client import IncompleteRead

import pytest
import yaml

from rag import cli, engine, ingest
from rag.cli import main
from rag.answer import Answer, AnswerUnavailable, Citation, Part, StoppedEarly
from rag.evaluate import load_run
from rag.models import Hit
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


def test_dropped_connection_is_reported_for_that_paper_only(tmp_path, monkeypatch, capsys):
    papers = tmp_path / "papers.yaml"
    papers.write_text(yaml.safe_dump([paper_entry("2401.00001"), paper_entry("2401.00002")]))

    def get(url):
        if "00001" in url:
            raise IncompleteRead(b"half")
        return ARTICLE

    monkeypatch.setattr(ingest, "_get", get)
    assert main(["download", "--papers", str(papers), "--cache", str(tmp_path)]) == 1
    out = capsys.readouterr()
    assert "2401.00001  failed" in out.err and "2401.00002  1 sections" in out.out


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
    assert "dev 0, test 0, dev2 0, test2 0, unanswerable 1, pending review 1" in capsys.readouterr().out


class FakeEmbedder:
    model_name = "fake-embedder"
    revision = "e1"

    def count_tokens(self, text):
        return len(text.split())

    def embed_query(self, text):
        return [1.0, 0.0]

    def embed_passages(self, texts):
        FakeEmbedder.embedded = texts
        return [[1.0, 0.0] for _ in texts]


class MemoryStore:
    chunks = []
    context = False

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        pass

    def has_context(self):
        return MemoryStore.context

    def replace_all(self, chunks, vectors, context=False):
        assert len(chunks) == len(vectors)
        MemoryStore.context = context
        MemoryStore.chunks = chunks

    def all_chunks(self):
        return MemoryStore.chunks

    def search(self, vector, k):
        return [Hit(c.id, 1.0) for c in MemoryStore.chunks][:k]


def use_fakes(monkeypatch):
    for module in (cli, engine):
        monkeypatch.setattr(module, "Embedder", FakeEmbedder)
        monkeypatch.setattr(module, "Store", MemoryStore)
    monkeypatch.setattr(engine, "Reranker", FakeReranker)


def test_index_then_search_shows_paper_section_and_text(tmp_path, monkeypatch, capsys):
    papers = tmp_path / "papers.yaml"
    papers.write_text(yaml.safe_dump([paper_entry("2401.00001")]))
    monkeypatch.setattr(ingest, "_get", lambda url: ARTICLE)
    use_fakes(monkeypatch)

    assert main(["index", "--papers", str(papers), "--cache", str(tmp_path)]) == 0
    assert "1 chunks from 1 papers" in capsys.readouterr().out

    assert main(["search", "passages", "--variant", "hybrid", "--papers", str(papers)]) == 0
    out = capsys.readouterr().out
    assert "2401.00001" in out and "1 Intro" in out and "Retrieval → finds passages" in out


def test_search_before_indexing_says_what_to_run(monkeypatch, capsys):
    use_fakes(monkeypatch)
    monkeypatch.setattr(MemoryStore, "chunks", [])
    assert main(["search", "passages"]) == 1
    assert "rag index" in capsys.readouterr().err


class FakeReranker:
    model_name = "fake-reranker"
    revision = "r1"

    def rerank(self, query, hits, texts):
        return hits


@pytest.fixture
def indexed(tmp_path, monkeypatch):
    """A one-paper corpus, indexed, with one reviewed question per split."""
    papers = tmp_path / "papers.yaml"
    papers.write_text(yaml.safe_dump([paper_entry("2401.00001")]))
    quote = "reranking improves the precision of the top results"
    page = ARTICLE.replace("Retrieval → finds passages", quote)
    monkeypatch.setattr(ingest, "_get", lambda url: page)
    use_fakes(monkeypatch)
    text = {"es": "¿Qué mejora reranking?", "en": "What does reranking improve?"}
    evidence = [{"paper_id": "2401.00001", "quote": quote}]
    base = {"kind": "concept", "text": text, "evidence": evidence, "reviewed": True}
    questions = tmp_path / "questions.yaml"
    questions.write_text(yaml.safe_dump([{"id": s, "split": s, **base} for s in ("dev", "test")]))
    shared = ["--papers", str(papers), "--cache", str(tmp_path)]
    assert main(["index", *shared]) == 0
    return [*shared, "--questions", str(questions), "--out", str(tmp_path / "runs")]


def test_evaluate_prints_the_table_and_saves_the_run(indexed, tmp_path, capsys):
    assert main(["evaluate", *indexed, "--k1", "0.9"]) == 0
    assert "| hybrid_rerank | en | 1.00 [1.00, 1.00]" in capsys.readouterr().out
    [saved] = (tmp_path / "runs").glob("*.json")
    run = load_run(saved)
    assert run.config["k1"] == 0.9 and run.config["split"] == "dev"
    assert {r.question_id for r in run.records} == {"dev"}


def test_evaluate_refuses_the_test_split_without_final(indexed, tmp_path, capsys):
    assert main(["evaluate", *indexed, "--split", "test"]) == 1
    assert "--final" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


def test_evaluate_refuses_an_index_that_does_not_match_the_papers(indexed, monkeypatch, capsys):
    stale = [replace(c, text="old text") for c in MemoryStore.chunks]
    monkeypatch.setattr(MemoryStore, "chunks", stale)
    assert main(["evaluate", *indexed]) == 1
    assert "rag index" in capsys.readouterr().err


def test_saved_run_records_what_is_needed_to_reproduce_it(indexed, tmp_path):
    assert main(["evaluate", *indexed]) == 0
    [saved] = (tmp_path / "runs").glob("*.json")
    config = load_run(saved).config
    assert len(config["chunks_sha256"]) == 64
    assert config["embedding_revision"] == "e1" and config["reranking_revision"] == "r1"


def test_index_with_context_embeds_it_and_records_it_in_the_run(indexed, tmp_path):
    papers_and_cache = indexed[:4]
    assert main(["index", *papers_and_cache, "--context"]) == 0
    assert FakeEmbedder.embedded[0].startswith("A title\n1 Intro\n")
    assert not MemoryStore.chunks[0].text.startswith("A title")
    assert main(["evaluate", *indexed]) == 0
    [saved] = (tmp_path / "runs").glob("*.json")
    assert load_run(saved).config["context"] is True


def test_final_run_refuses_a_configuration_different_from_frozen(indexed, tmp_path, capsys):
    frozen = tmp_path / "frozen.yaml"
    frozen.write_text(yaml.safe_dump({"retrieval": {"k1": 1.2, "b": 0.75, "rrf_k": 60, "context": False}}))
    args = [*indexed, "--split", "test", "--final", "--frozen", str(frozen)]
    assert main(["evaluate", *args, "--k1", "0.9"]) == 1
    assert "k1" in capsys.readouterr().err
    assert main(["evaluate", *args]) == 0


class FakeAnswerer:
    """Stands in for Claude: these tests never call the API."""

    result = None
    asked = []

    def __init__(self, model=None):
        self.model = model

    def answer(self, question, passages):
        FakeAnswerer.asked.append((question, [p.chunk.id for p in passages]))
        if isinstance(FakeAnswerer.result, Exception):
            raise FakeAnswerer.result
        return FakeAnswerer.result


@pytest.fixture
def ask(indexed, monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Answerer", FakeAnswerer)
    frozen = tmp_path / "frozen.yaml"
    frozen.write_text(yaml.safe_dump({"retrieval": {}, "answer_variant": "dense_rerank"}))
    return ["--papers", indexed[1], "--frozen", str(frozen)]


def test_ask_numbers_citations_and_links_them(ask, capsys):
    FakeAnswerer.result = Answer(
        [Part("Mejora la precisión.", [Citation(0, "improves the precision")])], True, "claude-opus-5-5", 3000, 400
    )
    assert main(["ask", "¿Qué mejora reranking?", *ask, "--yes"]) == 0
    out = capsys.readouterr().out
    assert "Mejora la precisión. [1]" in out
    assert "[1] A title, 1 Intro" in out
    assert "https://arxiv.org/html/2401.00001v1#:~:text=improves%20the%20precision" in out
    assert "$0.020" in out


def test_ask_says_when_nothing_was_found(ask, capsys):
    FakeAnswerer.result = Answer([Part("No está en los papers.", [])], False, "claude-opus-5-5", 3000, 50)
    assert main(["ask", "¿Cuánto cuesta Pinecone?", *ask, "--yes"]) == 0
    out = capsys.readouterr().out
    assert "not found in the papers" in out and "about $0.013" in out


def test_ask_shows_passages_when_the_api_fails(ask, capsys):
    FakeAnswerer.result = AnswerUnavailable("no Claude API credentials. Run `ant auth login`")
    assert main(["ask", "¿Qué mejora reranking?", *ask, "--yes"]) == 1
    captured = capsys.readouterr()
    assert "ant auth login" in captured.err
    assert "2401.00001:0000" in captured.out


def test_pool_sheet_hides_variants_and_rescore_saves_a_new_run(indexed, tmp_path, capsys):
    assert main(["evaluate", *indexed]) == 0
    [saved] = (tmp_path / "runs").glob("*.json")
    sheet = tmp_path / "missing.md"
    assert main(["pool", str(saved), *indexed[:6], "--sheet", str(sheet)]) == 0
    assert "dense" not in sheet.read_text(encoding="utf-8")
    assert main(["rescore", str(saved), *indexed, "--baseline", "bm25"]) == 0
    printed = capsys.readouterr().out
    assert "rescored" in printed and "against bm25" in printed
    assert len(list((tmp_path / "runs").glob("*.json"))) == 2


@pytest.fixture
def answer_all(ask, indexed, tmp_path):
    return [*ask, "--questions", indexed[5], "--cache", indexed[3], "--out", str(tmp_path / "answers")]


CITED = Answer([Part("Mejora la precisión.", [Citation(0, "improves the precision")])], True, "claude-opus-5-5", 3000, 400)


def test_answer_all_needs_yes_and_prints_estimate(answer_all, capsys):
    FakeAnswerer.asked = []
    assert main(["answer-all", *answer_all]) == 1
    captured = capsys.readouterr()
    assert "1 call" in captured.out and "$" in captured.out
    assert "--yes" in captured.err
    assert FakeAnswerer.asked == []


def test_answer_all_resumes_without_paying_twice(answer_all, tmp_path, capsys):
    FakeAnswerer.asked, FakeAnswerer.result = [], CITED
    assert main(["answer-all", *answer_all, "--yes"]) == 0
    assert [q for q, _ in FakeAnswerer.asked] == ["¿Qué mejora reranking?"]
    assert main(["answer-all", *answer_all]) == 0  # nothing left to pay for: no --yes needed
    assert len(FakeAnswerer.asked) == 1
    out = capsys.readouterr().out
    assert "0 calls" in out and "Answerable: 1 questions, 1 answered" in out
    saved = (tmp_path / "answers" / "answers.json").read_text(encoding="utf-8")
    assert "Mejora la precisión." in saved and "2401.00001:0000" in saved
    assert "faithful: null" in (tmp_path / "answers" / "verdicts.yaml").read_text(encoding="utf-8")
    assert "Mejora la precisión. [1]" in (tmp_path / "answers" / "review.md").read_text(encoding="utf-8")


def test_failed_call_is_reported_and_not_saved(answer_all, tmp_path, capsys):
    FakeAnswerer.asked, FakeAnswerer.result = [], AnswerUnavailable("too many requests to the Claude API")
    assert main(["answer-all", *answer_all, "--yes"]) == 1
    assert "test: too many requests" in capsys.readouterr().err
    assert '"test"' not in (tmp_path / "answers" / "answers.json").read_text(encoding="utf-8")


def test_answer_all_refuses_an_index_other_than_frozen(answer_all, tmp_path, capsys):
    frozen = tmp_path / "frozen.yaml"
    frozen.write_text(yaml.safe_dump({"retrieval": {"chunks_sha256": "other"}, "answer_variant": "dense_rerank"}))
    assert main(["answer-all", *answer_all, "--yes"]) == 1
    assert "chunks_sha256" in capsys.readouterr().err


def test_ask_without_yes_shows_passages_and_the_estimate_but_sends_nothing(ask, capsys):
    FakeAnswerer.asked = []
    assert main(["ask", "¿Qué mejora reranking?", *ask]) == 0
    out = capsys.readouterr().out
    assert "2401.00001:0000" in out and "$0.03" in out and "--yes" in out
    assert FakeAnswerer.asked == []


def test_billed_answer_that_stopped_early_is_not_paid_again(answer_all, tmp_path, capsys):
    FakeAnswerer.asked, FakeAnswerer.result = [], StoppedEarly("the answer stopped early (refusal)")
    assert main(["answer-all", *answer_all, "--yes"]) == 0
    assert main(["answer-all", *answer_all, "--yes"]) == 0
    assert len(FakeAnswerer.asked) == 1
    captured = capsys.readouterr()
    assert "0 calls" in captured.out and "1 stopped early" in captured.out
    assert "stopped early (refusal)" in (tmp_path / "answers" / "review.md").read_text(encoding="utf-8")


def test_verdict_without_a_saved_answer_is_ignored(answer_all, tmp_path):
    FakeAnswerer.result = CITED
    (tmp_path / "answers").mkdir()
    (tmp_path / "answers" / "verdicts.yaml").write_text("- {question: test, faithful: true, citations_support: true}")
    FakeAnswerer.result = AnswerUnavailable("too many requests")
    assert main(["answer-all", *answer_all, "--yes"]) == 1
