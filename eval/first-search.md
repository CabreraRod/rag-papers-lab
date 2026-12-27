# Improving the first search

**Result: inconclusive, so the search keeps 20 candidates.** Reading 30 was tested once on 40 new
held-out questions, under rules written first ([frozen-2.yaml](frozen-2.yaml)). It scored a little
higher, but the interval touches zero, and each search took 26% to 42% longer.

| | nDCG@10 es / en | Evidence among the candidates es / en | Median time es / en |
|---|---|---|---|
| 20 candidates | 0.63 / 0.79 | 0.72 / 0.90 | 13.0 / 12.6 s |
| 30 candidates | 0.68 / 0.79 | 0.82 / 0.90 | 16.4 / 17.9 s |

Difference in nDCG@10, both languages together: **+0.02 [-0.0002, +0.05]**.

- **The zero is missed by a hair, and the rule stands.** Loosening it after seeing the result would
  make the test worthless. The effect, if real, is about half of what development suggested.
- **It rests on 3 searches of 80**, all in Spanish: `q96`, `q101` and `q118` were missed with 20
  and found with 30. One English search (`q88`) lost 0.02.
- **Labels were completed after the run.** Four Claude readers judged the 280 unlabeled top-5
  passages without knowing which option found them, and accepted 44. Claude dropped 13 that did not
  fully answer, and the author accepted the other 31. Before that the difference was +0.01 [-0.01, +0.04].
- **The laptop was busy**, so these times compare only with each other.

Runs: `2026-12-27T021807.525Z` (as searched) and `2026-12-27T212818.947Z` (with completed labels).

## How the option was chosen

On the final questions, 21 of 25 misses happened before re-ranking. These options were compared on
46 development questions, in both languages: the 20 of `dev` and 26 new ones (`dev2`), written from
random passages. The 26 have not been reviewed by the author, and no labels were completed, so read
the differences and not the levels. No held-out question was used.

| Option | Evidence among the candidates | nDCG@10 after re-ranking | Difference [95% interval] |
|---|---|---|---|
| Today: 20 candidates | 0.83 | 0.668 | |
| **30 candidates** | 0.90 | 0.708 | +0.041 [-0.01, +0.10] |
| 40 candidates | 0.90 | 0.705 | +0.038 [-0.01, +0.10] |
| Vectors of single sentences added to those of passages, 20 candidates | 0.90 | 0.704 | +0.036 [-0.01, +0.09] |
| Three lists (passages, sentences, keywords), 30 candidates | 0.92 | 0.711 | +0.043 [-0.00, +0.10] |
| Meaning only, 40 candidates | 0.89 | 0.679 | +0.011 [-0.02, +0.05] |

- **30 candidates was chosen for being the simplest of a tie.** Sentence vectors gain the same, but
  add 8,682 vectors, about 3 MB for the site to download. The price of 30 is half again as much
  re-ranking time.
- **Matching word stems and taking 100 results from each list did not help.**
- **None of this was proof.** Every interval touches zero, and the best of 24 combinations looks
  better than it is. That is why it was checked on new questions.
