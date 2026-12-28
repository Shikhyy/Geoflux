export type MarketBar = { date: string; open: number; high: number; low: number; close: number; volume: number; tri_close?: number; vix_close?: number };

export function chartGeometry(bars: MarketBar[], width = 760, height = 220) {
  if (!bars.length) return null;
  const values = bars.map((bar) => bar.close);
  const minimum = Math.min(...bars.map((bar) => bar.low));
  const maximum = Math.max(...bars.map((bar) => bar.high));
  const padding = (maximum - minimum) * 0.08 || Math.max(Math.abs(maximum) * 0.01, 1);
  const low = minimum - padding;
  const high = maximum + padding;
  const points = values.map((value, index) => ({
    x: values.length === 1 ? width / 2 : index * width / (values.length - 1),
    y: height - (value - low) / (high - low) * height,
  }));
  return { low, high, points, path: points.map(({ x, y }, index) => `${index ? "L" : "M"}${x.toFixed(2)} ${y.toFixed(2)}`).join(" ") };
}
