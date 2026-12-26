// The chart: every right passage, by rank, at each step of the search.
import { CANDIDATES, SHOWN } from "./engine.js";

export const STEPS = [
  { key: "bm25", name: "Keywords", method: "BM25" },
  { key: "dense", name: "Meaning", method: "embeddings" },
  { key: "hybrid", name: "Fused", method: "RRF" },
  { key: "hybrid_rerank", name: "Re-ranked", method: "cross-encoder" },
];

/** 0 at rank 1 and 1 at the last rank, on a logarithmic scale. */
export const depth = (rank, last) => Math.log(rank) / Math.log(last);

/** Places dots apart and close to the middle. Past `limit` sideways, a row folds onto the next. */
export function swarm(heights, diameter, limit = Infinity) {
  const placed = [];
  for (let y of heights) {
    for (let i = 0; ; i++) {
      const away = Math.ceil(i / 2) * (diameter / 2);
      if (away > limit) {
        y += diameter;
        i = -1;
        continue;
      }
      const x = i % 2 ? away : -away || 0;
      if (placed.every((dot) => Math.hypot(dot.x - x, dot.y - y) >= diameter)) {
        placed.push({ x, y });
        break;
      }
    }
  }
  return placed;
}

const SVG = "http://www.w3.org/2000/svg";
function draw(parent, name, attributes, text) {
  const element = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text !== undefined) element.textContent = text;
  parent.append(element);
  return element;
}

const TOP = 74;
const TRAY = 74;
const TICKS = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000];

export function drawFigure(svg, { questions, language, selected, last, onSelect, onHover, animate }) {
  const width = svg.clientWidth;
  const height = svg.clientHeight;
  const narrow = width < 560;
  const left = narrow ? 44 : Math.max(64, width * 0.09);
  const right = narrow ? 54 : 150; // room for the names of the zones
  const bottom = height - TRAY;
  const radius = narrow ? 3 : 5;
  // Half a row of air above rank 1 and between the last rank and the tray.
  const y = (rank) => (rank === null ? bottom + TRAY * 0.3 : TOP + 14 + depth(rank, last) * (bottom - TOP - 34));
  const between = (rank) => (y(rank) + y(rank + 1)) / 2;
  const column = (width - left - right) / STEPS.length;
  const x = (step) => left + column * (step + 0.5);

  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.replaceChildren();

  const reach = between(CANDIDATES);
  draw(svg, "rect", { class: "band-low", x: 0, y: TOP, width, height: reach - TOP });
  draw(svg, "rect", { class: "band-top", x: 0, y: TOP, width, height: between(SHOWN) - TOP });
  for (const rank of [50, 200, 1000]) draw(svg, "line", { class: "contour", x1: left, x2: width - right, y1: y(rank), y2: y(rank) });
  draw(svg, "line", { class: "reach", x1: left, x2: width, y1: reach, y2: reach });
  draw(svg, "line", { class: "floor", x1: 0, x2: width, y1: bottom, y2: bottom });
  for (const rank of TICKS) draw(svg, "text", { class: "sounding", x: left - 12, y: y(rank) + 5 }, rank.toLocaleString("en"));
  const zone = (top, name, meaning) => {
    draw(svg, "text", { class: "zone", x: width - right, y: top + 24 }, name);
    if (!narrow) draw(svg, "text", { class: "zone meaning", x: width - right, y: top + 44 }, meaning);
  };
  zone(TOP, "Top 5", "an answer uses it");
  zone(between(SHOWN), "Top 20", "the re-ranker reads it");
  zone(reach, "Deeper", "nobody reads it");

  STEPS.forEach((step, i) => {
    draw(svg, "text", { class: "step", x: x(i), y: 34 }, step.name);
    draw(svg, "text", { class: "method", x: x(i), y: 54 }, step.method);
  });
  draw(svg, "text", { class: "tray", x: x(0), y: height - 10 }, narrow ? "no word" : "no shared word");
  draw(svg, "text", { class: "tray", x: (x(2) + x(3)) / 2, y: height - 10 }, narrow ? "cut" : "cut from the list");

  const order = [...questions].sort((a, b) => (a === selected) - (b === selected));
  const dots = draw(svg, "g", {});
  const chosen = [];
  STEPS.forEach((step, i) => {
    const heights = questions.map((question) => y(question.languages[language].ranks[step.key]));
    // The chosen dot is placed first, so its line stays in the middle of the column.
    const sorted = questions.map((_, n) => n).sort((a, b) => (questions[b] === selected) - (questions[a] === selected) || heights[a] - heights[b]);
    const places = new Map();
    const dotsHere = swarm(sorted.map((n) => heights[n]), radius * 2 + 2, column / 2 - radius - 3);
    dotsHere.forEach((place, n) => places.set(questions[sorted[n]], place));
    for (const question of order) {
      const cy = places.get(question).y;
      const cx = x(i) + places.get(question).x;
      if (question === selected) {
        chosen[i] = { x: cx, y: cy, rank: question.languages[language].ranks[step.key] };
        continue;
      }
      draw(dots, "circle", { class: "dot", cx, cy, r: radius });
      const target = draw(dots, "circle", { class: "target", cx, cy, r: radius + 3 });
      target.addEventListener("click", () => onSelect(question));
      target.addEventListener("pointerenter", () => onHover(question, cx, cy));
      target.addEventListener("pointerleave", () => onHover(null));
    }
  });

  const path = draw(svg, "g", { class: "path" });
  const curve = (a, b) => `M${a.x},${a.y}C${(a.x + b.x) / 2},${a.y} ${(a.x + b.x) / 2},${b.y} ${b.x},${b.y}`;
  [[0, 2], [1, 2], [2, 3]].forEach(([from, to]) => {
    // A passage that is in no list has nothing to pass on.
    if (chosen[from].rank === null) return;
    const line = draw(path, "path", { d: curve(chosen[from], chosen[to]), pathLength: 1 });
    if (animate) line.style.animation = `trace 600ms ${to === 3 ? 500 : 0}ms both ease-in-out`;
  });
  for (const { x: cx, y: cy, rank } of chosen) {
    draw(path, "circle", { cx, cy, r: radius + 3 });
    if (rank !== null) draw(path, "text", { x: cx + radius + 3, y: cy - 9 }, rank.toLocaleString("en"));
  }
}
