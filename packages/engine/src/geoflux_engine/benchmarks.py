from __future__ import annotations

from typing import Any

import pandas as pd

from .costs import apply_slippage, calculate_trade_cost, rates_on_date


def benchmark_comparison(
    data: pd.DataFrame,
    initial_capital: float,
    rates: dict[str, float],
    dividends_available: bool,
    cost_schedule: list[tuple[str, dict[str, float]]] | None = None,
) -> dict[str, Any]:
    """Compute simple period-matched TCS buy-and-hold and NIFTY TRI references."""
    if data.empty:
        return {"available": False, "reason": "no_evaluation_data"}
    ordered = data.sort_values("date").reset_index(drop=True)
    first = ordered.iloc[0]
    last = ordered.iloc[-1]

    first_rates = rates_on_date(
        pd.Timestamp(first["date"]).date().isoformat(), rates, cost_schedule or []
    )
    last_rates = rates_on_date(
        pd.Timestamp(last["date"]).date().isoformat(), rates, cost_schedule or []
    )
    # TRI has closing values only. Start both benchmarks at the first close.
    buy_fill = apply_slippage(float(first["close"]), "buy", first_rates)
    one_share_buy_cost = calculate_trade_cost(buy_fill, "buy", first_rates).total
    quantity = int(initial_capital / max(buy_fill + one_share_buy_cost, 1e-9))
    buy_notional = buy_fill * quantity
    buy_cost = calculate_trade_cost(buy_notional, "buy", first_rates)
    cash_left = initial_capital - buy_notional - buy_cost.total
    dividends = 0.0
    if quantity > 0 and "cash_per_adjusted_share" in ordered.columns:
        # Shares acquired at first session open are not entitled to an ex-date distribution
        # on that same session. Subsequent ex-dates accrue cash to the benchmark holder.
        dividends = quantity * float(
            ordered.loc[ordered.index > 0, "cash_per_adjusted_share"].fillna(0.0).sum()
        )
    sell_fill = apply_slippage(float(last["close"]), "sell", last_rates)
    sell_notional = sell_fill * quantity
    sell_cost = calculate_trade_cost(sell_notional, "sell", last_rates)
    tcs_final = cash_left + dividends + sell_notional - sell_cost.total
    tcs_return = (tcs_final / initial_capital - 1.0) * 100.0

    first_tri = float(first["tri_close"])
    last_tri = float(last["tri_close"])
    nifty_return = (last_tri / first_tri - 1.0) * 100.0 if first_tri > 0 else None
    return {
        "available": True,
        "period_start": pd.Timestamp(first["date"]).date().isoformat(),
        "period_end": pd.Timestamp(last["date"]).date().isoformat(),
        "entry_exit_convention": "first and last session close; benchmark only",
        "tcs_buy_and_hold_net_return_pct": tcs_return,
        "tcs_buy_and_hold_final_equity_inr": tcs_final,
        "tcs_buy_and_hold_dividends_available": bool(dividends_available),
        "tcs_buy_and_hold_basis": "split_adjusted_prices_plus_cash_dividends"
        if dividends_available
        else "price_only_no_dividend_file",
        "nifty_50_tri_return_pct": nifty_return,
        "nifty_50_tri_basis": "total_returns_index_price_ratio_no_strategy_costs",
        "tcs_buy_cost_inr": buy_cost.total,
        "tcs_sell_cost_inr": sell_cost.total,
        "tcs_dividends_received_inr": dividends,
        "warning": None
        if dividends_available
        else (
            "TCS buy-and-hold is price-only because dividends.csv was not supplied; "
            "do not call it a total-return benchmark."
        ),
    }
