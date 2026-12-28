"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import {
  apiRequest,
  factorLabels,
  formatNumber,
  readableName,
  tradesToCsv,
  type BacktestReport,
  type DecisionReceipt,
  type LatestDecision,
  type RunSummary,
  type Strategy,
} from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

function FactorBar({ value }: { value: number | null | undefined }) {
  if (typeof value !== "number" || !Number.isFinite(value)) return <span className="factor-bar-empty">—</span>;
  const clamped = Math.max(-1, Math.min(1, value));
  const widthPct = Math.abs(clamped) * 50;
  const leftPct = clamped >= 0 ? 50 : 50 - widthPct;
  const cls = clamped > 0.001 ? "factor-fill-pos" : clamped < -0.001 ? "factor-fill-neg" : "factor-fill-zero";
  return (
    <div className="factor-bar-track" aria-label={`Factor value ${formatNumber(value, 3)}`}>
      <div className="factor-bar-mid" />
      <div className={`factor-bar-fill ${cls}`} style={{ left: `${leftPct}%`, width: `${widthPct}%` }} />
    </div>
  );
}

function Receipt({ decision }: { decision: DecisionReceipt }) {
  return <div className="receipt">
    <div className="receipt-summary"><strong>{decision.action}</strong><span>{decision.signal_date ?? decision.date} · SIGNAL CLOSE</span><span>SCORE {formatNumber(decision.score, 3)}</span></div>
    <p className="detail-text">{readableName(decision.reason)}</p>
    <table className="terminal-table"><thead><tr><th>Factor</th><th>Weight</th><th>Signal</th><th>Value</th></tr></thead>
      <tbody>{Object.entries(factorLabels).map(([key, label]) => <tr key={key}>
        <td>{label}</td>
        <td>{formatNumber((decision.weights?.[key] ?? 0.2) * 100, 0)}%</td>
        <td style={{ minWidth: 110 }}><FactorBar value={decision.factors[key]} /></td>
        <td>{formatNumber(decision.factors[key], 3)}</td>
      </tr>)}</tbody></table>
    <h3 className="subheading">Eligibility gates</h3>
    <div className="gate-list">{Object.entries(decision.gates).map(([name, passed]) => <div key={name}><span>{readableName(name)}</span><b className={passed ? "positive" : "warning"}>{passed ? "PASS" : "BLOCKED"}</b></div>)}</div>
    <p className="detail-text">Execution eligibility: {decision.execution_eligible_date ? `${decision.execution_eligible_date} open` : decision.execution_status === "NO_NEXT_SESSION_IN_EVALUATION" ? "No following session in this evaluation" : "No pending execution"}</p>
  </div>;
}

const factorFormulas: Record<string, string> = {
  structural_trend: "0.5·tanh((EMA50/EMA200−1)/0.05) + 0.5·tanh((Close/EMA200−1)/0.08)",
  short_term_momentum: "tanh(R20 / max(2·Vol20·√20, ε))",
  relative_strength: "tanh((R63_TCS − R63_TRI) / max(0.10, 2·Vol20·√63))",
  india_vix_regime: "clip((70 − VIX_Pctl252) / 30, −1, +1)",
  gap_weighted_close_pressure: "clip(CLV · min(|Gap|/ATR20[t−1], 1) · min(Vol/(2·MedVol20), 1), −1, +1)",
};

