import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

import { WORDS, pickLanguage } from "../../site/words.js";

const shape = (value) =>
  value !== null && typeof value === "object"
    ? Object.fromEntries(Object.entries(value).map(([key, inner]) => [key, shape(inner)]))
    : typeof value;

test("both languages say the same things", () => {
  const { narrowSteps: _, ...en } = shape(WORDS.en);
  const { narrowSteps: __, ...es } = shape(WORDS.es);
  assert.deepEqual(es, en);
});

test("the page names only words that exist, and starts in English", async () => {
  const html = await readFile(new URL("../../site/index.html", import.meta.url), "utf8");
  const named = [...html.matchAll(/data-word="(\w+)"[^>]*>([^<]*)</g)];
  assert.ok(named.length > 25);
  for (const [, key, text] of named) assert.equal(text, WORDS.en[key], key);
  for (const [, key] of html.matchAll(/data-(?:label|example)="(\w+)"/g)) assert.equal(typeof WORDS.en[key], "string", key);
});

test("numbers follow the language", () => {
  assert.equal(WORDS.en.number(1915), "1,915");
  assert.equal(WORDS.es.number(1915), "1.915");
  assert.equal(WORDS.es.decimal(0.5), "0,50");
});

test("the address wins, then the last choice, then the browser", () => {
  assert.equal(pickLanguage("?lang=es", "en", ["en-US"]), "es");
  assert.equal(pickLanguage("?lang=toString", "es", ["en-US"]), "es");
  assert.equal(pickLanguage("", null, ["fr-FR", "es-AR", "en"]), "es");
  assert.equal(pickLanguage("", null, ["fr-FR"]), "en");
});
