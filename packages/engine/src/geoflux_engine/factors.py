from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

FACTOR_COLUMNS = [
    "structural_trend",
    "short_term_momentum",
    "relative_strength",
    "india_vix_regime",
    "gap_weighted_close_pressure",
]


def _clip_series(series: pd.Series) -> pd.Series:
    return series.clip(-1.0, 1.0)


def calculate_factors(data: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Calculate the five pre-registered factors with trailing-only observations."""
    frame = data.copy().sort_values("date").reset_index(drop=True)
    close = pd.to_numeric(frame["close"], errors="coerce")
    open_ = pd.to_numeric(frame["open"], errors="coerce")
    high = pd.to_numeric(frame["high"], errors="coerce")
    low = pd.to_numeric(frame["low"], errors="coerce")
    volume = pd.to_numeric(frame["volume"], errors="coerce")
    benchmark = pd.to_numeric(frame["tri_close"], errors="coerce")
    vix = pd.to_numeric(frame["india_vix_close"], errors="coerce")

    factor_cfg = config.get("factors", {})
    trend_cfg = factor_cfg.get("structural_trend", {})
    mom_cfg = factor_cfg.get("short_term_momentum", {})
    rs_cfg = factor_cfg.get("relative_strength", {})
    vix_cfg = factor_cfg.get("india_vix_regime", {})
    gap_cfg = factor_cfg.get("gap_weighted_close_pressure", {})

    ema_fast_n = int(trend_cfg.get("ema_fast", 50))
    ema_slow_n = int(trend_cfg.get("ema_slow", 200))
    ema_fast = close.ewm(span=ema_fast_n, adjust=False, min_periods=ema_fast_n).mean()
    ema_slow = close.ewm(span=ema_slow_n, adjust=False, min_periods=ema_slow_n).mean()
    trend_ratio_scale = float(trend_cfg.get("ema_ratio_scale", 0.05))
    price_scale = float(trend_cfg.get("price_extension_scale", 0.08))
    f1 = 0.5 * np.tanh(((ema_fast / ema_slow) - 1.0) / trend_ratio_scale) + 0.5 * np.tanh(
        ((close / ema_slow) - 1.0) / price_scale
    )

    mom_lookback = int(mom_cfg.get("lookback", 20))
    vol_lookback = int(mom_cfg.get("volatility_lookback", 20))
    vol_multiple = float(mom_cfg.get("volatility_multiple", 2.0))
    log_returns = np.log(close / close.shift(1))
    realized_vol = log_returns.rolling(vol_lookback, min_periods=vol_lookback).std(ddof=1)
    ret_mom = close / close.shift(mom_lookback) - 1.0
    mom_denom = (vol_multiple * realized_vol * np.sqrt(mom_lookback)).clip(lower=1e-12)
    f2 = np.tanh(ret_mom / mom_denom)

    rs_lookback = int(rs_cfg.get("lookback", 63))
    rs_floor = float(rs_cfg.get("volatility_floor", 0.10))
    rs_vol_multiple = float(rs_cfg.get("volatility_multiple", 2.0))
    stock_ret = close / close.shift(rs_lookback) - 1.0
    benchmark_ret = benchmark / benchmark.shift(rs_lookback) - 1.0
    rs_denom = (rs_vol_multiple * realized_vol * np.sqrt(rs_lookback)).clip(lower=rs_floor)
    f3 = np.tanh((stock_ret - benchmark_ret) / rs_denom)

    vix_window = int(vix_cfg.get("percentile_lookback", 252))
    # Compare the current close against the preceding complete window.
    # The current observation is excluded from the reference distribution.
    vix_percentile = pd.Series(np.nan, index=frame.index, dtype=float)
    for i in range(vix_window, len(vix)):
        history = vix.iloc[i - vix_window : i].to_numpy(dtype=float)
        current = vix.iloc[i]
        if np.isfinite(current) and np.isfinite(history).all():
            vix_percentile.iloc[i] = (
                100.0 * (np.sum(history < current) + 0.5 * np.sum(history == current)) / vix_window
            )
    vix_neutral = float(vix_cfg.get("neutral_percentile", 70))
    vix_scale = float(vix_cfg.get("scale", 30))
    f4 = ((vix_neutral - vix_percentile) / vix_scale).clip(-1.0, 1.0)

    atr_lookback = int(gap_cfg.get("atr_lookback", 20))
    volume_lookback = int(gap_cfg.get("volume_lookback", 20))
    volume_multiple = float(gap_cfg.get("volume_multiple", 2.0))
    previous_close = close.shift(1)
    true_range = pd.concat(
        [(high - low), (high - previous_close).abs(), (low - previous_close).abs()], axis=1
    ).max(axis=1)
    atr = true_range.rolling(atr_lookback, min_periods=atr_lookback).mean()
    atr_previous = atr.shift(1)
    day_range = (high - low).clip(lower=1e-12)
    close_location = ((close - low) - (high - close)) / day_range
    gap = (open_ - previous_close).abs()
    gap_weight = (gap / atr_previous.clip(lower=1e-12)).clip(upper=1.0)
    median_volume_previous = (
        volume.shift(1).rolling(volume_lookback, min_periods=volume_lookback).median()
    )
    volume_weight = (volume / (volume_multiple * median_volume_previous).clip(lower=1e-12)).clip(
        upper=1.0
    )
    f5 = (close_location * gap_weight * volume_weight).clip(-1.0, 1.0)

    base_columns = [
        "date",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "tri_close",
        "india_vix_close",
    ]
    if "cash_per_adjusted_share" in frame.columns:
        base_columns.append("cash_per_adjusted_share")
    out = frame[base_columns].copy()
    out["atr20"] = atr
    out["vix_percentile"] = vix_percentile
    out["median_volume20"] = median_volume_previous
    out["structural_trend"] = _clip_series(pd.Series(f1, index=frame.index))
    out["short_term_momentum"] = _clip_series(pd.Series(f2, index=frame.index))
    out["relative_strength"] = _clip_series(pd.Series(f3, index=frame.index))
    out["india_vix_regime"] = _clip_series(pd.Series(f4, index=frame.index))
    out["gap_weighted_close_pressure"] = _clip_series(pd.Series(f5, index=frame.index))

    weights = factor_cfg.get("weights", {})
    default_weights = {
        "structural_trend": 0.2,
        "short_term_momentum": 0.2,
        "relative_strength": 0.2,
        "india_vix_regime": 0.2,
        "gap_weighted_close_pressure": 0.2,
    }
    active_weights = {
        name: float(weights.get(name, default_weights[name])) for name in FACTOR_COLUMNS
    }
    if not np.isclose(sum(active_weights.values()), 1.0, atol=1e-9):
        raise ValueError(f"Factor weights must sum to 1.0; got {sum(active_weights.values())}")
    if any(not np.isclose(weight, 0.2, atol=1e-9) for weight in active_weights.values()):
        raise ValueError("Frozen v1.1 strategy requires five equal 20% weights")
    out["score"] = sum(out[name] * weight for name, weight in active_weights.items())
    out["factors_valid"] = np.isfinite(out[FACTOR_COLUMNS]).all(axis=1) & np.isfinite(out["score"])
    return out
