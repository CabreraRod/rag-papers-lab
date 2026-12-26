// Wires the page: the chart and its reading, the live search, and the results table.
import { BM25, CANDIDATES, SHOWN, dense, fate, fuse, rerankOrder } from "./engine.js";
import { STEPS, drawFigure } from "./figure.js";
import { MODEL_MB, embed, rerank } from "./models.js";
import { isSaved } from "./saved.js";
import { count, misses, story, tally } from "./story.js";

const $ = (id) => document.getElementById(id);
const make = (tag, props = {}, ...children) => {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...children);
  return element;
};
const get = async (name) => {
  const response = await fetch(new URL(`data/${name}`, import.meta.url));
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response;
};

let corpus, evaluation;
try {
  [corpus, evaluation] = await Promise.all(["corpus.json", "evaluation.json"].map(async (name) => (await get(name)).json()));
} catch (error) {
  $("outcome").textContent = "The data could not be loaded. Reload the page to try again.";
  throw error;
}
const { papers, passages } = corpus;
const { questions } = evaluation;

const LICENSES = [[/\/by-sa\//, "CC BY-SA"], [/\/by\//, "CC BY"]];
const licenseOf = (paper) => {
  const [, name] = LICENSES.find(([pattern]) => pattern.test(paper.license));
  return `${name} ${paper.license.match(/(\d\.\d)/)[1]}`;
};
const authorsOf = ({ authors }) => (authors.length > 2 ? `${authors[0]} et al.` : authors.join(" and "));
const paperOf = (id) => papers[passages[id][0]];
/** Link to the paper; with a quote, the browser scrolls to it and highlights it. */
const linkTo = (paper, quote) => make("a", {
  href: `https://arxiv.org/html/${paper.arxiv_id}v${paper.version}${quote ? `#:~:text=${encodeURIComponent(quote).replaceAll("-", "%2D")}` : ""}`,
  textContent: paper.title,
});

// ---- The chart and its reading ----

const state = { language: "en", selected: questions.find((question) => question.id === "q40") };
const fromAddress = () => {
  const [id, language] = location.hash.slice(1).split("-");
  const found = questions.find((question) => question.id === id);
  if (!found || !Object.hasOwn(found.languages, language)) return false;
  Object.assign(state, { selected: found, language });
  return true;
};

function hint(question, x, y) {
  $("hint").hidden = !question;
  if (!question) return;
  $("hint").textContent = question.text[state.language];
  const space = $("figure").clientWidth;
  $("hint").style.left = `${Math.min(x + 14, space - Math.min(280, space))}px`;
  $("hint").style.top = `${y + 14}px`;
}

const paint = (animate) => drawFigure($("figure"), {
  ...state, questions, last: passages.length, animate, onSelect: (question) => select({ selected: question }), onHover: hint,
});

function read() {
  const { selected: question, language } = state;
  const { ranks, lists } = question.languages[language];
  $("question").textContent = question.text[language].replaceAll("-", "\u2011"); // keeps "re-ranking" on one line
  $("question").lang = language;
  $("position").textContent = `Question ${questions.indexOf(question) + 1} of ${questions.length}`;
  $("story").textContent = story(ranks, passages.length);
  const paper = papers.find(({ arxiv_id }) => arxiv_id === question.source.paper);
  $("quote").textContent = question.source.quote;
  $("source").replaceChildren("The answer is in ", linkTo(paper, question.source.quote), `, ${authorsOf(paper)}`);
  $("shown").replaceChildren(...lists.hybrid_rerank.slice(0, SHOWN).map((id) => {
    const right = question.right.includes(id);
    const item = make("li", { className: right ? "right" : "" }, linkTo(paperOf(id)), `, ${passages[id][1] || "abstract"}`);
    if (right) item.append(" ", make("b", { textContent: "right passage" }));
    return item;
  }));
  document.querySelector("#reading summary").textContent = fate(ranks.hybrid_rerank) === "top" ? "The five passages it returned" : "What came up instead";
  document.querySelector(`#language [value=${language}]`).checked = true;
}

function summarize() {
  const { top, low, lost } = tally(questions, state.language);
  const name = { en: "English", es: "Spanish" }[state.language];
  $("outcome").textContent = `Asked in ${name}: ${count(top, "question")} ended with a right passage in the top ${SHOWN}, ${low} between ${SHOWN + 1} and ${CANDIDATES}, and ${lost} had every right passage cut before re-ranking.`;
}

function select(change) {
  Object.assign(state, change);
  hint(null);
  history.replaceState(null, "", `#${state.selected.id}-${state.language}`);
  paint(true);
  read();
  summarize();
}

const step = (by) => select({ selected: questions.at((questions.indexOf(state.selected) + by) % questions.length) });
$("previous").addEventListener("click", () => step(-1));
$("next").addEventListener("click", () => step(1));
$("language").addEventListener("change", ({ target }) => select({ language: target.value }));
addEventListener("hashchange", () => fromAddress() && select({}));

function explain() {
  const { searches, missed, cut, unfound, dropped } = misses(questions, ["en", "es"]);
  $("finding").textContent = `${cut} of ${missed} misses happened before the re-ranker read a word`;
  $("finding-text").replaceChildren(
    make("p", { textContent: `Across both languages, ${missed} of ${searches} searches left every right passage out of the top ${SHOWN}. In ${cut} of them none made the list of ${CANDIDATES}, so no re-ranker could have saved it.` }),
    make("p", { textContent: `The answer was always in the index. In ${unfound} of the ${cut}, neither keywords nor meaning had it in its top ${CANDIDATES}. In the other ${dropped}, one of them did and fusion dropped it.` }),
  );
  const columns = ["en", "es"].flatMap((language) => STEPS.map(({ key, name }) => ({ language, key, name })));
  const head = make("thead", {}, make("tr", {}, make("th", { textContent: "Question", scope: "col" }), ...columns.map(({ language, name }) =>
    make("th", { className: "number", scope: "col", textContent: `${name} (${language})` }))));
  const body = make("tbody", {}, ...questions.map((question) => {
    const open = make("button", { type: "button", textContent: question.text.en });
    open.addEventListener("click", () => {
      select({ selected: question });
      document.querySelector(".chart").scrollIntoView();
    });
    return make("tr", {}, make("th", { scope: "row" }, open), ...columns.map(({ language, key }) => {
      const rank = question.languages[language].ranks[key];
      const zone = rank === null || rank > CANDIDATES ? "" : fate(rank);
      return make("td", { className: `number ${zone}`, textContent: rank?.toLocaleString("en") ?? (key === "bm25" ? "no word" : "cut") });
    }));
  }));
  $("all").replaceChildren(head, body);
}

// ---- Live search ----

const bm25 = new BM25(passages.map((passage) => passage[2]));
let vectors;
let agreed = false; // to the download
let current; // the latest search; older ones stop drawing when it changes
let expanded = false;

function trail(search, id, place) {
  const at = (ids) => (ids.includes(id) ? ids.indexOf(id) + 1 : `below ${CANDIDATES}`);
  const line = (name, value) => make("div", {}, `${name} `, make("b", { textContent: value }));
  const lines = [line("Keywords", at(search.keywords))];
  if (search.meaning) lines.push(line("Meaning", at(search.meaning)), line("Fused", at(search.fused)));
  if (search.scores.size) lines.push(search.scores.has(id) ? line("Re-ranked", place) : make("div", { textContent: "Not read yet" }));
  return make("div", { className: "trail" }, ...lines);
}

function show(search) {
  if (search !== current) return;
  const ids = rerankOrder(search.fused ?? search.keywords, search.scores);
  const before = new Map([...$("results").children].map((item) => [item.dataset.id, item.getBoundingClientRect().top]));
  const open = new Set([...$("results").querySelectorAll("details[open]")].map((item) => item.closest("li").dataset.id));
  const focused = $("results").contains(document.activeElement) && {
    id: document.activeElement.closest("li").dataset.id,
    tag: document.activeElement.tagName,
  };
  $("results").replaceChildren(...ids.slice(0, expanded ? CANDIDATES : SHOWN).map((id, i) => {
    const paper = paperOf(id);
    const [, section, text] = passages[id];
    const words = text.split(" ");
    const body = words.length <= 60
      ? [make("p", { textContent: text })]
      : [make("p", { textContent: `${words.slice(0, 45).join(" ")}…` }), make("details", { open: open.has(String(id)) }, make("summary", { textContent: "Read the whole passage" }), make("p", { textContent: text }))];
    const item = make("li", { className: search.scores.size && !search.scores.has(id) ? "unread" : "" },
      make("span", { className: "place", textContent: i + 1 }),
      make("div", { className: "passage" }, ...body, make("div", { className: "source" }, linkTo(paper), `, ${section || "abstract"}. ${authorsOf(paper)}, ${licenseOf(paper)}`)),
      trail(search, id, i + 1));
    item.dataset.id = id;
    return item;
  }));
  // The list is redrawn as scores arrive; keep keyboard users where they were.
  if (focused) {
    const same = $("results").querySelector(`[data-id="${focused.id}"] ${focused.tag}`);
    (same ?? $("results").querySelector(focused.tag))?.focus({ preventScroll: true });
  }
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    for (const item of $("results").children) {
      const moved = before.get(item.dataset.id) - item.getBoundingClientRect().top;
      if (moved) item.animate([{ transform: `translateY(${moved}px)` }, { transform: "none" }], { duration: 350, easing: "ease-out" });
    }
  }
  $("more").hidden = expanded || ids.length <= SHOWN;
}

const say = (search, text) => { if (search === current) $("progress").textContent = text; };
/** Also read aloud, so only for the start and the end. */
const announce = (search, text) => {
  say(search, text);
  if (search === current) $("status").textContent = text;
};
// A download started by an earlier question also serves the current one.
const downloading = (which) => ({
  onProgress: (mb) => say(current, `Loading ${which}: ${Math.min(Math.round(mb), MODEL_MB)} of ${MODEL_MB} MB`),
});

async function deepen(search) {
  announce(search, "Searching by meaning…");
  vectors ??= new Int8Array(await (await get("vectors.bin")).arrayBuffer());
  const vector = await embed(search.question, downloading("the meaning model"));
  if (search !== current) return;
  search.meaning = dense(vector, vectors).slice(0, CANDIDATES).map((hit) => hit.id);
  search.fused = fuse([search.meaning, search.keywords]).map((hit) => hit.id);
  show(search);

  say(search, "Fused. Starting the re-ranker…");
  const candidates = search.fused.map((id) => ({ id, text: passages[id][2] }));
  await rerank(search.question, candidates, {
    ...downloading("the re-ranker"),
    wanted: () => search === current,
    onScore: ({ id, value }) => {
      search.scores.set(id, value);
      say(search, `The re-ranker has read ${search.scores.size} of ${candidates.length}`);
      show(search);
    },
  });
  announce(search, `Done: found by keywords and meaning, fused, then all ${candidates.length} read by the re-ranker.`);
}

async function run(search) {
  $("load").hidden = true;
  try {
    await deepen(search);
  } catch (error) {
    if (search !== current) return;
    agreed = false;
    announce(search, `${error.message} The results so far are still valid.`);
    $("load-models").textContent = "Try again";
    $("load").hidden = false;
  }
}

$("search").addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = $("ask").value.trim();
  if (!question) return;
  expanded = false;
  $("results").replaceChildren();
  const keywords = bm25.search(question).slice(0, CANDIDATES).map((hit) => hit.id);
  current = { question, keywords, scores: new Map() };
  show(current);
  const search = current;
  const go = agreed || (await isSaved("tokenizer.json", "embedder.onnx", "reranker.onnx"));
  if (search !== current) return;
  if (go) return run(search);
  announce(search, keywords.length ? "Showing keyword matches." : "No keyword matches.");
  $("load-text").textContent = `${keywords.length ? "" : "No passage shares a word with your question. "}To also search by meaning and re-rank, load the two language models once.`;
  $("load").hidden = false;
});
$("load-models").addEventListener("click", () => {
  agreed = true;
  run(current);
});
$("more").addEventListener("click", () => { expanded = true; show(current); });

