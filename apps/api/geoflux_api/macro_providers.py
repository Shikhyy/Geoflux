"""Macro context adapters. These observations never enter the trading engine."""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

from .intelligence import FRED_SERIES, MacroItem, _number, normalize_fred

WORLD_BANK_INDICATORS = {
    "NY.GDP.MKTP.CD": ("GDP", "current USD"),
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "percent"),
    "FP.CPI.TOTL.ZG": ("Inflation", "percent"),
    "SL.UEM.TOTL.ZS": ("Unemployment", "percent"),
    "NE.TRD.GNFS.ZS": ("Trade", "percent of GDP"),
    "BX.KLT.DINV.WD.GD.ZS": ("Foreign direct investment", "percent of GDP"),
    "SP.POP.TOTL": ("Population", "people"),
    "GC.DOD.TOTL.GD.ZS": ("Government debt", "percent of GDP"),
}
COT_URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"
COT_SOURCE = "https://publicreporting.cftc.gov/Commitments-of-Traders/Legacy-Futures-Only/6dca-aqww"


class MacroObservation(MacroItem):
    """Dimensions identify a series without conflating countries or contracts."""

    dimensions: dict[str, str]
    period_label: str
    change_from_previous: float | None = None
    percentile_52w: float | None = None


def normalize_world_bank(payload: Any, indicator: str, now: datetime) -> list[MacroObservation]:
    if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
        raise ValueError("Invalid World Bank response")
    title, unit = WORLD_BANK_INDICATORS[indicator]
    items: list[MacroObservation] = []
    for row in payload[1]:
        if not isinstance(row, dict) or not isinstance(row.get("countryiso3code"), str):
            continue
        country = row["countryiso3code"]
        year = str(row.get("date", ""))
        identity = row.get("indicator") or {}
        if not re.fullmatch(r"[A-Z]{3}", country) or not re.fullmatch(r"\d{4}", year):
            continue
        if not isinstance(identity, dict) or identity.get("id") != indicator:
            continue
        value = _number(row.get("value"))
        if value is None:
            continue
        country_name = row.get("country") or {}
        label = country_name.get("value", country) if isinstance(country_name, dict) else country
        items.append(
            MacroObservation(
                id=f"worldbank-{country}-{indicator}-{year}",
                title=f"{label} · {title}",
                series_id=f"WB:{country}:{indicator}",
                value=value,
                unit=unit,
                source_id="worldbank",
                source_url=f"https://data.worldbank.org/indicator/{indicator}?locations={country}",
                observed_at=datetime(int(year), 1, 1, tzinfo=UTC),
                ingested_at=now,
                frequency="annual",
                period_label=year,
                dimensions={"country": country, "indicator": indicator},
            )
        )
    return items


def normalize_cot(rows: Any, contract: str, now: datetime) -> list[MacroObservation]:
    if not isinstance(rows, list):
        raise ValueError("Invalid CFTC response")
    records: dict[str, tuple[dict[str, Any], dict[str, float]]] = {}
    fields = {
        "open_interest": "open_interest_all",
        "commercial_long": "comm_positions_long_all",
        "commercial_short": "comm_positions_short_all",
        "noncommercial_long": "noncomm_positions_long_all",
        "noncommercial_short": "noncomm_positions_short_all",
    }
    for row in rows:
        if not isinstance(row, dict) or row.get("cftc_contract_market_code") != contract:
            continue
        date = str(row.get("report_date_as_yyyy_mm_dd", ""))[:10]
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            continue
        parsed = {key: _number(row.get(field)) for key, field in fields.items()}
        if any(value is None or value < 0 for value in parsed.values()):
            continue
        clean = {key: float(value) for key, value in parsed.items() if value is not None}
        clean["noncommercial_net"] = clean["noncommercial_long"] - clean["noncommercial_short"]
        records[date] = (row, clean)
    items: list[MacroObservation] = []
    prior: tuple[str, dict[str, float]] | None = None
    history: list[tuple[str, float]] = []
    for date, (row, values) in sorted(records.items()):
        observed = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=UTC)
        history.append((date, values["noncommercial_net"]))
        # Require 52 consecutive source reports before displaying a percentile.
        window = history[-52:]
        continuous = len(window) == 52
        percentile = (
            100 * sum(v <= values["noncommercial_net"] for _, v in window) / 52
            if continuous
            else None
        )
        for metric, value in values.items():
            previous = (
                prior[1][metric]
                if prior and (observed.date() - datetime.fromisoformat(prior[0]).date()).days == 7
                else None
            )
            items.append(
                MacroObservation(
                    id=f"cftc-{contract}-{date}-{metric}",
                    title=(
                        f"{row.get('contract_market_name', contract)} · {metric.replace('_', ' ')}"
                    ),
                    series_id=f"COT:{contract}:{metric}",
                    value=value,
                    unit="contracts",
                    source_id="cftc",
                    source_url=COT_SOURCE,
                    observed_at=observed,
                    ingested_at=now,
                    frequency="weekly",
                    period_label=date,
                    dimensions={"contract": contract, "metric": metric},
                    change_from_previous=value - previous if previous is not None else None,
                    percentile_52w=percentile if metric == "noncommercial_net" else None,
                )
            )
        prior = (date, values)
    return list(reversed(items))


