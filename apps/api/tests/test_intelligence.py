from datetime import UTC, datetime, timedelta

import pytest

from apps.api.geoflux_api import intelligence as context

NOW = datetime(2026, 1, 20, 12, tzinfo=UTC)


def test_discovery_keeps_evidence_and_does_not_infer_location_or_publication():
    payload = {
        "articles": [
            {
                "url": "https://example.org/a",
                "title": "Central bank announces policy",
                "seendate": "20260120T110000Z",
                "domain": "example.org",
            },
            {"url": "https://example.org/a", "title": "Duplicate"},
            {
                "url": "https://example.org/b",
                "title": "Central bank announces policy",
                "seendate": "20260120T110100Z",
            },
        ]
    }
    items = context.normalize_events(payload, NOW)
    assert len(items) == 2
    assert all(isinstance(item, context.EventItem) for item in items)
    first, second = items
    assert first.published_at is None
    assert isinstance(first, context.EventItem)
    assert isinstance(second, context.EventItem)
    assert first.location_type == "unknown"
    assert first.latitude is None
    assert first.cluster_id == second.cluster_id
    assert first.observed_at == datetime(2026, 1, 20, 11, tzinfo=UTC)


def test_fred_preserves_observation_and_vintage_without_inventing_release():
    items = context.normalize_fred(
        {
            "observations": [
                {"date": "2026-01-19", "value": "4.25", "realtime_start": "2026-01-20"},
                {"date": "2026-01-18", "value": "."},
                {"date": "2026-01-17", "value": "NaN"},
            ]
        },
        "DFF",
        NOW,
    )
    assert len(items) == 1
    assert isinstance(items[0], context.MacroItem)
    assert items[0].value == 4.25
    assert items[0].vintage_date == "2026-01-20"
    assert items[0].published_at is None


def test_tvl_does_not_invent_chain_or_block():
    item = context.normalize_llama(1234.5, NOW)[0]
    assert isinstance(item, context.ChainItem)
    assert item.chain_id is None and item.block_number is None
    assert item.observed_at is None
    with pytest.raises(ValueError):
        context.normalize_llama(float("nan"), NOW)


def test_prediction_market_prices_and_criteria():
    items = context.normalize_polymarket(
        [
            {
                "id": "12",
                "question": "Example?",
                "outcomes": '["Yes","No"]',
                "outcomePrices": '["0.6","0.4"]',
                "liquidityNum": 100,
                "description": "Resolution criteria",
                "bestBid": "0.59",
                "bestAsk": "0.61",
            },
            {"id": "13", "question": "Invalid?", "outcomes": '["Yes"]', "outcomePrices": '["2"]'},
        ],
        NOW,
    )
    assert len(items) == 1
    assert isinstance(items[0], context.PredictionItem)
    assert items[0].outcome_prices == [0.6, 0.4]
    assert items[0].resolution_criteria == "Resolution criteria"


def test_prediction_active_filter_token_identity_and_spread():
    items = context.normalize_polymarket(
        [
            {
                "id": "1",
                "question": "Active?",
                "active": True,
                "closed": False,
                "outcomes": '["Yes","No"]',
                "outcomePrices": '["0.5","0.5"]',
                "clobTokenIds": '["123","456"]',
                "bestBid": "0.48",
                "bestAsk": "0.52",
                "volumeNum": "1000",
                "endDate": "2027-01-01T00:00:00Z",
            },
            {
                "id": "2",
                "question": "Closed?",
                "active": False,
                "outcomes": '["Yes"]',
                "outcomePrices": '["0.5"]',
            },
        ],
        NOW,
    )
    assert len(items) == 1
    assert isinstance(items[0], context.PredictionItem)
    assert items[0].token_ids == ["123", "456"]
    assert items[0].spread == pytest.approx(0.04)
    assert items[0].volume_usd == 1000


def test_prediction_keyset_pagination_is_bounded_and_deduplicated():
    calls = []

    def fetch(url):
        calls.append(url)
        return {
            "markets": [{"id": "1"}, {"id": "2"}]
            if len(calls) == 1
            else [{"id": "2"}, {"id": "3"}],
            "next_cursor": "cursor" if len(calls) == 1 else "cursor",
        }

    rows = context.market_pages(fetch, pages=5)
    assert [row["id"] for row in rows] == ["1", "2", "3"]
    assert len(calls) == 2


def test_order_book_checks_token_and_computes_best_levels():
    summary = context.book_summary(
        {
            "asset_id": "12",
            "bids": [{"price": "0.4", "size": "8"}, {"price": "0.5", "size": "2"}],
            "asks": [{"price": "0.7", "size": "3"}, {"price": "0.6", "size": "4"}],
        },
        "12",
    )
    assert summary["best_bid"] == 0.5
    assert summary["best_ask"] == 0.6
    assert summary["spread"] == pytest.approx(0.1)
    with pytest.raises(ValueError, match="mismatch"):
        context.book_summary({"asset_id": "13"}, "12")


def test_disabled_and_fixture_modes_are_explicit(monkeypatch):
    monkeypatch.delenv("GEOFLUX_CONTEXT_PROVIDERS", raising=False)
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    assert context.get_context("events")["source_status"] == "not_configured"
    monkeypatch.setenv("GEOFLUX_CONTEXT_FIXTURE", "1")
    for kind in ("events", "macro", "onchain", "prediction_markets"):
        response = context.get_context(kind)
        assert response["data_mode"] == "synthetic"
        assert response["items"]
        assert all(item["quality_status"] == "synthetic" for item in response["items"])


def test_failed_refresh_only_returns_explicitly_stale_cache(monkeypatch):
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.setenv("GEOFLUX_CONTEXT_PROVIDERS", "defillama")
    monkeypatch.setattr(context, "_cache", {})
    monkeypatch.setattr(context, "_fetch", lambda kind, now: context.normalize_llama(42, now))
    assert context.get_context("onchain")["source_status"] == "available"
    assert context.get_context("onchain")["source_status"] == "cached"
    _, items = context._cache["onchain"]
    context._cache["onchain"] = (datetime.now(UTC) - timedelta(hours=1), items)

    def failed_fetch(kind, now):
        raise OSError("provider unavailable")

    monkeypatch.setattr(context, "_fetch", failed_fetch)
    response = context.get_context("onchain")
    assert response["source_status"] == "stale"
    assert response["items"][0]["quality_status"] == "stale"
    context._cache.clear()
    response = context.get_context("onchain")
    assert response["source_status"] == "unavailable"
    assert response["items"] == []