// ---- Results table and papers ----

const VARIANTS = {
  bm25: ["Keywords", "BM25"],
  dense: ["Meaning", "embeddings"],
  hybrid: ["Fused", "both lists, RRF"],
  dense_rerank: ["Meaning, re-ranked", "no keywords"],
  hybrid_rerank: ["Fused, re-ranked", "the full search"],
};
const signed = (value) => `${value < 0 ? "−" : "+"}${Math.abs(value).toFixed(2)}`;

function results() {
  const time = (ms) => (ms < 10 ? "under 10 ms" : `${(ms / 1000).toFixed(1)} s`);
  $("scores").replaceChildren(
    make("thead", {}, make("tr", {}, ...["Search", "Asked in", "nDCG@10, from 0 to 1", "Score", "95% interval", "Time per question"].map((text, i) =>
      make("th", { textContent: text, scope: "col", className: i > 2 ? "number" : i === 2 ? "track" : "" })))),
    make("tbody", {}, ...Object.entries(VARIANTS).flatMap(([key, [name, method]]) => ["en", "es"].map((language, i) => {
      const { ndcg_10: [mean, low, high], median_ms: ms } = evaluation.scores[key][language];
      const bar = make("div", { className: "interval" },
        make("i", { style: `left:${low * 100}%;width:${(high - low) * 100}%` }), make("b", { style: `left:${mean * 100}%` }));
      const row = make("tr", {});
      if (!i) row.append(make("th", { scope: "rowgroup", rowSpan: 2 }, name, make("small", { textContent: method })));
      row.append(make("td", { textContent: language === "en" ? "English" : "Spanish" }), make("td", { className: "track" }, bar),
        make("td", { className: "number", textContent: mean.toFixed(2) }), make("td", { className: "number", textContent: `${low.toFixed(2)} to ${high.toFixed(2)}` }), make("td", { className: "number", textContent: time(ms) }));
      return row;
    }))),
  );
  const [mean, low, high] = evaluation.against_dense.hybrid_rerank;
  $("paired").textContent = `Compared question by question, the full search beats meaning alone by ${signed(mean)} (95% interval ${signed(low)} to ${signed(high)}, both languages together). It is the only variant whose interval stays clear of zero, and it costs seconds instead of a tenth of one, on a laptop CPU.`;
}

$("papers").replaceChildren(...papers.map((paper) => make("li", {}, linkTo(paper), `. ${authorsOf(paper)}. `, make("a", { href: paper.license.replace("http:", "https:"), textContent: licenseOf(paper) }))));

fromAddress();
read();
summarize();
explain();
results();
document.fonts.ready.then(() => paint(false));
let size = 0;
new ResizeObserver(([{ contentRect }]) => {
  if (size && size !== contentRect.width) paint(false);
  size = contentRect.width;
}).observe($("figure"));
