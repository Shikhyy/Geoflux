from __future__ import annotations

from datetime import datetime
from math import isfinite
from typing import Any


def labor_inflation_regime(context: dict[str, Any]) -> dict[str, Any]:
    """Describe US labor and inflation direction using current-revision monthly data."""
    result: dict[str, Any] = {
        "data_mode": context["data_mode"],
        "source_status": context["source_status"],
        "as_of": context["as_of"],
        "available": False,
        "method": "US labor and inflation direction, current-revision monthly observations",
        "inputs": [],
    }
    series: dict[str, dict[int, dict[str, Any]]] = {"UNRATE": {}, "CPIAUCSL": {}}
    for item in context["items"]:
        key = item.get("series_id")
        if key not in series or not item.get("observed_at"):
            continue
        try:
            observed = datetime.fromisoformat(item["observed_at"].replace("Z", "+00:00"))
            value = float(item["value"])
        except (ValueError, TypeError, KeyError):
            continue
        if not isfinite(value) or value <= 0:
            continue
        series[key][observed.year * 12 + observed.month] = item
    common = set(series["UNRATE"]) & set(series["CPIAUCSL"])
    if not common:
        return {**result, "reason": "Monthly unemployment and CPI observations are required"}
    latest = max(common)
    if any(month not in common for month in range(latest - 6, latest + 1)):
        return {**result, "reason": "Seven consecutive aligned monthly observations are required"}
    unemployment = series["UNRATE"]
    cpi = series["CPIAUCSL"]
    labor_change = float(unemployment[latest]["value"]) - float(unemployment[latest - 3]["value"])
    recent = (float(cpi[latest]["value"]) / float(cpi[latest - 3]["value"])) ** 4 * 100 - 100
    prior = (float(cpi[latest - 3]["value"]) / float(cpi[latest - 6]["value"])) ** 4 * 100 - 100
    inflation_change = recent - prior
    labor = (
        "easing"
        if labor_change >= 0.1 - 1e-9
        else "tightening"
        if labor_change <= -0.1 + 1e-9
        else "stable"
    )
    inflation = (
        "accelerating"
        if inflation_change >= 0.1
        else "decelerating"
        if inflation_change <= -0.1
        else "stable"
    )
    return {
        **result,
        "available": True,
        "labor_direction": labor,
        "inflation_direction": inflation,
        "unemployment_change_pp_3m": labor_change,
        "cpi_3m_annualized_pct": recent,
        "prior_cpi_3m_annualized_pct": prior,
        "inflation_change_pp": inflation_change,
        "inputs": [
            series[key][month]
            for key in ("UNRATE", "CPIAUCSL")
            for month in range(latest - 6, latest + 1)
        ],
        "method": (
            "US unemployment change over three months and change in annualized three-month "
            "CPI inflation versus the previous three months. Direction threshold 0.1 percentage "
            "points. Current revisions are descriptive and do not represent point-in-time releases."
        ),
    }
