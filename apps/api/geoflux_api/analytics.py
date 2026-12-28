from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd


def tcs_analytics(data: pd.DataFrame, mode: str, source: str) -> dict[str, Any]:
    """Descriptive research views using only the supplied, preselected sessions."""
    result: dict[str, Any] = {
        "data_mode": mode,
        "source": source,
        "as_of": None,
        "indicators": [],
        "correlations": [],
        "seasonality": [],
    }
    if data.empty:
        return result
    frame = data.sort_values("date").set_index("date")
    result["as_of"] = pd.Timestamp(frame.index[-1]).date().isoformat()
    close = frame["close"].astype(float)
    previous = close.shift(1)
    true_range = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - previous).abs(),
            (frame["low"] - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    values = [
        ("TCS close", close.iloc[-1], "INR"),
        ("EMA 50", close.ewm(span=50, adjust=False, min_periods=50).mean().iloc[-1], "INR"),
        ("EMA 200", close.ewm(span=200, adjust=False, min_periods=200).mean().iloc[-1], "INR"),
        ("ATR 20", true_range.rolling(20).mean().iloc[-1], "INR"),
        ("India VIX close", frame["india_vix_close"].iloc[-1], "index points"),
        ("NIFTY 50 TRI close", frame["tri_close"].iloc[-1], "index points"),
    ]
    result["indicators"] = [
        {"name": name, "value": float(value), "unit": unit}
        for name, value, unit in values
        if np.isfinite(value)
    ]
    returns = (
        frame[["close", "tri_close", "india_vix_close"]]
        .astype(float)
        .pct_change(fill_method=None)
        .tail(63)
    )
    names = {"close": "TCS", "tri_close": "NIFTY 50 TRI", "india_vix_close": "India VIX"}
    for left, right in combinations(returns.columns, 2):
        paired = returns[[left, right]].dropna()
        if len(paired) < 20:
            continue
        correlation = paired[left].corr(paired[right])
        if np.isfinite(correlation):
            result["correlations"].append(
                {
                    "left": names[left],
                    "right": names[right],
                    "value": float(correlation),
                    "sessions": len(paired),
                }
            )
    monthly_close = close.groupby(pd.DatetimeIndex(close.index).to_period("M")).last()
    monthly_returns = monthly_close.pct_change(fill_method=None).dropna() * 100
    for month, observations in monthly_returns.groupby(monthly_returns.index.month):
        result["seasonality"].append(
            {
                "month": int(month),
                "mean_return_pct": float(observations.mean()),
                "samples": len(observations),
            }
        )
    return result
