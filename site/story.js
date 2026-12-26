// What happened to the right passage, in words.
import { CANDIDATES, SHOWN, fate } from "./engine.js";

const rules = new Intl.PluralRules("en", { type: "ordinal" });
const SUFFIX = { one: "st", two: "nd", few: "rd", other: "th" };
export const ordinal = (n) => `${n.toLocaleString("en")}${SUFFIX[rules.select(n)]}`;
export const count = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;

const listed = ({ bm25, dense }) => Math.min(bm25 ?? Infinity, dense) <= CANDIDATES;

export function story({ bm25, dense, hybrid, hybrid_rerank: last }, passages) {
  const first = bm25 === null
    ? `No right passage shares a word with the question. By meaning, the best one came ${ordinal(dense)} of ${passages.toLocaleString("en")}.`
    : `Keywords put a right passage ${ordinal(bm25)} and meaning ${ordinal(dense)}.`;
  if (hybrid === null) {
    return listed({ bm25, dense })
      ? `${first} Fusion favours passages both lists rank high, so it missed the last of the ${CANDIDATES} places. The re-ranker never read it.`
      : `${first} Only ${CANDIDATES} passages move on, so the re-ranker never read it.`;
  }
  const outside = last > SHOWN ? `, outside the ${SHOWN} an answer would use` : "";
  if (last === hybrid) return `${first} Fused ${ordinal(hybrid)}, and the re-ranker left it there${outside}.`;
  return `${first} Fused ${ordinal(hybrid)}, then the re-ranker ${last < hybrid ? "raised" : "lowered"} it to ${ordinal(last)}${outside}.`;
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
