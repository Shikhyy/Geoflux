from __future__ import annotations

from datetime import date
from math import isfinite
from typing import Any

from .models import CostBreakdown

RATE_FIELDS = (
    "brokerage_rate",
    "stt_buy_rate",
    "stt_sell_rate",
    "exchange_transaction_rate",
    "stamp_duty_buy_rate",
    "sebi_turnover_rate",
    "gst_rate",
    "dp_charge_per_sell_order_inr",
    "slippage_bps_per_side",
)


def require_reference_coverage(config: dict[str, Any], first: str, last: str) -> None:
    """Require explicit evidence and a bounded reference schedule for historical runs."""
    source = config.get("source", {})
    if source.get("verification_status") not in {"verified", "documented_reference"}:
        raise ValueError("Historical runs require a verified or documented reference cost schedule")
    if not source.get("review_notes") or not source.get("valid_through"):
        raise ValueError("Historical costs require review notes and a validity end date")
    if date.fromisoformat(str(source["valid_through"])) < date.fromisoformat(last):
        raise ValueError(f"Cost reference does not cover {last}")
    evidence = source.get("rate_sources", {})
    if any(not evidence.get(key) for key in (*RATE_FIELDS, "ipft_rate")):
        raise ValueError("Historical costs require a source for every rate")
    schedule = load_cost_schedule(config)
    if not schedule:
        raise ValueError("Historical costs require an effective-dated schedule")
    if any("ipft_rate" not in item.get("rates", {}) for item in config["schedule"]):
        raise ValueError("Historical schedules must explicitly include IPFT")
    rates_on_date(first, schedule[0][1], schedule)


def load_cost_config(config: dict[str, Any]) -> dict[str, float]:
    rates = config.get("rates", config)
    missing = [key for key in RATE_FIELDS if key not in rates]
    if missing:
        raise ValueError(f"Cost config missing rates: {missing}")
    result = {key: float(rates[key]) for key in RATE_FIELDS}
    result["ipft_rate"] = float(rates.get("ipft_rate", 0.0))
    if any(not isfinite(value) or value < 0 for value in result.values()):
        raise ValueError("Cost rates must be finite and non-negative")
    if result["slippage_bps_per_side"] >= 10_000:
        raise ValueError("Slippage must be less than 10,000 bps")
    return result


def load_cost_schedule(config: dict[str, Any]) -> list[tuple[str, dict[str, float]]]:
    """Load ordered, effective-dated schedules. Flat example rates have no verified dates."""
    schedule = config.get("schedule")
    if not schedule:
        return []
    if not isinstance(schedule, list):
        raise ValueError("Cost schedule must be a list")
    result: list[tuple[str, dict[str, float]]] = []
    for item in schedule:
        effective = date.fromisoformat(str(item["effective_from"])).isoformat()
        if not item.get("source") or not item.get("retrieved_at_utc"):
            raise ValueError("Each cost schedule entry requires source and retrieved_at_utc")
        if result and effective <= result[-1][0]:
            raise ValueError("Cost schedule dates must be strictly increasing")
        result.append((effective, load_cost_config(item)))
    return result


def rates_on_date(
    day: str, fallback: dict[str, float], schedule: list[tuple[str, dict[str, float]]]
) -> dict[str, float]:
    if not schedule:
        return fallback
    for effective, rates in reversed(schedule):
        if effective <= day:
            return rates
    raise ValueError(f"No cost schedule is effective on {day}")


def calculate_trade_cost(notional: float, side: str, rates: dict[str, float]) -> CostBreakdown:
    """Calculate a configurable Indian cash-equity delivery cost."""
    if side not in {"buy", "sell"}:
        raise ValueError("side must be 'buy' or 'sell'")
    if not isfinite(notional) or notional < 0:
        raise ValueError("notional must be finite and non-negative")
    if notional == 0:
        return CostBreakdown()
    brokerage = notional * rates["brokerage_rate"]
    stt = notional * rates["stt_buy_rate" if side == "buy" else "stt_sell_rate"]
    exchange = notional * rates["exchange_transaction_rate"]
    ipft = notional * rates.get("ipft_rate", 0.0)
    stamp = notional * rates["stamp_duty_buy_rate"] if side == "buy" else 0.0
    sebi = notional * rates["sebi_turnover_rate"]
    gst = rates["gst_rate"] * (brokerage + exchange + ipft + sebi)
    dp = rates["dp_charge_per_sell_order_inr"] if side == "sell" else 0.0
    total = brokerage + stt + exchange + ipft + stamp + sebi + gst + dp
    return CostBreakdown(brokerage, stt, exchange, stamp, sebi, gst, dp, total, ipft)


def apply_slippage(reference_price: float, side: str, rates: dict[str, float]) -> float:
    if not isfinite(reference_price) or reference_price <= 0:
        raise ValueError("reference_price must be finite and positive")
    if side not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")
    bps = rates["slippage_bps_per_side"] / 10_000.0
    return reference_price * (1.0 + bps if side == "buy" else 1.0 - bps)
