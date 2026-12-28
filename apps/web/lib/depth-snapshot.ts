export type DepthLevel = { side: "bid" | "ask"; price: number; quantity: number };

export function parseDepthSnapshot(csv: string): DepthLevel[] {
  const lines = csv.trim().split(/\r?\n/).filter(line => line.trim());
  if (lines.shift()?.trim().toLowerCase().replace(/\s/g, "") !== "side,price,quantity") throw new Error("Use the header side,price,quantity.");
  if (!lines.length || lines.length > 500) throw new Error("Provide between 1 and 500 levels.");
  const levels = new Map<string, DepthLevel>();
  for (const line of lines) {
    const fields = line.split(",").map(value => value.trim());
    const side = fields[0]?.toLowerCase(), price = Number(fields[1]), quantity = Number(fields[2]);
    if (fields.length !== 3 || (side !== "bid" && side !== "ask") || !Number.isFinite(price) || !Number.isFinite(quantity) || price <= 0 || quantity <= 0)
      throw new Error("Each row needs bid or ask, a positive price and a positive quantity.");
    const key = `${side}:${price}`, previous = levels.get(key);
    levels.set(key, { side, price, quantity: quantity + (previous?.quantity ?? 0) });
  }
  const result = [...levels.values()];
  const bids = result.filter(level => level.side === "bid"), asks = result.filter(level => level.side === "ask");
  if (!bids.length || !asks.length) throw new Error("Include at least one bid and one ask.");
  if (Math.max(...bids.map(level => level.price)) >= Math.min(...asks.map(level => level.price))) throw new Error("Best bid must be below best ask.");
  return result.sort((a, b) => a.side === b.side ? a.side === "bid" ? b.price - a.price : a.price - b.price : a.side === "bid" ? -1 : 1);
}

export function cumulativeDepth(levels: DepthLevel[], side: DepthLevel["side"]) {
  let total = 0;
  return levels.filter(level => level.side === side).sort((a, b) => side === "bid" ? b.price - a.price : a.price - b.price)
    .map(level => ({ ...level, total: total += level.quantity }));
}
