# Working on this project

Read the [README](README.md) first. This page holds what the code cannot tell you.

## Rules that protect the results

- **The 30 `test` and 40 `test2` questions are spent.** Each set was searched once with frozen
  settings, and its failures have since been studied. Never tune on them. A new claim of improvement needs new
  held-out questions, written from the papers and never from search results.
- **Tune on `dev` and `dev2` only.** The author has not reviewed `dev2`.
- **Never edit files in `eval/runs/`.** A correction is a new run or a rescored copy.
- **Claude calls cost money.** `rag ask` and `rag answer-all` need `--yes`, after the author agrees.
  Tests never call the API.

## The search exists twice

`src/rag` is the reference. `site/engine.js` repeats BM25, fusion and the stop words for the
browser. `tests/site/engine.test.mjs` compares both on 60 searches, so change them together.

## Changing the site

| You changed | Run |
|---|---|
| Papers, chunks, questions or labels | `rag export-site`, then rebuild the models |
| `scripts/build_browser_models.py` or a model | Rebuild the models, raise `CACHE` in `site/saved.js`, open `tests/site/parity.html` |
| Anything in `site/` | `node --test "tests/site/*.test.mjs"`, then look at it in light, dark and at 375 px |

`export-site` stops if today's index no longer reproduces the published run. That is deliberate:
its deeper ranks would explain a different search.

## Languages

Every word the page shows is in `site/words.js`, in English and Spanish. A test fails if one
language lacks a text. The button changes the page and the questions; "Question in" changes only the
questions, because their results differ.

## Design

The page is a nautical chart where rank is depth. Buff is land (headers and notices), blue is what
someone reads, pale is what nobody reads. Magenta marks only the right passage and the focus ring.

## Decisions

- **The re-ranker reads 20 candidates.** 30 was tested on new questions and was inconclusive
  (`eval/first-search.md`).
- **No server.** 1,915 passages fit in 2.2 MB, and both models fit in 77 MB once trimmed to the word
  pieces Spanish and English use. The site costs nothing to run and questions stay on the device.
- **No build step or framework** in `site/`: plain modules, so the tests import what the page runs.
- **Several workers instead of threads.** Threads need headers GitHub Pages cannot send. Four
  workers cut re-ranking from 23 seconds to between 4 and 9 on the author's laptop.
- **Models are built when publishing**, not stored in git.
