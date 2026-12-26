"""Local demo, in Spanish. Run from the project folder: uv run streamlit run app/demo.py"""

import os
import re
from pathlib import Path
from statistics import fmean, median

import psycopg
import streamlit as st
import yaml
from dotenv import load_dotenv

from rag import answer as claude
from rag import engine as search_engine
from rag.evaluate import Record, Run, differences, extremes, load_run
from rag.questions import LANGUAGES
from rag.retrieval import RERANKED

ROOT = Path(__file__).resolve().parents[1]
FINAL_RUN = ROOT / "eval/runs/2026-12-22T051714.886Z.json"
SHOWN = 5  # passages given to Claude
EXAMPLES = [  # from the development questions
    "¿Para qué sirve la constante k=60 en Reciprocal Rank Fusion?",
    "¿Cuál es el tamaño de chunk ideal para un RAG?",
    "¿Por qué un re-ranker entrenado con búsquedas web puede empeorar los resultados en textos científicos?",
]
VARIANTS = {
    "bm25": "Palabras clave",
    "dense": "Embeddings",
    "hybrid": "Híbrida (las dos anteriores)",
    "dense_rerank": "Embeddings con re-ranking",
    "hybrid_rerank": "Híbrida con re-ranking",
}
PIECES = [
    ("Sumar palabras clave a los embeddings", "dense", "hybrid"),
    ("Re-ranking sobre los embeddings", "dense", "dense_rerank"),
    ("Re-ranking sobre la búsqueda híbrida", "hybrid", "hybrid_rerank"),
]


@st.cache_resource(show_spinner="Cargando los modelos. La primera vez tarda un poco…")
def load_engine(variant: str):
    opened = search_engine.open_engine(ROOT / "corpus/papers.yaml", rerank=variant in RERANKED)
    return opened, opened.__enter__()  # keep `opened` too: losing it would close the database


@st.cache_data
def final_run() -> Run:
    return load_run(FINAL_RUN)


@st.cache_data
def question_texts() -> dict[str, str]:
    entries = yaml.safe_load((ROOT / "eval/questions.yaml").read_text(encoding="utf-8"))
    return {entry["id"]: entry["text"]["es"] for entry in entries}


@st.cache_data(show_spinner=False)
def paid_answer(question: str, texts: tuple[str, ...], model: str, _passages: list) -> tuple[claude.Answer | None, str]:
    """Ask Claude once per question and passages: a second click must not pay again.

    Clicking twice restarts the page and loses what it had not stored yet; this cache keeps it.
    Errors that were not billed are raised instead, so they can be retried.
    """
    try:
        return claude.Answerer(model=model).answer(question, _passages), ""
    except claude.StoppedEarly as error:
        return None, str(error)


