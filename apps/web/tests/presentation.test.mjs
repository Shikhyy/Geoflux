import test from "node:test";
import assert from "node:assert/strict";
import { formatNumber, readableName, factorLabels } from "../lib/api.ts";
import { navigation } from "../lib/navigation.ts";

test("missing and non-finite values remain unavailable", () => {
  assert.equal(formatNumber(null), "—");
  assert.equal(formatNumber(Number.NaN), "—");
  assert.equal(formatNumber(0, 3), "0.000");
});
test("the strategy display has exactly five named factors", () => {
  assert.equal(Object.keys(factorLabels).length, 5);
  assert.equal(readableName("monthly_target_entry_lockout"), "Monthly target entry lockout");
});
test("navigation routes are unique and include core workspaces", () => {
  const routes = navigation.flatMap((section) => section.items.map((item) => item.href));
  assert.equal(new Set(routes).size, routes.length);
  for (const route of ["/decision-lab", "/backtest-studio", "/macro-map", "/assets/tcs"]) assert.ok(routes.includes(route));
});
