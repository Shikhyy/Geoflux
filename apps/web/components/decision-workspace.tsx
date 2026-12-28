"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, factorLabels, formatNumber, readableName, type BacktestReport, type DecisionReceipt, type LatestDecision, type RunSummary, type Strategy } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

function Receipt({ decision }: { decision: DecisionReceipt }) {
  return <div className="receipt">
    <div className="receipt-summary"><strong>{decision.action}</strong><span>{decision.date} · NSE SESSION</span><span>SCORE {formatNumber(decision.score, 3)}</span></div>
    <p className="detail-text">{readableName(decision.reason)}</p>
    <table className="terminal-table"><thead><tr><th>Factor</th><th>Weight</th><th>Value</th></tr></thead>
      <tbody>{Object.entries(factorLabels).map(([key, label]) => <tr key={key}><td>{label}</td><td>20%</td><td>{formatNumber(decision.factors[key], 3)}</td></tr>)}</tbody></table>
    <h3 className="subheading">Eligibility gates</h3>
    <div className="gate-list">{Object.entries(decision.gates).map(([name, passed]) => <div key={name}><span>{readableName(name)}</span><b className={passed ? "positive" : "warning"}>{passed ? "PASS" : "BLOCKED"}</b></div>)}</div>
    <p className="detail-text">Execution eligibility: {decision.execution_eligible_from ? readableName(decision.execution_eligible_from) : "No pending execution"}</p>
  </div>;
}

export function DecisionWorkspace() {
  const [state, setState] = useState<{ latest?: LatestDecision; strategy?: Strategy; error?: string }>({});
  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<LatestDecision>("/api/v1/decision/latest"),
      apiRequest<Strategy>("/api/v1/strategy"),
    ]).then(([latest, strategy]) => { if (active) setState({ latest, strategy }); })
      .catch((error: Error) => { if (active) setState({ error: error.message }); });
    return () => { active = false; };
  }, []);
  const latest = state.latest;
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">DUMROO / PROBLEM 1</div><h1>Decision Lab</h1><p>TCS · NSE · Daily cash-equity simulation</p></div><Link className="quiet-button" href="/backtest-studio">Open Backtest Studio →</Link></div>
    {latest?.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Plumbing demonstration only</div>}
    <div className="module-grid">
      <Panel title="Latest decision receipt" eyebrow="CLOSE-TIME SIGNAL">
        {!latest && !state.error ? <p role="status">Loading receipt…</p> : state.error ? <EmptyState title="API unavailable" description={state.error} /> : latest?.available && latest.decision ? <Receipt decision={latest.decision} /> : <EmptyState title="Decision unavailable" description={latest?.reason ?? "Connect validated daily data to calculate a decision."} />}
      </Panel>
      <Panel title="Frozen strategy" eyebrow="VERSIONED CONFIGURATION">
        <div className="gate-list">{Object.entries(factorLabels).map(([key, label]) => <div key={key}><span>{label}</span><b>{formatNumber((state.strategy?.factors.weights[key] ?? 0.2) * 100, 0)}%</b></div>)}</div>
        <h3 className="subheading">Risk controls</h3>
        <div className="gate-list">{Object.entries(state.strategy?.risk ?? {}).map(([key, value]) => <div key={key}><span>{readableName(key)}</span><b>{String(value)}</b></div>)}</div>
        <p className="detail-text">Signals are calculated at close. Eligible simulated fills occur no earlier than the next session open.</p>
      </Panel>
    </div>
  </div>;
}

