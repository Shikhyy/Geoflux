export const API_BASE = process.env.NEXT_PUBLIC_GEOFLUX_API_BASE ?? "http://localhost:8000";

export type DataStatus = {
  available: boolean;
  data_mode: string;
  message: string;
  rows?: number;
  ready_for_ps?: boolean;
  coverage_start?: string | null;
  coverage_end?: string | null;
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
  action: string;
  reason: string;
  score: number | null;
  factors: Record<string, number | null>;
  gates: Record<string, boolean>;
  execution_eligible_from?: string | null;
};

export type LatestDecision = {
  available: boolean;
  reason?: string;
  decision?: DecisionReceipt | null;
  data_mode?: string;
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

export type BacktestReport = {
  run_id: string;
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
  metrics: Record<string, unknown>;
  trades: Trade[];
  equity_curve: Array<{ date: string; net_liquidation_equity: number; drawdown_pct: number }>;
  decisions: DecisionReceipt[];
  costs_summary: Record<string, number>;
  warnings: string[];
  manifest?: Record<string, unknown>;
};

export async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: "no-store", ...options });
  if (!response.ok) {
    let message = `API returned ${response.status}`;
    try {
      const body = await response.json() as { detail?: unknown; message?: string };
      if (typeof body.detail === "string") message = body.detail;
      else if (body.message) message = body.message;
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
