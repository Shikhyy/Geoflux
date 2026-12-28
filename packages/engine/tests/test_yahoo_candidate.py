from __future__ import annotations

import json
import subprocess
import sys
from datetime import date

import pandas as pd
import pytest
from geoflux_engine.yahoo_candidate import (
    REQUEST_PARAMS,
    YAHOO_SYMBOLS,
    download_candidate,
    normalize_history,
)


def response(symbol: str, *, multi: bool = False) -> pd.DataFrame:
    frame = pd.DataFrame(
        {
            "Open": [100.0, 101.0],
            "High": [103.0, 104.0],
            "Low": [99.0, 100.0],
            "Close": [102.0, 103.0],
            "Adj Close": [101.0, 102.0],
            "Volume": [1000, 1100],
            "Dividends": [0.0, 2.0 if symbol == "TCS.NS" else 0.0],
            "Stock Splits": [0.0, 0.0],
        },
        index=pd.DatetimeIndex(["2024-01-02", "2024-01-03"], name="Date"),
    )
    if multi:
        frame.columns = pd.MultiIndex.from_product([frame.columns, [symbol]])
    return frame


def test_symbol_mapping_and_tri_is_not_yahoo_nifty_price_index():
    assert YAHOO_SYMBOLS["tcs"][0] == "TCS.NS"
    assert YAHOO_SYMBOLS["india_vix"][0] == "^INDIAVIX"
    assert YAHOO_SYMBOLS["nifty_price_index"] == ("^NSEI", "NIFTY_50_PRICE_INDEX_CANDIDATE")
    assert YAHOO_SYMBOLS["nifty_price_index"][1] != "NIFTY_50_TRI"


def test_multilevel_response_preserves_raw_ohlc_and_actions():
    normalized = normalize_history(response("TCS.NS", multi=True), "TCS.NS", "tcs")
    assert normalized.loc[0, ["open", "high", "low", "close"]].tolist() == [
        100.0,
        103.0,
        99.0,
        102.0,
    ]
    assert normalized.loc[0, "adjusted_close"] == 101.0
    assert normalized.loc[1, "dividends"] == 2.0
    assert normalized.loc[1, "stock_splits"] == 0.0


def test_timezone_dates_are_normalized_to_exchange_day():
    frame = response("TCS.NS").iloc[:1].copy()
    frame.index = pd.DatetimeIndex(["2024-01-01 19:00:00+00:00"])
    normalized = normalize_history(frame, "TCS.NS", "tcs")
    assert normalized.date.tolist() == ["2024-01-02"]


def test_duplicate_and_empty_provider_dates_rejected():
    frame = response("TCS.NS")
    frame.index = pd.DatetimeIndex(["2024-01-02", "2024-01-02"])
    with pytest.raises(ValueError, match="duplicate"):
        normalize_history(frame, "TCS.NS", "tcs")
    with pytest.raises(ValueError, match="no observations"):
        normalize_history(pd.DataFrame(), "TCS.NS", "tcs")


def test_malformed_infinite_and_fractional_volume_are_rejected():
    frame = response("TCS.NS")
    frame.iloc[0, frame.columns.get_loc("Open")] = float("inf")
    with pytest.raises(ValueError, match="OHLC"):
        normalize_history(frame, "TCS.NS", "tcs")
    frame = response("TCS.NS")
    frame["Volume"] = frame["Volume"].astype(float)
    frame.iloc[0, frame.columns.get_loc("Volume")] = 1.5
    with pytest.raises(ValueError, match="whole shares"):
        normalize_history(frame, "TCS.NS", "tcs")


def test_download_is_sequential_explicit_and_defaults_to_unverified(tmp_path):
    calls = []

    def downloader(symbol, **kwargs):
        calls.append((symbol, kwargs))
        return response(symbol)

    output = tmp_path / "yahoo_candidate"
    manifest = download_candidate(output, downloader=downloader, today=date(2024, 1, 4))
    assert [call[0] for call in calls] == ["TCS.NS", "^NSEI", "^INDIAVIX"]
    assert all(call[1]["start"] == "2020-07-01" for call in calls)
    assert all(call[1]["end"] == "2024-01-04" for call in calls)
    assert all({**REQUEST_PARAMS}.items() <= call[1].items() for call in calls)
    assert manifest["rights_status"] == "unverified"
    assert manifest["acquisition_status"] == "complete"
    assert manifest["competition_submission_permitted"] is False
    assert manifest["instruments"]["tcs"]["action_reconciliation"] == "unresolved"
    assert (output / "raw" / "tcs_TCS_NS_yfinance.csv").exists()
    assert (output / "tcs.csv").exists()
    assert manifest["instruments"]["tcs"]["duplicate_sessions"] == 0
    assert manifest["instruments"]["tcs"]["important_missing_values"]["close"] == 0


