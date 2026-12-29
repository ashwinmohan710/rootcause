import assert from "node:assert/strict";
import { test } from "node:test";
import { clock, openingIndex, verdict, type Check } from "./plant.ts";

const checks = (calls: number[]): Check[] => calls.map((call, i) => ({ sample: 20 + i * 5, call, top: [] }));

test("sample numbers read as hours and minutes", () => {
  assert.equal(clock(0), "00:00");
  assert.equal(clock(175), "08:45");
});

test("a shift opens after an alarm holds, not on a single blip", () => {
  assert.equal(openingIndex(checks([0, 4, 0, 0, 0])), 4);
  assert.equal(openingIndex(checks([0, 4, 0, 6, 6, 6, ...Array(40).fill(6)])), 29);
});

test("the verdict is the most common recent call", () => {
  assert.equal(verdict(checks([1, 1, 2, 2, 2])), 2);
  assert.equal(verdict(checks(Array(10).fill(0))), 0);
});