export function DecisionWorkspace() {
  const [state, setState] = useState<{ latest?: LatestDecision; strategy?: Strategy; history?: DecisionReceipt[]; error?: string }>({});
  const [actionFilter, setActionFilter] = useState<"ALL" | "BUY" | "SELL" | "STAY OUT">("ALL");
  const [selectedDate, setSelectedDate] = useState<string>("");
  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<LatestDecision>("/api/v1/decision/latest"),
      apiRequest<Strategy>("/api/v1/strategy"),
    ]).then(async ([latest, strategy]) => {
      if (!active) return;
      let history: DecisionReceipt[] = [];
      if (latest.run_id) {
        try {
          const run = await apiRequest<BacktestReport>(`/api/v1/backtests/${encodeURIComponent(latest.run_id)}`);
          history = run.decisions ?? [];
        } catch { /* Keep latest decision only if run fetch fails. */ }
      }
      if (active) setState({ latest, strategy, history });
    }).catch((error: Error) => { if (active) setState({ error: error.message }); });
    return () => { active = false; };
  }, []);
  const latest = state.latest;
  const filteredHistory = useMemo(() => {
    const list = [...(state.history ?? [])].reverse();
    return actionFilter === "ALL" ? list : list.filter((d) => d.action === actionFilter);
  }, [state.history, actionFilter]);
  const activeDecision = useMemo(() => {
    if (selectedDate && state.history?.length) {
      const match = state.history.find((d) => (d.signal_date ?? d.date) === selectedDate);
      if (match) return match;
    }
    return latest?.decision ?? null;
  }, [selectedDate, state.history, latest]);
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">DUMROO / PROBLEM 1</div><h1>Decision Lab</h1><p>TCS · NSE · Daily cash-equity simulation</p></div><Link className="quiet-button" href="/backtest-studio">Open Backtest Studio →</Link></div>
    {latest?.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Plumbing demonstration only</div>}
    {latest?.data_mode === "research" && <div className="notice">RESEARCH DATA · Yahoo Finance, unofficial · Benchmark is the NIFTY 50 price index, not TRI</div>}
    <div className="module-grid">
      <Panel title={selectedDate ? `Decision receipt · ${selectedDate}` : "Latest decision receipt"} eyebrow="CLOSE-TIME SIGNAL">
        {!latest && !state.error ? <p role="status">Loading receipt…</p> : state.error ? <EmptyState title="API unavailable" description={state.error} /> : latest?.available && activeDecision ? <Receipt decision={activeDecision} /> : <EmptyState title="Decision unavailable" description={latest?.reason ?? "Connect validated daily data to calculate a decision."} />}
      </Panel>
      <Panel title="Frozen strategy" eyebrow="VERSIONED CONFIGURATION">
        <div className="gate-list">{Object.entries(factorLabels).map(([key, label]) => <div key={key}><span>{label}<br /><small style={{ color: "var(--faint)", fontFamily: "ui-monospace, monospace", fontSize: 10 }}>{factorFormulas[key]}</small></span><b>{formatNumber((state.strategy?.factors.weights[key] ?? 0.2) * 100, 0)}%</b></div>)}</div>
        <h3 className="subheading">Risk controls</h3>
        <div className="gate-list">{Object.entries(state.strategy?.risk ?? {}).map(([key, value]) => <div key={key}><span>{readableName(key)}</span><b>{String(value)}</b></div>)}</div>
        <p className="detail-text">Signals are calculated at close. Eligible simulated fills occur no earlier than the next session open.</p>
      </Panel>
    </div>
    {!!state.history?.length && <Panel title="Session decision log" eyebrow={`SAVED RUN ${latest?.run_id ?? ""}`}>
      <div className="control-row">
        {(["ALL", "BUY", "SELL", "STAY OUT"] as const).map((kind) => (
          <button key={kind} className="quiet-button" aria-pressed={actionFilter === kind} onClick={() => setActionFilter(kind)}>{kind}</button>
        ))}
        {selectedDate && <button className="quiet-button" onClick={() => setSelectedDate("")}>Reset to latest</button>}
        <span className="detail-text" style={{ margin: 0 }}>Showing {Math.min(filteredHistory.length, 60)} of {filteredHistory.length} matching sessions</span>
      </div>
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Signal date</th><th>Action</th><th>Score</th><th>Reason</th></tr></thead><tbody>
        {filteredHistory.slice(0, 60).map((item) => {
          const d = item.signal_date ?? item.date;
          return <tr key={d} className={selectedDate === d ? "selected-row" : ""}>
            <td><button className="table-button" onClick={() => setSelectedDate(d)}>{d}</button></td>
            <td><b className={item.action === "BUY" ? "positive" : item.action === "SELL" ? "warning" : ""}>{item.action}</b></td>
            <td>{formatNumber(item.score, 3)}</td>
            <td>{readableName(item.reason)}</td>
          </tr>;
        })}
      </tbody></table></div>
    </Panel>}
  </div>;
}

