"use client";

import { useEffect, useState } from "react";
import { apiRequest, formatNumber } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

type Analytics = {
  data_mode: string; as_of?: string; source?: string;
  indicators: Array<{ name: string; value: number | null; unit: string }>;
  correlations: Array<{ left: string; right: string; value: number | null; sessions: number }>;
  seasonality: Array<{ month: string | number; mean_return_pct: number | null; samples: number }>;
};

export function AnalyticsWorkspace({ kind }: { kind: "indicators" | "correlations" | "seasonality" | "asset" }) {
  const [data, setData] = useState<Analytics | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<Analytics>("/api/v1/analytics/tcs").then((result) => { if (active) setData(result); })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  const rows = kind === "correlations" ? data?.correlations : kind === "seasonality" ? data?.seasonality : data?.indicators;
  return <Panel title={kind === "asset" ? "Calculated indicators" : "TCS analytical observations"} eyebrow="PRE-HOLDOUT DAILY SERIES">
    {data?.data_mode === "synthetic" && <p className="notice">SYNTHETIC FIXTURE · Demonstration only</p>}
    {error ? <EmptyState title="Analytics unavailable" description={error} /> : !data ? <p role="status">Loading analytics…</p> : !rows?.length ? <EmptyState title="No calculated observations" description="Validated pre-holdout daily data is required." /> : <>
      <p className="detail-text">Source: {data.source ?? "Unknown"} · As of {data.as_of ?? "Unknown"}</p>
      <div className="table-scroll"><table className="terminal-table">
        {kind === "correlations" ? <><thead><tr><th>Series</th><th>Compared with</th><th>Correlation</th><th>Sessions</th></tr></thead><tbody>{data.correlations.map((row, index) => <tr key={index}><td>{row.left}</td><td>{row.right}</td><td>{formatNumber(row.value, 3)}</td><td>{row.sessions}</td></tr>)}</tbody></> :
        kind === "seasonality" ? <><thead><tr><th>Month</th><th>Mean return</th><th>Samples</th></tr></thead><tbody>{data.seasonality.map((row, index) => <tr key={index}><td>{row.month}</td><td>{formatNumber(row.mean_return_pct)}%</td><td>{row.samples}</td></tr>)}</tbody></> :
        <><thead><tr><th>Indicator</th><th>Value</th><th>Unit</th></tr></thead><tbody>{data.indicators.map((row, index) => <tr key={index}><td>{row.name}</td><td>{formatNumber(row.value, 3)}</td><td>{row.unit}</td></tr>)}</tbody></>}
      </table></div>
    </>}
    {kind === "correlations" && <p className="detail-text">Correlation describes historical co-movement and does not establish causation.</p>}
    {kind === "seasonality" && <p className="detail-text">Calendar averages are descriptive. Sample counts matter and historical patterns may not persist.</p>}
  </Panel>;
}
