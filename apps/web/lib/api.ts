export const API_BASE = process.env.NEXT_PUBLIC_GEOFLUX_API_BASE ?? "http://localhost:8000";

export type DataStatus = {
  available: boolean;
  data_mode: string;
  message: string;
  rows?: number;
  ready_for_ps?: boolean;
  coverage_start?: string | null;
  coverage_end?: string | null;
  rights_status?: string | null;
  competition_submission_permitted?: boolean;
  instrument_coverage?: {
    tcs?: { rows?: number; first?: string | null; last?: string | null };
    nifty_50_tri_rows?: number;
    nifty_50_price_index_rows?: number;
    benchmark_series?: string;
    india_vix_rows?: number;
    session_calendar_rows?: number;
  };
  source_reliability_status?: string;
  corporate_action_reconciliation_status?: string;
  session_calendar_status?: string;
  cost_evidence_status?: string;
  holdout_registration_status?: string;
  dataset_fingerprint?: string | null;
  source_retrieved_at_utc?: string | null;
  warnings?: string[];
  issues?: Array<{ code: string; message: string; row_count: number }>;
};

export type Strategy = {
  strategy: { name: string; version: string; symbol: string; exchange: string; timeframe: string };
  factors: { weights: Record<string, number>; [key: string]: unknown };
  decisions: Record<string, number>;
  risk: Record<string, number | boolean>;
};

export type DecisionReceipt = {
  date: string;
  signal_date?: string;
  action: string;
  reason: string;
  score: number | null;
  factors: Record<string, number | null>;
  gates: Record<string, boolean>;
  weights: Record<string, number>;
  execution_eligible_from?: string | null;
  execution_eligible_date?: string | null;
  execution_status?: string;
};

export type LatestDecision = {
  available: boolean;
  reason?: string;
  decision?: DecisionReceipt | null;
  data_mode?: string;
  run_id?: string;
  split?: string;
};

export type RunSummary = {
  run_id: string;
  created_at_utc: string;
  split: string;
  data_mode: string;
  start_date: string;
  end_date: string;
  total_return_pct: number;
};

export type Trade = {
  trade_id: number;
  entry_signal_date: string;
  entry_date: string;
  entry_price: number;
  quantity: number;
  stop_price: number;
  exit_date: string;
  exit_price: number;
  exit_reason: string;
  net_pnl: number;
  planned_risk_inr: number;
  entry_costs: Record<string, number>;
  exit_costs: Record<string, number>;
};

export type PeriodReturn = { period: string; return_pct: number };

export type BenchmarkComparison = {
  available: boolean;
  reason?: string;
  period_start?: string;
  period_end?: string;
  tcs_buy_and_hold_net_return_pct?: number;
  tcs_buy_and_hold_final_equity_inr?: number;
  tcs_buy_and_hold_basis?: string;
  nifty_50_tri_return_pct?: number | null;
  nifty_50_tri_basis?: string;
  nifty_50_price_index_return_pct?: number | null;
  nifty_50_price_index_basis?: string;
  warning?: string | null;
};

export type BacktestMetrics = {
  total_return_pct?: number;
  cagr_pct?: number | null;
  win_rate_pct?: number;
  trade_count?: number;
  largest_realized_loss_inr?: number;
  largest_realized_loss_pct_of_entry_equity?: number | null;
  max_drawdown_pct?: number;
  sharpe_ratio?: number | null;
  profit_factor?: number | string | null;
  monthly_returns?: PeriodReturn[];
  quarterly_returns?: PeriodReturn[];
  annual_returns?: PeriodReturn[];
  average_holding_calendar_days?: number | null;
  sessions?: number;
  exposure_pct?: number;
  months_target_achieved?: number;
  costs_to_absolute_gross_trade_pnl?: number | null;
  slippage_inr?: number;
  risk_halt_occurred?: boolean;
  benchmarks?: BenchmarkComparison;
  [key: string]: unknown;
};

export type ExecutionEvent = {
  date: string;
  type: string;
  [key: string]: unknown;
};

export type BacktestReport = {
  run_id: string;
  split?: string;
  strategy_name: string;
  strategy_version: string;
  symbol: string;
  exchange: string;
  data_mode: string;
  start_date: string;
  end_date: string;
  initial_capital: number;
  final_equity: number;
  total_return_pct: number;
  metrics: BacktestMetrics;
  trades: Trade[];
  equity_curve: Array<{ date: string; net_liquidation_equity: number; drawdown_pct: number }>;
  decisions: DecisionReceipt[];
  costs_summary: Record<string, number>;
  execution_events?: ExecutionEvent[];
  warnings: string[];
  manifest?: Record<string, unknown>;
};

export function apiErrorMessage(body: unknown, status: number): string {
  if (body && typeof body === "object") {
    const response = body as { detail?: unknown; message?: unknown };
    if (typeof response.detail === "string") return response.detail;
    if (response.detail && typeof response.detail === "object") {
      const detail = response.detail as { message?: unknown };
      if (typeof detail.message === "string") return detail.message;
    }
    if (typeof response.message === "string") return response.message;
  }
  return `API returned ${status}`;
}

export async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: "no-store", ...options });
  if (!response.ok) {
    let message = `API returned ${response.status}`;
    try {
      message = apiErrorMessage(await response.json(), response.status);
    } catch { /* Keep the HTTP status when no JSON response is available. */ }
    throw new Error(message);
  }
  return await response.json() as T;
}

export async function getDataStatus(): Promise<DataStatus> {
  try {
    return await apiRequest<DataStatus>("/api/v1/data/status");
  } catch {
    return {
      available: false,
      data_mode: "api_unavailable",
      message: "API unavailable. Start the local FastAPI service to inspect configured data.",
    };
  }
}

export const factorLabels: Record<string, string> = {
  structural_trend: "Structural trend",
  short_term_momentum: "Short-term momentum",
  relative_strength: "Relative strength",
  india_vix_regime: "India VIX regime",
  gap_weighted_close_pressure: "Gap-weighted close pressure",
};

export function readableName(value: string): string {
  return value.replaceAll("_", " ").replace(/^./, (letter) => letter.toUpperCase());
}

export function formatNumber(value: number | null | undefined, digits = 2): string {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toLocaleString("en-IN", { maximumFractionDigits: digits, minimumFractionDigits: digits })
    : "—";
}

export function tradesToCsv(trades: Trade[]): string {
  const header = ["trade_id", "entry_signal_date", "entry_date", "entry_price", "quantity", "stop_price", "exit_date", "exit_price", "exit_reason", "net_pnl", "planned_risk_inr"];
  const rows = trades.map((t) => [
    t.trade_id, t.entry_signal_date, t.entry_date, t.entry_price, t.quantity, t.stop_price,
    t.exit_date, t.exit_price, t.exit_reason, t.net_pnl, t.planned_risk_inr,
  ].map((v) => `"${String(v ?? "").replaceAll('"', '""')}"`).join(","));
  return [header.join(","), ...rows].join("\n");
}
