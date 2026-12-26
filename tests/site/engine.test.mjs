// Run with: node --test tests/site/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { BM25, dense, fate, fuse, rerankOrder, tokenize } from "../../site/engine.js";

const data = (name) => new URL(`../../site/data/${name}`, import.meta.url);
const corpus = JSON.parse(readFileSync(data("corpus.json"), "utf8"));
const evaluation = JSON.parse(readFileSync(data("evaluation.json"), "utf8"));

test("tokenize keeps technical terms whole, as the Python version does", () => {
  assert.deepEqual(tokenize("nDCG@10, re-ranking y GPT-3.5: ¿qué año?"), [
    "ndcg@10", "re-ranking", "y", "gpt-3.5", "qué", "año",
  ]);
});

test("keyword search gives the published top 20 for all 60 searches", () => {
  const bm25 = new BM25(corpus.passages.map((passage) => passage[2]));
  for (const question of evaluation.questions) {
    for (const [language, { lists, ranks }] of Object.entries(question.languages)) {
      const hits = bm25.search(question.text[language]);
      const label = `${question.id} ${language}`;
      assert.deepEqual(hits.slice(0, 20).map((hit) => hit.id), lists.bm25, label);
      const found = hits.findIndex((hit) => question.right.includes(hit.id));
      assert.equal(found < 0 ? null : found + 1, ranks.bm25, label);
    }
  }
});

test("fusion gives the published hybrid list for all 60 searches", () => {
  for (const question of evaluation.questions) {
    for (const { lists } of Object.values(question.languages)) {
      assert.deepEqual(fuse([lists.dense, lists.bm25]).map((hit) => hit.id), lists.hybrid);
    }
  }
});

test("a question made only of common words finds nothing by keywords", () => {
  assert.deepEqual(new BM25(["what is this"]).search("what is this"), []);
});

test("dense search orders by similarity, and ties by position", () => {
  const vectors = Int8Array.from([0, 127, 127, 0, 0, 127]);
  assert.deepEqual(dense(Float32Array.from([0, 1]), vectors).map((hit) => hit.id), [0, 2, 1]);
});

test("re-ranking keeps unread passages in their old order, below the read ones", () => {
  assert.deepEqual(rerankOrder([7, 8, 9], new Map([[8, 1.5], [7, -2]])), [8, 7, 9]);
});

test("the fate of the right passage", () => {
  assert.equal(fate(1), "top");
  assert.equal(fate(5), "top");
  assert.equal(fate(6), "low");
  assert.equal(fate(null), "lost");
});
