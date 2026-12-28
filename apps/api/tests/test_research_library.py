import json

from apps.api.geoflux_api import research_library as library


def test_all_synthetic_snapshots_are_labeled(monkeypatch):
    monkeypatch.setenv("GEOFLUX_CONTEXT_FIXTURE", "1")
    for kind in library.VALUE_TYPES:
        response = library.get_library(kind)
        assert response["data_mode"] == "synthetic"
        assert response["source_status"] == "loaded"
        assert response["items"][0]["quality_status"] == "synthetic"
        assert response["items"][0]["values"]


def test_unconfigured_and_invalid_data_do_not_return_observations(monkeypatch, tmp_path):
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.delenv("GEOFLUX_RESEARCH_DIR", raising=False)
    assert library.get_library("calendar")["source_status"] == "not_configured"
    monkeypatch.setenv("GEOFLUX_RESEARCH_DIR", str(tmp_path))
    assert library.get_library("calendar")["source_status"] == "file_unavailable"
    (tmp_path / "calendar.json").write_text('{"data_mode":"user_supplied","items":[{}]}')
    response = library.get_library("calendar")
    assert response["source_status"] == "invalid_data"
    assert response["items"] == []


def test_local_data_checks_typed_values_and_timestamps(monkeypatch, tmp_path):
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.setenv("GEOFLUX_RESEARCH_DIR", str(tmp_path))
    item = {
        "id": "local-1",
        "title": "Local bond",
        "source_id": "user-source",
        "source_url": "https://example.org/source",
        "observed_at": "2025-01-01T12:00:00+05:30",
        "ingested_at": "2025-01-02T00:00:00Z",
        "frequency": "daily",
        "values": {
            "issuer": "Example",
            "maturity": "2030-01-01",
            "yield_pct": 5.2,
            "currency": "INR",
            "instrument": "bond",
        },
    }
    path = tmp_path / "bonds.json"
    path.write_text(json.dumps({"data_mode": "user_supplied", "items": [item]}))
    result = library.get_library("bonds")
    assert result["data_mode"] == "user_supplied"
    assert result["items"][0]["observed_at"] == "2025-01-01T06:30:00Z"
    item["values"]["yield_pct"] = "NaN"
    path.write_text(json.dumps({"data_mode": "user_supplied", "items": [item]}))
    assert library.get_library("bonds")["source_status"] == "invalid_data"


def test_duplicate_ids_and_synthetic_mislabel_are_rejected(monkeypatch, tmp_path):
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.setenv("GEOFLUX_RESEARCH_DIR", str(tmp_path))
    source = library.ROOT / "data" / "research_fixture" / "currency.json"
    snapshot = json.loads(source.read_text())
    snapshot["data_mode"] = "user_supplied"
    path = tmp_path / "currency.json"
    path.write_text(json.dumps(snapshot))
    assert library.get_library("currency")["source_status"] == "invalid_data"
    snapshot["items"][0]["quality_status"] = "provisional"
    snapshot["items"].append(snapshot["items"][0].copy())
    path.write_text(json.dumps(snapshot))
    assert library.get_library("currency")["source_status"] == "invalid_data"
