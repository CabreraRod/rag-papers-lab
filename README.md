# RAG Papers Lab

**How deep does search bury the answer?** A retrieval system built from its parts, a test that
shows where each part loses the right passage, and a live version that runs in your browser.

**[Open the live site](https://cabrerarod.github.io/rag-papers-lab/)**

![Thirty questions, each a dot at the rank where every search step put its answer. One answer falls to rank 45 and is cut before the re-ranker](docs/images/site.jpg)

An assistant that answers from documents (RAG) can only use what its search finds. This project
searches 38 research papers in English, with questions in Spanish or English. Chunking, BM25,
rank fusion and the metrics are written from scratch, without a RAG framework.

## What it found

**21 of 25 misses happened before the re-ranker read a word.** On 30 held-out questions in two
languages, 25 of 60 searches left every right passage out of the top 5. In 21 of them none had
reached the 20 candidates, so a better re-ranker could not have saved them. In 18, neither
keywords nor embeddings had found it: the worst case ranks 1,028th of 1,915 by meaning. In the
other 3, one of the two did find it and fusion dropped it.

**The full search still beats embeddings alone**, by 0.08 nDCG@10 (95% interval +0.01 to +0.17,
both languages together), at about 3 seconds per question on a laptop CPU.

## What is different here

- **It shows the failures.** You can follow each right passage through every step, including
  the ones that were lost, and link to any of them.
- **It runs on your device.** No server, no key, no cost. The two models take 75 MB
  instead of the 236 MB of their usual 8-bit versions, by dropping word pieces of other languages.
- **The browser is held to the published numbers.** Keyword search and fusion return the exact
  published lists in 60 of 60 searches, checked by a test. The trimmed models are close, not
  identical: search by meaning shares 89% of its top 20, and the right passage lands in the same
  zone (top 5, top 20 or below) in 58 of 60. Given the published candidates, so does re-ranking
  in 60 of 60.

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

**Search**, for every question (the dotted step runs only when an answer is requested):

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

## From passages to an answer

Claude writes the answer from the 5 best passages of `dense_rerank`, the variant chosen
before the final test.

```mermaid
flowchart LR
    P["5 passages"] --> C["Claude"]
    C --> V{"Is each quote<br/>in its passage?"}
    V -->|"at least one is"| A["Answer with<br/>linked citations"]
    V -->|"none is"| N["Not found in<br/>the papers"]
    A ~~~ space["&nbsp;<br/>&nbsp;"]
    style space fill:none,stroke:none
```

- **Citations are checked by the code.** A quote that is not in its passage is dropped.
  An answer left without citations is shown as not found.
- **Each citation links to the sentence** in the paper, which the browser highlights.
- **An answer cut short or refused is never shown as complete.** The passages still appear.

Answers run locally, not on the site. They have been tested with a simulated Claude only, and
their quality has not been measured yet.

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

## Final results

30 held-out questions, each asked in Spanish (es) and English (en). Scores go from 0 to 1.
The settings were frozen first, and the search ran once.

| Variant | Recall@5 es / en | nDCG@10 es / en | Median latency |
|---|---|---|---|
| 1. `bm25` | 0.27 / 0.60 | 0.20 / 0.45 | 1 ms |
| 2. `dense` | 0.48 / 0.53 | 0.40 / 0.45 | 0.1 s |
| 3. `hybrid` | 0.42 / 0.50 | 0.36 / 0.50 | 0.1 s |
| 4. `dense_rerank` | **0.50** / 0.55 | **0.50** / 0.48 | 3.2 s |
| 5. `hybrid_rerank` | 0.48 / **0.62** | 0.49 / **0.53** | 2.7 s |

Latency was measured on a laptop CPU (Core i7-1365U).

Change in nDCG@10 against `dense`, paired by question, with 95% intervals:

| Variant | Change | Interval | Clear difference? |
|---|---|---|---|
| `bm25` | -0.10 | -0.22 to +0.03 | No |
| `hybrid` | +0.01 | -0.09 to +0.11 | No |
| `dense_rerank` | +0.07 | -0.00 to +0.15 | Almost |
| `hybrid_rerank` | +0.08 | +0.01 to +0.17 | Yes, better |

The gain of `hybrid_rerank` is clear in Spanish (+0.09, from +0.02 to +0.18) but not in
English alone (+0.07, from -0.03 to +0.18). The intervals are not corrected for making four
comparisons.

These scores use labels completed after the run. Claude screened the 502 unlabeled passages
that any variant had put in its top 5, without seeing which one, and proposed 27 that could
answer. The author accepted all 27. Of the passages from other papers, 291 were screened by
their opening lines only, so some correct ones may still be missing.
[The full result](eval/final-result.md) shows the tables before and after that review.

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
  from randomly sampled passages, and ran through the search once, at the end. The command
  refuses to use them without an explicit `--final` flag and the frozen settings.
- **Every score has a margin of error**, a 95% bootstrap interval. Variants are
  compared question by question.

| Metric | What it tells you |
|---|---|
| Recall@5 | How much of the evidence is in the first 5 results |
| nDCG@10 | How close to the top the evidence appears |
| MRR@10 | How high the first correct result is |

## What measuring taught

- **Re-ranking helps, but cannot recover what search missed.** On the final questions,
  about 4 in 10 pieces of evidence were not among the 20 candidates.
- **Incomplete labels can distort differences.** Papers repeat their findings, so some
  correct passages counted as misses. On the development questions, accepting 20 more
  passages cut the lead of `hybrid_rerank` over `dense` from 0.14 to 0.05. On the final
  questions, completing labels raised every score and barely moved the differences.
- **Function words cross languages.** In Spanish questions, "al" matched "et al." and
  "de" matched names such as "de Jong". Ignoring them raised BM25's Recall@20 in Spanish
  from 0.40 to 0.65, before the labels were completed.
- **Tuning was not worth it.** Twelve combinations of BM25 and RRF parameters moved the
  average nDCG@10 of `hybrid` by 0.015 at most, so the defaults stayed.
- **Adding the paper title and section to each chunk did not help.** On the development
  questions, `dense_rerank` went from 0.76 to 0.70, a drop that could be chance, so the
  simpler index stayed.
- **A gain in development did not hold up.** Letting the re-ranker read 30 candidates instead of
  20 gained +0.04 nDCG@10 on development questions. On 40 new held-out questions it gained +0.02,
  with an interval that touches zero (-0.0002 to +0.05), and took 26% to 42% longer. By the rule
  written before the run that is inconclusive, so the search keeps 20.
  [The full test](eval/first-search.md) lists every option tried.

## Known limits

- With 30 test questions, the intervals are wide. Small differences cannot be told apart.
- Claude drafted the questions and screened the missing labels. One person, the author,
  approved them, without a second reviewer.
- Spanish questions search English papers, which is where keyword search is weakest.
- The corpus is 38 open-license papers, so many questions about RAG have no answer in it.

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

To open the site locally, build the small models once and serve the folder:

```
uv run --with onnx==1.24.0 --with onnxruntime==1.32.0 scripts/build_browser_models.py
uv run python -m http.server 8000 --bind 127.0.0.1 --directory site
```

**Written answers** use the Claude API, which charges for each one: about $0.03, an estimate not
yet checked against real calls. Sign in with `ant auth login`, or copy `.env.example` to `.env`
and set `ANTHROPIC_API_KEY`. `ask` shows the passages and the estimate, and calls Claude only
with `--yes`. A local page in Spanish does the same with a button:

```
uv run rag ask "¿Qué es un cross-encoder?" --yes
uv run streamlit run app/demo.py
```

`download` waits 3 seconds between papers, to go easy on arXiv. `index` takes about
5 minutes on a laptop CPU.

Run the tests with `uv run pytest` and `node --test "tests/site/*.test.mjs"`. Add
`-m "not integration"` to the first to skip the ones that need the models or the database.
[AGENTS.md](AGENTS.md) has the rules and decisions to know before changing anything.

## Project layout

| Path | What it holds |
|---|---|
| `src/rag/ingest.py`, `chunking.py` | From HTML to clean passages |
| `src/rag/embeddings.py`, `store.py` | Vectors and Postgres |
| `src/rag/bm25.py`, `retrieval.py`, `rerank.py` | The search variants |
| `src/rag/metrics.py`, `evaluate.py` | Scores, intervals and the results table |
| `src/rag/answer.py` | Answers from Claude and the citation check |
| `src/rag/review.py` | Blind label review and rescoring |
| `site/` | The live site, in English and Spanish: search engine, chart and data |
| `src/rag/site.py`, `scripts/build_browser_models.py` | What the site needs, made from the index and models |
| `app/demo.py` | The local page for written answers |
| `corpus/papers.yaml` | The papers, with authors and licenses |
| `eval/questions.yaml` | The questions and their evidence |
| `eval/first-search.md` | Test of a better first search, and its inconclusive result |
| `eval/runs/` | Every evaluation run, saved in full |
| `docs/superpowers/` | Design and plan, in Spanish |

## Papers and licenses

The code is under the [MIT license](LICENSE). The papers keep their own licenses.

Every paper is CC BY or CC BY-SA, checked against arXiv's metadata and credited in
[corpus/papers.yaml](corpus/papers.yaml). `site/data/corpus.json` holds their text, cleaned and
split into passages, under the license of each paper. The site credits every one.

The models are [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT)
and [mmarco-mMiniLMv2](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1)
(Apache 2.0), trimmed and rounded to 8 bits for the site. The typeface is Alegreya Sans (OFL).

## How it was built

Built with [Claude Code](https://claude.com/claude-code). The author chose the topic,
the papers and the approach, and reviewed the evaluation questions.
