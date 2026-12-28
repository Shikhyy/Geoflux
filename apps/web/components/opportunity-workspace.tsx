"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, formatNumber, readableName, type LatestDecision } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

export function OpportunityWorkspace() {
  const [latest, setLatest] = useState<LatestDecision | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<LatestDecision>("/api/v1/decision/latest")
      .then(result => { if (active) setLatest(result); })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  const decision = latest?.decision;
  const label = decision?.action === "BUY" ? "Entry signal"
    : decision?.action === "SELL" ? "Exit signal" : "No new entry";
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">ACT / SIMULATION</div>
      <h1>Opportunities</h1><p>Review the latest evaluated TCS decision and its eligibility gates.</p></div></div>
    {latest?.data_mode === "synthetic" && <p className="notice">SYNTHETIC FIXTURE · Simulation only</p>}
    <Panel title="TCS · NSE" eyebrow="LATEST EVALUATED BASE RUN">
      {error ? <EmptyState title="Decision service unavailable" description={error} /> :
        !latest ? <p role="status">Loading decision…</p> :
        !latest.available || !decision ? <EmptyState title="No saved decision"
          description="Run a simulation in Backtest Studio to create a decision receipt." /> : <>
          <div className="receipt-summary"><strong>{label}</strong><span>{decision.date}</span>
            <span>SCORE {formatNumber(decision.score, 3)}</span></div>
          <p className="detail-text">{readableName(decision.reason)}</p>
          <div className="gate-list">{Object.entries(decision.gates).map(([key, passed]) =>
            <div key={key}><span>{readableName(key)}</span>
              <b className={passed ? "positive" : "warning"}>{passed ? "PASS" : "BLOCKED"}</b></div>)}</div>
          {latest.run_id && <p className="detail-text">{latest.split} · Saved run {latest.run_id}</p>}
          <Link className="quiet-button" href="/decision-lab">Inspect decision receipt →</Link>
        </>}
      <Link className="quiet-button" href="/backtest-studio">Open Backtest Studio →</Link>
      <p className="detail-text">Signals are historical simulation outputs. A close-time
        entry signal remains subject to next-session execution and risk checks.</p>
    </Panel>
  </div>;
}
