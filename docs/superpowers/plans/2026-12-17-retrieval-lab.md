# Laboratorio de búsqueda (etapas 1 a 4) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Indexar papers de RAG y medir cuatro formas de buscar en ellos con preguntas de prueba en español e inglés.

**Architecture:** Un paquete de Python con un módulo por pieza. Los chunks y sus vectores viven en Postgres con pgvector; BM25, la fusión y las métricas son código propio en memoria. Un comando indexa y otro evalúa.

**Tech Stack:** Python 3.13, uv, Postgres 17 + pgvector, sentence-transformers, BeautifulSoup, psycopg, pytest.

**Spec:** `docs/superpowers/specs/2026-12-17-rag-papers-design.md`

**Alcance:** etapas 1 a 4 del diseño. Las etapas 5 a 7 (respuestas con citas, resultado final, demo y publicación) van en un segundo plan, que se escribe con los resultados de este.

## Global Constraints

- Python 3.13 administrado por `uv`; no tocar el Python 3.15 instalado.
- Todo corre en CPU. Postgres corre en Docker.
- Solo papers CC BY, CC BY-SA o CC0, verificados por OAI-PMH. Entre 30 y 50; si no se llega, se informa la cantidad.
- Los textos de los papers no se suben al repositorio: `data/` va en `.gitignore`.
- Embeddings: `intfloat/multilingual-e5-small`, con prefijos `query: ` y `passage: `. Re-ranking: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`.
- Chunks de hasta 300 tokens. Cada búsqueda devuelve 20 resultados.
- 50 preguntas con respuesta (20 `dev`, 30 `test`) y 10 sin respuesta, cada una en `es` y `en`.
- Las preguntas `test` no se usan para tomar decisiones.
- Código, commits y README en inglés.
- Ningún framework de RAG (LlamaIndex, LangChain).
- Al cerrar cada tarea: explicarle al autor en español qué se hizo y por qué, y sumar el concepto a la guía de estudio.

## Review Focus

1. Paper cuyo HTML no trae secciones: error con el id del paper, nunca un paper vacío en silencio (Tarea 2).
2. Indexar dos veces: mismos chunks, sin duplicados (Tarea 6).
3. Términos como `nDCG@10`, `BM25`, `re-ranking` o palabras con acento: BM25 los encuentra (Tarea 7).
4. Pregunta vacía o solo espacios: error claro antes de buscar (Tarea 8).
5. Docker apagado: mensaje que dice cómo iniciar Postgres, no un error interno (Tarea 6).

## Archivos

| Archivo | Responsabilidad |
|---|---|
| `src/rag/models.py` | Tipos compartidos |
| `src/rag/corpus.py` | Lista de papers y licencias |
| `src/rag/ingest.py` | Descarga y lectura del HTML |
| `src/rag/chunking.py` | División en chunks |
| `src/rag/metrics.py` | Coincidencia de evidencia, métricas, bootstrap |
| `src/rag/questions.py` | Carga y validación de preguntas |
| `src/rag/embeddings.py`, `store.py` | Vectores y base de datos |
| `src/rag/bm25.py`, `retrieval.py`, `rerank.py` | Búsquedas |
| `src/rag/evaluate.py` | Corridas y tabla |
| `src/rag/cli.py` | Comandos `rag …` |

Respecto del diseño se agregan `models.py`, `corpus.py`, `questions.py`, `metrics.py` y `cli.py`, para que cada archivo tenga una sola tarea.

---

### Task 1: Proyecto y lista de papers

**Files:** Create `pyproject.toml`, `.python-version`, `.gitignore`, `README.md`, `corpus/papers.yaml`, `src/rag/{__init__,models,corpus,cli}.py`, `tests/test_corpus.py`

**Interfaces:**
- Produces, en `models.py` (dataclasses inmutables): `Paper(arxiv_id: str, version: int, title: str, authors: list[str], license: str)` · `Section(title: str, paragraphs: list[str])` · `Chunk(id: str, paper_id: str, section: str, position: int, text: str)` · `Hit(chunk_id: str, score: float)`
- Produces, en `corpus.py`: `load_papers(path: Path) -> list[Paper]` · `fetch_paper(arxiv_id: str) -> Paper` · `is_open_license(uri: str) -> bool`

- [ ] **Step 1:** Instalar `uv` con `winget install astral-sh.uv`, previa confirmación del autor. Ejecutar `git init -b main` y `uv init --package --python 3.13`. Agregar dependencias y el script `rag = "rag.cli:main"`. `.gitignore`: `data/`, `.env`, `.venv/`, `__pycache__/`.
- [ ] **Step 2: Escribir las pruebas que fallan**

```python
@pytest.mark.parametrize("uri,ok", [
    ("http://creativecommons.org/licenses/by/4.0/", True),
    ("http://creativecommons.org/licenses/by-sa/4.0/", True),
    ("http://creativecommons.org/publicdomain/zero/1.0/", True),
    ("http://creativecommons.org/licenses/by-nc-nd/4.0/", False),
    ("http://creativecommons.org/licenses/by-nc-sa/4.0/", False),
    ("http://arxiv.org/licenses/nonexclusive-distrib/1.0/", False),
    ("", False),
])
def test_is_open_license(uri, ok):
    assert is_open_license(uri) is ok

