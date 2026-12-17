# RAG Papers Lab

**Ask a question in Spanish or English, and find the passage that answers it across 38 research papers about RAG.**

Retrieval-augmented generation (RAG) lets a language model answer from documents
it looks up instead of from memory. The answer can only be as good as the passages
it finds, so this project focuses on that step: it builds the search piece by
piece and **measures what each piece adds and what it costs**.

Chunking, BM25, rank fusion and the evaluation metrics are written from scratch,
without a RAG framework. The embedding and re-ranking models are open and
pre-trained, and run on a laptop CPU.

| Working now | Next |
|---|---|
| Paper download and license checks | Answers with citations |
| Five search variants | Final test on 30 held-out questions |
| Evaluation in two languages | Web demo |

## How it works

**Preparation**, once for all the papers:

```mermaid
flowchart LR
    A["38 arXiv papers"] --> B["Clean<br/>sections"]
    B --> C["Short<br/>chunks"]
    C --> D["Embeddings"]
    D --> E[("Postgres +<br/>pgvector")]
    E ~~~ space["&nbsp;<br/>&nbsp;"]
    style space fill:none,stroke:none
```

**Search**, for every question (the dotted step comes next):

```mermaid
flowchart LR
    Q["Question<br/>es or en"] --> V["Embeddings:<br/>by meaning"]
    Q --> K["BM25:<br/>by keywords"]
    V --> F["Rank<br/>fusion"]
    K --> F
    F --> R["Cross-encoder<br/>re-ranking"]
    R --> P["Ranked<br/>passages"]
    P -.-> L["Answer with<br/>citations"]
    L ~~~ space["&nbsp;<br/>&nbsp;"]
    style space fill:none,stroke:none
```

1. **Chunks.** Each paper is split by section into short passages. A split table
   repeats its caption and header, so its numbers keep their meaning.
2. **Embeddings** find passages with a similar meaning, even when the question is
   in Spanish and the paper in English.
3. **BM25** finds exact terms, such as a method name or a metric.
4. **Reciprocal Rank Fusion** merges both lists by position, because their scores
   are not comparable.
5. **The cross-encoder** reads the question together with each of the 20
   candidates and reorders them. It is more precise, and much slower.

## The five variants

Each variant adds or removes one piece, so its effect can be isolated.

```mermaid
flowchart LR
    BM["BM25<br/>top 20"] --> O1(["1. bm25"])
    DE["Embeddings<br/>top 20"] --> O2(["2. dense"])
    BM --> RRF["RRF<br/>top 20"]
    DE --> RRF
    RRF --> O3(["3. hybrid"])
    DE --> CE1["Cross-encoder"]
    CE1 --> O4(["4. dense_rerank"])
    RRF --> CE2["Cross-encoder"]
    CE2 --> O5(["5. hybrid_rerank"])
```

## Preliminary results

20 development questions, each asked in Spanish (es) and English (en). Scores go from
0 to 1. These questions were also used to find and fix problems, so **this is not the
final result**.

| Variant | Recall@5 es / en | nDCG@10 es / en | Typical latency |
|---|---|---|---|
| 1. `bm25` | 0.45 / 0.55 | 0.35 / 0.50 | 1 ms |
| 2. `dense` | 0.70 / 0.75 | 0.70 / 0.66 | 30 to 90 ms |
| 3. `hybrid` | 0.72 / 0.82 | 0.63 / 0.63 | 30 to 140 ms |
| 4. `dense_rerank` | **0.90** / 0.80 | **0.79** / 0.72 | 1.5 to 3 s |
| 5. `hybrid_rerank` | 0.80 / 0.80 | 0.72 / **0.75** | 1.6 to 4 s |

Latency is the range of medians across runs on a laptop CPU (Core i7-1365U).

Change in nDCG@10 against `dense`, paired by question, with 95% intervals:

| Variant | Change | Interval | Clear difference? |
|---|---|---|---|
| `bm25` | -0.25 | -0.41 to -0.09 | Yes, worse |
| `hybrid` | -0.05 | -0.15 to +0.05 | No |
| `dense_rerank` | +0.08 | -0.04 to +0.20 | No |
| `hybrid_rerank` | +0.05 | -0.06 to +0.18 | No |

