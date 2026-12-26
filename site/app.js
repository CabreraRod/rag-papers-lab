// Wires the page: the chart and its reading, the live search, and the results table.
import { BM25, CANDIDATES, SHOWN, dense, fate, fuse, rerankOrder } from "./engine.js";
import { STEPS, drawFigure } from "./figure.js";
import { embed, rerank } from "./models.js";
import { isSaved } from "./saved.js";
import { misses, story, tally } from "./story.js";
import { MODEL_MB, WORDS, pickLanguage } from "./words.js";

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

// ---- The language of the page ----

const LANGUAGE = "page-language";
let page = pickLanguage(location.search, localStorageOr(() => localStorage.getItem(LANGUAGE)), navigator.languages);
let words = WORDS[page];

/** Private windows may refuse to store anything. */
function localStorageOr(use) {
  try { return use(); } catch { return null; }
}

/** The fixed words. Everything else is written by the functions in `redraw`. */
function translate() {
  words = WORDS[page];
  document.documentElement.lang = page;
  document.title = words.title;
  for (const element of document.querySelectorAll("[data-word]")) element.textContent = words[element.dataset.word];
  for (const element of document.querySelectorAll("[data-label]")) element.setAttribute("aria-label", words[element.dataset.label]);
  $("ask").placeholder = words[$("ask").dataset.example];
  $(LANGUAGE).lang = page === "en" ? "es" : "en";
  for (const input of document.querySelectorAll("#language input")) input.nextElementSibling.textContent = words.languages[input.value];
}
translate();

let corpus, evaluation;
try {
  [corpus, evaluation] = await Promise.all(["corpus.json", "evaluation.json"].map(async (name) => (await get(name)).json()));
} catch (error) {
  $("outcome").textContent = words.broken;
  throw error;
}
const { papers, passages } = corpus;
const { questions } = evaluation;