function EquityChart({ report }: { report: BacktestReport }) {
  const [cursor, setCursor] = useState<number | null>(null);
  const curve = report.equity_curve.filter((row) => Number.isFinite(row.net_liquidation_equity));
  if (curve.length < 2) return <p className="detail-text">Equity series unavailable.</p>;
  const values = curve.map((row) => row.net_liquidation_equity);
  const drawdowns = curve.map((row) => Number.isFinite(row.drawdown_pct) ? row.drawdown_pct : 0);
  const low = Math.min(...values), high = Math.max(...values);
  const minDd = Math.min(-8.5, ...drawdowns);
  const points = values.map((value, index) => `${(index / (values.length - 1) * 600).toFixed(2)},${(130 - (value - low) / (high - low || 1) * 120).toFixed(2)}`).join(" ");
  const ddPoints = drawdowns.map((dd, index) => `${(index / (drawdowns.length - 1) * 600).toFixed(2)},${(4 + (0 - dd) / (0 - minDd || 1) * 52).toFixed(2)}`).join(" ");
  const haltY = (4 + (8 / (0 - minDd || 1)) * 52).toFixed(2);
  const active = curve[Math.min(cursor ?? curve.length - 1, curve.length - 1)];
  const cursorX = cursor !== null ? (cursor / (curve.length - 1) * 600).toFixed(2) : null;
  return <div className="equity-chart" tabIndex={0} role="group" aria-label="Daily equity and drawdown chart. Use left and right arrows to inspect sessions."
    onKeyDown={(event) => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        setCursor((i) => Math.max(0, Math.min(curve.length - 1, (i ?? curve.length - 1) + (event.key === "ArrowLeft" ? -1 : 1))));
      }
    }} onBlur={() => setCursor(null)}>
    <div className="chart-readout">
      <span>{active.date}</span>
      <span>EQUITY <b>₹{formatNumber(active.net_liquidation_equity, 0)}</b></span>
      <span>DRAWDOWN <b className={active.drawdown_pct <= -5 ? "warning" : ""}>{formatNumber(active.drawdown_pct, 2)}%</b></span>
    </div>
    <svg viewBox="0 0 600 140" role="img" aria-label="Daily net liquidation equity curve" preserveAspectRatio="none"
      onPointerMove={(event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        setCursor(Math.max(0, Math.min(curve.length - 1, Math.round((event.clientX - rect.left) / rect.width * (curve.length - 1)))));
      }} onPointerLeave={() => setCursor(null)}>
      <polyline points={points} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      {cursorX && <line x1={cursorX} x2={cursorX} y1="0" y2="140" stroke="#c5b189" strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />}
    </svg>
    <svg viewBox="0 0 600 64" role="img" aria-label="Daily drawdown percentage with 8 percent halt threshold" preserveAspectRatio="none" style={{ height: 64, color: "var(--red)" }}
      onPointerMove={(event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        setCursor(Math.max(0, Math.min(curve.length - 1, Math.round((event.clientX - rect.left) / rect.width * (curve.length - 1)))));
      }} onPointerLeave={() => setCursor(null)}>
      <line x1="0" x2="600" y1="4" y2="4" stroke="#303638" strokeWidth="1" vectorEffect="non-scaling-stroke" />
      <line x1="0" x2="600" y1={haltY} y2={haltY} stroke="#d5a45f" strokeDasharray="4 4" strokeWidth="1" vectorEffect="non-scaling-stroke" />
      <polyline points={ddPoints} fill="none" stroke="currentColor" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
      {cursorX && <line x1={cursorX} x2={cursorX} y1="0" y2="64" stroke="#c5b189" strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />}
    </svg>
    <div className="chart-caption"><span>{report.start_date}</span><span>NET LIQUIDATION EQUITY &amp; DRAWDOWN (DASHED -8% HALT)</span><span>{report.end_date}</span></div>
  </div>;
}

