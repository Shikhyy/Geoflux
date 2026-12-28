"""Read-only quantitative research extensions, isolated from the frozen v1.1.0 core."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from geoflux_engine.backtest import run_backtest
from geoflux_engine.costs import load_cost_config, load_cost_schedule


def monte_carlo_bootstrap(
    trades: list[dict[str, Any]],
    initial_capital: float,
    iterations: int = 500,
    seed: int = 42,
) -> dict[str, Any]:
    """Bootstrap trade-level net P&L sequences to estimate outcome dispersion."""
    pnls = np.array([float(t["net_pnl"]) for t in trades], dtype=float)
    if len(pnls) < 2:
        return {
            "available": False,
            "reason": "At least 2 closed trades are required for trade-sequence bootstrap.",
            "trade_count": int(len(pnls)),
        }
    rng = np.random.default_rng(seed)
    n = len(pnls)
    terminal_equities = np.empty(iterations, dtype=float)
    max_drawdowns_pct = np.empty(iterations, dtype=float)
    for idx in range(iterations):
        sample = rng.choice(pnls, size=n, replace=True)
        equity_path = initial_capital + np.cumsum(sample)
        full_path = np.concatenate(([initial_capital], equity_path))
        peaks = np.maximum.accumulate(full_path)
        dd = np.where(peaks > 0, (full_path / peaks - 1.0) * 100.0, 0.0)
        terminal_equities[idx] = float(full_path[-1])
        max_drawdowns_pct[idx] = float(dd.min())

    returns_pct = (terminal_equities / initial_capital - 1.0) * 100.0
    return {
        "available": True,
        "method": "iid_trade_pnl_bootstrap",
        "iterations": iterations,
        "seed": seed,
        "trade_count": n,
        "prob_loss_pct": float((returns_pct < 0).mean() * 100.0),
        "terminal_equity_percentiles": {
            "p05": float(np.percentile(terminal_equities, 5)),
            "p25": float(np.percentile(terminal_equities, 25)),
            "p50": float(np.percentile(terminal_equities, 50)),
            "p75": float(np.percentile(terminal_equities, 75)),
            "p95": float(np.percentile(terminal_equities, 95)),
        },
        "return_pct_percentiles": {
            "p05": float(np.percentile(returns_pct, 5)),
            "p25": float(np.percentile(returns_pct, 25)),
            "p50": float(np.percentile(returns_pct, 50)),
            "p75": float(np.percentile(returns_pct, 75)),
            "p95": float(np.percentile(returns_pct, 95)),
        },
        "max_drawdown_pct_percentiles": {
            "p05_worst": float(np.percentile(max_drawdowns_pct, 5)),
            "p50_median": float(np.percentile(max_drawdowns_pct, 50)),
            "p95_mildest": float(np.percentile(max_drawdowns_pct, 95)),
        },
        "note": (
            "Trade-sequence bootstrap assumes i.i.d. closed-trade P&L and ignores "
            "serial regime clustering."
        ),
    }


def covariance_and_frontier(data: pd.DataFrame, points: int = 21) -> dict[str, Any]:
    """Compute sample covariance, correlation, and a long-only 3-asset efficient frontier."""
    ordered = data.sort_values("date").reset_index(drop=True)
    if len(ordered) < 30:
        return {"available": False, "reason": "At least 30 aligned sessions are required."}

    tcs_ret = ordered["close"].astype(float).pct_change().dropna()
    bench_ret = ordered["tri_close"].astype(float).pct_change().dropna()
    aligned = pd.DataFrame({"TCS": tcs_ret, "NIFTY": bench_ret}).dropna()
    if len(aligned) < 20:
        return {"available": False, "reason": "Insufficient finite return pairs."}

    ann = 252.0
    mu_vec = np.array(
        [float(aligned["TCS"].mean() * ann), float(aligned["NIFTY"].mean() * ann), 0.0],
        dtype=float,
    )
    cov_2 = aligned[["TCS", "NIFTY"]].cov().to_numpy(dtype=float) * ann
    corr_2 = aligned[["TCS", "NIFTY"]].corr().to_numpy(dtype=float)

    cov_3 = np.zeros((3, 3), dtype=float)
    cov_3[:2, :2] = cov_2

    # Sample long-only simplex (w_tcs, w_nifty, w_cash >= 0, sum = 1)
    frontier_candidates: list[dict[str, Any]] = []
    step = max(1, points - 1)
    for i in range(step + 1):
        for j in range(step + 1 - i):
            w_tcs = i / step
            w_nifty = j / step
            w_cash = max(0.0, 1.0 - w_tcs - w_nifty)
            w = np.array([w_tcs, w_nifty, w_cash], dtype=float)
            ret = float(w @ mu_vec)
            vol = float(math.sqrt(max(0.0, float(w @ cov_3 @ w))))
            sharpe = ret / vol if vol > 1e-9 else 0.0
            frontier_candidates.append(
                {
                    "weights": {
                        "TCS": round(w_tcs, 4),
                        "NIFTY": round(w_nifty, 4),
                        "CASH": round(w_cash, 4),
                    },
                    "expected_return_pct": round(ret * 100.0, 3),
                    "volatility_pct": round(vol * 100.0, 3),
                    "sharpe": round(sharpe, 3),
                }
            )

    # Extract upper-left Pareto efficient frontier (non-dominated in return vs vol)
    sorted_cands = sorted(
        frontier_candidates, key=lambda x: (x["volatility_pct"], -x["expected_return_pct"])
    )
    efficient: list[dict[str, Any]] = []
    best_ret = -1e18
    for cand in sorted_cands:
        if cand["expected_return_pct"] > best_ret + 1e-6:
            efficient.append(cand)
            best_ret = cand["expected_return_pct"]

    risky_only = [c for c in frontier_candidates if c["weights"]["CASH"] < 0.999]
    max_sharpe = max(risky_only, key=lambda x: x["sharpe"], default=frontier_candidates[0])
    min_var_risky = min(
        [c for c in frontier_candidates if c["weights"]["CASH"] == 0.0],
        key=lambda x: x["volatility_pct"],
        default=frontier_candidates[0],
    )

    return {
        "available": True,
        "sessions": int(len(aligned)),
        "assets": ["TCS", "NIFTY", "CASH"],
        "annualized_return_pct": {
            "TCS": round(float(mu_vec[0] * 100.0), 3),
            "NIFTY": round(float(mu_vec[1] * 100.0), 3),
            "CASH": 0.0,
        },
        "annualized_volatility_pct": {
            "TCS": round(float(math.sqrt(max(0.0, cov_2[0, 0])) * 100.0), 3),
            "NIFTY": round(float(math.sqrt(max(0.0, cov_2[1, 1])) * 100.0), 3),
            "CASH": 0.0,
        },
        "covariance_annualized": [
            [round(float(cov_2[0, 0]), 6), round(float(cov_2[0, 1]), 6)],
            [round(float(cov_2[1, 0]), 6), round(float(cov_2[1, 1]), 6)],
        ],
        "correlation": round(float(corr_2[0, 1]), 4),
        "max_sharpe_portfolio": max_sharpe,
        "min_variance_risky_portfolio": min_var_risky,
        "frontier": efficient,
        "note": (
            "Long-only, unleveraged sample efficient frontier (no shorting). "
            "Sample mean-variance estimates are sensitive to estimation windows."
        ),
    }


def spread_pairs_monitor(data: pd.DataFrame, window: int = 60) -> dict[str, Any]:
    """Read-only TCS vs NIFTY relative-value spread & rolling hedge-ratio monitor."""
    ordered = data.sort_values("date").reset_index(drop=True)
    if len(ordered) < window + 5:
        return {"available": False, "reason": f"At least {window + 5} sessions are required."}

    log_tcs = np.log(ordered["close"].astype(float))
    log_nifty = np.log(ordered["tri_close"].astype(float))
    cov_xy = log_tcs.rolling(window).cov(log_nifty)
    var_y = log_nifty.rolling(window).var()
    beta = cov_xy / var_y.replace(0.0, np.nan)
    spread = log_tcs - beta * log_nifty
    spread_mean = spread.rolling(window).mean()
    spread_std = spread.rolling(window).std(ddof=1).replace(0.0, np.nan)
    zscore = (spread - spread_mean) / spread_std

    valid_z = zscore.dropna()
    if valid_z.empty:
        return {"available": False, "reason": "Unable to compute finite spread z-score."}

    # Ornstein-Uhlenbeck half-life estimate from AR(1) on trailing spread
    tail_spread = spread.dropna().tail(window).to_numpy(dtype=float)
    half_life: float | None = None
    if len(tail_spread) >= 20:
        lag = tail_spread[:-1]
        diff = np.diff(tail_spread)
        lag_centered = lag - lag.mean()
        denom = float(np.dot(lag_centered, lag_centered))
        if denom > 1e-12:
            phi = float(np.dot(lag_centered, diff - diff.mean()) / denom)
            if phi < -1e-6:
                half_life = round(-math.log(2.0) / phi, 1)

    latest_z = float(valid_z.iloc[-1])
    latest_beta = float(beta.dropna().iloc[-1])
    regime_note = (
        "TCS rich vs NIFTY (+2σ)"
        if latest_z >= 2.0
        else "TCS cheap vs NIFTY (-2σ)"
        if latest_z <= -2.0
        else "Within ±2σ band"
    )
    series = [
        {
            "date": str(ordered.iloc[idx]["date"])[:10],
            "zscore": round(float(val), 3),
            "beta": round(float(beta.iloc[idx]), 3) if pd.notna(beta.iloc[idx]) else None,
        }
        for idx, val in valid_z.tail(60).items()
    ]
    return {
        "available": True,
        "window": window,
        "latest_date": str(ordered.iloc[-1]["date"])[:10],
        "rolling_beta": round(latest_beta, 3),
        "latest_zscore": round(latest_z, 3),
        "half_life_sessions": half_life,
        "regime_label": regime_note,
        "series": series,
        "note": (
            "Read-only relative-value diagnostic (no short selling). "
            "Spread mean-reversion is not guaranteed."
        ),
    }


def walk_forward_pre_holdout(
    data: pd.DataFrame,
    config_path: Path,
    costs_path: Path,
    data_mode: str,
    window_sessions: int = 252,
    step_sessions: int = 126,
) -> dict[str, Any]:
    """Run rolling pre-holdout evaluation windows using the frozen strategy config."""
    ordered = data.sort_values("date").reset_index(drop=True)
    if data_mode != "synthetic":
        ordered = ordered[ordered["date"] < "2024-01-01"].reset_index(drop=True)

    warmup = 252
    if len(ordered) < warmup + window_sessions:
        return {
            "available": False,
            "reason": (
                f"Need at least {warmup + window_sessions} pre-holdout sessions "
                f"(found {len(ordered)})."
            ),
        }

    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    config_wf = {
        **config,
        "backtest": {**config.get("backtest", {}), "minimum_daily_sessions": window_sessions},
    }
    with costs_path.open("r", encoding="utf-8") as handle:
        costs_cfg = yaml.safe_load(handle)
    cost_rates = load_cost_config(costs_cfg)
    cost_schedule = load_cost_schedule(costs_cfg)

    windows: list[dict[str, Any]] = []
    start_idx = warmup
    while start_idx + window_sessions <= len(ordered):
        end_idx = start_idx + window_sessions - 1
        start_date = pd.Timestamp(ordered.iloc[start_idx]["date"]).date().isoformat()
        end_date = pd.Timestamp(ordered.iloc[end_idx]["date"]).date().isoformat()
        try:
            res = run_backtest(
                ordered,
                config_wf,
                cost_rates,
                split="full",
                data_mode=data_mode,
                eval_start=start_date,
                eval_end=end_date,
                cost_schedule=cost_schedule,
            )
        except ValueError as exc:
            return {"available": False, "reason": str(exc)}
        windows.append(
            {
                "window": f"{start_date} → {end_date}",
                "start_date": start_date,
                "end_date": end_date,
                "return_pct": round(float(res.total_return_pct), 3),
                "max_drawdown_pct": round(float(res.metrics.get("max_drawdown_pct", 0.0)), 3),
                "sharpe_ratio": round(float(res.metrics["sharpe_ratio"]), 3)
                if res.metrics.get("sharpe_ratio") is not None
                else None,
                "trade_count": int(res.metrics.get("trade_count", 0)),
            }
        )
        start_idx += step_sessions

    return {
        "available": True,
        "window_sessions": window_sessions,
        "step_sessions": step_sessions,
        "windows": windows,
        "note": (
            "Rolling pre-holdout walk-forward windows only; locked holdout (>= 2024-01-01) "
            "is excluded."
        ),
    }


def market_making_quote_sim(
    data: pd.DataFrame,
    gamma: float = 0.1,
    kappa: float = 1.5,
    max_inventory: int = 5,
    horizon: int = 60,
) -> dict[str, Any]:
    """Deterministic Avellaneda-Stoikov quote & inventory-skew simulation (educational only)."""
    ordered = data.sort_values("date").reset_index(drop=True)
    if len(ordered) < 30:
        return {"available": False, "reason": "At least 30 sessions are required."}

    tail = ordered.tail(horizon).reset_index(drop=True)
    closes = tail["close"].astype(float).to_numpy()
    log_rets = np.diff(np.log(closes))
    sigma_price = float(np.std(np.diff(closes), ddof=1)) if len(closes) > 2 else 1.0
    sigma_price = max(sigma_price, 1e-4)

    inventory = 0
    cash = 0.0
    fills = 0
    rows: list[dict[str, Any]] = []
    n = len(tail)
    for t in range(n - 1):
        mid = float(closes[t])
        tau = max(1.0 / n, (n - 1 - t) / n)
        reservation = mid - inventory * gamma * (sigma_price**2) * tau
        optimal_spread = gamma * (sigma_price**2) * tau + (2.0 / gamma) * math.log(
            1.0 + gamma / kappa
        )
        half_spread = max(optimal_spread / 2.0, mid * 0.0005)
        bid = reservation - half_spread
        ask = reservation + half_spread

        next_low = float(tail.iloc[t + 1]["low"])
        next_high = float(tail.iloc[t + 1]["high"])
        if next_low <= bid and inventory < max_inventory:
            inventory += 1
            cash -= bid
            fills += 1
        if next_high >= ask and inventory > -max_inventory:
            inventory -= 1
            cash += ask
            fills += 1

        mtm = cash + inventory * float(closes[t + 1])
        rows.append(
            {
                "date": str(tail.iloc[t + 1]["date"])[:10],
                "mid": round(float(closes[t + 1]), 2),
                "reservation": round(reservation, 2),
                "bid": round(bid, 2),
                "ask": round(ask, 2),
                "inventory": inventory,
                "mtm_pnl_inr": round(mtm, 2),
            }
        )

    final_mtm = rows[-1]["mtm_pnl_inr"] if rows else 0.0
    return {
        "available": True,
        "simulation_only": True,
        "parameters": {
            "gamma": gamma,
            "kappa": kappa,
            "max_inventory": max_inventory,
            "horizon_sessions": n,
        },
        "daily_sigma_inr": round(sigma_price, 2),
        "daily_return_vol_pct": round(float(np.std(log_rets, ddof=1) * 100.0), 3)
        if len(log_rets) > 1
        else 0.0,
        "total_simulated_fills": fills,
        "final_inventory_shares": inventory,
        "simulated_mtm_pnl_inr": final_mtm,
        "quotes": rows[-20:],
        "note": (
            "SIMULATION ONLY · Educational Avellaneda-Stoikov microstructure lab on daily bars. "
            "No live orders, no queue-position modeling, and not part of the competition strategy."
        ),
    }
