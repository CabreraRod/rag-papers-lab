# RAG over RAG papers

Ask a question in Spanish or English and search 38 open-license research papers
about retrieval-augmented generation. Every retrieval piece is written from
scratch and measured, to see what each one adds and what it costs.

**Status:** retrieval and its evaluation work. Answers with citations, the final
test and a demo come next. The [design](docs/superpowers/specs/2026-12-17-rag-papers-design.md)
is in Spanish.

## Preliminary results

20 development questions, each asked in both languages. These questions were
used to find and fix problems, so **they are not the final result**; 30 separate
questions will be reserved for that.

| Variant | Recall@5 es / en | nDCG@10 es / en | Median latency |
|---|---|---|---|
| BM25 | 0.45 / 0.55 | 0.35 / 0.50 | 1 ms |
| Dense (multilingual E5 small) | 0.70 / 0.75 | 0.70 / 0.66 | 30 ms |
| Hybrid (RRF) | 0.72 / 0.82 | 0.63 / 0.63 | 29 ms |
| Dense + cross-encoder | 0.90 / 0.80 | 0.79 / 0.72 | 1.5 s |
| Hybrid + cross-encoder | 0.80 / 0.80 | 0.72 / 0.75 | 1.6 s |

Change in nDCG@10 against dense, paired by question, with 95% intervals:

- BM25: -0.25 [-0.41, -0.09]
- Hybrid: -0.05 [-0.15, +0.05]
- Dense + cross-encoder: +0.08 [-0.04, +0.20]
- Hybrid + cross-encoder: +0.05 [-0.06, +0.18]

Only the BM25 gap is clear. The two re-ranked variants have the best averages,
but with 20 questions their gain over dense retrieval could be chance, and they
are about 50 times slower on a laptop CPU (Core i7-1365U).

## What measuring taught

- **Incomplete labels distort the comparison.** Papers repeat their findings, so
  correct passages were being counted as misses. After reviewing the top results
  of every variant, 20 more passages were accepted, and the lead of hybrid
  re-ranking over dense retrieval (average of both languages) fell from 0.14 to 0.05.
- **Stopwords matter across languages.** Spanish "al" and "de" matched "et al."
  and "de Jong". Ignoring function words raised BM25 Recall@20 in Spanish from
  0.40 to 0.65, measured before the label review.
- **Tuning did not help.** Twelve combinations of BM25 and RRF parameters moved
  hybrid nDCG@10 by 0.015 at most, so the defaults stayed. This ran before the
  stopword fix.
- **One question still fails everywhere**: the problems that appear when an
  answer is spread over several passages.

## How it works

```
papers (HTML) -> sections -> chunks (up to 300 tokens) -> embeddings -> Postgres + pgvector

question -> dense top 20 --+
         -> BM25 top 20 ---+-> RRF top 20 -> cross-encoder -> ranked passages

The dense + cross-encoder variant skips BM25 and RRF.
```

Relevance is defined by quotes from the papers, not chunk ids, so the questions
stay valid when the chunking changes. Questions were drafted from the papers
before running any search, and reviewed by the author.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Docker. Models download on first use
(about 1 GB).

```
docker compose up -d --wait
uv sync
uv run rag download    # papers, from arXiv, one every 3 seconds
uv run rag index       # about 5 minutes on a laptop CPU
uv run rag search "¿Qué es un cross-encoder?" --variant hybrid_rerank
uv run rag evaluate    # prints the table above
uv run pytest          # add -m "not integration" to skip models and database
```

## Papers and licenses

[corpus/papers.yaml](corpus/papers.yaml) lists every paper with its authors and
license (CC BY or CC BY-SA, checked against arXiv metadata). The texts are
downloaded from arXiv and are not stored here.
