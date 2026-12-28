from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

import pandas as pd

from .factors import FACTOR_COLUMNS


@dataclass(slots=True)
class Decision:
    action: str
    reason: str
    score: float | None
    factor_values: dict[str, float | None]
    gates: dict[str, bool]


def evaluate_decision(
    row: pd.Series,
    position_open: bool,
    monthly_lockout: bool,
    halted: bool,
    config: dict[str, Any],
    active_factors: list[str] | None = None,
) -> Decision:
    decisions = config.get("decisions", {})
    risk = config.get("risk", {})
    active = FACTOR_COLUMNS if active_factors is None else active_factors

    def finite_value(name: str) -> float | None:
        value = row.get(name)
        return None if pd.isna(value) or not isfinite(float(value)) else float(value)

    factor_values = {name: finite_value(name) for name in FACTOR_COLUMNS}
    score = finite_value("score")
    vix_percentile = finite_value("vix_percentile")
    vix_gate = vix_percentile is not None and vix_percentile < float(
        risk.get("max_vix_percentile_for_entry", 90)
    )
    valid_factors = (
        all(
            factor_values[name] is not None and -1 <= float(factor_values[name] or 0) <= 1
            for name in active
        )
        and score is not None
    )
    trend_value = factor_values["structural_trend"]
    trend_buy = "structural_trend" not in active or (
        trend_value is not None
        and trend_value > float(decisions.get("structural_trend_buy_min", 0.0))
    )
    gates = {
        "factors_valid": valid_factors,
        "score_buy_threshold": score is not None
        and score >= float(decisions.get("buy_score_min", 0.40)),
        "structural_trend_positive": trend_buy,
        "vix_below_entry_block": vix_gate,
        "monthly_target_lockout_inactive": not monthly_lockout,
        "drawdown_halt_inactive": not halted,
        "currently_flat": not position_open,
    }
    if halted:
        return Decision("STAY OUT", "PORTFOLIO_RISK_HALT", score, factor_values, gates)
    if not valid_factors:
        return Decision("STAY OUT", "DATA_UNAVAILABLE", score, factor_values, gates)
    if position_open:
        if score is not None and score <= float(decisions.get("sell_score_max", 0.0)):
            return Decision("SELL", "COMPOSITE_SCORE_EXIT", score, factor_values, gates)
        if (
            "structural_trend" in active
            and trend_value is not None
            and trend_value < float(decisions.get("structural_trend_exit_below", -0.20))
        ):
            return Decision("SELL", "STRUCTURAL_TREND_EXIT", score, factor_values, gates)
        return Decision("STAY OUT", "HOLD_EXISTING_POSITION", score, factor_values, gates)
    if monthly_lockout:
        return Decision("STAY OUT", "MONTHLY_TARGET_ENTRY_LOCKOUT", score, factor_values, gates)
    if gates["score_buy_threshold"] and trend_buy and vix_gate:
        return Decision("BUY", "ALL_ENTRY_GATES_PASSED", score, factor_values, gates)
    return Decision("STAY OUT", "ENTRY_GATES_NOT_MET", score, factor_values, gates)