const LICENSES = [[/\/by-sa\//, "CC BY-SA"], [/\/by\//, "CC BY"]];
const licenseOf = (paper) => {
  const [, name] = LICENSES.find(([pattern]) => pattern.test(paper.license));
  return `${name} ${paper.license.match(/(\d\.\d)/)[1]}`;
};
const authorsOf = ({ authors }) => (authors.length > 2 ? `${authors[0]} et al.` : authors.join(words.and));
const paperOf = (id) => papers[passages[id][0]];
/** Link to the paper; with a quote, the browser scrolls to it and highlights it. */
const linkTo = (paper, quote) => make("a", {
  href: `https://arxiv.org/html/${paper.arxiv_id}v${paper.version}${quote ? `#:~:text=${encodeURIComponent(quote).replaceAll("-", "%2D")}` : ""}`,
  textContent: paper.title,
  lang: "en",
});

// ---- The chart and its reading ----

const state = { language: page, selected: questions.find((question) => question.id === "q40") };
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
  $("hint").lang = state.language;
  const space = $("figure").clientWidth;
  $("hint").style.left = `${Math.min(x + 14, space - Math.min(280, space))}px`;
  $("hint").style.top = `${y + 14}px`;
}

const paint = (animate) => drawFigure($("figure"), {
  ...state, questions, words, last: passages.length, animate, onSelect: (question) => select({ selected: question }), onHover: hint,
});

function read() {
  const { selected: question, language } = state;
  const { ranks, lists } = question.languages[language];
  $("question").textContent = question.text[language].replaceAll("-", "\u2011"); // keeps "re-ranking" on one line
  $("question").lang = language;
  $("position").textContent = words.position(questions.indexOf(question) + 1, questions.length);
  $("story").textContent = story(ranks, passages.length, words.story);
  const paper = papers.find(({ arxiv_id }) => arxiv_id === question.source.paper);
  $("quote").textContent = question.source.quote;
  $("source").replaceChildren(words.answerIn, linkTo(paper, question.source.quote), `, ${authorsOf(paper)}`);
  $("shown").replaceChildren(...lists.hybrid_rerank.slice(0, SHOWN).map((id) => {
    const right = question.right.includes(id);
    const item = make("li", { className: right ? "right" : "" }, linkTo(paperOf(id)), `, ${passages[id][1] || words.abstract}`);
    if (right) item.append(" ", make("b", { textContent: words.rightPassage }));
    return item;
  }));
  document.querySelector("#reading summary").textContent = fate(ranks.hybrid_rerank) === "top" ? words.returned : words.instead;
  document.querySelector(`#language [value=${language}]`).checked = true;
}

function summarize() {
  $("outcome").textContent = words.outcome(state.language, tally(questions, state.language));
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
  const found = misses(questions, ["en", "es"]);
  $("finding").textContent = words.finding(found);
  $("finding-text").replaceChildren(...words.findingText(found).map((text) => make("p", { textContent: text })));
  const columns = ["en", "es"].flatMap((language) => STEPS.map((key) => ({ language, key })));
  const head = make("thead", {}, make("tr", {}, make("th", { textContent: words.question, scope: "col" }), ...columns.map(({ language, key }) =>
    make("th", { className: "number", scope: "col", textContent: `${words.steps[key]} (${language})` }))));
  const body = make("tbody", {}, ...questions.map((question) => {
    const open = make("button", { type: "button", textContent: question.text[page] });
    open.addEventListener("click", () => {
      select({ selected: question });
      document.querySelector(".chart").scrollIntoView();
    });
    return make("tr", {}, make("th", { scope: "row" }, open), ...columns.map(({ language, key }) => {
      const rank = question.languages[language].ranks[key];
      const zone = rank === null || rank > CANDIDATES ? "" : fate(rank);
      return make("td", { className: `number ${zone}`, textContent: rank === null ? (key === "bm25" ? words.noWord : words.cut) : words.number(rank) });
    }));
  }));
  $("all").replaceChildren(head, body);
}

// ---- Live search ----

const bm25 = new BM25(passages.map((passage) => passage[2]));
let vectors;
let agreed = false; // to the download
let failed = false; // the last download
let current; // the latest search; older ones stop drawing when it changes
let expanded = false;

function trail(search, id, place) {
  const at = (ids) => (ids.includes(id) ? ids.indexOf(id) + 1 : words.below);
  const line = (name, value) => make("div", {}, `${name} `, make("b", { textContent: value }));
  const lines = [line(words.steps.bm25, at(search.keywords))];
  if (search.meaning) lines.push(line(words.steps.dense, at(search.meaning)), line(words.steps.hybrid, at(search.fused)));
  if (search.scores.size) lines.push(search.scores.has(id) ? line(words.steps.hybrid_rerank, place) : make("div", { textContent: words.unread }));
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
      ? [make("p", { textContent: text, lang: "en" })]
      : [make("p", { textContent: `${words.slice(0, 45).join(" ")}…`, lang: "en" }), make("details", { open: open.has(String(id)) }, make("summary", { textContent: words.whole }), make("p", { textContent: text, lang: "en" }))];
    const item = make("li", { className: search.scores.size && !search.scores.has(id) ? "unread" : "" },
      make("span", { className: "place", textContent: i + 1 }),
      make("div", { className: "passage" }, ...body, make("div", { className: "source" }, linkTo(paper), `, ${section || words.abstract}. ${authorsOf(paper)}, ${licenseOf(paper)}`)),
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

/** Kept as a name and its values, so a change of language can say it again. */
const say = (search, ...message) => {
  search.message = message;
  if (search === current) $("progress").textContent = spoken(search);
};
const spoken = ({ message: [name, ...values] }) => words.progress[name](...values);
/** Also read aloud, so only for the start and the end. */
const announce = (search, ...message) => {
  say(search, ...message);
  if (search === current) $("status").textContent = spoken(search);
};
// A download started by an earlier question also serves the current one.
const downloading = (which) => ({
  onProgress: (mb) => say(current, which, Math.min(Math.round(mb), MODEL_MB)),
});

async function deepen(search) {
  announce(search, "searching");
  vectors ??= new Int8Array(await (await get("vectors.bin")).arrayBuffer());
  const vector = await embed(search.question, downloading("loadingMeaning"));
  if (search !== current) return;
  search.meaning = dense(vector, vectors).slice(0, CANDIDATES).map((hit) => hit.id);
  search.fused = fuse([search.meaning, search.keywords]).map((hit) => hit.id);
  show(search);

  say(search, "fused");
  const candidates = search.fused.map((id) => ({ id, text: passages[id][2] }));
  await rerank(search.question, candidates, {
    ...downloading("loadingReranker"),
    wanted: () => search === current,
    onScore: ({ id, value }) => {
      search.scores.set(id, value);
      say(search, "reading", search.scores.size, candidates.length);
      show(search);
    },
  });
  announce(search, "done", candidates.length);
}

/** Asks before downloading the models. */
function offer() {
  $("load-text").textContent = words.offer(current.keywords.length > 0);
  $("load-models").textContent = failed ? words.again : words.load;
  $("load").hidden = false;
}

async function run(search) {
  $("load").hidden = true;
  try {
    await deepen(search);
  } catch (error) {
    if (search !== current) return;
    console.error(error);
    agreed = false;
    failed = true;
    announce(search, "failed");
    offer();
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
  announce(search, keywords.length ? "found" : "nothing");
  offer();
});
$("load-models").addEventListener("click", () => {
  agreed = true;
  run(current);
});
$("more").addEventListener("click", () => { expanded = true; show(current); });

// ---- Results table and papers ----

const signed = (value) => `${value < 0 ? "−" : "+"}${words.decimal(Math.abs(value))}`;

function results() {
  const time = (ms) => (ms < 10 ? words.instant : `${words.decimal(ms / 1000, 1)} s`);
  $("scores").replaceChildren(
    make("thead", {}, make("tr", {}, ...words.columns.map((text, i) =>
      make("th", { textContent: text, scope: "col", className: i > 2 ? "number" : i === 2 ? "track" : "" })))),
    make("tbody", {}, ...Object.entries(words.variants).flatMap(([key, [name, method]]) => ["en", "es"].map((language, i) => {
      const { ndcg_10: [mean, low, high], median_ms: ms } = evaluation.scores[key][language];
      const bar = make("div", { className: "interval" },
        make("i", { style: `left:${low * 100}%;width:${(high - low) * 100}%` }), make("b", { style: `left:${mean * 100}%` }));
      const row = make("tr", {});
      if (!i) row.append(make("th", { scope: "rowgroup", rowSpan: 2 }, name, make("small", { textContent: method })));
      row.append(make("td", { textContent: words.languages[language] }), make("td", { className: "track" }, bar),
        make("td", { className: "number", textContent: words.decimal(mean) }), make("td", { className: "number", textContent: words.range(words.decimal(low), words.decimal(high)) }), make("td", { className: "number", textContent: time(ms) }));
      return row;
    }))),
  );
  const [mean, low, high] = evaluation.against_dense.hybrid_rerank;
  $("paired").textContent = words.paired(signed(mean), signed(low), signed(high));
}

const credit = () => $("papers").replaceChildren(...papers.map((paper) => make("li", {}, linkTo(paper), `. ${authorsOf(paper)}. `, make("a", { href: paper.license.replace("http:", "https:"), textContent: licenseOf(paper) }))));

/** Everything written by code, in the language of the page. */
function redraw() {
  read();
  summarize();
  explain();
  results();
  credit();
  if (!current) return;
  show(current);
  if (current.message) announce(current, ...current.message);
  if (!$("load").hidden) offer();
}

$(LANGUAGE).addEventListener("click", () => {
  page = page === "en" ? "es" : "en";
  localStorageOr(() => localStorage.setItem(LANGUAGE, page));
  const address = new URL(location);
  address.searchParams.set("lang", page);
  history.replaceState(null, "", address);
  translate();
  select({ language: page }); // the questions follow; "Question in" can still tell them apart
  redraw();
});

fromAddress();
redraw();
document.fonts.ready.then(() => paint(false));
let size = 0;
new ResizeObserver(([{ contentRect }]) => {
  if (size && size !== contentRect.width) paint(false);
  size = contentRect.width;
}).observe($("figure"));