def test_load_papers_rejects_closed_license(tmp_path):
    # papers.yaml with one paper, 2005.11401, under nonexclusive-distrib
    with pytest.raises(ValueError, match="2005.11401"):
        load_papers(path)

def test_load_papers_rejects_duplicate_ids(tmp_path):
    with pytest.raises(ValueError, match="duplicate"):
        load_papers(path)
```

- [ ] **Step 3:** `uv run pytest tests/test_corpus.py -v` → FAIL por importación.
- [ ] **Step 4:** Implementar `models.py` y `corpus.py`. `fetch_paper` consulta `https://oaipmh.arxiv.org/oai` con `verb=GetRecord` y `metadataPrefix=arXiv` para la licencia, y `arXivRaw` para la versión. Espera 3 segundos entre pedidos y usa un User-Agent genérico, sin datos del autor.
- [ ] **Step 5:** Agregar el comando `rag add-paper <arxiv_id>`, que llama a `fetch_paper`, rechaza licencias cerradas y agrega el paper a `corpus/papers.yaml`.
- [ ] **Step 6:** Repetir las pruebas → PASS.
- [ ] **Step 7:** Buscar candidatos sobre embeddings, chunking, búsqueda híbrida, re-ranking y evaluación. Agregar entre 30 y 50 y mostrarle la lista al autor para que la apruebe.
- [ ] **Step 8:** Commit `feat: project setup and open-license paper list`.

### Task 2: Descarga y lectura de papers

**Files:** Create `src/rag/ingest.py`, `tests/test_ingest.py`, `tests/fixtures/paper.html` (HTML inventado con las clases de arXiv)

**Interfaces:**
- Consumes: `Paper`, `Section`
- Produces: `download_html(paper: Paper, cache_dir: Path) -> Path` · `extract_sections(html: str, paper_id: str) -> list[Section]` · `load_sections(paper: Paper, cache_dir: Path) -> list[Section]`

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_extracts_abstract_and_sections_in_order():
    assert [s.title for s in extract_sections(HTML, "x")] == ["Abstract", "1 Introduction", "2 Method", "2.1 Reranking"]

def test_skips_bibliography_and_appendix():
    text = all_text(extract_sections(HTML, "x"))
    assert "Reference entry" not in text and "Appendix text" not in text

def test_keeps_math_as_latex_and_tables_as_text():
    text = all_text(extract_sections(HTML, "x"))
    assert r"\frac{a}{b}" in text
    assert "Recall | 0.81" in text

def test_subsection_text_is_not_repeated_in_parent():
    assert all_text(extract_sections(HTML, "x")).count("Cross-encoders read both texts") == 1

