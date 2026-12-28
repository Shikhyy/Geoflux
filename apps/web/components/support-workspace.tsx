"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, getDataStatus, readableName, type DataStatus } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

type Source = { kind: string; source_status: string; data_mode: string; as_of: string };
export function SupportWorkspace() {
  const [status, setStatus] = useState<DataStatus | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    getDataStatus().then((result) => { if (active) setStatus(result); });
    apiRequest<{ items: Source[] }>("/api/v1/sources").then((result) => { if (active) setSources(result.items); })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">WORKSPACE / SUPPORT</div><h1>Source health</h1><p>Inspect local data coverage and provider availability.</p></div></div>
    <Panel title="Market data" eyebrow="COMPETITION INPUTS">
      {!status ? <p role="status">Loading status…</p> : <><p className="detail-text">{status.message}</p>
        <div className="gate-list">{[["Mode", status.data_mode], ["Coverage start", status.coverage_start], ["Coverage end", status.coverage_end], ["Rows", status.rows], ["PS readiness", status.ready_for_ps ? "Ready" : "Not ready"]].map(([key, value]) => <div key={String(key)}><span>{key}</span><b>{value ?? "Unknown"}</b></div>)}</div>
        {status.issues?.map((issue) => <p className="notice" key={issue.code}>{issue.code} · {issue.message} ({issue.row_count})</p>)}
        {status.warnings?.map((warning) => <p className="notice" key={warning}>{warning}</p>)}</>}
    </Panel>
    <Panel title="Context sources" eyebrow="PROVIDER STATUS">
      {error ? <EmptyState title="Status unavailable" description={error} /> : sources.length ? <div className="gate-list">{sources.map((source) => <div key={source.kind}><span>{readableName(source.kind)} · {source.as_of}</span><b>{readableName(source.source_status)} / {source.data_mode}</b></div>)}</div> : <p role="status">No provider status returned.</p>}
    </Panel>
    <Panel title="Local setup" eyebrow="RUNBOOK"><p className="detail-text">Configure the API with authorized daily TCS OHLCV, NIFTY 50 TRI and India VIX files and their manifest. See docs/DATA_CONTRACTS.md for the import contract.</p><Link href="/backtest-studio" className="quiet-button">Backtest Studio →</Link></Panel>
  </div>;
}
