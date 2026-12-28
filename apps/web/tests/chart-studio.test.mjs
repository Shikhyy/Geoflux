import test from "node:test";
import assert from "node:assert/strict";
import { sma, ema, rsi, atr, macd } from "../lib/chart-indicators.ts";
import { parseDepthSnapshot, cumulativeDepth } from "../lib/depth-snapshot.ts";
import { fibonacciLevels } from "../lib/chart-drawings.ts";

test("moving averages preserve warm-up gaps and seed EMA from SMA", () => {
  assert.deepEqual(sma([1, 2, 3, 4], 3), [null, null, 2, 3]);
  assert.deepEqual(ema([1, 2, 3, 4], 3), [null, null, 2, 3]);
  assert.throws(() => sma([1], 0));
});

test("RSI handles flat and one-direction series", () => {
  assert.deepEqual(rsi([2, 2, 2, 2], 2), [null, null, 50, 50]);
  assert.deepEqual(rsi([1, 2, 3], 2), [null, null, 100]);
  assert.deepEqual(rsi([3, 2, 1], 2), [null, null, 0]);
});

test("ATR accounts for gaps and MACD retains alignment", () => {
  const bars = [{ date: "2023-01-01", open: 10, high: 12, low: 9, close: 11, volume: 1 },
    { date: "2023-01-02", open: 17, high: 18, low: 16, close: 17, volume: 1 }];
  assert.deepEqual(atr(bars, 2), [null, 5]);
  const result = macd(Array.from({ length: 40 }, (_, i) => i + 1));
  assert.equal(result.line.length, 40);
  assert.equal(result.line[24], null);
  assert.equal(result.signal[32], null);
  assert.notEqual(result.signal[33], null);
});

test("depth snapshots validate spread, aggregate levels and calculate cumulative quantities", () => {
  const levels = parseDepthSnapshot("side,price,quantity\nbid,99,2\nbid,98,3\nbid,99,1\nask,101,4");
  assert.deepEqual(cumulativeDepth(levels, "bid").map(row => row.total), [3, 6]);
  assert.throws(() => parseDepthSnapshot("side,price,quantity\nbid,101,1\nask,100,1"));
  assert.throws(() => parseDepthSnapshot("side,price,quantity\nbid,99,1"));
});

test("Fibonacci levels follow the selected price direction", () => {
  const levels = fibonacciLevels(100, 200);
  assert.deepEqual(levels, [100, 123.6, 138.2, 150, 161.8, 200]);
  assert.equal(fibonacciLevels(200, 100)[3], 150);
});