def test_paper_without_sections_fails_with_its_id():
    with pytest.raises(ValueError, match="2401.00001"):
        extract_sections("<html><body><p>No HTML available</p></body></html>", "2401.00001")

def test_download_uses_cache(tmp_path, monkeypatch):
    # second call must not reach the network
    assert download_html(PAPER, tmp_path) == download_html(PAPER, tmp_path)
    assert request_count == 1
```

- [ ] **Step 2:** `uv run pytest tests/test_ingest.py -v` → FAIL.
- [ ] **Step 3:** Implementar con BeautifulSoup. Clases de arXiv: `ltx_abstract`, `ltx_section`, `ltx_subsection`, `ltx_bibliography`, `ltx_appendix`, `ltx_tabular`; la fórmula está en el atributo `alttext` de `<math>`. URL: `https://arxiv.org/html/{id}v{version}`. Esperar 3 segundos entre descargas.
- [ ] **Step 4:** Repetir → PASS.
- [ ] **Step 5:** Agregar `rag download`: baja todos los papers e informa secciones y palabras de cada uno. Los que fallan se listan y se reemplazan.
- [ ] **Step 6:** Commit `feat: download and parse arXiv HTML`.

### Task 3: Chunks

**Files:** Create `src/rag/chunking.py`, `tests/test_chunking.py`

**Interfaces:**
- Consumes: `Section`, `Chunk`
- Produces: `chunk_sections(paper_id: str, sections: list[Section], count_tokens: Callable[[str], int], max_tokens: int = 300, max_overlap: int = 60) -> list[Chunk]`

- [ ] **Step 1: Escribir las pruebas que fallan** (`count_tokens` cuenta palabras)

