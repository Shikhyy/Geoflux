from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from geoflux_engine.data import load_market_data
from geoflux_research.service import DEFAULT_CONFIG, DEFAULT_COSTS, execute_run

from apps.api.geoflux_api.quant_lab import (
    covariance_and_frontier,
    market_making_quote_sim,
    monte_carlo_bootstrap,
    spread_pairs_monitor,
    walk_forward_pre_holdout,
)
from apps.api.geoflux_api.research_routes import create_research_router

ROOT = Path(__file__).resolve().parents[3]
DEMO_DIR = ROOT / "data" / "demo"


def test_monte_carlo_bootstrap_deterministic_and_bounded():
    trades = [
        {"net_pnl": 1200.0},
        {"net_pnl": -800.0},
        {"net_pnl": 1500.0},
        {"net_pnl": -500.0},
        {"net_pnl": 900.0},
    ]
    first = monte_carlo_bootstrap(trades, 1_000_000.0, iterations=200, seed=42)
    second = monte_carlo_bootstrap(trades, 1_000_000.0, iterations=200, seed=42)
    assert first["available"] is True
    assert first == second
    p = first["terminal_equity_percentiles"]
    assert p["p05"] <= p["p25"] <= p["p50"] <= p["p75"] <= p["p95"]
    assert monte_carlo_bootstrap([{"net_pnl": 100.0}], 1_000_000.0)["available"] is False


def test_covariance_frontier_long_only_weights():
    data, _ = load_market_data(DEMO_DIR)
    res = covariance_and_frontier(data, points=11)
    assert res["available"] is True
    assert -1.0 <= res["correlation"] <= 1.0
    assert len(res["frontier"]) >= 1
    for pt in res["frontier"]:
        weights = pt["weights"]
        assert all(w >= 0.0 for w in weights.values())
        assert abs(sum(weights.values()) - 1.0) < 1e-3


def test_spread_monitor_and_market_making_sim():
    data, _ = load_market_data(DEMO_DIR)
    spread = spread_pairs_monitor(data, window=60)
    assert spread["available"] is True
    assert len(spread["series"]) > 0
    mm = market_making_quote_sim(data, gamma=0.1, max_inventory=3, horizon=40)
    assert mm["available"] is True
    assert mm["simulation_only"] is True
    assert abs(mm["final_inventory_shares"]) <= 3


def test_walk_forward_excludes_holdout_in_historical_mode():
    data, manifest = load_market_data(DEMO_DIR)
    wf = walk_forward_pre_holdout(
        data, DEFAULT_CONFIG, DEFAULT_COSTS, data_mode=str(manifest["data_mode"])
    )
    assert wf["available"] is True
    assert len(wf["windows"]) >= 1


def test_quant_lab_routes_end_to_end(tmp_path):
    registry = tmp_path / "registry.sqlite"
    run = execute_run(DEMO_DIR, "full", DEFAULT_CONFIG, DEFAULT_COSTS, registry)
    app = FastAPI()
    app.include_router(create_research_router(DEMO_DIR, DEFAULT_CONFIG, DEFAULT_COSTS, registry))
    client = TestClient(app)

    overview = client.get("/api/v1/quant-lab/overview?gamma=0.2&max_inventory=4")
    assert overview.status_code == 200
    body = overview.json()
    assert body["available"] is True
    assert body["competition_core_isolated"] is True
    assert body["market_making"]["parameters"]["gamma"] == 0.2

    mc = client.get(f"/api/v1/quant-lab/monte-carlo/{run['run_id']}?iterations=150")
    assert mc.status_code == 200
    assert mc.json()["run_id"] == run["run_id"]
