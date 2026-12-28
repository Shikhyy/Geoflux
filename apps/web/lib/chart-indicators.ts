import type { MarketBar } from "./market-chart";

export type Point = number | null;
export function sma(values: number[], period: number): Point[] {
  if (!Number.isInteger(period) || period < 1) throw new RangeError("Period must be positive");
  let sum = 0;
  return values.map((value, index) => {
    sum += value;
    if (index >= period) sum -= values[index - period];
    return index < period - 1 ? null : sum / period;
  });
}

export function ema(values: number[], period: number): Point[] {
  const seed = sma(values, period);
  const alpha = 2 / (period + 1);
  let previous: number | null = null;
  return values.map((value, index) => {
    if (index < period - 1) return null;
    previous = previous === null ? seed[index] : value * alpha + previous * (1 - alpha);
    return previous;
  });
}

export function rsi(values: number[], period = 14): Point[] {
  if (!Number.isInteger(period) || period < 1) throw new RangeError("Period must be positive");
  let gain = 0, loss = 0;
  return values.map((value, index) => {
    if (!index) return null;
    const change = value - values[index - 1];
    const up = Math.max(change, 0), down = Math.max(-change, 0);
    if (index <= period) { gain += up / period; loss += down / period; }
    else { gain = (gain * (period - 1) + up) / period; loss = (loss * (period - 1) + down) / period; }
    if (index < period) return null;
    return loss === 0 ? gain === 0 ? 50 : 100 : 100 - 100 / (1 + gain / loss);
  });
}

export function atr(bars: MarketBar[], period = 20): Point[] {
  if (!Number.isInteger(period) || period < 1) throw new RangeError("Period must be positive");
  let average = 0;
  return bars.map((bar, index) => {
    const previous = index ? bars[index - 1].close : bar.close;
    const range = Math.max(bar.high - bar.low, Math.abs(bar.high - previous), Math.abs(bar.low - previous));
    if (index < period) average += range / period;
    else average = (average * (period - 1) + range) / period;
    return index < period - 1 ? null : average;
  });
}

export function macd(values: number[]) {
  const fast = ema(values, 12), slow = ema(values, 26);
  const line = values.map((_, i) => fast[i] === null || slow[i] === null ? null : fast[i]! - slow[i]!);
  const compact = line.filter((value): value is number => value !== null);
  const signalValues = ema(compact, 9);
  let cursor = 0;
  const signal = line.map(value => value === null ? null : signalValues[cursor++]);
  const histogram = line.map((value, i) => value === null || signal[i] === null ? null : value - signal[i]!);
  return { line, signal, histogram };
}
