"use client";

import { useCallback, useEffect, useState } from "react";
import { apiRequest, formatNumber } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";

type FrontierPoint = {
  weights: { TCS: number; NIFTY: number; CASH: number };
  expected_return_pct: number;
  volatility_pct: number;
  sharpe: number;
};

type QuantOverview = {
  available: boolean;
  data_mode: string;
  source?: string;
  competition_core_isolated?: boolean;
  covariance_frontier?: {
    available: boolean;
    reason?: string;
    sessions?: number;
    annualized_return_pct?: Record<string, number>;
    annualized_volatility_pct?: Record<string, number>;
    covariance_annualized?: number[][];
    correlation?: number;
    max_sharpe_portfolio?: FrontierPoint;
    min_variance_risky_portfolio?: FrontierPoint;
    frontier?: FrontierPoint[];
    note?: string;
  };
  spread_monitor?: {
    available: boolean;
    reason?: string;
    window?: number;
    latest_date?: string;
    rolling_beta?: number;
    latest_zscore?: number;
    half_life_sessions?: number | null;
    regime_label?: string;
    series?: Array<{ date: string; zscore: number; beta: number | null }>;
    note?: string;
  };
  walk_forward?: {
    available: boolean;
    reason?: string;
    window_sessions?: number;
    step_sessions?: number;
    windows?: Array<{
      window: string;
      return_pct: number;
      max_drawdown_pct: number;
      sharpe_ratio: number | null;
      trade_count: number;
    }>;
    note?: string;
  };
  market_making?: {
    available: boolean;
    reason?: string;
    simulation_only?: boolean;
    parameters?: { gamma: number; kappa: number; max_inventory: number; horizon_sessions: number };
    daily_sigma_inr?: number;
    daily_return_vol_pct?: number;
    total_simulated_fills?: number;
    final_inventory_shares?: number;
    simulated_mtm_pnl_inr?: number;
    quotes?: Array<{
      date: string;
      mid: number;
      reservation: number;
      bid: number;
      ask: number;
      inventory: number;
      mtm_pnl_inr: number;
    }>;
    note?: string;
  };
};

function FrontierChart({ frontier }: { frontier: FrontierPoint[] }) {
  if (frontier.length < 2) return null;
  const vols = frontier.map((p) => p.volatility_pct);
  const rets = frontier.map((p) => p.expected_return_pct);
  const minV = Math.min(...vols), maxV = Math.max(...vols);
  const minR = Math.min(...rets), maxR = Math.max(...rets);
  const pts = frontier.map((p) => {
    const x = 16 + ((p.volatility_pct - minV) / (maxV - minV || 1)) * 568;
    const y = 128 - ((p.expected_return_pct - minR) / (maxR - minR || 1)) * 112;
    return `${x.toFixed(2)},${y.toFixed(2)}`;
  }).join(" ");
  return (
    <div className="equity-chart">
      <svg viewBox="0 0 600 140" role="img" aria-label="Long-only efficient frontier" preserveAspectRatio="none">
        <polyline points={pts} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="chart-caption">
        <span>VOLATILITY {formatNumber(minV, 1)}%</span>
        <span>LONG-ONLY EFFICIENT FRONTIER</span>
        <span>{formatNumber(maxV, 1)}%</span>
      </div>
    </div>
  );
}

