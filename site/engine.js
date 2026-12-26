// The search engine of src/rag, without the models: pure functions over passage positions.
// tests/site/engine.test.mjs checks that it returns the lists published in the evaluation.

export const CANDIDATES = 20;
export const SHOWN = 5;

const TOKEN = /[\p{L}\p{N}_]+(?:[-@.][\p{L}\p{N}_]+)*/gu;

// Keep equal to STOPWORDS in src/rag/bm25.py.
const STOPWORDS = new Set(
  `a al algo ante aunque como con cual cuál cuales cuáles cuando cuándo cuanto cuánto de del desde
  donde dónde e el él ella en entre era eran es esa ese eso esta está están este esto fue ha han
  hasta hay la las le les lo los más me mi muy ni no nos o otra otro para pero por porque que qué
  quien quién se ser si sí sin sobre son su sus también tan tanto te tiene tienen u un una uno y ya
  about an and any are as at be been but by can could did do does for from had has have how if in
  into is it its of on or our should so than that the their them then there these they this those to
  was we were what when where which while who why will with would you your`.split(/\s+/),
);

export const tokenize = (text) => text.normalize("NFKC").toLowerCase().match(TOKEN) ?? [];

export const terms = (question) => tokenize(question).filter((term) => !STOPWORDS.has(term));

const byScore = (a, b) => b.score - a.score || a.id - b.id;

const ranked = (scores) => [...scores].map(([id, score]) => ({ id, score })).sort(byScore);

export class BM25 {
  constructor(texts, k1 = 1.2, b = 0.75) {
    this.k1 = k1;
    this.b = b;
    this.postings = new Map();
    this.lengths = texts.map((text, id) => {
      const tokens = tokenize(text);
      for (const term of tokens) {
        if (!this.postings.has(term)) this.postings.set(term, new Map());
        const counts = this.postings.get(term);
        counts.set(id, (counts.get(id) ?? 0) + 1);
      }
      return tokens.length;
    });
    this.meanLength = this.lengths.reduce((sum, n) => sum + n, 0) / texts.length;
  }

  /** Every passage that shares a word with the question, best first. */
  search(question) {
    const scores = new Map();
    for (const term of terms(question)) {
      const counts = this.postings.get(term);
      if (!counts) continue;
      const idf = Math.log(1 + (this.lengths.length - counts.size + 0.5) / (counts.size + 0.5));
      for (const [id, count] of counts) {
        const length = this.lengths[id] / this.meanLength;
        const saturation = count + this.k1 * (1 - this.b + this.b * length);
        scores.set(id, (scores.get(id) ?? 0) + (idf * count * (this.k1 + 1)) / saturation);
      }
    }
    return ranked(scores);
  }
}

/** Every passage by similarity of meaning. `vectors` holds one signed byte per dimension. */
export function dense(query, vectors) {
  const size = query.length;
  return Array.from({ length: vectors.length / size }, (_, id) => {
    let score = 0;
    for (let i = 0; i < size; i++) score += query[i] * vectors[id * size + i];
    return { id, score };
  }).sort(byScore);
}

/** Reciprocal Rank Fusion over lists of ids. */
export function fuse(lists, k = 60) {
  const scores = new Map();
  for (const list of lists) {
    list.forEach((id, i) => scores.set(id, (scores.get(id) ?? 0) + 1 / (k + i + 1)));
  }
  return ranked(scores).slice(0, CANDIDATES);
}

/** Order while the re-ranker is still reading: scored passages first, the rest as they were. */
export function rerankOrder(ids, scores) {
  const read = ids.filter((id) => scores.has(id));
  read.sort((a, b) => scores.get(b) - scores.get(a) || a - b);
  return [...read, ...ids.filter((id) => !scores.has(id))];
}

/** What happened to the right passage at the end: in the answer's reach, too low, or cut. */
export function fate(rank) {
  if (rank === null) return "lost";
  return rank <= SHOWN ? "top" : "low";
}
