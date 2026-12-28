"""Read-only contextual observations. None of these inputs enter the strategy."""

from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlencode
from urllib.request import urlopen

from pydantic import BaseModel, Field, ValidationError

ContextKind = Literal["events", "macro", "onchain", "prediction_markets"]
ROOT = Path(__file__).resolve().parents[3]
PROVIDERS: dict[ContextKind, str] = {
    "events": "gdelt",
    "macro": "fred",
    "onchain": "defillama",
    "prediction_markets": "polymarket",
}


class ContextItem(BaseModel):
    id: str
    title: str
    source_id: str
    source_url: str
    observed_at: datetime | None = None
    published_at: datetime | None = None
    ingested_at: datetime
    quality_status: Literal["provisional", "synthetic", "stale"] = "provisional"
    timezone: str = "UTC"
    frequency: str


class ExposureRelationship(BaseModel):
    target_id: str
    target_label: str
    relationship_type: Literal["possible_exposure", "mentions", "observed_relation"]
    epistemic_status: Literal["observed", "source_verified", "inferred", "analyst_note"]
    evidence_url: str
    rationale: str


class EventItem(ContextItem):
    kind: Literal["event"] = "event"
    event_type: str = "article_discovery"
    location_type: Literal[
        "event_location", "mentioned_location", "source_location", "affected_region", "unknown"
    ] = "unknown"
    latitude: float | None = None
    longitude: float | None = None
    location_confidence: float | None = None
    publisher: str | None = None
    occurrence_at: datetime | None = None
    cluster_id: str | None = None
    relationships: list[ExposureRelationship] = Field(default_factory=list)


class MacroItem(ContextItem):
    kind: Literal["macro"] = "macro"
    series_id: str
    value: float
    unit: str
    vintage_date: str | None = None


class ChainItem(ContextItem):
    kind: Literal["onchain"] = "onchain"
    protocol: str
    metric: str
    value: float
    unit: str
    chain_id: int | None = None
    block_number: int | None = None


class PredictionItem(ContextItem):
    kind: Literal["prediction_market"] = "prediction_market"
    outcomes: list[str]
    outcome_prices: list[float | None]
    liquidity_usd: float | None = None
    best_bid: float | None = None
    best_ask: float | None = None
    resolution_criteria: str | None = None


ITEM_TYPES: dict[ContextKind, type[ContextItem]] = {
    "events": EventItem,
    "macro": MacroItem,
    "onchain": ChainItem,
    "prediction_markets": PredictionItem,
}


def _json(url: str) -> Any:
    with urlopen(url, timeout=8) as response:
        return json.load(response)


def _time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        if len(value) == 16 and value.endswith("Z") and "T" in value:
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result.astimezone(UTC) if result.tzinfo else None
    except ValueError:
        return None


def _number(value: Any) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _id(prefix: str, text: str) -> str:
    return prefix + "-" + hashlib.sha256(text.encode()).hexdigest()[:20]


def normalize_events(payload: Any, now: datetime) -> list[ContextItem]:
    if not isinstance(payload, dict) or not isinstance(payload.get("articles"), list):
        raise ValueError("Invalid GDELT response")
    items: list[ContextItem] = []
    seen: set[str] = set()
    for article in payload["articles"]:
        if not isinstance(article, dict):
            continue
        url, title = article.get("url"), article.get("title")
        if (
            not isinstance(url, str)
            or not url.startswith(("https://", "http://"))
            or not isinstance(title, str)
            or url in seen
        ):
            continue
        seen.add(url)
        # GDELT's seendate is the discovery time, not publication or occurrence.
        items.append(
            EventItem(
                id=_id("gdelt", url),
                title=title,
                source_id="gdelt",
                source_url=url,
                observed_at=_time(article.get("seendate")),
                ingested_at=now,
                frequency="on discovery",
                publisher=article.get("domain"),
            )
        )
    # Similar headlines are grouped as story candidates, never as confirmed events.
    # Retain every article and its URL so evidence remains inspectable.
    event_items = [item for item in items if isinstance(item, EventItem)]
    representatives: list[tuple[set[str], EventItem]] = []
    for item in sorted(event_items, key=lambda event: event.id):
        words = set(item.title.lower().split())
        cluster_id = None
        for previous_words, previous in representatives:
            union = words | previous_words
            if union and len(words & previous_words) / len(union) >= 0.85:
                if (
                    item.observed_at
                    and previous.observed_at
                    and abs(item.observed_at - previous.observed_at) > timedelta(days=2)
                ):
                    continue
                cluster_id = previous.cluster_id
                break
        item.cluster_id = cluster_id or _id("story", item.id)
        if not cluster_id:
            representatives.append((words, item))
    return items


FRED_SERIES = {
    "DFF": ("Effective federal funds rate", "percent", "daily"),
    "UNRATE": ("US unemployment rate", "percent", "monthly"),
    "CPIAUCSL": ("US consumer price index", "index 1982–1984=100", "monthly"),
}


def normalize_fred(payload: Any, series: str, now: datetime) -> list[ContextItem]:
    if not isinstance(payload, dict) or not isinstance(payload.get("observations"), list):
        raise ValueError("Invalid FRED response")
    title, unit, frequency = FRED_SERIES[series]
    items: list[ContextItem] = []
    for row in payload["observations"]:
        if not isinstance(row, dict):
            continue
        value = _number(row.get("value"))
        date = row.get("date")
        if value is None or not isinstance(date, str):
            continue
        try:
            observed = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=UTC)
        except ValueError:
            continue
        items.append(
            MacroItem(
                id=f"fred-{series}-{date}",
                title=title,
                series_id=series,
                value=value,
                unit=unit,
                frequency=frequency,
                source_id="fred",
                source_url=f"https://fred.stlouisfed.org/series/{series}",
                observed_at=observed,
                ingested_at=now,
                vintage_date=row.get("realtime_start"),
            )
        )
    return items