```python
def test_no_chunk_exceeds_limit():
    assert all(words(c.text) <= 300 for c in chunk_sections("p", LONG, words))

def test_chunks_never_mix_sections():
    chunks = chunk_sections("p", [Section("A", ["alpha"]), Section("B", ["beta"])], words)
    assert [(c.section, c.text) for c in chunks] == [("A", "alpha"), ("B", "beta")]

def test_short_last_paragraph_is_repeated_in_next_chunk():
    s = Section("A", ["a " * 200, "short bridge", "b " * 200])
    first, second = chunk_sections("p", [s], words)
    assert first.text.endswith("short bridge") and second.text.startswith("short bridge")

def test_long_paragraph_is_split_by_sentence_without_losing_text():
    # one 700-word paragraph made of 10-word sentences
    assert set(SENTENCES) <= set(split_back(chunk_sections("p", [ONE_PARAGRAPH], words)))

def test_ids_are_stable():
    assert [c.id for c in chunk_sections("p", LONG, words)][:2] == ["p:0000", "p:0001"]
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar; una oración sola de más de 300 tokens se corta por palabras. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Revisar con el autor 10 chunks reales elegidos al azar y corregir lo que se lea mal.
- [ ] **Step 6:** Commit `feat: section-aware chunking`.

### Task 4: Métricas

**Files:** Create `src/rag/metrics.py`, `tests/test_metrics.py`

**Interfaces:**
- Produces: `matches(chunk_text: str, quote: str) -> bool` · `covered(ranked_texts: list[str], quotes: list[str]) -> list[set[int]]` (evidencias nuevas que aporta cada puesto) · `recall_at(cov: list[set[int]], n: int, k: int) -> float` · `mrr_at(ranked_texts: list[str], quotes: list[str], k: int) -> float` · `ndcg_at(cov: list[set[int]], n: int, k: int) -> float` · `bootstrap_ci(values: list[float], seed: int = 0, rounds: int = 10_000) -> tuple[float, float]`

`matches`: minúsculas, Unicode NFKC y sin puntuación; verdadero si la secuencia más larga de palabras **seguidas** en común abarca al menos la mitad de la cita.

`ndcg_at`: la ganancia de un puesto es la cantidad de evidencias nuevas; el ideal supone una evidencia por puesto; el resultado tiene tope 1.

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_matches_half_contiguous_but_not_scattered_words():
    quote = "reranking improves the precision of the top results"      # 8 words
    assert matches("We show reranking improves the precision here.", quote)      # 4 in a row
    assert not matches("The cost of reranking and the precision of results", quote)

def test_recall_counts_evidence_not_chunks():
    cov = covered(["has E1 text", "also E1 text", "nothing"], ["E1 text", "E2 text"])
    assert recall_at(cov, n=2, k=3) == 0.5

def test_mrr_uses_first_correct_rank():
    assert mrr_at(["nothing", "has E1 text"], ["E1 text"], k=10) == 0.5
    assert mrr_at(["nothing"], ["E1 text"], k=10) == 0.0

def test_ndcg_hand_computed():
    cov = covered(["nothing", "has E1 text"], ["E1 text"])
    assert ndcg_at(cov, n=1, k=10) == pytest.approx(0.6309, abs=1e-4)      # 1 / log2(3)

def test_bootstrap_is_reproducible_and_contains_mean():
    lo, hi = bootstrap_ci([0, 1, 1, 0, 1])
    assert (lo, hi) == bootstrap_ci([0, 1, 1, 0, 1]) and lo <= 0.6 <= hi
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Commit `feat: evidence-based retrieval metrics`.

### Task 5: Preguntas de prueba

**Files:** Create `src/rag/questions.py`, `eval/questions.yaml`, `tests/test_questions.py`

**Interfaces:**
- Consumes: `Section`, `load_sections`
- Produces, en `models.py`: `Evidence(paper_id: str, quote: str)` · `Question(id: str, kind: Literal["concept","exact","comparison","unanswerable"], split: Literal["dev","test","unanswerable"], text: dict[str, str], evidence: list[Evidence], reviewed: bool)`
- Produces, en `questions.py`: `load_questions(path: Path, paper_text: dict[str, str]) -> list[Question]`

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_rejects_quote_not_in_paper():        # ValueError naming question id and paper id
def test_rejects_missing_language():          # text without "es" or without "en"
def test_rejects_answerable_without_evidence():
def test_rejects_unanswerable_with_evidence():
def test_quote_check_ignores_case_and_line_breaks():
```

Cada rechazo se comprueba con `pytest.raises(ValueError, match=<question id>)`.

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar; la cita tiene que aparecer completa en el paper, con la misma normalización que `matches`. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Agregar `rag check-questions`: valida e informa cantidades por grupo, tipo y cuántas faltan revisar.
- [ ] **Step 6:** Claude redacta 10 borradores en los dos idiomas. El autor los revisa contra el paper, los corrige y marca `reviewed: true`. Repetir en tandas de 10 hasta 60. **El autor hace esta revisión; nadie marca `reviewed` por él.**
- [ ] **Step 7:** `uv run rag check-questions` → `dev 20, test 30, unanswerable 10, pending review 0`.
- [ ] **Step 8:** Commit `feat: bilingual evaluation questions`.

Las tareas 6 a 9 pueden avanzar mientras el autor revisa. La Tarea 10 necesita las 20 `dev` revisadas. Ninguna pregunta se redacta mirando resultados de búsqueda.

### Task 6: Embeddings y base de datos

**Files:** Create `docker-compose.yml`, `src/rag/embeddings.py`, `src/rag/store.py`, `tests/test_embeddings.py`, `tests/test_store.py`

**Interfaces:**
- Consumes: `Chunk`, `Hit`, `chunk_sections`, `load_sections`
- Produces: `Embedder(model_name: str)` con `embed_query(text: str) -> np.ndarray`, `embed_passages(texts: list[str]) -> np.ndarray`, `count_tokens(text: str) -> int` · `Store(dsn: str)` con `replace_all(chunks: list[Chunk], vectors: np.ndarray) -> None`, `all_chunks() -> list[Chunk]`, `search(vector: np.ndarray, k: int) -> list[Hit]`

