from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.geoflux_api import main

ROOT = Path(__file__).resolve().parents[3]


def test_health_and_data_status_expose_honest_unavailable_states(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "no-market-data")
    client = TestClient(main.app)
    assert client.get("/health").json()["status"] == "ok"
    status = client.get("/api/v1/data/status").json()
    assert status["data_mode"] == "not_connected"
    assert status["instrument_coverage"]["nifty_50_tri_rows"] == 0
    assert status["session_calendar_status"] == "unavailable"
    assert status["corporate_action_reconciliation_status"] == "unavailable"
    assert status["competition_submission_permitted"] is False
    assert status["dataset_fingerprint"] is None


def test_synthetic_data_status_never_reports_competition_readiness(monkeypatch):
    monkeypatch.setattr(main, "DATA_DIR", ROOT / "data" / "demo")
    status = TestClient(main.app).get("/api/v1/data/status").json()
    assert status["data_mode"] == "synthetic"
    assert status["available"] is True
    assert status["ready_for_ps"] is False
    assert status["source_reliability_status"] == "unverified"
    assert status["corporate_action_reconciliation_status"] == "unverified"