def fetch_world_bank(now: datetime, load: Callable[[str], Any]) -> list[MacroItem]:
    countries = os.getenv("GEOFLUX_WB_COUNTRIES", "IND,USA,GBR,CHN").upper().split(",")
    if (
        not countries
        or len(countries) > 12
        or any(not re.fullmatch(r"[A-Z]{3}", c) for c in countries)
    ):
        raise ValueError("Invalid World Bank country list")
    items: list[MacroItem] = []
    for indicator in WORLD_BANK_INDICATORS:
        for page in range(1, 11):
            query = urlencode(
                {
                    "format": "json",
                    "date": f"{now.year - 10}:{now.year}",
                    "per_page": 1000,
                    "page": page,
                }
            )
            payload = load(
                f"https://api.worldbank.org/v2/country/{';'.join(countries)}/indicator/{indicator}?{query}"
            )
            if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
                raise ValueError("Invalid World Bank pagination")
            items.extend(normalize_world_bank(payload, indicator, now))
            if page >= int(payload[0].get("pages", 1)):
                break
        else:
            raise ValueError("World Bank pagination exceeds configured limit")
    return items


def fetch_cot(now: datetime, load: Callable[[str], Any]) -> list[MacroItem]:
    contracts = os.getenv("GEOFLUX_COT_CONTRACTS", "088691").upper().split(",")
    if (
        not contracts
        or len(contracts) > 10
        or any(not re.fullmatch(r"[A-Z0-9]{6}", c) for c in contracts)
    ):
        raise ValueError("Invalid CFTC contract list")
    items: list[MacroItem] = []
    for contract in contracts:
        query = urlencode(
            {
                "$where": f"cftc_contract_market_code='{contract}'",
                "$order": "report_date_as_yyyy_mm_dd DESC",
                "$limit": 104,
            }
        )
        items.extend(normalize_cot(load(f"{COT_URL}?{query}"), contract, now))
    return items


def fetch_fred(now: datetime, load: Callable[[str], Any]) -> list[MacroItem]:
    key = os.getenv("FRED_API_KEY")
    if not key:
        raise ValueError("FRED_API_KEY is not configured")
    vintage = os.getenv("FRED_VINTAGE_DATE")
    if vintage:
        datetime.strptime(vintage, "%Y-%m-%d")
    items: list[MacroItem] = []
    # Existing FRED series normalization retains native units and frequency.
    for series in FRED_SERIES:
        params: dict[str, Any] = {
            "series_id": series,
            "api_key": key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": 120,
        }
        if vintage:
            params.update(realtime_start=vintage, realtime_end=vintage)
        rows = normalize_fred(
            load("https://api.stlouisfed.org/fred/series/observations?" + urlencode(params)),
            series,
            now,
        )
        for item in rows:
            if isinstance(item, MacroItem) and vintage:
                item.vintage_date = vintage
                item.id += f"-{vintage}"
        items.extend(item for item in rows if isinstance(item, MacroItem))
    return items


_provider_cache: dict[str, tuple[datetime, list[MacroItem]]] = {}
_ttl = timedelta(minutes=5)


def macro_context(now: datetime, enabled: set[str], load: Callable[[str], Any]) -> dict[str, Any]:
    """Fetch independent sources and expose partial failures without losing other data."""
    fetchers = {"worldbank": fetch_world_bank, "fred": fetch_fred, "cftc": fetch_cot}
    selected = [name for name in fetchers if name in enabled]

    def fetch(name: str) -> tuple[str, str, list[MacroItem]]:
        previous = _provider_cache.get(name)
        if previous and now - previous[0] < _ttl:
            return name, "cached", previous[1]
        try:
            items = fetchers[name](now, load)
            if not items:
                raise ValueError("No valid observations")
            _provider_cache[name] = (now, items)
            return name, "available", items
        except (OSError, ValueError, TypeError, KeyError):
            if previous:
                return (
                    name,
                    "stale",
                    [item.model_copy(update={"quality_status": "stale"}) for item in previous[1]],
                )
            return name, "unavailable", []

    with ThreadPoolExecutor(max_workers=max(1, len(selected))) as executor:
        results = list(executor.map(fetch, selected))
    statuses = {name: status for name, status, _ in results}
    items = [item.model_dump(mode="json") for _, _, rows in results for item in rows]
    if not results:
        status, mode = "not_configured", "not_connected"
    elif not items:
        status, mode = "unavailable", "provider_unavailable"
    elif any(s in {"unavailable", "stale"} for s in statuses.values()):
        status, mode = (
            "partial",
            "cached" if all(s != "available" for s in statuses.values()) else "provider",
        )
    elif all(s == "cached" for s in statuses.values()):
        status, mode = "cached", "cached"
    else:
        status, mode = "available", "provider"
    return {
        "items": items,
        "data_mode": mode,
        "source_status": status,
        "as_of": now.isoformat(),
        "provider_status": statuses,
    }