- [ ] **Step 1:** `docker-compose.yml` con `pgvector/pgvector:pg17`, puerto `127.0.0.1:5433`, volumen propio y bases `rag` y `rag_test`. La contraseña es solo para desarrollo local y figura en `.env.example`.
- [ ] **Step 2: Escribir las pruebas que fallan** (marca `integration` si usan la base o el modelo)

```python
def test_prefixes(fake_model):
    Embedder_with(fake_model).embed_query("hola")
    assert fake_model.seen == ["query: hola"]          # and "passage: ..." for embed_passages

def test_vectors_are_normalized_384():                  # integration
    v = embedder.embed_query("hola")
    assert v.shape == (384,) and np.linalg.norm(v) == pytest.approx(1, abs=1e-3)

def test_search_orders_by_cosine(store):                # integration, hand-made vectors
    assert [h.chunk_id for h in store.search(X_AXIS, k=2)] == ["p:0000", "p:0001"]

def test_indexing_twice_does_not_duplicate(store):      # integration
    store.replace_all(CHUNKS, VECTORS); store.replace_all(CHUNKS, VECTORS)
    assert len(store.all_chunks()) == len(CHUNKS)

def test_database_off_explains_how_to_start_it():
    with pytest.raises(RuntimeError, match="docker compose up -d"):
        Store("postgresql://localhost:1/none")
```

- [ ] **Step 3:** Correr → FAIL. **Step 4:** Implementar; `replace_all` es una sola transacción; `search` usa el operador `<=>` sin índice aproximado y devuelve `1 - distancia`. **Step 5:** Correr → PASS.
- [ ] **Step 6:** Agregar `rag index`: papers → secciones → chunks → vectores → base. Informa cantidades y demora.
- [ ] **Step 7:** Commit `feat: embeddings and pgvector store`.

### Task 7: BM25

**Files:** Create `src/rag/bm25.py`, `tests/test_bm25.py`

**Interfaces:**
- Produces: `tokenize(text: str) -> list[str]` · `BM25(chunks: list[Chunk], k1: float = 1.2, b: float = 0.75)` con `search(query: str, k: int) -> list[Hit]`

Puntaje: suma, por término de la pregunta, de `idf · tf·(k1+1) / (tf + k1·(1 − b + b·largo/largo_medio))`, con `idf = ln(1 + (N − df + 0,5)/(df + 0,5))`.

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_tokenize_keeps_technical_terms():
    assert tokenize("nDCG@10, BM25 y Evaluación re-ranking") == ["ndcg@10", "bm25", "y", "evaluación", "re-ranking"]

def test_hand_computed_score():
    # chunks "cat" and "dog": N=2, df=1, tf=1, equal lengths -> ln(2)
    assert BM25(TWO).search("cat", 5) == [Hit("p:0000", pytest.approx(0.6931, abs=1e-4))]

def test_rare_term_beats_common_term():
def test_query_without_matches_returns_empty_list():
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar; los chunks con puntaje 0 no se devuelven y los empates se ordenan por id. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Commit `feat: BM25 from scratch`.

### Task 8: Variantes y fusión

**Files:** Create `src/rag/retrieval.py`, `tests/test_retrieval.py`

**Interfaces:**
- Consumes: `Embedder`, `Store`, `BM25`
- Produces: `rrf(rankings: list[list[Hit]], k: int = 60, limit: int = 20) -> list[Hit]` · `Variant = Literal["bm25","dense","hybrid","hybrid_rerank"]` · `SearchResult(hits: list[Hit], timings_ms: dict[str, float])` · `Retriever(embedder, store, bm25, reranker=None, rrf_k=60)` con `search(query: str, variant: Variant) -> SearchResult`

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_rrf_hand_computed():
    out = rrf([[Hit("a", 9), Hit("b", 8)], [Hit("b", 0.9), Hit("c", 0.1)]])
    assert [h.chunk_id for h in out] == ["b", "a", "c"]
    assert out[0].score == pytest.approx(1/62 + 1/61)

