from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from geoflux_research.registry import RegistryConflict, RunRegistry
from geoflux_research.service import (
    DEFAULT_CONFIG,
    DEFAULT_COSTS,
    check_holdout_coverage,
    diagnostic_runs,
    execute_run,
    read_yaml,
    register_holdout,
    require_frozen_config,
)

from apps.api.geoflux_api.research_routes import create_research_router

ROOT = Path(__file__).resolve().parents[3]


def test_historical_strategy_configuration_is_frozen(tmp_path):
    require_frozen_config(DEFAULT_CONFIG)
    modified = tmp_path / "strategy.yaml"
    modified.write_text(DEFAULT_CONFIG.read_text() + "\n# changed\n")
    with pytest.raises(ValueError, match="frozen v1"):
        require_frozen_config(modified)


def test_registry_holdout_is_one_use(tmp_path):
    registry = RunRegistry(tmp_path / "registry.sqlite")
    registry.register("competition", "fingerprint")
    registry.register("competition", "fingerprint")
    with pytest.raises(RegistryConflict):
        registry.consume("competition", "other")
    registry.consume("competition", "fingerprint")
    with pytest.raises(RegistryConflict):
        registry.consume("competition", "fingerprint")
    with pytest.raises(RegistryConflict):
        registry.register("competition", "new")


def test_synthetic_cannot_register_holdout(tmp_path):
    with pytest.raises(ValueError, match="historical"):
        register_holdout(ROOT / "data/demo", DEFAULT_CONFIG, DEFAULT_COSTS, tmp_path / "r.sqlite")
    with pytest.raises(ValueError, match="historical"):
        execute_run(ROOT / "data/demo", "holdout", registry_path=tmp_path / "r.sqlite")


def test_holdout_preflight_rejects_empty_period():
    with pytest.raises(ValueError, match="No sessions"):
        check_holdout_coverage(ROOT / "data/demo", read_yaml(DEFAULT_CONFIG), DEFAULT_COSTS)


def test_synthetic_validation_diagnostics_are_labelled(tmp_path):
    rows = diagnostic_runs(
        ROOT / "data/demo", "validation", "ablation", registry_path=tmp_path / "runs.sqlite"
    )
    assert len(rows) == 6
    assert all(row["data_mode"] == "synthetic" for row in rows)
    with pytest.raises(ValueError, match="final holdout"):
        diagnostic_runs(ROOT / "data/demo", "holdout", "ablation")


def test_research_api_persists_simulation_and_receipt(tmp_path, monkeypatch):
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.delenv("GEOFLUX_CONTEXT_PROVIDERS", raising=False)
    app = FastAPI()
    app.include_router(
        create_research_router(
            ROOT / "data/demo", DEFAULT_CONFIG, DEFAULT_COSTS, tmp_path / "runs.sqlite"
        )
    )
    client = TestClient(app)
    assert client.get("/api/v1/backtests").json() == {"items": []}
    assert client.get("/api/v1/decision/latest").json()["available"] is False
    assert client.post("/api/v1/backtests", json={"split": "holdout"}).status_code == 422
    response = client.post("/api/v1/backtests", json={"split": "full"})
    assert response.status_code == 200
    run = response.json()
    assert run["data_mode"] == "synthetic"
    assert run["manifest"]["data_mode"] == "synthetic"
    assert client.get("/api/v1/backtests").json()["items"][0]["run_id"] == run["run_id"]
    assert client.get(f"/api/v1/backtests/{run['run_id']}/metrics").status_code == 200
    assert client.get(f"/api/v1/backtests/{run['run_id']}/trades?limit=1").json()["total"] == len(
        run["trades"]
    )
    assert client.get("/api/v1/decision/latest").json()["available"] is True
    assert client.get("/api/v1/backtests/absent").status_code == 404
    assert client.get("/api/v1/assets?q=TCS").json()["items"][0]["id"] == "TCS"
    assert client.get("/api/v1/events").json()["data_mode"] == "not_connected"
    assert client.get("/api/v1/market/tcs?limit=1").json()["data_mode"] == "synthetic"
    analytics = client.get("/api/v1/analytics/tcs").json()
    assert analytics["data_mode"] == "synthetic"
    assert len(analytics["indicators"]) == 6
    assert len(analytics["correlations"]) == 3
    assert all(row["samples"] > 0 for row in analytics["seasonality"])
