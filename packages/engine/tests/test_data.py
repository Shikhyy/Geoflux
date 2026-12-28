from __future__ import annotations

from pathlib import Path

from geoflux_engine.data import validate_dataset
from geoflux_engine.models import ValidationReport

ROOT = Path(__file__).resolve().parents[3]


def test_demo_fixture_is_valid_but_explicitly_synthetic():
    report = validate_dataset(ROOT / "data" / "demo", minimum_sessions=504)
    assert report.ok
    assert report.data_mode == "synthetic"
    assert any("SYNTHETIC DATA" in warning for warning in report.warnings)


def test_unofficial_research_data_validates_without_becoming_competition_ready(tmp_path):
    import json

    root = _copy_fixture(tmp_path)
    path = root / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(
        {
            "data_mode": "research",
            "symbol": "TCS",
            "exchange": "NSE",
            "provider": "Yahoo Finance, unofficial",
            "price_adjustment_basis": "as_reported_by_yahoo_unadjusted",
            "volume_adjustment_basis": "as_reported_by_yahoo",
            "dividend_treatment": "separate_cash",
            "benchmark_series": "NIFTY_50_PRICE_INDEX",
            "volatility_series": "INDIA_VIX",
            "retrieved_at_utc": "2026-12-28T00:00:00+00:00",
        }
    )
    path.write_text(json.dumps(manifest))
    report = validate_dataset(root, minimum_sessions=100)
    assert report.ok
    assert report.data_mode == "research"
    assert report.instrument_coverage["nifty_50_price_index_rows"] > 0
    assert not report.ready_for_ps


def test_competition_readiness_requires_rights_and_submission_permission():
    base = {
        "data_mode": "historical",
        "rows": 756,
        "coverage_start": "2021-01-01",
        "coverage_end": "2025-12-31",
        "valid_sessions": 756,
        "rights_status": "official_authorized",
        "competition_submission_permitted": True,
    }
    assert ValidationReport(**base).ready_for_ps
    assert not ValidationReport(**{**base, "competition_submission_permitted": False}).ready_for_ps
    assert not ValidationReport(**{**base, "rights_status": "personal_research_only"}).ready_for_ps


def _copy_fixture(tmp_path):
    import shutil

    shutil.copytree(ROOT / "data" / "demo", tmp_path / "data")
    return tmp_path / "data"


def _rehash(root, filename):
    import hashlib
    import json

    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["files"][filename] = hashlib.sha256((root / filename).read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest))


def test_modified_file_fails_checksum(tmp_path):
    root = _copy_fixture(tmp_path)
    with (root / "prices.csv").open("a") as file:
        file.write("\n")
    report = validate_dataset(root)
    assert not report.ok
    assert any(issue.code == "CHECKSUM_MISMATCH" for issue in report.issues)


def test_nonfinite_and_missing_sessions_rejected(tmp_path):
    import pandas as pd

    root = _copy_fixture(tmp_path)
    prices = pd.read_csv(root / "prices.csv")
    prices.loc[4, "close"] = float("inf")
    prices.to_csv(root / "prices.csv", index=False)
    _rehash(root, "prices.csv")
    vix = pd.read_csv(root / "india_vix.csv").drop(index=4)
    vix.to_csv(root / "india_vix.csv", index=False)
    _rehash(root, "india_vix.csv")
    codes = {issue.code for issue in validate_dataset(root).issues}
    assert {"INVALID_NUMBER", "MISSING_SESSION"} <= codes


def test_unsorted_and_wrong_identity_rejected(tmp_path):
    import json

    import pandas as pd

    root = _copy_fixture(tmp_path)
    prices = pd.read_csv(root / "prices.csv").iloc[::-1]
    prices.to_csv(root / "prices.csv", index=False)
    _rehash(root, "prices.csv")
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["data_mode"] = "historical"
    manifest_path.write_text(json.dumps(manifest))
    report = validate_dataset(root)
    assert not report.ready_for_ps
    assert {"UNSORTED_DATE", "MANIFEST_MISMATCH"} <= {i.code for i in report.issues}
