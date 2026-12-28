from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def calculate_metrics(
    equity_curve: pd.DataFrame,
    trades: list[dict[str, Any]],
    initial_capital: float,
    annualization: int = 252,
) -> dict[str, Any]:
    if equity_curve.empty:
        return {
            "total_return_pct": 0.0,
            "win_rate_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "trade_count": 0,
        }
    data = equity_curve.copy()
    data["date"] = pd.to_datetime(data["date"])
    data = data.sort_values("date")
    equity = data["net_liquidation_equity"].astype(float)
    returns = equity.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    final_equity = float(equity.iloc[-1])
    total_return = final_equity / initial_capital - 1.0
    elapsed_days = max((data["date"].iloc[-1] - data["date"].iloc[0]).days, 1)
    years = elapsed_days / 365.25
    cagr = (
        (final_equity / initial_capital) ** (1.0 / years) - 1.0
        if years >= 1 and final_equity > 0
        else None
    )
    hwm = equity.cummax().clip(lower=initial_capital)
    drawdown = equity / hwm - 1.0
    max_drawdown = float(drawdown.min()) if len(drawdown) else 0.0
    daily_std = float(returns.std(ddof=1)) if len(returns) > 1 else 0.0
    sharpe = (
        (float(returns.mean()) / daily_std * math.sqrt(annualization)) if daily_std > 0 else None
    )
    trade_returns = [float(trade["net_pnl"]) for trade in trades]
    wins = [value for value in trade_returns if value > 0]
    losses = [value for value in trade_returns if value < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))

    monthly_returns: list[dict[str, Any]] = []
    monthly_groups = data.groupby(data["date"].dt.to_period("M"), sort=True)
    prior_month_end = initial_capital
    for period, group in monthly_groups:
        month_end = float(group.iloc[-1]["net_liquidation_equity"])
        month_return = month_end / prior_month_end - 1.0 if prior_month_end else 0.0
        monthly_returns.append({"period": str(period), "return_pct": month_return * 100.0})
        prior_month_end = month_end

    annual_returns: list[dict[str, Any]] = []
    annual_groups = data.groupby(data["date"].dt.to_period("Y"), sort=True)
    prior_year_end = initial_capital
    for period, group in annual_groups:
        year_end = float(group.iloc[-1]["net_liquidation_equity"])
        year_return = year_end / prior_year_end - 1.0 if prior_year_end else 0.0
        annual_returns.append({"period": str(period), "return_pct": year_return * 100.0})
        prior_year_end = year_end

    quarterly_returns: list[dict[str, Any]] = []
    prior_quarter_end = initial_capital
    for period, group in data.groupby(data["date"].dt.to_period("Q"), sort=True):
        quarter_end = float(group.iloc[-1]["net_liquidation_equity"])
        quarterly_returns.append(
            {"period": str(period), "return_pct": (quarter_end / prior_quarter_end - 1) * 100}
        )
        prior_quarter_end = quarter_end
    worst = min(trades, key=lambda trade: float(trade["net_pnl"])) if trades else None
    loss = min(0.0, float(worst["net_pnl"])) if worst else 0.0
    entry_equity = float(worst.get("entry_equity_inr", 0)) if worst else 0.0
    holding_days = [
        (pd.Timestamp(trade["exit_date"]) - pd.Timestamp(trade["entry_date"])).days
        for trade in trades
    ]
    return {
        "total_return_pct": total_return * 100.0,
        "cagr_pct": cagr * 100.0 if cagr is not None else None,
        "win_rate_pct": (len(wins) / len(trades) * 100.0) if trades else 0.0,
        "trade_count": len(trades),
        "largest_realized_loss_inr": loss,
        "largest_realized_loss_pct_of_entry_equity": loss / entry_equity * 100
        if entry_equity
        else None,
        "max_drawdown_pct": max_drawdown * 100.0,
        "sharpe_ratio": sharpe,
        "profit_factor": (gross_profit / gross_loss)
        if gross_loss > 0
        else (None if gross_profit == 0 else "infinite_no_losses"),
        "monthly_returns": monthly_returns,
        "quarterly_returns": quarterly_returns,
        "annual_returns": annual_returns,
        "average_holding_calendar_days": sum(holding_days) / len(holding_days)
        if holding_days
        else None,
        "cagr_minimum_years": 1,
        "sessions": len(data),
        "exposure_pct": float(data["in_position"].mean() * 100.0),
        "risk_free_rate_annual_assumption": 0.0,
        "annualization_sessions": annualization,
        "drawdown_method": "daily net liquidation equity peak-to-trough",
        "win_definition": "closed trade net P&L > 0; breakeven is not a win",
    }
