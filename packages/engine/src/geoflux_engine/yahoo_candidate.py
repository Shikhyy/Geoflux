"""Quarantined Yahoo Finance acquisition helpers for local research only.

Yahoo Finance data is never upgraded to competition-authorized data here. Raw
DataFrames returned by yfinance are retained as provider-response CSV snapshots;
they are not the original HTTP wire payloads.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

YAHOO_SYMBOLS = {
    "tcs": ("TCS.NS", "TCS_EQUITY_CANDIDATE"),
    "nifty_price_index": ("^NSEI", "NIFTY_50_PRICE_INDEX_CANDIDATE"),
    "india_vix": ("^INDIAVIX", "INDIA_VIX_CANDIDATE"),
}
YAHOO_SOURCE = "https://finance.yahoo.com/"
YAHOO_TERMS = "https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html"
REQUEST_PARAMS: dict[str, Any] = {
    "interval": "1d",
    "auto_adjust": False,
    "actions": True,
    "group_by": "column",
    "repair": False,
    "progress": False,
    "threads": False,
    "keepna": True,
    "multi_level_index": False,
    "timeout": 20,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def exchange_date(index: Any) -> str:
    stamp = pd.Timestamp(index)
    if stamp.tzinfo is not None:
        stamp = stamp.tz_convert("Asia/Kolkata")
    return str(stamp.date().isoformat())


def _flatten_yahoo_columns(frame: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Select the requested ticker from either Yahoo MultiIndex column ordering."""
    result = frame.copy()
    if isinstance(result.columns, pd.MultiIndex):
        matches: list[pd.DataFrame] = []
        for level in range(result.columns.nlevels):
            values = result.columns.get_level_values(level).astype(str)
            if symbol in set(values):
                selected = result.xs(symbol, axis=1, level=level, drop_level=True)
                if isinstance(selected.columns, pd.MultiIndex):
                    selected.columns = [
                        next((str(item) for item in col if str(item) not in {symbol, ""}), "")
                        for col in selected.columns
                    ]
                matches.append(selected)
        if not matches:
            raise ValueError(f"Yahoo response has no MultiIndex columns for {symbol}")
        result = matches[0]
    result.columns = [str(column).strip() for column in result.columns]
    if result.columns.duplicated().any():
        raise ValueError(f"Yahoo response has duplicate columns for {symbol}")
    return result


def normalize_history(
    frame: pd.DataFrame, symbol: str, instrument: str, *, strict: bool = True
) -> pd.DataFrame:
    """Preserve unadjusted OHLC, adjusted close, volume, dividends and splits."""
    if frame is None or frame.empty:
        raise ValueError(f"Yahoo returned no observations for {symbol}")
    selected = _flatten_yahoo_columns(frame, symbol)
    selected.index = pd.Index([exchange_date(value) for value in selected.index], name="date")
    if selected.index.has_duplicates and strict:
        raise ValueError(f"Yahoo returned duplicate sessions for {symbol}")
    selected = selected.sort_index()
    available = {column.casefold(): column for column in selected.columns}
    required = ["open", "high", "low", "close"]
    missing = [column for column in required if column not in available]
    if missing:
        raise ValueError(f"Yahoo {symbol} response lacks columns: {', '.join(missing)}")

    def column(name: str, default: float = 0.0) -> pd.Series:
        found = available.get(name.casefold())
        if found is None:
            return pd.Series(default, index=selected.index, dtype="float64")
        return pd.to_numeric(selected[found], errors="coerce")

    output = pd.DataFrame(index=selected.index)
    for name in required:
        output[name] = column(name)
    output["adjusted_close"] = column("adj close", float("nan"))
    output["volume"] = column("volume", float("nan"))
    output["dividends"] = column("dividends", float("nan"))
    output["stock_splits"] = column("stock splits", float("nan"))
    numeric = output.to_numpy(dtype="float64")
    invalid_ohlc = ~np.isfinite(numeric[:, :4]).all(axis=1) | (numeric[:, :4] <= 0).any(axis=1)
    if invalid_ohlc.any() and strict:
        raise ValueError(f"Yahoo {symbol} includes missing or non-positive raw OHLC")
    invalid_volume = ~np.isfinite(numeric[:, 5]) | (numeric[:, 5] < 0)
    if instrument == "tcs":
        invalid_volume |= numeric[:, 5] == 0
    if invalid_volume.any() and strict:
        raise ValueError(f"Yahoo {symbol} includes missing or negative volume")
    fractional_volume = ~np.isclose(numeric[:, 5], np.round(numeric[:, 5]), rtol=0, atol=1e-8)
    if fractional_volume.any() and strict:
        raise ValueError(f"Yahoo {symbol} volume must be whole shares")
    adjusted = numeric[:, 4]
    if (np.isinf(adjusted).any() or ((~np.isnan(adjusted)) & (adjusted <= 0)).any()) and strict:
        raise ValueError(f"Yahoo {symbol} includes malformed adjusted close")
    invalid_actions = ~np.isfinite(numeric[:, 6:]).all(axis=1) | (numeric[:, 6:] < 0).any(axis=1)
    if instrument == "tcs" and invalid_actions.any() and strict:
        raise ValueError(f"Yahoo {symbol} did not provide complete action fields")
    if instrument != "tcs":
        output[["dividends", "stock_splits"]] = 0.0
    output.insert(0, "instrument", instrument)
    return output.reset_index()


