import assert from "node:assert/strict";
import test from "node:test";

import { misses, story, tally } from "../../site/story.js";
import { WORDS } from "../../site/words.js";

const ranks = (bm25, dense, hybrid, hybrid_rerank) => ({ bm25, dense, hybrid, hybrid_rerank });

test("lost before the re-ranker", () => {
  assert.equal(
    story(ranks(null, 45, null, null), 1915, WORDS.en.story),
    "No right passage shares a word with the question. By meaning, the best one came 45th of 1,915. Only 20 passages move on, so the re-ranker never read it.",
  );
});

test("in one list, but fusion still dropped it", () => {
  assert.equal(
    story(ranks(12, 300, null, null), 1915, WORDS.en.story),
    "Keywords put a right passage 12th and meaning 300th. Fusion favours passages both lists rank high, so it missed the last of the 20 places. The re-ranker never read it.",
  );
});

test("rescued, kept or pushed down by re-ranking", () => {
  assert.match(story(ranks(3, 15, 9, 1), 1915, WORDS.en.story), /Fused 9th, then the re-ranker raised it to 1st\.$/);
  assert.match(story(ranks(1, 1, 1, 1), 1915, WORDS.en.story), /Fused 1st, and the re-ranker left it there\.$/);
  assert.match(story(ranks(1, 2, 1, 8), 1915, WORDS.en.story), /Fused 1st, then the re-ranker lowered it to 8th, outside the 5 an answer would use\.$/);
});

test("ordinals", () => {
  const line = story(ranks(22, 113, null, null), 1915, WORDS.en.story);
  assert.match(line, /22nd and meaning 113th/);
});

test("tally counts how every question ended", () => {
  const question = (rank) => ({ languages: { es: { ranks: { hybrid_rerank: rank } } } });
  assert.deepEqual(tally([1, 5, 6, null].map(question), "es"), { top: 2, low: 1, lost: 1 });
});

test("splits the misses into never found and dropped by fusion", () => {
  const question = (bm25, dense, hybrid, last) => ({ languages: { es: { ranks: ranks(bm25, dense, hybrid, last) } } });
  const all = [question(1, 1, 1, 1), question(3, 9, 9, 8), question(null, 45, null, null), question(40, 18, null, null)];
  assert.deepEqual(misses(all, ["es"]), { searches: 4, missed: 3, cut: 2, unfound: 1, dropped: 1 });
});

test("the same story in Spanish", () => {
  const cuento = (...all) => story(ranks(...all), 1915, WORDS.es.story);
  assert.equal(cuento(null, 45, null, null), "Ningún pasaje correcto comparte palabras con la pregunta. Por significado, el mejor quedó en el puesto 45 de 1.915. Solo avanzan 20 pasajes, así que el re-ranker nunca lo leyó.");
  assert.match(cuento(1, 2, 1, 8), /; por significado, en el 2\. La fusión lo dejó en el puesto 1 y el re-ranker lo bajó al 8, fuera de los 5 que usaría una respuesta\.$/);
});
