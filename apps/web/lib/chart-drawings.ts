export function fibonacciLevels(start: number, end: number): number[] {
  return [0, 0.236, 0.382, 0.5, 0.618, 1].map(ratio => start + (end - start) * ratio);
}
