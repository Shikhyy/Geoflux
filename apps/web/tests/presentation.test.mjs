import test from "node:test";
import assert from "node:assert/strict";
import { formatNumber, readableName, factorLabels } from "../lib/api.ts";
import { navigation } from "../lib/navigation.ts";
import { chartGeometry } from "../lib/market-chart.ts";
import { defaultLayout, movePanel, parseDockLayout } from "../lib/dock-layout.ts";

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

test("market chart handles empty and flat series", () => {
  assert.equal(chartGeometry([]), null);
  const flat = chartGeometry([{ date: "2023-01-01", open: 10, high: 10, low: 10, close: 10, volume: 1 }]);
  assert.ok(flat.high > flat.low);
  assert.ok(!flat.path.includes("NaN"));
  assert.equal(flat.points[0].x, 380);
});

test("market chart maps closes in chronological order", () => {
  const chart = chartGeometry([10, 20].map((close, i) => ({ date: String(i), open: close, high: close, low: close, close, volume: 1 })));
  assert.equal(chart.points[0].x, 0);
  assert.equal(chart.points[1].x, 760);
  assert.ok(chart.points[1].y < chart.points[0].y);
});

test("dock layouts reject invalid panel IDs and clamp the split", () => {
  const layout = parseDockLayout({ order: ["events", "events", "unknown"], split: 99 });
  assert.deepEqual(layout.order, ["events", "price", "decision", "observations"]);
  assert.equal(layout.split, 75);
  assert.deepEqual(parseDockLayout(null), defaultLayout);
});

test("moving a dock panel preserves all other panels", () => {
  assert.deepEqual(movePanel(defaultLayout.order, "events", "price"), ["events", "price", "decision", "observations"]);
  assert.deepEqual(defaultLayout.order, ["price", "decision", "observations", "events"]);
});

test("structured API errors expose their actionable message", async () => {
  const { apiErrorMessage } = await import("../lib/api.ts");
  assert.equal(apiErrorMessage({ detail: { code: "DATA_UNAVAILABLE", message: "Configure data" } }, 503), "Configure data");
  assert.equal(apiErrorMessage({ detail: "Unavailable" }, 503), "Unavailable");
  assert.equal(apiErrorMessage(null, 502), "API returned 502");
});

test("tradesToCsv formats trade ledger rows with escaped values", async () => {
  const { tradesToCsv } = await import("../lib/api.ts");
  const csv = tradesToCsv([{
    trade_id: 1,
    entry_signal_date: "2023-01-02",
    entry_date: "2023-01-03",
    entry_price: 3250.5,
    quantity: 10,
    stop_price: 3100,
    exit_date: "2023-01-12",
    exit_price: 3320,
    exit_reason: "signal_exit",
    net_pnl: 620.4,
    planned_risk_inr: 5000,
    entry_costs: {},
    exit_costs: {},
  }]);
  const lines = csv.split("\n");
  assert.equal(lines.length, 2);
  assert.ok(lines[0].startsWith("trade_id,entry_signal_date,"));
  assert.ok(lines[1].includes('"3250.5"'));
  assert.ok(lines[1].includes('"signal_exit"'));
});
