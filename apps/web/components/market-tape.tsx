"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, formatNumber, type LatestDecision } from "@/lib/api";
import type { MarketBar } from "@/lib/market-chart";

function pctDelta(current?: number, prev?: number): number | null {
  if (typeof current !== "number" || typeof prev !== "number" || !Number.isFinite(current) || !Number.isFinite(prev) || prev === 0) {
    return null;
  }
  return (current / prev - 1) * 100;
}

export function MarketTape() {
  const [data, setData] = useState<{ items: MarketBar[]; data_mode: string } | null>(null);
  const [decision, setDecision] = useState<LatestDecision | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    apiRequest<{ items: MarketBar[]; data_mode: string }>("/api/v1/market/tcs?limit=2")
      .then(result => { if (active) setData(result); }).catch(() => { if (active) setFailed(true); });
    apiRequest<LatestDecision>("/api/v1/decision/latest")
      .then(result => { if (active) setDecision(result); }).catch(() => {});
    return () => { active = false; };
  }, []);
  const last = data?.items.at(-1), prior = data?.items.at(-2);
  const tcsDelta = pctDelta(last?.close, prior?.close);
  const niftyDelta = pctDelta(last?.tri_close, prior?.tri_close);
  const vixDelta = pctDelta(last?.vix_close, prior?.vix_close);
  const latest = decision?.decision;
  return <div className="market-tape" aria-label="Latest daily market observation">
    <span className="tape-label">DAILY TAPE</span>
    <Link href="/assets/tcs"><b>TCS IN</b><strong>{last ? formatNumber(last.close) : "—"}</strong>
      <span className={tcsDelta === null ? "" : tcsDelta >= 0 ? "positive" : "negative"}>{tcsDelta === null ? "—" : `${tcsDelta >= 0 ? "+" : ""}${formatNumber(tcsDelta)}%`}</span></Link>
    {typeof last?.tri_close === "number" && <Link href="/chart-studio"><b>{data?.data_mode === "research" ? "NIFTY 50" : "NIFTY TRI"}</b><strong>{formatNumber(last.tri_close)}</strong>
      <span className={niftyDelta === null ? "" : niftyDelta >= 0 ? "positive" : "negative"}>{niftyDelta === null ? "—" : `${niftyDelta >= 0 ? "+" : ""}${formatNumber(niftyDelta)}%`}</span></Link>}
    {typeof last?.vix_close === "number" && <Link href="/decision-lab"><b>INDIA VIX</b><strong>{formatNumber(last.vix_close)}</strong>
      <span className={vixDelta === null ? "" : vixDelta <= 0 ? "positive" : "negative"}>{vixDelta === null ? "—" : `${vixDelta >= 0 ? "+" : ""}${formatNumber(vixDelta)}%`}</span></Link>}
    {latest && <Link href="/decision-lab"><b>SIGNAL</b><strong className={latest.action === "BUY" ? "positive" : latest.action === "SELL" ? "warning" : ""}>{latest.action}</strong>
      <span>{formatNumber(latest.score, 3)}</span></Link>}
    <span className="tape-session">{last?.date.slice(0, 10) ?? (failed ? "SOURCE UNAVAILABLE" : data ? "NO SESSION" : "LOADING")}</span>
    {data?.data_mode === "synthetic" && <span className="tape-mode">SYNTHETIC</span>}
    {data?.data_mode === "research" && <span className="tape-mode">RESEARCH</span>}
  </div>;
}
