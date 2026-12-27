# Improving the first search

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
- **Nothing here is proven.** Every interval touches zero, and the best of 24 combinations looks
  better than it is. The 40 `test2` questions exist to check it once, under the rules in
  [frozen-2.yaml](frozen-2.yaml).
