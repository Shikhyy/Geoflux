"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, getDataStatus, readableName, type DataStatus } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

type Source = { kind: string; source_status: string; data_mode: string; as_of: string | null; rights_status?: string; error?: string };
export function SupportWorkspace() {
  const [status, setStatus] = useState<DataStatus | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [error, setError] = useState("");
  const coverage = status?.instrument_coverage;
  const benchmarkIsPrice = status?.data_mode === "research";
  const observed = (rows?: number) => {
    if (!rows) return "Unavailable";
    const scope = status?.data_mode === "synthetic" || status?.rights_status === "personal_research_only"
      ? "Research-only"
      : status?.available ? "Available" : "Partial · validation failed";
    return `${scope} · ${rows} rows`;
  };
  const readiness = status ? [
    ["TCS price history", observed(coverage?.tcs?.rows)],
    ["India VIX history", observed(coverage?.india_vix_rows)],
    [benchmarkIsPrice ? "NIFTY 50 price index (not TRI)" : "NIFTY 50 TRI", observed(benchmarkIsPrice ? coverage?.nifty_50_price_index_rows : coverage?.nifty_50_tri_rows)],
    ["NSE session calendar", status.session_calendar_status ?? "Unavailable"],
    ["Corporate-action reconciliation", status.corporate_action_reconciliation_status ?? "Unknown"],
    ["Historical cost evidence", status.cost_evidence_status ?? "Not attached"],
    ["Source reliability", status.source_reliability_status ?? "Unverified"],
    ["Data rights", status.rights_status ?? "Unknown"],
    ["Submission permission", status.competition_submission_permitted ? "Attested" : "Blocked · not attested"],
    ["Holdout registration", status.holdout_registration_status ?? "Not checked"],
    ["Source freshness", status.source_retrieved_at_utc ?? "Unavailable · no retrieval timestamp"],
    ["Dataset fingerprint", status.dataset_fingerprint ?? "Unavailable"],
  ] : [];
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
        <div className="gate-list">{[["Mode", status.data_mode], ["TCS coverage", status.coverage_start && status.coverage_end ? `${status.coverage_start} → ${status.coverage_end}` : "Unavailable"], ["Five-factor readiness", status.ready_for_ps ? "Ready" : "Blocked"]].map(([key, value]) => <div key={String(key)}><span>{key}</span><b>{value ?? "Unknown"}</b></div>)}</div>
        <div className="gate-list">{readiness.map(([key, value]) => <div key={key}><span>{key}</span><b>{value}</b></div>)}</div>
        {status.issues?.map((issue) => <p className="notice" key={issue.code}>{issue.code} · {issue.message} ({issue.row_count})</p>)}
        {status.warnings?.map((warning) => <p className="notice" key={warning}>{warning}</p>)}</>}
    </Panel>
    <Panel title="Context sources" eyebrow="PROVIDER STATUS">
      {error ? <EmptyState title="Status unavailable" description={error} /> : sources.length ? <div className="gate-list">{sources.map((source) => <div key={source.kind}><span>{readableName(source.kind)} · {source.as_of ?? "no timestamp"}{source.rights_status ? ` · ${readableName(source.rights_status)}` : ""}</span><b>{readableName(source.source_status)} / {source.data_mode}{source.error ? ` · ${source.error}` : ""}</b></div>)}</div> : <p role="status">No provider status returned.</p>}
    </Panel>
    <Panel title="Local setup" eyebrow="RUNBOOK"><p className="detail-text">Configure the API with authorized daily TCS OHLCV, NIFTY 50 TRI and India VIX files and their manifest. See docs/DATA_CONTRACTS.md for the import contract.</p><Link href="/backtest-studio" className="quiet-button">Backtest Studio →</Link></Panel>
  </div>;
}
