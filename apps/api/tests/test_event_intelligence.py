from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from geoflux_research.service import DEFAULT_CONFIG, DEFAULT_COSTS

from apps.api.geoflux_api import intelligence
from apps.api.geoflux_api.research_routes import create_research_router

NOW = datetime(2026, 1, 20, 12, tzinfo=UTC)


def article(url: str, title: str, date: str = "20260120T110000Z") -> dict[str, str]:
    return {"url": url, "title": title, "seendate": date, "domain": url.split("/")[2]}


def test_story_group_is_stable_and_preserves_sources_without_location_inference():
    articles = [
        article("https://one.example/story", "TCS announces quarterly results in Mumbai"),
        article("https://two.example/story", "TCS announces quarterly results in Mumbai"),
        article(
            "https://three.example/story",
            "TCS announces quarterly results in Mumbai",
            "20260124T110000Z",
        ),
    ]

    def grouped(rows):
        return {item.id: item for item in intelligence.normalize_events({"articles": rows}, NOW)}

    result = grouped(articles)
    reversed_result = grouped(articles[::-1])
    assert {key: item.cluster_id for key, item in result.items()} == {
        key: item.cluster_id for key, item in reversed_result.items()
    }
    first = next(item for item in result.values() if item.publisher == "one.example")
    later = next(item for item in result.values() if item.publisher == "three.example")
    assert first.cluster_id != later.cluster_id
    assert first.publisher_count == 2
    assert {source.publisher for source in first.cluster_sources} == {"one.example", "two.example"}
    assert first.location_type == "unknown" and first.latitude is None
    assert first.published_at is None and first.occurrence_at is None
    assert first.relationships[0].target_id == "TCS"
    assert first.relationships[0].relationship_type == "mentions"
    assert first.relationships[0].evidence_url == first.source_url


def test_numeric_changes_do_not_merge_distinct_stories():
    items = intelligence.normalize_events(
        {
            "articles": [
                article(
                    "https://one.example/story", "Central bank raises policy rate to 6 percent"
                ),
                article(
                    "https://two.example/story", "Central bank raises policy rate to 7 percent"
                ),
            ]
        },
        NOW,
    )
    assert items[0].cluster_id != items[1].cluster_id


def test_event_detail_and_graph_expose_evidence_and_asset_mention(tmp_path, monkeypatch):
    items = intelligence.normalize_events(
        {
            "articles": [
                article("https://one.example/story", "India VIX rises after policy announcement"),
                article("https://two.example/story", "India VIX rises after policy announcement"),
            ]
        },
        NOW,
    )
    response = {"items": [item.model_dump(mode="json") for item in items], "data_mode": "provider"}
    monkeypatch.setattr("apps.api.geoflux_api.research_routes.get_context", lambda kind: response)
    app = FastAPI()
    app.include_router(
        create_research_router(
            Path("data/demo"), DEFAULT_CONFIG, DEFAULT_COSTS, tmp_path / "runs.sqlite"
        )
    )
    client = TestClient(app)
    detail = client.get(f"/api/v1/events/{items[0].id}").json()["item"]
    assert len(detail["cluster_sources"]) == 2
    graph = client.get(f"/api/v1/events/{items[0].id}/graph").json()
    assert graph["edges"][0]["target_id"] == "INDIAVIX"
    assert graph["edges"][0]["epistemic_status"] == "observed"
    assert "causation" in graph["interpretation"]
