"""Offline tests for private candidate ingestion; all values are synthetic."""

import hashlib
import json
from datetime import date

import pytest

from scripts import download_tej_tcs as tej


def sample(**overrides):
    return {
        "date": "2024-01-03",
        "symbol": "TCS",
        "series": "EQ",
        "isin": tej.ISIN,
        "open": 10,
        "high": 12,
        "low": 9,
        "close": 11,
        "volume": 100,
        **overrides,
    }


def test_month_windows_include_leap_day():
    assert list(tej.month_windows(date(2024, 1, 31), date(2024, 3, 2))) == [
        (date(2024, 1, 31), date(2024, 1, 31)),
        (date(2024, 2, 1), date(2024, 2, 29)),
        (date(2024, 3, 1), date(2024, 3, 2)),
    ]
    with pytest.raises(ValueError):
        list(tej.month_windows(date(2024, 2, 1), date(2024, 1, 1)))


@pytest.mark.parametrize(
    "changes",
    [
        {"isin": "OTHER"},
        {"series": "BE"},
        {"symbol": "OTHER"},
        {"volume": 1.5},
        {"close": float("nan")},
        {"low": 11},
        {"date": "2024-02-01"},
    ],
)
def test_candidate_rejects_invalid_rows(changes):
    with pytest.raises(ValueError):
        tej.normalize({"data": [sample(**changes)]}, date(2024, 1, 1), date(2024, 1, 31))


def test_candidate_rejects_duplicate_sessions():
    with pytest.raises(ValueError, match="Duplicate"):
        tej.normalize({"data": [sample(), sample()]}, date(2024, 1, 1), date(2024, 1, 31))


def test_candidate_preserves_raw_bytes_and_marks_unverified(tmp_path, monkeypatch):
    body = json.dumps({"data": [sample()]}).encode()
    monkeypatch.setattr(tej, "fetch", lambda _: body)
    out = tmp_path / "candidate"
    tej.download(date(2024, 1, 1), date(2024, 1, 31), out)
    manifest = json.loads((out / "candidate_manifest.json").read_text())
    assert manifest["status"] == "downloaded_unverified"
    assert not manifest["official_authorized"]
    raw = out / manifest["responses"][0]["file"]
    assert raw.read_bytes() == body
    assert manifest["responses"][0]["sha256"] == hashlib.sha256(body).hexdigest()
    with pytest.raises(FileExistsError):
        tej.download(date(2024, 1, 1), date(2024, 1, 31), out)


def test_invalid_payload_retains_incomplete_provenance(tmp_path, monkeypatch):
    monkeypatch.setattr(tej, "fetch", lambda _: b'{"data": [null]}')
    out = tmp_path / "candidate"
    with pytest.raises(ValueError):
        tej.download(date(2024, 1, 1), date(2024, 1, 31), out)
    manifest = json.loads((out / "candidate_manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert len(manifest["responses"]) == 1
    assert not (out / "TCS_TejHQ_CANDIDATE.csv").exists()