export function QuantLabWorkspace() {
  const [data, setData] = useState<QuantOverview | null>(null);
  const [error, setError] = useState("");
  const [gamma, setGamma] = useState(0.1);
  const [maxInv, setMaxInv] = useState(5);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (g: number, inv: number) => {
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest<QuantOverview>(`/api/v1/quant-lab/overview?gamma=${g}&max_inventory=${inv}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Quant Lab unavailable.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    apiRequest<QuantOverview>("/api/v1/quant-lab/overview?gamma=0.1&max_inventory=5")
      .then((res) => { if (active) setData(res); })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);

  const cov = data?.covariance_frontier;
  const spread = data?.spread_monitor;
  const wf = data?.walk_forward;
  const mm = data?.market_making;

  return (
    <div className="module-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">RESEARCH EXTENSIONS / ISOLATED FROM V1.1.0</div>
          <h1>Quant Lab</h1>
          <p>Walk-forward, covariance &amp; long-only efficient frontier, relative-value spread, and educational quote simulator.</p>
        </div>
      </div>
      <div className="notice">
        RESEARCH EXTENSION · None of these diagnostics modify the frozen v1.1.0 five-factor TCS score or holdout evaluation.
        {data?.data_mode === "synthetic" && " Currently running on SYNTHETIC FIXTURE data."}
      </div>
      {error ? (
        <EmptyState title="Quant Lab unavailable" description={error} />
      ) : !data ? (
        <p role="status">Computing pre-holdout quantitative diagnostics…</p>
      ) : !data.available ? (
        <EmptyState title="Data unavailable" description="Configure validated daily data to compute quantitative diagnostics." />
      ) : (
        <>
          <Panel title="Rolling pre-holdout walk-forward" eyebrow={`FROZEN V1.1.0 · ${wf?.window_sessions ?? 252}D WINDOW / ${wf?.step_sessions ?? 126}D STEP`}>
            {wf?.available && wf.windows?.length ? (
              <>
                <div className="table-scroll">
                  <table className="terminal-table">
                    <thead><tr><th>Window</th><th>Net return</th><th>Max drawdown</th><th>Sharpe</th><th>Trades</th></tr></thead>
                    <tbody>
                      {wf.windows.map((w) => (
                        <tr key={w.window}>
                          <td>{w.window}</td>
                          <td className={w.return_pct >= 0 ? "positive" : "warning"}>{w.return_pct >= 0 ? "+" : ""}{formatNumber(w.return_pct)}%</td>
                          <td>{formatNumber(w.max_drawdown_pct)}%</td>
                          <td>{formatNumber(w.sharpe_ratio, 2)}</td>
                          <td>{w.trade_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {wf.note && <p className="detail-text">{wf.note}</p>}
              </>
            ) : (
              <p className="detail-text">{wf?.reason ?? "Walk-forward unavailable."}</p>
            )}
          </Panel>

          <div className="module-grid">
            <Panel title="Covariance &amp; long-only frontier" eyebrow={`SAMPLE (${cov?.sessions ?? 0} SESSIONS)`}>
              {cov?.available ? (
                <>
                  <div className="gate-list">
                    <div><span>TCS ann. return / vol</span><b>{formatNumber(cov.annualized_return_pct?.TCS)}% / {formatNumber(cov.annualized_volatility_pct?.TCS)}%</b></div>
                    <div><span>NIFTY ann. return / vol</span><b>{formatNumber(cov.annualized_return_pct?.NIFTY)}% / {formatNumber(cov.annualized_volatility_pct?.NIFTY)}%</b></div>
                    <div><span>TCS–NIFTY correlation</span><b>{formatNumber(cov.correlation, 3)}</b></div>
                    <div><span>Covariance (TCS, NIFTY)</span><b>{formatNumber(cov.covariance_annualized?.[0]?.[1], 4)}</b></div>
                    {cov.max_sharpe_portfolio && (
                      <div>
                        <span>Max-Sharpe long-only weights</span>
                        <b>TCS {formatNumber(cov.max_sharpe_portfolio.weights.TCS * 100, 0)}% · NIFTY {formatNumber(cov.max_sharpe_portfolio.weights.NIFTY * 100, 0)}% · CASH {formatNumber(cov.max_sharpe_portfolio.weights.CASH * 100, 0)}%</b>
                      </div>
                    )}
                    {cov.min_variance_risky_portfolio && (
                      <div>
                        <span>Min-variance risky weights</span>
                        <b>TCS {formatNumber(cov.min_variance_risky_portfolio.weights.TCS * 100, 0)}% · NIFTY {formatNumber(cov.min_variance_risky_portfolio.weights.NIFTY * 100, 0)}%</b>
                      </div>
                    )}
                  </div>
                  {cov.frontier && <FrontierChart frontier={cov.frontier} />}
                  {cov.note && <p className="detail-text">{cov.note}</p>}
                </>
              ) : (
                <p className="detail-text">{cov?.reason ?? "Frontier unavailable."}</p>
              )}
            </Panel>

            <Panel title="Relative-value spread monitor" eyebrow={`READ-ONLY PAIRS DIAGNOSTIC · ${spread?.window ?? 60}D`}>
              {spread?.available ? (
                <>
                  <div className="gate-list">
                    <div><span>Latest session</span><b>{spread.latest_date}</b></div>
                    <div><span>Rolling OLS beta (log TCS ~ log NIFTY)</span><b>{formatNumber(spread.rolling_beta, 3)}</b></div>
                    <div><span>Current spread Z-score</span><b className={Math.abs(spread.latest_zscore ?? 0) >= 2 ? "warning" : ""}>{formatNumber(spread.latest_zscore, 3)}σ</b></div>
                    <div><span>Estimated half-life</span><b>{spread.half_life_sessions != null ? `${formatNumber(spread.half_life_sessions, 1)} sessions` : "Non-stationary / > window"}</b></div>
                    <div><span>Regime</span><b>{spread.regime_label}</b></div>
                  </div>
                  {!!spread.series?.length && (
                    <div className="table-scroll">
                      <table className="terminal-table">
                        <thead><tr><th>Date</th><th>Z-score</th><th>Beta</th></tr></thead>
                        <tbody>
                          {[...spread.series].reverse().slice(0, 8).map((row) => (
                            <tr key={row.date}>
                              <td>{row.date}</td>
                              <td className={Math.abs(row.zscore) >= 2 ? "warning" : ""}>{formatNumber(row.zscore, 3)}</td>
                              <td>{formatNumber(row.beta, 3)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  {spread.note && <p className="detail-text">{spread.note}</p>}
                </>
              ) : (
                <p className="detail-text">{spread?.reason ?? "Spread monitor unavailable."}</p>
              )}
            </Panel>
          </div>

          <Panel title="Avellaneda-Stoikov quote simulator" eyebrow="SIMULATION ONLY · NO LIVE ORDERS">
            <div className="control-row">
              <label>
                Risk aversion (γ)
                <input type="number" min={0.01} max={2} step={0.05} value={gamma} onChange={(e) => setGamma(Number(e.target.value))} />
              </label>
              <label>
                Max inventory (shares)
                <input type="number" min={1} max={50} step={1} value={maxInv} onChange={(e) => setMaxInv(Number(e.target.value))} />
              </label>
              <button className="quiet-button" disabled={busy} onClick={() => void load(gamma, maxInv)}>
                {busy ? "Simulating…" : "Run quote simulation"}
              </button>
            </div>
            {mm?.available ? (
              <>
                <div className="metric-strip">
                  <div><span>Daily σ (INR)</span><strong>₹{formatNumber(mm.daily_sigma_inr)}</strong></div>
                  <div><span>Simulated fills</span><strong>{formatNumber(mm.total_simulated_fills, 0)}</strong></div>
                  <div><span>Final inventory</span><strong>{mm.final_inventory_shares} sh</strong></div>
                  <div><span>Simulated MTM P&amp;L</span><strong className={(mm.simulated_mtm_pnl_inr ?? 0) >= 0 ? "positive" : "warning"}>₹{formatNumber(mm.simulated_mtm_pnl_inr)}</strong></div>
                </div>
                {!!mm.quotes?.length && (
                  <div className="table-scroll">
                    <table className="terminal-table">
                      <thead><tr><th>Date</th><th>Mid</th><th>Reservation</th><th>Bid</th><th>Ask</th><th>Inv</th><th>MTM P&amp;L</th></tr></thead>
                      <tbody>
                        {[...mm.quotes].reverse().slice(0, 10).map((q) => (
                          <tr key={q.date}>
                            <td>{q.date}</td>
                            <td>₹{formatNumber(q.mid)}</td>
                            <td>₹{formatNumber(q.reservation)}</td>
                            <td>₹{formatNumber(q.bid)}</td>
                            <td>₹{formatNumber(q.ask)}</td>
                            <td>{q.inventory}</td>
                            <td className={q.mtm_pnl_inr >= 0 ? "positive" : "warning"}>₹{formatNumber(q.mtm_pnl_inr)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {mm.note && <p className="detail-text">{mm.note}</p>}
              </>
            ) : (
              <p className="detail-text">{mm?.reason ?? "Quote simulator unavailable."}</p>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}