function downloadBlob(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

type MonteCarloResult = {
  available: boolean;
  reason?: string;
  iterations?: number;
  trade_count?: number;
  prob_loss_pct?: number;
  terminal_equity_percentiles?: Record<string, number>;
  return_pct_percentiles?: Record<string, number>;
  max_drawdown_pct_percentiles?: Record<string, number>;
  note?: string;
};

function MonteCarloPanel({ runId }: { runId: string }) {
  const [mc, setMc] = useState<MonteCarloResult | null>(null);
  useEffect(() => {
    let active = true;
    apiRequest<MonteCarloResult>(`/api/v1/quant-lab/monte-carlo/${encodeURIComponent(runId)}?iterations=500`)
      .then((res) => { if (active) setMc(res); })
      .catch(() => {});
    return () => { active = false; };
  }, [runId]);
  if (!mc) return null;
  return (
    <Panel title="Monte Carlo trade-sequence bootstrap" eyebrow={`RESEARCH EXTENSION · ${mc.iterations ?? 500} ITERATIONS`}>
      {mc.available && mc.terminal_equity_percentiles && mc.return_pct_percentiles && mc.max_drawdown_pct_percentiles ? (
        <>
          <div className="gate-list">
            <div><span>Closed trades resampled</span><b>{mc.trade_count}</b></div>
            <div><span>Probability of net loss</span><b className={(mc.prob_loss_pct ?? 0) > 50 ? "warning" : ""}>{formatNumber(mc.prob_loss_pct)}%</b></div>
            <div><span>5th / 50th / 95th terminal equity</span><b>₹{formatNumber(mc.terminal_equity_percentiles.p05, 0)} / ₹{formatNumber(mc.terminal_equity_percentiles.p50, 0)} / ₹{formatNumber(mc.terminal_equity_percentiles.p95, 0)}</b></div>
            <div><span>5th / 50th / 95th return</span><b>{formatNumber(mc.return_pct_percentiles.p05)}% / {formatNumber(mc.return_pct_percentiles.p50)}% / {formatNumber(mc.return_pct_percentiles.p95)}%</b></div>
            <div><span>Worst 5th / median drawdown</span><b>{formatNumber(mc.max_drawdown_pct_percentiles.p05_worst)}% / {formatNumber(mc.max_drawdown_pct_percentiles.p50_median)}%</b></div>
          </div>
          {mc.note && <p className="detail-text">{mc.note}</p>}
        </>
      ) : (
        <p className="detail-text">{mc.reason ?? "Monte Carlo bootstrap unavailable."}</p>
      )}
    </Panel>
  );
}

function ReportView({ report }: { report: BacktestReport }) {
  const [selectedTrade, setSelectedTrade] = useState<number | null>(null);
  const [periodTab, setPeriodTab] = useState<"monthly" | "quarterly" | "annual">("monthly");
  const [decisionFilter, setDecisionFilter] = useState<"ALL" | "BUY" | "SELL" | "STAY OUT">("BUY");
  const [inspectedDecisionDate, setInspectedDecisionDate] = useState<string>("");
  const trade = report.trades.find((item) => item.trade_id === selectedTrade);
  const entryDecision = trade
    ? report.decisions.find((item) => item.signal_date === trade.entry_signal_date || item.date === trade.entry_signal_date)
    : undefined;
  const m = report.metrics;
  const benchmarks = m.benchmarks;
  const periods = periodTab === "monthly" ? (m.monthly_returns ?? []) : periodTab === "quarterly" ? (m.quarterly_returns ?? []) : (m.annual_returns ?? []);
  const profitFactor = m.profit_factor === "infinite_no_losses" ? "∞ (no losses)" : formatNumber(typeof m.profit_factor === "number" ? m.profit_factor : null, 2);
  const filteredDecisions = useMemo(() => {
    const list = [...report.decisions].reverse();
    return decisionFilter === "ALL" ? list : list.filter((d) => d.action === decisionFilter);
  }, [report.decisions, decisionFilter]);
  const inspectedDecision = report.decisions.find((d) => (d.signal_date ?? d.date) === inspectedDecisionDate);
  const events = report.execution_events ?? [];

  return <>
    {report.data_mode === "research" && <div className="notice">RESEARCH DATA · Yahoo Finance, unofficial · Benchmark is the NIFTY 50 price index, not TRI</div>}
    {report.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Results cannot support a historical performance claim</div>}
    <Panel title="Equity and metrics" eyebrow={`${report.symbol} / ${report.exchange} / ${report.data_mode.toUpperCase()}`}>
      <div className="metric-strip">{[
        ["Net return", `${formatNumber(report.total_return_pct)}%`],
        ["Final equity", `₹${formatNumber(report.final_equity, 0)}`],
        ["CAGR", m.cagr_pct != null ? `${formatNumber(m.cagr_pct)}%` : "< 1 yr"],
        ["Sharpe", formatNumber(m.sharpe_ratio, 2)],
        ["Win rate", `${formatNumber(m.win_rate_pct)}%`],
        ["Max drawdown", `${formatNumber(m.max_drawdown_pct)}%`],
        ["Closed trades", formatNumber(m.trade_count, 0)],
      ].map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
      <div className="gate-list">
        <div><span>Profit factor</span><b>{profitFactor}</b></div>
        <div><span>Exposure (% of sessions invested)</span><b>{formatNumber(m.exposure_pct)}%</b></div>
        <div><span>Average holding period</span><b>{m.average_holding_calendar_days != null ? `${formatNumber(m.average_holding_calendar_days, 1)} days` : "—"}</b></div>
        <div><span>Largest realized loss</span><b>₹{formatNumber(m.largest_realized_loss_inr)} ({formatNumber(m.largest_realized_loss_pct_of_entry_equity)}%)</b></div>
        <div><span>Months +1% target achieved</span><b>{formatNumber(m.months_target_achieved, 0)}</b></div>
        <div><span>Portfolio drawdown halt triggered</span><b className={m.risk_halt_occurred ? "warning" : "positive"}>{m.risk_halt_occurred ? "YES" : "NO"}</b></div>
      </div>
      <EquityChart report={report} />
      <div className="control-row" style={{ marginTop: 12 }}>
        <button className="quiet-button" onClick={() => downloadBlob(`${report.run_id}-trades.csv`, tradesToCsv(report.trades), "text/csv;charset=utf-8")}>Export trades CSV</button>
        <button className="quiet-button" onClick={() => downloadBlob(`${report.run_id}-report.json`, JSON.stringify(report, null, 2), "application/json")}>Export full JSON</button>
      </div>
    </Panel>

    <div className="module-grid">
      <Panel title="Benchmark comparison" eyebrow="PERIOD-MATCHED">
        {benchmarks?.available ? <div className="gate-list">
          <div><span>Period</span><b>{benchmarks.period_start} → {benchmarks.period_end}</b></div>
          <div><span>TCS Buy &amp; Hold (net)</span><b>{formatNumber(benchmarks.tcs_buy_and_hold_net_return_pct)}% (₹{formatNumber(benchmarks.tcs_buy_and_hold_final_equity_inr, 0)})</b></div>
          {benchmarks.nifty_50_tri_return_pct !== undefined && <div><span>NIFTY 50 TRI</span><b>{formatNumber(benchmarks.nifty_50_tri_return_pct)}%</b></div>}
          {benchmarks.nifty_50_price_index_return_pct !== undefined && <div><span>NIFTY 50 price index (not TRI)</span><b>{formatNumber(benchmarks.nifty_50_price_index_return_pct)}%</b></div>}
        </div> : <p className="detail-text">Benchmark comparison unavailable.</p>}
        {benchmarks?.tcs_buy_and_hold_basis && <p className="detail-text">TCS basis: {readableName(benchmarks.tcs_buy_and_hold_basis)}</p>}
        {benchmarks?.warning && <p className="notice">{benchmarks.warning}</p>}
      </Panel>

      <Panel title="Transaction costs &amp; slippage" eyebrow="RECONCILED LEDGER">
        <div className="gate-list">
          {Object.entries(report.costs_summary ?? {}).map(([key, value]) => <div key={key}><span>{readableName(key)}</span><b>₹{formatNumber(value)}</b></div>)}
          <div><span>Modeled slippage (cash impact)</span><b>₹{formatNumber(m.slippage_inr)}</b></div>
          <div><span>Costs / gross trade P&amp;L</span><b>{m.costs_to_absolute_gross_trade_pnl != null ? `${formatNumber(m.costs_to_absolute_gross_trade_pnl * 100)}%` : "—"}</b></div>
        </div>
      </Panel>
    </div>

    <Panel title="Profit by period" eyebrow="NET LIQUIDATION RETURNS">
      <div className="control-row">
        {(["monthly", "quarterly", "annual"] as const).map((tab) => (
          <button key={tab} className="quiet-button" aria-pressed={periodTab === tab} onClick={() => setPeriodTab(tab)}>{readableName(tab)}</button>
        ))}
      </div>
      {periods.length ? <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Period</th><th>Net return</th></tr></thead><tbody>
        {periods.map((row) => <tr key={row.period}><td>{row.period}</td><td className={row.return_pct >= 0 ? "positive" : "warning"}>{row.return_pct >= 0 ? "+" : ""}{formatNumber(row.return_pct)}%</td></tr>)}
      </tbody></table></div> : <p className="detail-text">No period breakdown available.</p>}
    </Panel>

    <Panel title="Trade ledger" eyebrow="SIMULATED FILLS">
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Trade</th><th>Entry</th><th>Exit</th><th>Qty</th><th>Net P&amp;L</th><th>Reason</th></tr></thead><tbody>
        {report.trades.map((item) => <tr key={item.trade_id} className={selectedTrade === item.trade_id ? "selected-row" : ""}><td><button className="table-button" onClick={() => setSelectedTrade(item.trade_id)}>#{item.trade_id}</button></td><td>{item.entry_date}</td><td>{item.exit_date}</td><td>{item.quantity}</td><td className={item.net_pnl >= 0 ? "positive" : "warning"}>₹{formatNumber(item.net_pnl)}</td><td>{readableName(item.exit_reason)}</td></tr>)}
      </tbody></table></div>
      {!report.trades.length && <p className="detail-text">No closed trades in this run.</p>}
      {trade && <div className="trade-detail"><h3 className="subheading">Trade #{trade.trade_id} · entry decision</h3><p className="detail-text">Signal {trade.entry_signal_date} · {readableName(entryDecision?.reason ?? "entry reason unavailable")}</p>{entryDecision && <table className="terminal-table"><thead><tr><th>Factor</th><th>Weight</th><th>Signal value</th></tr></thead><tbody>{Object.entries(factorLabels).map(([key, label]) => <tr key={key}><td>{label}</td><td>{formatNumber(entryDecision.weights[key] * 100, 0)}%</td><td>{formatNumber(entryDecision.factors[key], 3)}</td></tr>)}</tbody></table>}<h3 className="subheading">Cost breakdown</h3><div className="gate-list">{Object.entries(trade.entry_costs).map(([key, value]) => <div key={`entry-${key}`}><span>Entry · {readableName(key)}</span><b>₹{formatNumber(value)}</b></div>)}{Object.entries(trade.exit_costs).map(([key, value]) => <div key={`exit-${key}`}><span>Exit · {readableName(key)}</span><b>₹{formatNumber(value)}</b></div>)}</div></div>}
    </Panel>

    <Panel title="Decision receipts" eyebrow={`CLOSE-TIME SIGNALS (${report.decisions.length})`}>
      <div className="control-row">
        {(["BUY", "SELL", "STAY OUT", "ALL"] as const).map((kind) => (
          <button key={kind} className="quiet-button" aria-pressed={decisionFilter === kind} onClick={() => setDecisionFilter(kind)}>{kind}</button>
        ))}
        <span className="detail-text" style={{ margin: 0 }}>Showing {Math.min(filteredDecisions.length, 50)} of {filteredDecisions.length}</span>
      </div>
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Date</th><th>Action</th><th>Score</th><th>Reason</th></tr></thead><tbody>
        {filteredDecisions.slice(0, 50).map((item) => {
          const d = item.signal_date ?? item.date;
          return <tr key={d} className={inspectedDecisionDate === d ? "selected-row" : ""}>
            <td><button className="table-button" onClick={() => setInspectedDecisionDate(d)}>{d}</button></td>
            <td><b className={item.action === "BUY" ? "positive" : item.action === "SELL" ? "warning" : ""}>{item.action}</b></td>
            <td>{formatNumber(item.score, 3)}</td>
            <td>{readableName(item.reason)}</td>
          </tr>;
        })}
      </tbody></table></div>
      {inspectedDecision && <div className="trade-detail"><Receipt decision={inspectedDecision} /></div>}
    </Panel>

    {!!events.length && <Panel title="Execution &amp; risk events" eyebrow={`STATE TRANSITIONS (${events.length})`}>
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Date</th><th>Event</th><th>Details</th></tr></thead><tbody>
        {events.slice(0, 100).map((ev, i) => <tr key={`${ev.date}-${ev.type}-${i}`}>
          <td>{ev.date}</td>
          <td><b>{readableName(ev.type)}</b></td>
          <td style={{ whiteSpace: "normal" }}>{Object.entries(ev).filter(([k]) => k !== "date" && k !== "type").map(([k, v]) => `${k}: ${typeof v === "object" && v !== null ? (typeof (v as { total?: unknown }).total === "number" ? `₹${formatNumber((v as { total: number }).total)}` : JSON.stringify(v)) : String(v)}`).join(" · ") || "—"}</td>
        </tr>)}
      </tbody></table></div>
    </Panel>}

    <MonteCarloPanel runId={report.run_id} />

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
  const [diagnostics, setDiagnostics] = useState<Array<{ variant: string; metrics?: { total_return_pct?: number; trade_count?: number; max_drawdown_pct?: number; sharpe_ratio?: number | null }; run_id?: string; data_mode?: string }>>([]);
  const [diagnosticKind, setDiagnosticKind] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<{ items: RunSummary[] }>("/api/v1/backtests").then(async (result) => {
      if (!active) return;
      setRuns(result.items);
      if (result.items.length > 0) {
        try {
          const latestReport = await apiRequest<BacktestReport>(`/api/v1/backtests/${encodeURIComponent(result.items[0].run_id)}`);
          if (active) setReport(latestReport);
        } catch { /* Leave report unselected if latest run fails to load. */ }
      }
    }).catch((error: Error) => { if (active) setMessage(error.message); });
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
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Variant</th><th>Return</th><th>Drawdown</th><th>Sharpe</th><th>Trades</th><th>Run</th></tr></thead><tbody>
        {diagnostics.map((row) => <tr key={row.variant}><td>{readableName(row.variant)}</td><td>{formatNumber(row.metrics?.total_return_pct)}%</td><td>{formatNumber(row.metrics?.max_drawdown_pct)}%</td><td>{formatNumber(row.metrics?.sharpe_ratio, 2)}</td><td>{formatNumber(row.metrics?.trade_count, 0)}</td><td>{row.run_id && <button className="table-button" onClick={() => loadRun(row.run_id!)}>Inspect</button>}</td></tr>)}
      </tbody></table></div>
    </Panel>}
    <Panel title="Run history" eyebrow="LOCAL REPORTS">
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Run</th><th>Split</th><th>Period</th><th>Mode</th><th>Return</th></tr></thead><tbody>
        {runs.map((item) => <tr key={item.run_id}><td><button className="table-button" disabled={busy} onClick={() => loadRun(item.run_id)}>{item.run_id}</button></td><td>{item.split}</td><td>{item.start_date} – {item.end_date}</td><td>{item.data_mode}</td><td>{formatNumber(item.total_return_pct)}%</td></tr>)}
      </tbody></table></div>
      {!runs.length && <p className="detail-text">No saved runs available.</p>}
    </Panel>
    {runs.length >= 2 && <RunComparisonPanel runs={runs} />}
    {report && <ReportView key={report.run_id} report={report} />}
  </div>;
}

function RunComparisonPanel({ runs }: { runs: RunSummary[] }) {
  const [leftId, setLeftId] = useState(runs[0]?.run_id ?? "");
  const [rightId, setRightId] = useState(runs[1]?.run_id ?? "");
  const [left, setLeft] = useState<BacktestReport | null>(null);
  const [right, setRight] = useState<BacktestReport | null>(null);
  useEffect(() => {
    let active = true;
    if (leftId) apiRequest<BacktestReport>(`/api/v1/backtests/${encodeURIComponent(leftId)}`).then((r) => { if (active) setLeft(r); }).catch(() => {});
    if (rightId) apiRequest<BacktestReport>(`/api/v1/backtests/${encodeURIComponent(rightId)}`).then((r) => { if (active) setRight(r); }).catch(() => {});
    return () => { active = false; };
  }, [leftId, rightId]);
  const rows: Array<[string, string, string]> = left && right ? [
    ["Split", left.split ?? "—", right.split ?? "—"],
    ["Period", `${left.start_date} → ${left.end_date}`, `${right.start_date} → ${right.end_date}`],
    ["Net return", `${formatNumber(left.total_return_pct)}%`, `${formatNumber(right.total_return_pct)}%`],
    ["CAGR", left.metrics.cagr_pct != null ? `${formatNumber(left.metrics.cagr_pct)}%` : "—", right.metrics.cagr_pct != null ? `${formatNumber(right.metrics.cagr_pct)}%` : "—"],
    ["Sharpe", formatNumber(left.metrics.sharpe_ratio, 2), formatNumber(right.metrics.sharpe_ratio, 2)],
    ["Max drawdown", `${formatNumber(left.metrics.max_drawdown_pct)}%`, `${formatNumber(right.metrics.max_drawdown_pct)}%`],
    ["Win rate", `${formatNumber(left.metrics.win_rate_pct)}%`, `${formatNumber(right.metrics.win_rate_pct)}%`],
    ["Closed trades", formatNumber(left.metrics.trade_count, 0), formatNumber(right.metrics.trade_count, 0)],
    ["Exposure", `${formatNumber(left.metrics.exposure_pct)}%`, `${formatNumber(right.metrics.exposure_pct)}%`],
    ["Total costs", `₹${formatNumber(left.costs_summary?.total)}`, `₹${formatNumber(right.costs_summary?.total)}`],
  ] : [];
  return (
    <Panel title="Side-by-side run comparison" eyebrow="COMPARE SAVED RUNS">
      <div className="control-row">
        <label>Run A <select value={leftId} onChange={(e) => setLeftId(e.target.value)}>{runs.map((r) => <option key={r.run_id} value={r.run_id}>{r.run_id} ({r.split})</option>)}</select></label>
        <label>Run B <select value={rightId} onChange={(e) => setRightId(e.target.value)}>{runs.map((r) => <option key={r.run_id} value={r.run_id}>{r.run_id} ({r.split})</option>)}</select></label>
      </div>
      {!!rows.length && (
        <div className="table-scroll">
          <table className="terminal-table">
            <thead><tr><th>Metric</th><th>Run A ({left?.run_id})</th><th>Run B ({right?.run_id})</th></tr></thead>
            <tbody>{rows.map(([label, a, b]) => <tr key={label}><td>{label}</td><td>{a}</td><td>{b}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}