def plain(text: str) -> str:
    """Show text from papers as it is, without letting it become formatting, links or images."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|$<>~:])", r"\\\1", " ".join(text.split()))


def comma(value: float, spec: str) -> str:
    return format(value, spec).replace(".", ",")


def ask_page() -> None:
    with st.form("search", border=False):
        question = st.text_input("Tu pregunta, en español o en inglés", key="question", max_chars=500)
        pressed = st.form_submit_button("Buscar", type="primary")
    if pressed or st.session_state.pop("chosen", False):
        st.session_state.pop("found", None)
        st.session_state.pop("answer", None)
        _search(question.strip())
    if "found" in st.session_state:
        _show_found()
    else:
        st.caption("O probá con un ejemplo:")
        for example in EXAMPLES:
            st.button(example, on_click=_choose, args=(example,))


def _choose(example: str) -> None:
    st.session_state.question = example
    st.session_state.chosen = True


def _search(question: str) -> None:
    if not question:
        st.info("Escribí una pregunta para buscar en los papers.")
        return
    variant = yaml.safe_load((ROOT / "eval/frozen.yaml").read_text(encoding="utf-8"))["answer_variant"]
    try:
        _, engine = load_engine(variant)
        with st.spinner("Buscando en los papers…"):
            result = engine.search(question, variant)
            passages = engine.passages(result.hits[:SHOWN])
    except (RuntimeError, OSError, psycopg.Error) as error:
        load_engine.clear()  # a lost connection never recovers; the next search opens a new one
        st.error(
            "No se pudo buscar. Revisá que Docker esté abierto y que la base esté en marcha "
            "con `docker compose up -d`. Si es la primera vez, faltan `rag download` y `rag index`."
        )
        st.caption(f"Detalle: {plain(str(error))}")
        return
    before = [hit.chunk_id for hit in result.before]
    st.session_state.found = {
        "question": question,
        "passages": passages,
        "before": [before.index(p.chunk.id) + 1 if p.chunk.id in before else None for p in passages],
        "seconds": result.timings_ms["total"] / 1000,
    }


def _show_found() -> None:
    found = st.session_state.found
    passages = found["passages"]
    model = os.environ.get("RAG_ANSWER_MODEL", claude.DEFAULT_MODEL)
    st.markdown(f"**{plain(found['question'])}**")
    if "answer" not in st.session_state:
        cost = claude.estimate_cost(*claude.EXPECTED_TOKENS, model)
        price = f"unos US\\${comma(cost, '.2f')}" if cost is not None else "consulta paga"
        if st.button(f"Escribir la respuesta con Claude ({price})"):
            with st.spinner("Claude está leyendo los fragmentos…"):
                texts = tuple(passage.chunk.text for passage in passages)
                try:
                    answer, problem = paid_answer(found["question"], texts, model, passages)
                except claude.AnswerUnavailable as error:
                    answer, problem = None, str(error)
            if answer:
                st.session_state.answer = answer
                st.rerun()
            st.warning("No se pudo escribir la respuesta. Abajo están los fragmentos encontrados.")
            st.caption(f"Motivo: {problem}")
    numbers = _show_answer(st.session_state.answer, passages) if "answer" in st.session_state else {}

    st.markdown("#### Fragmentos encontrados")
    st.caption(
        f"Los {len(passages)} mejores, en {comma(found['seconds'], '.1f')} s. "
        "Los números muestran su puesto antes → después del re-ranking."
    )
    for rank, (passage, before) in enumerate(zip(passages, found["before"], strict=True), start=1):
        marks = "".join(f"\\[{number}\\]" for number in numbers.get(rank - 1, []))
        with st.container(border=True):
            st.markdown(f"**{before or '–'} → {rank}** · {marks}{' ' if marks else ''}[{plain(passage.paper.title)}]({passage.url()})")
            st.caption(plain(passage.chunk.section))
            with st.expander("Leer el fragmento", expanded=rank == 1):
                st.markdown(plain(passage.chunk.text))


def _show_answer(answer: claude.Answer, passages: list) -> dict[int, list[int]]:
    """Print the answer; return the citation numbers of each cited passage."""
    text, citations = claude.numbered(answer)
    safe = re.sub(r"([$\[\]<])", r"\\\1", text)  # no formulas, links or images
    if not answer.found:
        st.info("La respuesta no está en los papers.")
        st.markdown(safe)
        return {}
    st.markdown(safe)
    for number, citation in citations.items():
        passage = passages[citation.passage]
        st.markdown(
            f"\\[{number}\\] [{plain(passage.paper.title)}]({passage.url(citation.quote)}): "
            f"«{plain(citation.quote)}»"
        )
    cost = claude.estimate_cost(answer.input_tokens, answer.output_tokens, answer.model)
    price = f" · unos US\\${comma(cost, '.3f')}" if cost is not None else ""
    st.caption(f"{answer.model}{price}")
    numbers: dict[int, list[int]] = {}
    for number, citation in citations.items():
        numbers.setdefault(citation.passage, []).append(number)
    return numbers


def results_page() -> None:
    run = final_run()
    st.markdown(
        "Resultado final con **30 preguntas reservadas**, que no se usaron para ajustar nada. "
        "Cada una se hizo en español (es) y en inglés (en). Las notas van de 0 a 1."
    )
    st.markdown(_scores_table(run))
    st.caption(
        "Recall@5: cuánta evidencia aparece entre los 5 primeros. nDCG@10: qué tan arriba aparece. "
        "Demora: mediana en la CPU de una laptop."
    )
    st.markdown("#### ¿La diferencia es clara?")
    st.markdown(_differences_table(run))
    st.caption(
        "Cambio en nDCG@10 frente a usar solo embeddings, comparando pregunta por pregunta. "
        "Si el intervalo del 95 % incluye el cero, la diferencia puede ser azar."
    )
    st.markdown("#### Dónde ayudó y dónde empeoró cada pieza")
    st.caption("Los casos más extremos en español. El puesto es el del primer fragmento correcto.")
    for title, before, after in PIECES:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            helped, hurt = extremes(run, before, after, "es")
            _example("Ayudó", helped)
            _example("Empeoró", hurt)


def _scores_table(run: Run) -> str:
    lines = ["| Búsqueda | Recall@5 es / en | nDCG@10 es / en | Demora |", "|---|---|---|---|"]
    for variant, name in VARIANTS.items():
        rows = [r for r in run.records if r.variant == variant]
        cells = [name]
        for field in ("recall_5", "ndcg_10"):
            means = (fmean(getattr(r, field) for r in rows if r.language == language) for language in LANGUAGES)
            cells.append(" / ".join(comma(mean, ".2f") for mean in means))
        ms = median(r.timings_ms["total"] for r in rows)
        cells.append(f"{comma(ms / 1000, '.1f')} s" if ms >= 1000 else f"{ms:.0f} ms")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _differences_table(run: Run) -> str:
    lines = ["| Búsqueda | Cambio | Intervalo | ¿Clara? |", "|---|---|---|---|"]
    for variant, change, low, high in re.findall(r"(\w+) ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", differences(run)):
        clear = float(low) > 0 or float(high) < 0
        cells = [VARIANTS[variant], change, f"{low} a {high}", "Sí" if clear else "No"]
        lines.append("| " + " | ".join(cell.replace(".", ",") for cell in cells) + " |")
    return "\n".join(lines)


def _example(label: str, pair: tuple[Record, Record] | None) -> None:
    if pair is None:
        st.markdown(f"{label}: en ninguna pregunta.")
        return
    old, new = pair
    st.markdown(f"{label}: {plain(question_texts()[old.question_id])}  \n{_place(old)} → {_place(new)}")


def _place(record: Record) -> str:
    return f"puesto {round(1 / record.mrr_10)}" if record.mrr_10 else "fuera de los 10 primeros"


load_dotenv(ROOT / ".env")
st.set_page_config(page_title="RAG Papers Lab", page_icon="🔎")
st.title("RAG Papers Lab")
st.markdown("Preguntá y encontrá el pasaje que responde, entre 38 papers sobre RAG.")
ask, results = st.tabs(["Preguntar", "Resultados"])
with ask:
    ask_page()
with results:
    results_page()
