"use client";

import { useMemo, useState } from "react";
import { cumulativeDepth, parseDepthSnapshot, type DepthLevel } from "@/lib/depth-snapshot";
import { formatNumber } from "@/lib/api";

export function DepthView() {
  const [levels, setLevels] = useState<DepthLevel[]>([]);
  const [source, setSource] = useState("");
  const [observed, setObserved] = useState("");
  const [metadata, setMetadata] = useState<{ source: string; observed: string } | null>(null);
  const [csv, setCsv] = useState("");
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const bids = useMemo(() => cumulativeDepth(levels, "bid"), [levels]);
  const asks = useMemo(() => cumulativeDepth(levels, "ask"), [levels]);
  const bestBid = bids[0]?.price, bestAsk = asks[0]?.price;
  const min = bids.at(-1)?.price ?? 0, max = asks.at(-1)?.price ?? 1;
  const maxTotal = Math.max(bids.at(-1)?.total ?? 0, asks.at(-1)?.total ?? 0, 1);
  const x = (price: number) => 12 + (price - min) / (max - min || 1) * 736;
  const y = (total: number) => 148 - total / maxTotal * 132;
  function depthPath(side: typeof bids) {
    if (!side.length) return "";
    const ordered = [...side].sort((a, b) => a.price - b.price);
    let path = `M ${x(ordered[0].price)} 148 L ${x(ordered[0].price)} ${y(ordered[0].total)}`;
    for (let i = 1; i < ordered.length; i++) {
      path += ` H ${x(ordered[i].price)} V ${y(ordered[i].total)}`;
    }
    return path + ` L ${x(ordered.at(-1)!.price)} 148 Z`;
  }
  return <section className="depth-view">
    <div className="depth-heading"><div><span className="terminal-overline">READ-ONLY / ORDER LEVELS</span><h2>Market depth</h2></div>
      <button onClick={() => setEditing(!editing)}>{editing ? "Close import" : "Import snapshot"}</button></div>
    {editing && <form className="depth-import" onSubmit={event => {
      event.preventDefault();
      try {
        const parsed = parseDepthSnapshot(csv);
        if (!source.trim() || !observed || !Number.isFinite(Date.parse(observed))) throw new Error("Provide a source and observation time.");
        setLevels(parsed); setMetadata({ source: source.trim(), observed: new Date(observed).toISOString() }); setError(""); setEditing(false);
      } catch (err) { setError(err instanceof Error ? err.message : "Invalid snapshot."); }
    }}>
      <p>Paste a CSV snapshot for TCS with the header <code>side,price,quantity</code>. Prices are INR and quantities are shares.</p>
      <div><label>Source<input value={source} onChange={event => setSource(event.target.value)} required placeholder="Source name"/></label>
        <label>Observed at (local time)<input type="datetime-local" value={observed} onChange={event => setObserved(event.target.value)} required/></label></div>
      <label>CSV snapshot<textarea value={csv} onChange={event => setCsv(event.target.value)} rows={5} required placeholder="side,price,quantity"/></label>
      {error && <p role="alert">{error}</p>}<button type="submit">Load snapshot</button>
    </form>}
    {!levels.length ? <p className="depth-empty">No order-level snapshot loaded. Daily OHLCV cannot establish bid/ask depth.</p> : <>
      <div className="depth-meta">MANUAL SNAPSHOT · {metadata?.source} · {metadata?.observed} <button onClick={() => { setLevels([]); setMetadata(null); setError(""); }}>Clear</button></div>
      <div className="depth-grid">
        <div><div className="depth-spread">Best bid <b className="positive">{formatNumber(bestBid)}</b> · Best ask <b className="negative">{formatNumber(bestAsk)}</b> · Spread {formatNumber((bestAsk! - bestBid!) / ((bestAsk! + bestBid!) / 2) * 100)}%</div>
          <svg viewBox="0 0 760 165" preserveAspectRatio="none" className="depth-chart" role="img" aria-label="Cumulative bid and ask depth by price">
            {[0, 1, 2, 3].map(i => <line key={i} x1="12" x2="748" y1={16 + i * 44} y2={16 + i * 44} stroke="#303638"/>)}
            <path d={depthPath(bids)} fill="#34846e55" stroke="#45b998" strokeWidth="2" vectorEffect="non-scaling-stroke"/>
            <path d={depthPath(asks)} fill="#a6535155" stroke="#db736e" strokeWidth="2" vectorEffect="non-scaling-stroke"/>
          </svg><div className="depth-axis"><span>{formatNumber(min)}</span><span>Price · INR</span><span>{formatNumber(max)}</span></div>
        </div>
        <div className="table-scroll depth-table"><table className="terminal-table"><thead><tr><th>Bid qty</th><th>Bid</th><th>Ask</th><th>Ask qty</th></tr></thead>
          <tbody>{Array.from({ length: Math.max(bids.length, asks.length) }, (_, i) => <tr key={i}>
            <td>{bids[i] ? formatNumber(bids[i].quantity, 0) : "—"}</td><td className="positive">{formatNumber(bids[i]?.price)}</td>
            <td className="negative">{formatNumber(asks[i]?.price)}</td><td>{asks[i] ? formatNumber(asks[i].quantity, 0) : "—"}</td>
          </tr>)}</tbody></table></div>
      </div>
    </>}
  </section>;
}
