"use client";

import { useEffect, useState } from "react";
import { apiRequest, formatNumber } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

type Regime = {
  available: boolean;
  data_mode: string;
  reason?: string;
  method: string;
  labor_direction?: string;
  inflation_direction?: string;
  unemployment_change_pp_3m?: number;
  cpi_3m_annualized_pct?: number;
  prior_cpi_3m_annualized_pct?: number;
  inflation_change_pp?: number;
  as_of: string;
  inputs: Array<{ id: string; series_id: string; observed_at: string; source_id: string }>;
};

export function MacroRegime() {
  const [data, setData] = useState<Regime | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<Regime>("/api/v1/macro/regime").then((result) => {
      if (active) setData(result);
    }).catch((failure: Error) => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, []);
  return <Panel title="US labor and inflation" eyebrow="DESCRIPTIVE REGIME">
    {data?.data_mode === "synthetic" && <p className="notice">SYNTHETIC FIXTURE · Demonstration only</p>}
    {error ? <EmptyState title="Regime unavailable" description={error} /> :
      !data ? <p role="status">Loading regime inputs…</p> :
      !data.available ? <EmptyState title="Regime unavailable" description={data.reason ?? "Monthly observations are required."} /> :
      <div className="gate-list">
        <div><span>Labor direction</span><b>{data.labor_direction}</b></div>
        <div><span>Inflation direction</span><b>{data.inflation_direction}</b></div>
        <div><span>Unemployment change · 3 months</span><b>{formatNumber(data.unemployment_change_pp_3m)} pp</b></div>
        <div><span>CPI · recent 3 months annualized</span><b>{formatNumber(data.cpi_3m_annualized_pct)}%</b></div>
        <div><span>CPI · prior 3 months annualized</span><b>{formatNumber(data.prior_cpi_3m_annualized_pct)}%</b></div>
      </div>}
    {data && <><p className="detail-text">{data.method} · Calculated {data.as_of}</p>
      {!!data.inputs.length && <details><summary>Inspect input observations</summary>
        {data.inputs.map((item) => <div className="gate-list" key={item.id}>
          <div><span>{item.series_id} · {item.source_id}</span><b>{item.observed_at}</b></div>
        </div>)}
      </details>}
    </>}
  </Panel>;
}
