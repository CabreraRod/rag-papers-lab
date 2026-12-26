// What happened to the right passage, in words.
import { CANDIDATES, SHOWN, fate } from "./engine.js";

const listed = ({ bm25, dense }) => Math.min(bm25 ?? Infinity, dense) <= CANDIDATES;

/** `words` is the `story` part of one language in words.js. */
export function story({ bm25, dense, hybrid, hybrid_rerank: last }, passages, words) {
  const first = bm25 === null ? words.unshared(dense, passages) : words.both(bm25, dense);
  if (hybrid === null) return `${first} ${listed({ bm25, dense }) ? words.dropped : words.limit}`;
  const then = last === hybrid ? words.kept(hybrid) : words.moved(hybrid, last);
  return `${first} ${then}${last > SHOWN ? words.outside : ""}.`;
}

/** How many questions ended with the right passage in the top 5, lower, or cut. */
export function tally(questions, language) {
  const total = { top: 0, low: 0, lost: 0 };
  for (const question of questions) total[fate(question.languages[language].ranks.hybrid_rerank)]++;
  return total;
}

/** Every search that ended outside the top 5, split by where the right passage was lost. */
export function misses(questions, languages) {
  const searches = questions.flatMap((question) => languages.map((language) => question.languages[language].ranks));
  const cut = searches.filter((ranks) => ranks.hybrid === null);
  const dropped = cut.filter(listed).length;
  const missed = searches.filter((ranks) => fate(ranks.hybrid_rerank) !== "top").length;
  return { searches: searches.length, missed, cut: cut.length, unfound: cut.length - dropped, dropped };
}