Re-ranking has the best averages, but with 20 questions its advantage over plain
embeddings could still be chance.

## How it is evaluated

```mermaid
flowchart TB
    W["Draft questions<br/>from the papers"] --> H["The author checks each one<br/>against the paper"]
    H --> DEV["20 development<br/>questions"]
    H --> TEST["30 test<br/>questions"]
    H --> NO["10 questions the<br/>papers do not answer"]
    DEV --> M["Run the five variants<br/>in both languages"]
    M --> X["Study the errors,<br/>fix and repeat"]
    X --> M
    TEST --> FINAL["One final run,<br/>with everything frozen"]
    NO --> ABS["Check that the assistant<br/>admits it does not know"]
```

- **Evidence is a quote from the paper, not a chunk number**, so the questions stay
  valid when the chunking changes. A passage counts as correct when it contains at
  least half of the quote as one unbroken run of words.
- **The test questions are held back.** They were written from the papers, most of them
  from randomly sampled passages, and have never been run through the search. The command
  refuses to use them without an explicit `--final` flag.
- **Every score has a margin of error**, a 95% bootstrap interval. Variants are
  compared question by question.

| Metric | What it tells you |
|---|---|
| Recall@5 | How much of the evidence is in the first 5 results |
| nDCG@10 | How close to the top the evidence appears |
| MRR@10 | How high the first correct result is |

## What measuring taught

- **Incomplete labels exaggerate differences.** Papers repeat their findings, so some
  correct passages counted as misses. Reviewing the top results of the first four
  variants added 20 accepted passages, and the lead of `hybrid_rerank` over `dense` fell
  from 0.14 to 0.05. `dense_rerank` joined later, so a few of its results were never
  reviewed, which can only lower its score.
- **Function words cross languages.** In Spanish questions, "al" matched "et al." and
  "de" matched names such as "de Jong". Ignoring them raised BM25's Recall@20 in Spanish
  from 0.40 to 0.65, before the labels were completed.
- **Tuning was not worth it.** Twelve combinations of BM25 and RRF parameters moved the
  average nDCG@10 of `hybrid` by 0.015 at most, so the defaults stayed.
- **One question still defeats every variant:** what goes wrong when an answer is spread
  over several passages.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Docker. The two models (about 1 GB)
download on first use.

```
docker compose up -d --wait
uv sync
uv run rag download
uv run rag index
uv run rag search "¿Qué es un cross-encoder?" --variant hybrid_rerank
uv run rag evaluate
```

`evaluate` prints every score by language, with its interval, and saves the run.

`download` waits 3 seconds between papers, to go easy on arXiv. `index` takes about
5 minutes on a laptop CPU.

Run the tests with `uv run pytest`. Add `-m "not integration"` to skip the ones that
need the models or the database.

## Project layout

| Path | What it holds |
|---|---|
| `src/rag/ingest.py`, `chunking.py` | From HTML to clean passages |
| `src/rag/embeddings.py`, `store.py` | Vectors and Postgres |
| `src/rag/bm25.py`, `retrieval.py`, `rerank.py` | The search variants |
| `src/rag/metrics.py`, `evaluate.py` | Scores, intervals and the results table |
| `corpus/papers.yaml` | The papers, with authors and licenses |
| `eval/questions.yaml` | The 60 questions and their evidence |
| `eval/runs/` | Every evaluation run, saved in full |
| `docs/superpowers/` | Design and plan, in Spanish |

## Papers and licenses

The code is under the [MIT license](LICENSE). The papers keep their own licenses.

Every paper is CC BY or CC BY-SA, checked against arXiv's metadata and credited in
[corpus/papers.yaml](corpus/papers.yaml). Their full texts are downloaded from arXiv
and are not stored here; the evaluation files include short quotes.

## How it was built

Built with [Claude Code](https://claude.com/claude-code). The author chose the topic,
the papers and the approach, and reviewed the evaluation questions.