def test_retries_are_bounded_and_do_not_silently_return_empty(tmp_path):
    calls = []
    waits = []

    def downloader(symbol, **kwargs):
        calls.append(symbol)
        raise RuntimeError("temporary network failure")

    manifest = download_candidate(
        tmp_path / "candidate",
        downloader=downloader,
        today=date(2024, 1, 4),
        attempts=2,
        sleep=waits.append,
    )
    assert calls == ["TCS.NS", "TCS.NS", "^NSEI", "^NSEI", "^INDIAVIX", "^INDIAVIX"]
    assert waits == [1, 1, 1]
    assert manifest["acquisition_status"] == "partial"
    assert len(manifest["download_failures"]) == 3
    manifest_path = tmp_path / "candidate" / "acquisition_manifest.json"
    failure_manifest = json.loads(manifest_path.read_text())
    assert failure_manifest["acquisition_status"] == "partial"
    assert failure_manifest["rights_status"] == "unverified"


def test_rate_limit_is_not_retried():
    calls = []
    waits = []

    def downloader(symbol, **kwargs):
        calls.append(symbol)
        raise RuntimeError("HTTP 429 Too Many Requests")

    with pytest.raises(RuntimeError, match="after 1 attempts"):
        from geoflux_engine.yahoo_candidate import _download_with_retries

        _download_with_retries(downloader, "TCS.NS", "2024-01-01", "2024-01-10", 2, waits.append)
    assert len(calls) == 1
    assert waits == []


def test_smoke_mode_uses_recent_window_and_is_marked(tmp_path):
    calls = []

    def downloader(symbol, **kwargs):
        calls.append((symbol, kwargs))
        frame = response(symbol)
        frame.index = pd.DatetimeIndex(["2024-01-08", "2024-01-09"])
        return frame

    manifest = download_candidate(
        tmp_path / "smoke", downloader=downloader, today=date(2024, 1, 20), smoke=True
    )
    assert manifest["acquisition_kind"] == "live_smoke"
    assert manifest["requested_start"] == "2024-01-06"
    assert all(call[1]["end"] == "2024-01-20" for call in calls)


def test_invalid_provider_rows_are_preserved_and_do_not_skip_later_symbols(tmp_path):
    calls = []

    def downloader(symbol, **kwargs):
        calls.append(symbol)
        frame = response(symbol)
        if symbol == "^NSEI":
            frame.loc[frame.index[0], "Close"] = float("nan")
        return frame

    manifest = download_candidate(
        tmp_path / "candidate", downloader=downloader, today=date(2024, 1, 4)
    )
    assert calls == ["TCS.NS", "^NSEI", "^INDIAVIX"]
    assert manifest["acquisition_status"] == "complete"
    assert manifest["candidate_validation_status"] == "failed"
    assert manifest["instruments"]["nifty_price_index"]["invalid_price_observation_dates"] == [
        "2024-01-02"
    ]
    assert (tmp_path / "candidate" / "india_vix.csv").is_file()
    assert pd.read_csv(tmp_path / "candidate" / "nifty_price_index.csv").close.isna().sum() == 1


def test_missing_optional_yfinance_reports_install_command(tmp_path, monkeypatch):
    import builtins

    original_import = builtins.__import__

    def no_yfinance(name, *args, **kwargs):
        if name == "yfinance":
            raise ImportError("not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_yfinance)
    with pytest.raises(RuntimeError, match="pip install -e"):
        download_candidate(tmp_path / "not-created")
    assert not (tmp_path / "not-created").exists()


def test_research_validator_smokes_frozen_factors_without_backtesting(tmp_path):
    candidate = tmp_path / "candidate"
    download_candidate(
        candidate,
        downloader=lambda symbol, **kwargs: response(symbol),
        today=date(2024, 1, 4),
    )
    tri = tmp_path / "tri.csv"
    tri.write_text(
        "Index Name,Date,Total Returns Index\n"
        "NIFTY 50,02-Jan-2024,21000\nNIFTY 50,03-Jan-2024,21100\n"
    )
    sessions = tmp_path / "sessions.csv"
    sessions.write_text("date\n2024-01-02\n2024-01-03\n")
    out = candidate / "research_output"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/validate_yahoo_research.py",
            "--candidate",
            str(candidate),
            "--tri",
            str(tri),
            "--sessions",
            str(sessions),
            "--out",
            str(out),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads((out / "research_validation_report.json").read_text())
    assert "RESEARCH ONLY" in result.stdout
    assert report["factor_smoke"]["completed"] is True
    assert report["backtest_or_holdout_run"] is False
    assert report["performance_metrics_generated"] is False
    assert not (out / "report.json").exists()
