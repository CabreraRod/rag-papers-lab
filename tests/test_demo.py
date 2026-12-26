"""The demo with a fake search and a fake Claude: these tests never call the API."""

from contextlib import contextmanager
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from rag import answer, engine
from rag.answer import Answer, AnswerUnavailable, Citation, Part, StoppedEarly
from rag.engine import Passage
from rag.models import Chunk, Hit, Paper
from rag.retrieval import SearchResult

DEMO = Path(__file__).parents[1] / "app" / "demo.py"
QUESTION = "¿Qué mejora el re-ranking?"
PAPER = Paper("2401.00001", 1, "A title", ["Ana"], "CC BY 4.0")


class FakeEngine:
    def __init__(self):
        self.chunks = {f"c{i}": Chunk(f"c{i}", "2401.00001", f"{i} Section", i, f"passage number {i}") for i in range(8)}

    def search(self, question, variant):
        assert variant == "dense_rerank"
        before = [Hit(f"c{i}", 1.0) for i in range(8)]
        return SearchResult(before[::-1], {"total": 1234.0}, before)

    def passages(self, hits):
        return [Passage(self.chunks[h.chunk_id], PAPER) for h in hits]


class FakeAnswerer:
    result = None
    calls = 0

    def __init__(self, model=None):
        self.model = model

    def answer(self, question, passages):
        FakeAnswerer.calls += 1
        if isinstance(FakeAnswerer.result, Exception):
            raise FakeAnswerer.result
        return FakeAnswerer.result


@pytest.fixture
def demo(monkeypatch):
    @contextmanager
    def open_fake(*args, **kwargs):
        yield FakeEngine()

    monkeypatch.setattr(engine, "open_engine", open_fake)
    monkeypatch.setattr(answer, "Answerer", FakeAnswerer)
    monkeypatch.delenv("RAG_ANSWER_MODEL", raising=False)
    FakeAnswerer.calls = 0
    st.cache_resource.clear()
    st.cache_data.clear()
    return AppTest.from_file(str(DEMO), default_timeout=60).run()


def shown(app):
    kinds = (app.markdown, app.caption, app.warning, app.error, app.info, app.text)
    return "\n".join(str(element.value) for kind in kinds for element in kind)


def search(app, question=QUESTION):
    app.text_input[0].set_value(question)
    return button(app, "Buscar").click().run()


def button(app, label):
    return next(b for b in app.button if b.label.startswith(label))


def write_answer(app):
    return button(app, "Escribir la respuesta").click().run()


def test_passages_show_rank_before_and_after_reranking(demo):
    text = shown(search(demo))
    assert "8 → 1" in text and "4 → 5" in text
    assert "passage number 7" in text and "passage number 2" not in text


def test_searching_never_calls_claude_and_the_paid_button_shows_the_cost(demo):
    app = search(demo)
    assert FakeAnswerer.calls == 0
    assert "0,03" in button(app, "Escribir la respuesta").label


def test_answer_shows_numbered_citations(demo):
    FakeAnswerer.result = Answer(
        [Part("Mejora la precisión.", [Citation(2, "passage number 5")])], True, "claude-opus-5-5", 3000, 400
    )
    app = write_answer(search(demo))
    text = shown(app)
    assert not app.exception
    assert "Mejora la precisión. \\[1\\]" in text
    assert "https://arxiv.org/html/2401.00001v1#:~:text=passage%20number%205" in text


def test_not_found_has_its_own_message(demo):
    FakeAnswerer.result = Answer([Part("Los papers no lo dicen.", [])], False, "claude-opus-5-5", 3000, 50)
    text = shown(write_answer(search(demo)))
    assert "no está en los papers" in text and "Los papers no lo dicen." in text


def test_without_credentials_passages_still_appear(demo):
    FakeAnswerer.result = AnswerUnavailable("no Claude API credentials. Run `ant auth login`")
    text = shown(write_answer(search(demo)))
    assert "ant auth login" in text and "passage number 7" in text


def test_a_new_search_clears_the_previous_answer(demo):
    FakeAnswerer.result = Answer([Part("Los papers no lo dicen.", [])], False, "claude-opus-5-5", 3000, 50)
    app = search(write_answer(search(demo)), "¿Otra pregunta?")
    assert "Los papers no lo dicen." not in shown(app)


def test_empty_question_asks_for_one(demo):
    app = search(demo, "   ")
    assert not app.exception and "Escribí una pregunta" in shown(app)


def test_closed_database_is_explained_and_can_be_retried(demo, monkeypatch):
    def closed(*args, **kwargs):
        raise RuntimeError("cannot connect to Postgres")

    working = engine.open_engine
    monkeypatch.setattr(engine, "open_engine", closed)
    app = search(demo)
    assert not app.exception and "docker compose up -d" in shown(app)
    monkeypatch.setattr(engine, "open_engine", working)
    assert "8 → 1" in shown(search(app))


def test_markdown_in_a_passage_is_shown_as_text(demo, monkeypatch):
    monkeypatch.setattr(FakeEngine, "passages", lambda self, hits: [
        Passage(Chunk("x", "2401.00001", "S", 0, "costs $5 ![x](http://evil.test/a.png) $6"), PAPER)] )
    app = search(demo)
    assert "![x](" not in "\n".join(m.value for m in app.markdown)


def test_results_page_reads_the_final_run(demo):
    text = shown(demo)
    assert "| Embeddings con re-ranking | 0,50 / 0,55 | 0,50 / 0,48 |" in text
    assert "| Híbrida con re-ranking | +0,08 | +0,01 a +0,17 | Sí |" in text


def test_an_example_searches_with_one_click(demo):
    app = button(demo, "¿Para qué sirve la constante k=60").click().run()
    assert "8 → 1" in shown(app) and app.text_input[0].value.startswith("¿Para qué sirve")


@pytest.mark.parametrize("result", [
    Answer([Part("Los papers no lo dicen.", [])], False, "claude-opus-5-5", 3000, 50),
    StoppedEarly("the answer stopped early (refusal)"),
])
def test_a_paid_call_is_never_repeated_if_the_page_loses_it(demo, result):
    """A second click makes Streamlit restart the page before it stores the answer."""
    FakeAnswerer.result = result
    app = write_answer(search(demo))
    if "answer" in app.session_state:
        del app.session_state["answer"]
        app.run()
    write_answer(app)
    assert FakeAnswerer.calls == 1


def test_a_failure_that_was_not_billed_can_be_retried(demo):
    FakeAnswerer.result = AnswerUnavailable("no connection")
    write_answer(write_answer(search(demo)))
    assert FakeAnswerer.calls == 2


def test_passage_lists_every_citation_number_that_points_to_it(demo):
    FakeAnswerer.result = Answer(
        [Part("A.", [Citation(0, "passage")]), Part(" B.", [Citation(0, "number 7")])], True, "claude-opus-5-5", 9, 9)
    text = shown(write_answer(search(demo)))
    assert "\\[1\\]\\[2\\] [A title]" in text and "text=number%207" in text