function EquityChart({ report }: { report: BacktestReport }) {
  const values = report.equity_curve.map((row) => row.net_liquidation_equity).filter(Number.isFinite);
  if (values.length < 2) return <p className="detail-text">Equity series unavailable.</p>;
  const low = Math.min(...values), high = Math.max(...values);
  const points = values.map((value, index) => `${(index / (values.length - 1) * 600).toFixed(2)},${(130 - (value - low) / (high - low || 1) * 120).toFixed(2)}`).join(" ");
  return <div className="equity-chart"><svg viewBox="0 0 600 140" role="img" aria-label="Daily net liquidation equity curve" preserveAspectRatio="none"><polyline points={points} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" /></svg><div className="chart-caption"><span>{report.start_date}</span><span>NET LIQUIDATION EQUITY · INR</span><span>{report.end_date}</span></div></div>;
}

function ReportView({ report }: { report: BacktestReport }) {
  const [selectedTrade, setSelectedTrade] = useState<number | null>(null);
  const trade = report.trades.find((item) => item.trade_id === selectedTrade);
  return <>
    {report.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Results cannot support a historical performance claim</div>}
    <Panel title="Equity and metrics" eyebrow={`${report.symbol} / ${report.exchange} / ${report.data_mode.toUpperCase()}`}>
      <div className="metric-strip">{[
        ["Net return", `${formatNumber(report.total_return_pct)}%`],
        ["Final equity", `₹${formatNumber(report.final_equity, 0)}`],
        ["Win rate", `${formatNumber(report.metrics.win_rate_pct as number)}%`],
        ["Drawdown", `${formatNumber(report.metrics.max_drawdown_pct as number)}%`],
        ["Closed trades", formatNumber(report.metrics.trade_count as number, 0)],
      ].map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
      <EquityChart report={report} />
    </Panel>
    <Panel title="Trade ledger" eyebrow="SIMULATED FILLS">
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Trade</th><th>Entry</th><th>Exit</th><th>Qty</th><th>Net P&amp;L</th><th>Reason</th></tr></thead><tbody>
        {report.trades.map((item) => <tr key={item.trade_id}><td><button className="table-button" onClick={() => setSelectedTrade(item.trade_id)}>#{item.trade_id}</button></td><td>{item.entry_date}</td><td>{item.exit_date}</td><td>{item.quantity}</td><td>₹{formatNumber(item.net_pnl)}</td><td>{readableName(item.exit_reason)}</td></tr>)}
      </tbody></table></div>
      {!report.trades.length && <p className="detail-text">No closed trades in this run.</p>}
      {trade && <div className="trade-detail"><h3 className="subheading">Trade #{trade.trade_id} · cost breakdown</h3><div className="gate-list">{Object.entries(trade.entry_costs).map(([key, value]) => <div key={key}><span>Entry · {readableName(key)}</span><b>₹{formatNumber(value)}</b></div>)}{Object.entries(trade.exit_costs).map(([key, value]) => <div key={key}><span>Exit · {readableName(key)}</span><b>₹{formatNumber(value)}</b></div>)}</div></div>}
    </Panel>
    <Panel title="Run provenance" eyebrow="REPRODUCIBILITY">
      <p className="detail-text">Run {report.run_id} · {report.start_date} to {report.end_date}</p>
      {report.warnings?.map((warning) => <p className="notice" key={warning}>{warning}</p>)}
      {report.manifest && <details><summary>Inspect run manifest</summary><pre className="manifest">{JSON.stringify(report.manifest, null, 2)}</pre></details>}
    </Panel>
  </>;
}

export function BacktestStudio() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [report, setReport] = useState<BacktestReport | null>(null);
  const [split, setSplit] = useState<"development" | "validation" | "full">("development");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [diagnostics, setDiagnostics] = useState<Array<{ variant: string; metrics?: { total_return_pct?: number; trade_count?: number }; run_id?: string; data_mode?: string }>>([]);
  const [diagnosticKind, setDiagnosticKind] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<{ items: RunSummary[] }>("/api/v1/backtests").then((result) => { if (active) setRuns(result.items); })
      .catch((error: Error) => { if (active) setMessage(error.message); });
    return () => { active = false; };
  }, []);
  async function loadRun(id: string) {
    setBusy(true); setMessage("");
    try { setReport(await apiRequest<BacktestReport>(`/api/v1/backtests/${encodeURIComponent(id)}`)); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Unable to load run."); }
    finally { setBusy(false); }
  }
  async function run() {
    setBusy(true); setMessage("");
    try {
      const response = await fetch("/api/simulations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ split }) });
      const result = await response.json() as BacktestReport & { detail?: string };
      if (!response.ok) throw new Error(result.detail ?? "Simulation failed.");
      setReport(result);
      const history = await apiRequest<{ items: RunSummary[] }>("/api/v1/backtests");
      setRuns(history.items);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Unable to run simulation."); }
    finally { setBusy(false); }
  }
  async function diagnose(kind: "ablation" | "slippage") {
    if (split === "full") { setMessage("Choose development or validation for diagnostics."); return; }
    setBusy(true); setMessage(""); setDiagnostics([]);
    try {
      const response = await fetch("/api/diagnostics", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind, split }) });
      const result = await response.json() as { items?: typeof diagnostics; detail?: string };
      if (!response.ok) throw new Error(result.detail ?? "Diagnostic failed.");
      setDiagnostics(result.items ?? []); setDiagnosticKind(kind);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Unable to run diagnostic."); }
    finally { setBusy(false); }
  }
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">RESEARCH / SIMULATION</div><h1>Backtest Studio</h1><p>Run and inspect reproducible, cash-only historical simulations.</p></div><Link href="/decision-lab" className="quiet-button">Decision Lab →</Link></div>
    <Panel title="Run configuration" eyebrow="FROZEN STRATEGY">
      <div className="control-row"><label htmlFor="split">Evaluation split</label><select id="split" value={split} onChange={(event) => setSplit(event.target.value as typeof split)}><option value="development">Development</option><option value="validation">Validation</option><option value="full">Full · synthetic only</option></select><button className="quiet-button" disabled={busy} onClick={run}>{busy ? "Working…" : "Run simulation"}</button></div>
      <div className="control-row"><button className="quiet-button" disabled={busy || split === "full"} onClick={() => diagnose("ablation")}>Run factor ablation</button><button className="quiet-button" disabled={busy || split === "full"} onClick={() => diagnose("slippage")}>Run slippage sensitivity</button></div>
      {message && <p role="alert" className="notice">{message}</p>}
    </Panel>
    {!!diagnostics.length && <Panel title={readableName(diagnosticKind)} eyebrow="DIAGNOSTIC COMPARISON">
      {diagnostics.some((row) => row.data_mode === "synthetic") && <p className="notice">SYNTHETIC FIXTURE · Demonstration only</p>}
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Variant</th><th>Return</th><th>Trades</th><th>Run</th></tr></thead><tbody>
        {diagnostics.map((row) => <tr key={row.variant}><td>{readableName(row.variant)}</td><td>{formatNumber(row.metrics?.total_return_pct)}%</td><td>{formatNumber(row.metrics?.trade_count, 0)}</td><td>{row.run_id && <button className="table-button" onClick={() => loadRun(row.run_id!)}>Inspect</button>}</td></tr>)}
      </tbody></table></div>
    </Panel>}
    <Panel title="Run history" eyebrow="LOCAL REPORTS">
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Run</th><th>Split</th><th>Period</th><th>Mode</th><th>Return</th></tr></thead><tbody>
        {runs.map((item) => <tr key={item.run_id}><td><button className="table-button" disabled={busy} onClick={() => loadRun(item.run_id)}>{item.run_id}</button></td><td>{item.split}</td><td>{item.start_date} – {item.end_date}</td><td>{item.data_mode}</td><td>{formatNumber(item.total_return_pct)}%</td></tr>)}
      </tbody></table></div>
      {!runs.length && <p className="detail-text">No saved runs available.</p>}
    </Panel>
    {report && <ReportView key={report.run_id} report={report} />}
  </div>;
}
