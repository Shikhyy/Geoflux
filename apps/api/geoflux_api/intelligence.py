"""Read-only contextual observations. None of these inputs enter the strategy."""

from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal, cast
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field, ValidationError

from .event_intelligence import mentioned_assets, story_groups
from .prediction_data import book_summary, market_pages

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


class ArticleEvidence(BaseModel):
    id: str
    title: str
    source_url: str
    publisher: str | None = None
    published_at: datetime | None = None
    discovered_at: datetime | None = None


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
    cluster_sources: list[ArticleEvidence] = Field(default_factory=list)
    publisher_count: int = 0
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
    token_ids: list[str] = Field(default_factory=list)
    end_at: datetime | None = None
    volume_usd: float | None = None
    spread: float | None = None
    book_summary: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


ITEM_TYPES: dict[ContextKind, type[ContextItem]] = {
    "events": EventItem,
    "macro": MacroItem,
    "onchain": ChainItem,
    "prediction_markets": PredictionItem,
}


def _json(url: str) -> Any:
    with urlopen(url, timeout=8) as response:
        return json.load(response)


def _json_post(url: str, payload: Any) -> Any:
    request = Request(
        url,
        data=json.dumps(payload, allow_nan=False).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "GEOFLUX-local-research/1.0"},
        method="POST",
    )
    with urlopen(request, timeout=8) as response:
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
    # Keep each article and its evidence even when headlines group together.
    event_items = [item for item in items if isinstance(item, EventItem)]
    for group in story_groups(event_items):
        cluster_id = _id("story", group[0].id)
        sources = [
            ArticleEvidence(
                id=article.id,
                title=article.title,
                source_url=article.source_url,
                publisher=article.publisher,
                published_at=article.published_at,
                discovered_at=article.observed_at,
            )
            for article in group
        ]
        publishers = {article.publisher.casefold() for article in group if article.publisher}
        for item in group:
            item.cluster_id = cluster_id
            item.cluster_sources = sources
            item.publisher_count = len(publishers)
            item.relationships = [
                ExposureRelationship(
                    target_id=asset,
                    target_label=asset,
                    relationship_type="mentions",
                    epistemic_status="observed",
                    evidence_url=item.source_url,
                    rationale=(
                        f"Headline explicitly contains {alias}; no market effect is established."
                    ),
                )
                for asset, alias in mentioned_assets(item.title)
            ]
    return items


FRED_SERIES = {
    "DFF": ("Effective federal funds rate", "percent", "daily"),
    "DGS2": ("US 2-year Treasury yield", "percent", "daily"),
    "DGS10": ("US 10-year Treasury yield", "percent", "daily"),
    "T10YIE": ("US 10-year breakeven inflation", "percent", "daily"),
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
        if row.get("closed") is True or row.get("active") is False:
            continue
        end_at = _time(row.get("endDate"))
        if end_at is not None and end_at <= now:
            continue
        outcomes = [str(v) for v in _list(row.get("outcomes"))]
        prices = [_number(v) for v in _list(row.get("outcomePrices"))]
        if len(outcomes) != len(prices) or not outcomes:
            continue
        if any(p is not None and not 0 <= p <= 1 for p in prices):
            continue
        market_id = str(row["id"])
        bid, ask = _number(row.get("bestBid")), _number(row.get("bestAsk"))
        bid = bid if bid is not None and 0 <= bid <= 1 else None
        ask = ask if ask is not None and 0 <= ask <= 1 else None
        token_ids = [str(v) for v in _list(row.get("clobTokenIds")) if str(v).isdigit()]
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
                best_bid=bid,
                best_ask=ask,
                resolution_criteria=row.get("description"),
                token_ids=token_ids if len(token_ids) == len(outcomes) else [],
                end_at=end_at,
                volume_usd=_number(row.get("volumeNum", row.get("volume"))),
                spread=ask - bid if bid is not None and ask is not None and ask >= bid else None,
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
    prediction_items: list[PredictionItem] = []
    for item in normalize_polymarket(market_pages(_json), now):
        if isinstance(item, PredictionItem):
            prediction_items.append(item)
    token_ids = list(dict.fromkeys(token for item in prediction_items for token in item.token_ids))[
        :40
    ]
    if token_ids:
        try:
            books = _json_post(
                "https://clob.polymarket.com/books", [{"token_id": token} for token in token_ids]
            )
            if isinstance(books, list):
                by_token = {}
                for book in books:
                    if not isinstance(book, dict) or not isinstance(book.get("asset_id"), str):
                        continue
                    token = book["asset_id"]
                    by_token[token] = book_summary(book, token)
                for item in prediction_items:
                    summaries = [by_token[token] for token in item.token_ids if token in by_token]
                    if summaries:
                        first = by_token.get(item.token_ids[0])
                        if first:
                            item.best_bid = first["best_bid"]
                            item.best_ask = first["best_ask"]
                            item.spread = first["spread"]
                        item.book_summary = summaries
                    else:
                        item.warnings.append("Order book unavailable at retrieval time")
        except (OSError, ValueError, TypeError):
            for item in prediction_items:
                item.warnings.append("Order book unavailable at retrieval time")
    return cast(list[ContextItem], prediction_items)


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
    if kind == "macro":
        from .macro_providers import macro_context

        return macro_context(now, enabled, _json)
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