def normalize_llama(payload: Any, now: datetime) -> list[ContextItem]:
    value = _number(payload)
    if value is None or value < 0:
        raise ValueError("Invalid DeFiLlama TVL response")
    # The scalar endpoint supplies no observation timestamp or chain/block.
    return [
        ChainItem(
            id="llama-aave-v3-tvl",
            title="Aave V3 total value locked",
            protocol="aave-v3",
            metric="tvl",
            value=value,
            unit="USD",
            source_id="defillama",
            source_url="https://defillama.com/protocol/aave-v3",
            ingested_at=now,
            frequency="provider snapshot",
        )
    ]


def _list(value: Any) -> list[Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []
    return value if isinstance(value, list) else []


def normalize_polymarket(payload: Any, now: datetime) -> list[ContextItem]:
    if not isinstance(payload, list):
        raise ValueError("Invalid Polymarket response")
    items: list[ContextItem] = []
    for row in payload:
        if (
            not isinstance(row, dict)
            or not row.get("id")
            or not isinstance(row.get("question"), str)
        ):
            continue
        outcomes = [str(v) for v in _list(row.get("outcomes"))]
        prices = [_number(v) for v in _list(row.get("outcomePrices"))]
        if len(outcomes) != len(prices) or not outcomes:
            continue
        if any(p is not None and not 0 <= p <= 1 for p in prices):
            continue
        market_id = str(row["id"])
        items.append(
            PredictionItem(
                id=f"polymarket-{market_id}",
                title=row["question"],
                source_id="polymarket",
                source_url=f"https://gamma-api.polymarket.com/markets/{market_id}",
                observed_at=_time(row.get("updatedAt")),
                ingested_at=now,
                frequency="provider snapshot",
                outcomes=outcomes,
                outcome_prices=prices,
                liquidity_usd=_number(row.get("liquidityNum", row.get("liquidity"))),
                best_bid=_number(row.get("bestBid")),
                best_ask=_number(row.get("bestAsk")),
                resolution_criteria=row.get("description"),
            )
        )
    return items


def _fetch(kind: ContextKind, now: datetime) -> list[ContextItem]:
    if kind == "events":
        query = urlencode(
            {
                "query": '(economy OR markets OR "central bank")',
                "mode": "artlist",
                "format": "json",
                "maxrecords": 30,
                "timespan": "24h",
            }
        )
        return normalize_events(_json("https://api.gdeltproject.org/api/v2/doc/doc?" + query), now)
    if kind == "macro":
        key = os.getenv("FRED_API_KEY")
        if not key:
            raise ValueError("FRED_API_KEY is not configured")
        items: list[ContextItem] = []
        for series in FRED_SERIES:
            query = urlencode(
                {
                    "series_id": series,
                    "api_key": key,
                    "file_type": "json",
                    "sort_order": "desc",
                    "limit": 12,
                }
            )
            items.extend(
                normalize_fred(
                    _json("https://api.stlouisfed.org/fred/series/observations?" + query),
                    series,
                    now,
                )
            )
        return items
    if kind == "onchain":
        return normalize_llama(_json("https://api.llama.fi/tvl/aave-v3"), now)
    return normalize_polymarket(
        _json("https://gamma-api.polymarket.com/markets?limit=20&active=true&closed=false"), now
    )


# Cache successful provider responses for a short period. A failed refresh can
# return the previous observations only with an explicit stale status.
_cache: dict[ContextKind, tuple[datetime, list[ContextItem]]] = {}
TTL = timedelta(minutes=5)


def get_context(kind: ContextKind) -> dict[str, Any]:
    now = datetime.now(UTC)
    base: dict[str, Any] = {
        "items": [],
        "data_mode": "not_connected",
        "source_status": "not_configured",
        "as_of": now.isoformat(),
    }
    if os.getenv("GEOFLUX_CONTEXT_FIXTURE") == "1":
        path = ROOT / "data" / "context" / f"{kind}.json"
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            items = [
                ITEM_TYPES[kind].model_validate({**row, "quality_status": "synthetic"})
                for row in rows
            ]
            return {
                **base,
                "items": [item.model_dump(mode="json") for item in items],
                "data_mode": "synthetic",
                "source_status": "fixture",
            }
        except (OSError, ValueError, ValidationError, TypeError):
            return {**base, "source_status": "fixture_unavailable"}
    enabled = {
        part.strip().lower() for part in os.getenv("GEOFLUX_CONTEXT_PROVIDERS", "").split(",")
    }
    if PROVIDERS[kind] not in enabled:
        return base
    previous = _cache.get(kind)
    if previous and now - previous[0] < TTL:
        items = previous[1]
        status = "cached"
    else:
        try:
            items = _fetch(kind, now)
            _cache[kind] = (now, items)
            status = "available"
        except (OSError, ValueError, TypeError, KeyError, ValidationError):
            if not previous:
                return {**base, "source_status": "unavailable", "data_mode": "provider_unavailable"}
            items = [item.model_copy(update={"quality_status": "stale"}) for item in previous[1]]
            status = "stale"
    return {
        **base,
        "items": [item.model_dump(mode="json") for item in items],
        "data_mode": "cached" if status in {"cached", "stale"} else "provider",
        "source_status": status,
    }
