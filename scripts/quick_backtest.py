"""Run the frozen GEOFLUX engine on unofficial Yahoo daily research data.

    python scripts/quick_backtest.py             # development + validation
    python scripts/quick_backtest.py --holdout   # final test: run ONCE, after freezing

Yahoo Finance is unofficial, ``^NSEI`` is a price index rather than TRI, and the
current cost rates are applied to all years. This script never upgrades Yahoo rights.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from geoflux_engine.backtest import run_backtest
from geoflux_engine.factors import FACTOR_COLUMNS

OUT = Path("reports/quick")
SPLITS = {
    "development": ("2019-01-01", "2021-12-31"),
    "validation": ("2022-01-01", "2023-12-31"),
}
HOLDOUT = {"holdout": ("2024-01-01", "2026-12-24")}
ENTRY_GATES = (
    "factors_valid",
    "score_buy_threshold",
    "structural_trend_positive",
    "vix_below_entry_block",
    "monthly_target_lockout_inactive",
    "drawdown_halt_inactive",
    "currently_flat",
)


def fetch(ticker: str) -> pd.DataFrame:
    cache = OUT / f"{ticker.strip('^')}.csv"
    if not cache.exists():
        import yfinance as yf

        raw = yf.Ticker(ticker).history(
            start="2017-01-01", end="2026-12-25", auto_adjust=False, actions=True
        )
        if raw.empty:
            raise SystemExit(f"No data for {ticker}; provider returned an empty history")
        raw.index = pd.to_datetime(raw.index.strftime("%Y-%m-%d"))
        raw.rename_axis("date").to_csv(cache)
    frame = pd.read_csv(cache, parse_dates=["date"]).set_index("date").sort_index()
    if frame.index.has_duplicates:
        raise ValueError(f"Duplicate Yahoo sessions for {ticker}")
    return frame


def load() -> pd.DataFrame:
    stock, index, vix = fetch("TCS.NS"), fetch("^NSEI"), fetch("^INDIAVIX")
    data = stock[["Open", "High", "Low", "Close", "Volume"]].rename(columns=str.lower)
    data["cash_per_adjusted_share"] = stock["Dividends"]
    data["tri_close"] = index["Close"]
    data["india_vix_close"] = vix["Close"]
    original_rows = len(data)
    numeric = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "cash_per_adjusted_share",
        "tri_close",
        "india_vix_close",
    ]
    data[numeric] = data[numeric].apply(pd.to_numeric, errors="coerce")
    valid = data[numeric].notna().all(axis=1)
    valid &= np.isfinite(data[numeric].to_numpy(dtype=float)).all(axis=1)
    valid &= data["volume"] > 0
    valid &= data[["open", "high", "low", "close"]].gt(0).all(axis=1)
    valid &= data["tri_close"] > 0
    valid &= data["india_vix_close"] > 0
    data = data.loc[valid]
    valid_ohlc = (
        (data["high"] >= data[["open", "close"]].max(axis=1))
        & (data["low"] <= data[["open", "close"]].min(axis=1))
        & (data["low"] <= data["high"])
    )
    data = data.loc[valid_ohlc]
    dropped = original_rows - len(data)
    print(f"Yahoo rows: {original_rows}; kept: {len(data)}; dropped: {dropped}")
    if data.empty:
        raise ValueError("No aligned finite sessions remain after strict row validation")
    data = data.reset_index()
    data.attrs["dividends_available"] = True
    data.attrs["research_rows_dropped"] = dropped
    return data


def gate_summary(decisions: list[dict[str, Any]]) -> dict[str, dict[str, int | float]]:
    total = len(decisions)
    result: dict[str, dict[str, int | float]] = {}
    for gate in (*ENTRY_GATES, "all_entry_gates"):
        passed = sum(
            all(bool(item["gates"].get(name, False)) for name in ENTRY_GATES)
            if gate == "all_entry_gates"
            else bool(item["gates"].get(gate, False))
            for item in decisions
        )
        result[gate] = {
            "passed_sessions": passed,
            "evaluated_sessions": total,
            "pass_pct": (passed / total * 100) if total else 0.0,
        }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", action="store_true")
    holdout = parser.parse_args().holdout
    OUT.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load(Path("config/strategy.yaml").read_text())
    rates = yaml.safe_load(Path("config/costs.yaml").read_text())["rates"]
    data = load()
    rows: list[dict[str, Any]] = []
    gates_by_split: dict[str, dict[str, dict[str, int | float]]] = {}
    for split, (start, end) in (HOLDOUT if holdout else SPLITS).items():
        variants = {"all_five": None}
        variants |= {
            f"without_{factor}": [name for name in FACTOR_COLUMNS if name != factor]
            for factor in FACTOR_COLUMNS
        }
        for name, active in variants.items():
            result = run_backtest(
                data,
                config,
                rates,
                data_mode="research",
                split=split,
                active_factors=active,
                eval_start=start,
                eval_end=end,
            ).to_dict()
            metrics = result["metrics"]
            benchmark = metrics["benchmarks"]
            row = {
                "split": split,
                "variant": name,
                "return_pct": result["total_return_pct"],
                "max_dd_pct": metrics["max_drawdown_pct"],
                "trades": metrics["trade_count"],
                "win_rate_pct": metrics["win_rate_pct"],
                "sharpe": metrics["sharpe_ratio"],
                "tcs_buy_hold_net_pct": benchmark["tcs_buy_and_hold_net_return_pct"],
                "yahoo_nifty_price_index_pct": benchmark["nifty_50_price_index_return_pct"],
                "total_costs_inr": result["costs_summary"]["total"],
                "data_source": "Yahoo Finance, unofficial",
                "cost_assumption": "2026-12-28 current rates applied to all years",
            }
            rows.append(row)
            if active is None:
                gates_by_split[split] = gate_summary(result["decisions"])
                result["research_metadata"] = {
                    "source": "Yahoo Finance, unofficial",
                    "benchmark": "Yahoo ^NSEI price index, not NIFTY 50 TRI",
                    "cost_assumption": "2026-12-28 current rates applied to all years",
                    "dropped_rows": int(data.attrs.get("research_rows_dropped", 0)),
                    "entry_gate_passes": gates_by_split[split],
                }
                (OUT / f"{split}.json").write_text(
                    json.dumps(result, indent=2, default=str), encoding="utf-8"
                )
    table = pd.DataFrame(rows)
    table.to_csv(OUT / ("holdout.csv" if holdout else "dev_validation.csv"), index=False)
    print("Yahoo Finance, unofficial; ^NSEI is a price index, not TRI.")
    print("2026-12-28 current cost rates applied to every year; see report limitation.")
    print(table.to_string(index=False))
    for split, gates in gates_by_split.items():
        print(f"\nEntry gate passes: {split}")
        print(pd.DataFrame.from_dict(gates, orient="index").to_string())


if __name__ == "__main__":
    main()
