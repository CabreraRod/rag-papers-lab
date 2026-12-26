# Final retrieval result

The 30 `test` questions were held out until this run. All settings were frozen first
(`eval/frozen.yaml`), and the search ran once (`eval/runs/2026-12-21T231559.746Z.json`).
It was committed before its details were read.

The labels list the passages known to answer each question. They were incomplete, so
the unlabeled passages in the top 5 of every variant were pooled, without saying which
variant found them. Claude screened the 502 and proposed 27, and the author accepted all
27. It read the 211 from the papers that hold the evidence in full, and the 291 from other
papers by their first 190 characters, so some correct ones may still be missing. The second
table rescores the same saved results with those labels (`eval/runs/2026-12-22T051714.886Z.json`).
Nothing was searched again.

Brackets are 95% bootstrap intervals over questions. Each language has 30 questions.

## Before completing labels

| Variant | Language | Recall@5 | Recall@20 | MRR@10 | nDCG@10 | Median ms | p95 ms |
|---|---|---|---|---|---|---|---|
| bm25 | es | 0.20 [0.07, 0.33] | 0.27 [0.13, 0.42] | 0.12 [0.04, 0.21] | 0.14 [0.06, 0.24] | 0 | 1 |
| bm25 | en | 0.48 [0.32, 0.65] | 0.55 [0.38, 0.72] | 0.33 [0.20, 0.47] | 0.36 [0.22, 0.50] | 2 | 4 |
| dense | es | 0.42 [0.25, 0.58] | 0.57 [0.40, 0.73] | 0.30 [0.17, 0.45] | 0.33 [0.19, 0.48] | 109 | 329 |
| dense | en | 0.43 [0.27, 0.60] | 0.55 [0.38, 0.72] | 0.33 [0.19, 0.48] | 0.36 [0.21, 0.51] | 112 | 274 |
| hybrid | es | 0.35 [0.20, 0.52] | 0.48 [0.32, 0.65] | 0.28 [0.15, 0.42] | 0.31 [0.18, 0.43] | 118 | 206 |
| hybrid | en | 0.42 [0.25, 0.58] | 0.60 [0.43, 0.77] | 0.38 [0.23, 0.54] | 0.42 [0.27, 0.56] | 108 | 219 |
| dense_rerank | es | 0.43 [0.27, 0.60] | 0.57 [0.40, 0.73] | 0.42 [0.26, 0.59] | 0.44 [0.28, 0.59] | 3180 | 6333 |
| dense_rerank | en | 0.47 [0.30, 0.63] | 0.55 [0.38, 0.72] | 0.39 [0.24, 0.55] | 0.40 [0.26, 0.55] | 3137 | 7020 |
| hybrid_rerank | es | 0.42 [0.25, 0.60] | 0.48 [0.32, 0.65] | 0.42 [0.25, 0.58] | 0.42 [0.26, 0.58] | 2684 | 9444 |
| hybrid_rerank | en | 0.53 [0.37, 0.70] | 0.60 [0.43, 0.77] | 0.43 [0.28, 0.59] | 0.45 [0.30, 0.60] | 2635 | 7642 |

nDCG@10 against dense: bm25 -0.09 [-0.21, +0.03], hybrid +0.01 [-0.07, +0.11], dense_rerank +0.07 [+0.01, +0.15], hybrid_rerank +0.09 [+0.01, +0.17]

## After completing labels

| Variant | Language | Recall@5 | Recall@20 | MRR@10 | nDCG@10 | Median ms | p95 ms |
|---|---|---|---|---|---|---|---|
| bm25 | es | 0.27 [0.13, 0.42] | 0.33 [0.18, 0.50] | 0.20 [0.09, 0.32] | 0.20 [0.10, 0.32] | 0 | 1 |
| bm25 | en | 0.60 [0.43, 0.77] | 0.62 [0.45, 0.78] | 0.42 [0.28, 0.57] | 0.45 [0.31, 0.59] | 2 | 4 |
| dense | es | 0.48 [0.32, 0.65] | 0.62 [0.43, 0.78] | 0.37 [0.22, 0.53] | 0.40 [0.25, 0.55] | 109 | 329 |
| dense | en | 0.53 [0.35, 0.70] | 0.62 [0.43, 0.78] | 0.44 [0.28, 0.60] | 0.45 [0.30, 0.61] | 112 | 274 |
| hybrid | es | 0.42 [0.25, 0.58] | 0.57 [0.38, 0.73] | 0.33 [0.19, 0.48] | 0.36 [0.24, 0.49] | 118 | 206 |
| hybrid | en | 0.50 [0.32, 0.67] | 0.67 [0.50, 0.82] | 0.50 [0.33, 0.66] | 0.50 [0.35, 0.65] | 108 | 219 |
| dense_rerank | es | 0.50 [0.33, 0.67] | 0.62 [0.43, 0.78] | 0.51 [0.34, 0.68] | 0.50 [0.34, 0.66] | 3180 | 6333 |
| dense_rerank | en | 0.55 [0.37, 0.72] | 0.62 [0.43, 0.78] | 0.47 [0.31, 0.64] | 0.48 [0.33, 0.64] | 3137 | 7020 |
| hybrid_rerank | es | 0.48 [0.32, 0.65] | 0.57 [0.38, 0.73] | 0.51 [0.34, 0.68] | 0.49 [0.34, 0.65] | 2684 | 9444 |
| hybrid_rerank | en | 0.62 [0.43, 0.78] | 0.67 [0.50, 0.82] | 0.52 [0.35, 0.68] | 0.53 [0.37, 0.68] | 2635 | 7642 |

nDCG@10 against dense: bm25 -0.10 [-0.22, +0.03], hybrid +0.01 [-0.09, +0.11], dense_rerank +0.07 [-0.00, +0.15], hybrid_rerank +0.08 [+0.01, +0.17]

## Reading it

- **Re-ranking helps on held-out questions.** Against dense search, `hybrid_rerank` gains
  +0.08 nDCG@10 and its interval stays above zero. `dense_rerank`, the variant chosen
  for answers before this run, gains +0.07, and its interval now touches zero.
- **Completing labels raised every score** (dense nDCG@10 from 0.33/0.36 to 0.40/0.45)
  but barely moved the differences. The missing labels hid good results from all
  variants about equally.
- **The gain is clear in Spanish, not in English alone.** `hybrid_rerank` gains +0.09
  [+0.02, +0.18] in Spanish and +0.07 [-0.03, +0.18] in English. No interval here is
  corrected for comparing four variants.
- **Scores are lower than on the dev questions.** Most test questions were written from
  random passages instead of abstracts, so they ask about narrower details.
- **Recall@20 is about 0.6.** About 4 in 10 pieces of evidence are not among the
  first 20 results, and re-ranking cannot bring back what search never found.
- **Keyword search is weak in Spanish** (0.20 against 0.45 in English), because the
  papers are in English and BM25 matches words, not meaning.
- **Re-ranking costs about 3 seconds per question** on this laptop's CPU.

