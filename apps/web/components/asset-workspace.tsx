"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, type LatestDecision } from "@/lib/api";
import { AnalyticsWorkspace } from "@/components/analytics-workspace";
import { EmptyState, Panel } from "@/components/panel";

export type Asset = { id: string; title: string; type?: string; exchange?: string; [key: string]: unknown };

export function AssetWorkspace({ overview = false }: { overview?: boolean }) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [query, setQuery] = useState("");
  const [saved, setSaved] = useState<string[]>([]);
  const [message, setMessage] = useState("Loading asset catalogue…");
  const [decision, setDecision] = useState<LatestDecision | null>(null);
  const [market, setMarket] = useState<{ items: Array<{ date: string; open: number; high: number; low: number; close: number; volume: number }>; data_mode: string; source?: string } | null>(null);
  useEffect(() => {
    let active = true;
    if (!overview) Promise.resolve().then(() => { if (active) setQuery(new URLSearchParams(window.location.search).get("q") ?? ""); });
    apiRequest<{ items: Asset[] }>("/api/v1/assets").then((result) => { if (active) { setAssets(result.items); setMessage(""); } })
      .catch((error: Error) => { if (active) setMessage(error.message); });
    apiRequest<LatestDecision>("/api/v1/decision/latest").then((result) => { if (active) setDecision(result); }).catch(() => {});
    if (overview) apiRequest<NonNullable<typeof market>>("/api/v1/market/tcs?limit=20").then((result) => { if (active) setMarket(result); }).catch(() => {});
    Promise.resolve().then(() => {
      if (!active) return;
      try { setSaved(JSON.parse(localStorage.getItem("geoflux-watchlist") ?? "[]") as string[]); } catch { /* Start with an empty local watchlist. */ }
    });
    return () => { active = false; };
  }, [overview]);
  function toggle(id: string) {
    const next = saved.includes(id) ? saved.filter((item) => item !== id) : [...saved, id];
    setSaved(next);
    localStorage.setItem("geoflux-watchlist", JSON.stringify(next));
  }
  const filtered = assets.filter((asset) => `${asset.title} ${asset.id} ${asset.exchange ?? ""}`.toLowerCase().includes(query.toLowerCase()));
  const tcs = assets.find((asset) => asset.id.toLowerCase() === "tcs" || asset.title.toLowerCase().includes("tcs") || asset.title.toLowerCase().includes("tata consultancy"));
  if (overview) return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">ASSET OVERVIEW / EQUITY</div><h1>{tcs?.title ?? "TCS"}</h1><p>NSE India · Daily cash equity</p></div></div>
    <Link href="/chart-studio" className="quiet-button">Open Chart Studio →</Link>
    <div className="module-grid"><Panel title="Instrument record" eyebrow="REFERENCE DATA">
      {tcs ? <div className="gate-list">{[["Identifier", tcs.id], ["Type", tcs.type], ["Exchange", tcs.exchange]].map(([label, value]) => <div key={label}><span>{label}</span><b>{value ?? "Unknown"}</b></div>)}
      <button className="quiet-button" onClick={() => toggle(tcs.id)}>{saved.includes(tcs.id) ? "Remove from watchlist" : "Add to watchlist"}</button></div> : <EmptyState title="Asset record unavailable" description={message || "The asset catalogue does not include TCS."} />}
    </Panel><Panel title="Strategy context" eyebrow="DECISION LAB">
      <p className="detail-text">{decision?.available ? `Latest signal: ${decision.decision?.action ?? "Unavailable"} · ${decision.decision?.date ?? ""}` : "No validated close-time decision is available."}</p>
      <Link href="/decision-lab" className="quiet-button">Inspect decision receipt →</Link>
    </Panel></div>
    <AnalyticsWorkspace kind="asset" />
    <Panel title="Market observations" eyebrow="DAILY SERIES">
      {market?.data_mode === "synthetic" && <p className="notice">SYNTHETIC FIXTURE · Not historical market data</p>}
      {market?.items.length ? <><p className="detail-text">Source: {market.source ?? "Unknown"} · {market.data_mode}</p>
        <div className="table-scroll"><table className="terminal-table"><thead><tr>{["Session", "Open", "High", "Low", "Close", "Volume"].map((label) => <th key={label}>{label}</th>)}</tr></thead><tbody>
          {[...market.items].reverse().map((row) => <tr key={row.date}><td>{row.date.slice(0, 10)}</td>{[row.open, row.high, row.low, row.close, row.volume].map((value, index) => <td key={index}>{value.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</td>)}</tr>)}
        </tbody></table></div></> : <p className="detail-text">No validated daily observations available. Price and volume require an authorized daily series with a declared adjustment basis.</p>}
      <Link href="/support" className="quiet-button">Inspect data status →</Link>
    </Panel>
  </div>;
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">REFERENCE / WATCHLIST</div><h1>Assets</h1><p>Search the instrument catalogue and maintain a local watchlist.</p></div></div>
    <Panel title="Asset catalogue" eyebrow="REFERENCE DATA">
      <div className="control-row"><label htmlFor="asset-search">Search assets</label><input id="asset-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Name, symbol or exchange" /></div>
      {message ? <EmptyState title="Catalogue status" description={message} /> : <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Asset</th><th>Type</th><th>Exchange</th><th>Watchlist</th></tr></thead><tbody>
        {filtered.map((asset) => <tr key={asset.id}><td>{asset.title}</td><td>{asset.type ?? "—"}</td><td>{asset.exchange ?? "—"}</td><td><button className="table-button" onClick={() => toggle(asset.id)}>{saved.includes(asset.id) ? "Remove" : "Add"}</button></td></tr>)}
      </tbody></table>{!filtered.length && <p className="detail-text">No matching assets.</p>}</div>}
    </Panel>
    <Panel title="Local watchlist" eyebrow="SAVED ON THIS DEVICE">
      {saved.length ? saved.map((id) => <div className="gate-list" key={id}><div><span>{assets.find((asset) => asset.id === id)?.title ?? id}</span><button className="table-button" onClick={() => toggle(id)}>Remove</button></div></div>) : <p className="detail-text">Add an asset from the catalogue to begin.</p>}
    </Panel>
    <Link href="/assets/tcs" className="quiet-button">Open TCS overview →</Link>
  </div>;
}