def test_hybrid_returns_at_most_20_unique_chunks():
def test_bm25_variant_does_not_call_the_embedder():

@pytest.mark.parametrize("q", ["", "   \n"])
def test_blank_query_is_rejected(q):
    with pytest.raises(ValueError, match="empty"):
        retriever.search(q, "hybrid")
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar; claves de `timings_ms`: `embed`, `dense`, `bm25`, `fusion`, `rerank`, `total`. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Agregar `rag search "<pregunta>" --variant hybrid`, que muestra puesto, paper, sección y comienzo del chunk.
- [ ] **Step 6:** Commit `feat: hybrid retrieval with RRF`.

### Task 9: Re-ranking

**Files:** Create `src/rag/rerank.py`, `tests/test_rerank.py`; Modify `src/rag/retrieval.py`

**Interfaces:**
- Produces: `Reranker(model_name: str)` con `rerank(query: str, hits: list[Hit], texts: dict[str, str]) -> list[Hit]`

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_reorders_without_adding_or_losing_chunks(fake_model):
def test_empty_hits_returns_empty_without_calling_model(fake_model):
def test_hybrid_rerank_has_same_chunks_as_hybrid():
def test_real_model_prefers_the_answer():      # integration; Spanish question, English passages
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar con `CrossEncoder` de sentence-transformers y conectarlo a `hybrid_rerank`. **Step 4:** Correr → PASS.
- [ ] **Step 5:** Commit `feat: cross-encoder re-ranking`.

### Task 10: Evaluación y primer resultado

**Files:** Create `src/rag/evaluate.py`, `tests/test_evaluate.py`; Modify `README.md`

**Interfaces:**
- Consumes: todo lo anterior
- Produces: `evaluate(questions: list[Question], retriever: Retriever, texts: dict[str, str], variants: list[Variant]) -> Run` · `save_run(run: Run, directory: Path) -> Path` · `to_markdown(run: Run) -> str`
- `Run` guarda configuración, versiones de los modelos, fecha y, por pregunta, idioma y variante: chunks, métricas y demoras.

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
def test_only_reviewed_dev_questions_by_default():
def test_test_split_requires_final_flag():      # `rag evaluate --split test` without --final exits non-zero
def test_unanswerable_are_excluded_from_retrieval_metrics():
def test_table_has_four_variants_times_two_languages():
def test_saved_run_can_be_read_back_identical():
```

- [ ] **Step 2:** Correr → FAIL. **Step 3:** Implementar; antes de medir demoras se hace una consulta de calentamiento. Columnas: Recall@5, Recall@20, MRR@10, nDCG@10 (cada una con su intervalo), mediana y percentil 95 en ms. **Step 4:** Correr → PASS.
- [ ] **Step 5:** `uv run rag evaluate` con las 20 `dev` → tabla de 8 filas y archivo en `eval/runs/`.
- [ ] **Step 6:** Ajustar solo con `dev`: `k1` en {0,9; 1,2; 1,5}, `b` en {0,5; 0,75} y `rrf_k` en {10; 60}. Elegir por nDCG@10 promedio de los dos idiomas y registrar todas las corridas. Con 20 preguntas, una diferencia dentro del intervalo no justifica cambiar el valor inicial.
- [ ] **Step 7:** Mirar con el autor 5 preguntas en las que cada pieza ayudó o empeoró, y anotar por qué.
- [ ] **Step 8:** README: cómo reproducirlo, con los resultados marcados como preliminares.
- [ ] **Step 9:** `uv run pytest` → todo en PASS. Commit `feat: retrieval evaluation and dev results`.

## Queda para el segundo plan

Respuestas con citas, comparación con modelos más grandes si la demora lo permite, revisión a ciegas de respuestas faltantes, corrida final con las 30 `test`, demo en Streamlit y publicación.