def _download_with_retries(
    downloader: Callable[..., pd.DataFrame],
    symbol: str,
    start: str,
    end: str,
    attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> pd.DataFrame:
    error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = downloader(symbol, start=start, end=end, **REQUEST_PARAMS)
            if response is None or response.empty:
                raise ValueError(f"Yahoo returned an empty response for {symbol}")
            return response
        except Exception as exc:  # Provider exceptions vary by yfinance/requests version.
            error = exc
            message = str(exc).casefold()
            blocked = any(
                phrase in message
                for phrase in (
                    "429",
                    "401",
                    "403",
                    "rate limit",
                    "too many requests",
                    "forbidden",
                    "unauthorized",
                )
            )
            empty = "empty response" in message
            if attempt + 1 < attempts and not blocked and not empty:
                sleep(min(2**attempt, 8))
            else:
                break
    raise RuntimeError(f"Yahoo download failed for {symbol} after {attempt + 1} attempts: {error}")


def classify_provider_error(error: Exception) -> str:
    """Return an actionable category without hiding the provider's actual message."""
    message = str(error).casefold()
    if (
        "nodename nor servname" in message
        or "name resolution" in message
        or "getaddrinfo" in message
    ):
        return "dns_failure"
    if "certificate" in message or "tls" in message or "ssl" in message:
        return "tls_or_certificate_failure"
    if "429" in message or "rate limit" in message or "too many requests" in message:
        return "rate_limited"
    if "401" in message or "403" in message or "forbidden" in message or "unauthorized" in message:
        return "access_denied"
    if "timeout" in message or "timed out" in message:
        return "network_timeout"
    if "empty response" in message or "no observations" in message:
        return "empty_provider_response"
    return "provider_or_validation_failure"


def download_candidate(
    output: Path,
    *,
    downloader: Callable[..., pd.DataFrame] | None = None,
    today: date | None = None,
    smoke: bool = False,
    attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Download a local research candidate, never an authorized competition set."""
    if output.exists():
        raise ValueError(f"Candidate output directory already exists: {output}")
    if downloader is None:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise RuntimeError(
                "Install the optional provider with pip install -e '.[yahoo]'"
            ) from exc
        downloader = yf.download
        version = str(yf.__version__)
    else:
        version = "mocked-test-provider"
    cutoff = today or datetime.now(ZoneInfo("Asia/Kolkata")).date()
    start = (cutoff - timedelta(days=14)).isoformat() if smoke else "2020-07-01"
    end = cutoff.isoformat()  # yfinance end is exclusive; never request today's partial candle.
    output.mkdir(parents=True)
    raw_dir = output / "raw"
    raw_dir.mkdir()
    manifest: dict[str, Any] = {
        "workflow": "RESEARCH ONLY — NOT AUTHORIZED FOR SUBMISSION",
        "provider": "Yahoo Finance via yfinance",
        "yfinance_version": version,
        "rights_status": "unverified",
        "competition_submission_permitted": False,
        "authorized_historical": False,
        "research_only": True,
        "acquisition_kind": "live_smoke" if smoke else "historical_candidate",
        "requested_start": start,
        "requested_end_exclusive": end,
        "exchange_timezone": "Asia/Kolkata",
        "acquired_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "acquisition_status": "in_progress",
        "request_parameters": {"start": start, "end": end, **REQUEST_PARAMS},
        "instruments": {},
        "limitations": [
            "Yahoo observations are candidate data and do not establish exchange authorization.",
            "NIFTY 50 Yahoo ticker is a price index, not the required NIFTY 50 TRI.",
            "Yahoo action rows are unverified and may not cover all corporate actions.",
            "Raw files preserve yfinance-returned DataFrames as CSV, not original HTTP wire bytes.",
        ],
    }
    manifest_path = output / "acquisition_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    download_failures: list[dict[str, str]] = []
    for key, (symbol, series) in YAHOO_SYMBOLS.items():
        try:
            response = _download_with_retries(downloader, symbol, start, end, attempts, sleep)
            retrieved_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
            raw_path = raw_dir / f"{key}_{symbol.replace('^', '').replace('.', '_')}_yfinance.csv"
            response.to_csv(raw_path, index=True, index_label="Date")
            normalized = normalize_history(response, symbol, key, strict=False)
            if (normalized.date < start).any() or (normalized.date >= end).any():
                raise ValueError(f"Yahoo {symbol} returned observations outside requested bounds")
            normalized_path = output / f"{key}.csv"
            normalized.to_csv(normalized_path, index=False, float_format="%.10g")
        except Exception as exc:
            failure = {
                "instrument": key,
                "ticker": symbol,
                "category": classify_provider_error(exc),
                "error": str(exc),
            }
            download_failures.append(failure)
            manifest["download_failures"] = download_failures
            manifest["acquisition_status"] = "partial"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            continue
        info = {
            "provider": "Yahoo Finance via yfinance",
            "original_ticker": symbol,
            "series": series,
            "source_url": f"{YAHOO_SOURCE}quote/{symbol}",
            "terms_url": YAHOO_TERMS,
            "interval": "1d",
            "currency": "INR",
            "first_observation": normalized.date.iloc[0],
            "last_observation": normalized.date.iloc[-1],
            "rows": int(len(normalized)),
            "returned_columns": [str(column) for column in response.columns],
            "important_missing_values": {
                column: int(normalized[column].isna().sum())
                for column in ("open", "high", "low", "close", "volume")
            },
            "duplicate_sessions": int(normalized.date.duplicated().sum()),
            "invalid_price_observation_dates": normalized.loc[
                ~np.isfinite(normalized[["open", "high", "low", "close", "volume"]]).all(axis=1)
                | (normalized[["open", "high", "low", "close"]] <= 0).any(axis=1)
                | (normalized.volume < 0)
                | ((key == "tcs") & (normalized.volume == 0))
                | ~np.isclose(normalized.volume, np.round(normalized.volume), rtol=0, atol=1e-8),
                "date",
            ].tolist(),
            "invalid_action_observation_dates": normalized.loc[
                ~np.isfinite(normalized[["dividends", "stock_splits"]]).all(axis=1)
                | (normalized[["dividends", "stock_splits"]] < 0).any(axis=1),
                "date",
            ].tolist(),
            "raw_file": str(raw_path.relative_to(output)),
            "raw_sha256": sha256(raw_path),
            "normalized_file": normalized_path.name,
            "normalized_sha256": sha256(normalized_path),
            "rights_status": "unverified",
            "competition_submission_permitted": False,
            "known_limitations": list(manifest["limitations"]),
            "retrieved_at_utc": retrieved_at,
        }
        manifest["instruments"][key] = info
        if key == "tcs":
            action_fields_complete = bool(
                normalized[["dividends", "stock_splits"]].notna().all(axis=None)
            )
            actions = normalized.loc[
                normalized[["dividends", "stock_splits"]].notna().all(axis=1)
                & ((normalized.dividends != 0) | (normalized.stock_splits != 0)),
                ["date", "dividends", "stock_splits"],
            ].copy()
            action_path = output / "tcs_actions_candidate.csv"
            actions.to_csv(action_path, index=False, float_format="%.10g")
            manifest["instruments"][key]["action_rows"] = int(len(actions))
            manifest["instruments"][key]["action_fields_complete"] = action_fields_complete
            manifest["instruments"][key]["action_file"] = action_path.name
            manifest["instruments"][key]["action_sha256"] = sha256(action_path)
            manifest["instruments"][key]["action_reconciliation"] = "unresolved"
            manifest["instruments"][key]["empty_actions_is_not_absence_evidence"] = (
                len(actions) == 0
            )
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    manifest["acquisition_status"] = "partial" if download_failures else "complete"
    manifest["candidate_validation_status"] = (
        "failed"
        if download_failures
        or any(
            item.get("duplicate_sessions", 0)
            or item.get("invalid_price_observation_dates")
            or item.get("invalid_action_observation_dates")
            for item in manifest["instruments"].values()
        )
        else "passed"
    )
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
