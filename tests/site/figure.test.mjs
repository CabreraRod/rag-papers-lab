import assert from "node:assert/strict";
import test from "node:test";

import { depth, swarm } from "../../site/figure.js";

test("dots never overlap and keep their height", () => {
  const heights = [10, 10, 10, 12, 60];
  const dots = swarm(heights, 8);
  dots.forEach((a, i) => dots.slice(0, i).forEach((b) => {
    assert.ok(Math.hypot(a.x - b.x, a.y - b.y) >= 8);
  }));
  assert.deepEqual(dots.map((dot) => dot.y), heights);
  assert.equal(dots[4].x, 0);
});

test("a crowded row folds down instead of reaching the next column", () => {
  const dots = swarm(Array(9).fill(10), 8, 16);
  assert.ok(dots.every((dot) => Math.abs(dot.x) <= 16));
  assert.deepEqual(new Set(dots.map((dot) => dot.y)), new Set([10, 18]));
});

test("depth grows with the logarithm of the rank", () => {
  assert.equal(depth(1, 1000), 0);
  assert.equal(depth(1000, 1000), 1);
  assert.ok(Math.abs(depth(10, 1000) - 1 / 3) < 1e-9);
});
