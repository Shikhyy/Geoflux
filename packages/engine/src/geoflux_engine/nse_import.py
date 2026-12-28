"""Import operator-supplied NSE exports without fetching or filling observations."""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .data import validate_dataset

TCS_ISIN = "INE467B01029"


def fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_export(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(members) != 1:
                raise ValueError(f"{path.name}: expected exactly one CSV in archive")
            with archive.open(members[0]) as stream:
                frame = pd.read_csv(stream, dtype=str, keep_default_na=False)
    else:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame.columns = frame.columns.str.strip().str.lstrip("\ufeff")
    if frame.columns.duplicated().any():
        raise ValueError(f"{path.name}: duplicate columns")
    return frame


def session_date(value: str) -> str:
    value = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d-%b-%Y", "%d-%B-%Y"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"Unsupported date: {value!r}")


def numbers(frame: pd.DataFrame, columns: list[str]) -> None:
    for column in columns:
        values = pd.to_numeric(frame[column], errors="coerce")
        if (~np.isfinite(values) | (values < 0)).any():
            raise ValueError(f"Invalid numeric values in {column}")
        frame[column] = values


def prices_from_export(path: Path) -> pd.DataFrame:
    frame = read_export(path)
    schemas = [
        {
            "TradDt": "date",
            "TckrSymb": "symbol",
            "SctySrs": "series",
            "ISIN": "isin",
            "Src": "source",
            "Sgmt": "segment",
            "OpnPric": "open",
            "HghPric": "high",
            "LwPric": "low",
            "ClsPric": "close",
            "TtlTradgVol": "volume",
        },
        {
            "TIMESTAMP": "date",
            "SYMBOL": "symbol",
            "SERIES": "series",
            "ISIN": "isin",
            "OPEN": "open",
            "HIGH": "high",
            "LOW": "low",
            "CLOSE": "close",
            "TTL_TRD_QNTY": "volume",
        },
    ]
    schemas.append(
        {
            ("TOTTRDQTY" if key == "TTL_TRD_QNTY" else key): value
            for key, value in schemas[1].items()
        }
    )
    schema = next((s for s in schemas if set(s).issubset(frame.columns)), None)
    if schema is None:
        raise ValueError(f"{path.name}: unsupported NSE bhavcopy columns")
    frame = frame.rename(columns=schema)
    frame = frame[(frame.symbol.str.strip() == "TCS") & (frame.series.str.strip() == "EQ")].copy()
    if frame.empty or not frame["isin"].eq(TCS_ISIN).all():
        raise ValueError(f"{path.name}: missing or unexpected TCS EQ ISIN")
    if "source" in frame and not frame.source.eq("NSE").all():
        raise ValueError(f"{path.name}: unexpected exchange")
    if "segment" in frame and not frame.segment.eq("CM").all():
        raise ValueError(f"{path.name}: unexpected segment")
    frame["date"] = frame.date.map(session_date)
    columns = ["date", "open", "high", "low", "close", "volume"]
    frame = frame[columns].copy()
    numbers(frame, columns[1:])
    return frame


def series_from_export(path: Path, kind: str) -> pd.DataFrame:
    frame = read_export(path)
    if kind == "tri":
        # Nifty Indices CSV has appeared with both display-label spellings.
        index_name_column = next(
            (name for name in ("IndexName", "Index Name") if name in frame.columns), None
        )
        required = {"Date", "Total Returns Index"}
        if not required.issubset(frame.columns) or index_name_column is None:
            raise ValueError("TRI requires Date, Total Returns Index and IndexName")
        if not frame[index_name_column].str.strip().eq("NIFTY 50").all():
            raise ValueError("Expected NIFTY 50 Total Returns Index")
        value, target = "Total Returns Index", "tri_close"
    elif kind == "vix":
        if not {"Date", "Close"}.issubset(frame.columns):
            raise ValueError("India VIX requires Date and Close")
        if "Index Name" in frame and not frame["Index Name"].str.strip().eq("INDIA VIX").all():
            raise ValueError("Unexpected VIX index name")
        value, target = "Close", "close"
    else:
        raise ValueError("Unknown series")
    result = frame[["Date", value]].rename(columns={"Date": "date", value: target}).copy()
    result["date"] = result.date.map(session_date)
    numbers(result, [target])
    return result


def ordered(frame: pd.DataFrame, key: str) -> pd.DataFrame:
    if frame[key].duplicated().any():
        raise ValueError(f"Duplicate {key} values")
    return frame.sort_values(key).reset_index(drop=True)


def adjust_prices(
    prices: pd.DataFrame, actions: pd.DataFrame, dividends: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Express raw prices, volume and cash dividends on the final session share basis."""
    prices = ordered(prices.copy(), "date")
    actions = ordered(actions.copy(), "ex_date")
    dividends = ordered(dividends.copy(), "ex_date")
    sessions = set(prices.date)
    if not set(actions.ex_date).issubset(sessions) or not set(dividends.ex_date).issubset(sessions):
        raise ValueError("Corporate actions and dividends must fall on supplied sessions")
    if not actions.action_type.isin(["split", "bonus"]).all():
        raise ValueError("Only split and bonus share ratios can be adjusted automatically")
    numbers(actions, ["ratio"])
    numbers(dividends, ["cash_per_share"])
    if (actions.ratio <= 0).any() or not dividends.currency.eq("INR").all():
        raise ValueError("Invalid ratio or dividend currency")
    for frame in (actions, dividends):
        if frame.source_ref.str.strip().eq("").any():
            raise ValueError("Corporate actions and dividends require source references")

    # An action on an ex-date is assumed effective at that session's open.
    def future_ratio(day: str) -> float:
        return float(actions.loc[actions.ex_date > day, "ratio"].prod())

    factors = prices.date.map(future_ratio)
    if not np.isfinite(factors).all() or (factors <= 0).any():
        raise ValueError("Invalid cumulative adjustment factor")
    for column in ["open", "high", "low", "close"]:
        prices[column] = prices[column] / factors
    volume = prices.volume * factors
    if not np.isfinite(volume).all() or not np.allclose(
        volume, np.round(volume), rtol=0, atol=1e-6
    ):
        raise ValueError("Adjusted volume is not a whole number of shares")
    prices["volume"] = np.round(volume).astype("int64")
    dividends["cash_per_adjusted_share"] = dividends.cash_per_share / dividends.ex_date.map(
        future_ratio
    )
    return prices, dividends[["ex_date", "cash_per_adjusted_share", "currency", "source_ref"]]


def import_history(inputs: dict[str, Any], metadata_path: Path, output: Path) -> dict[str, Any]:
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if (
        metadata.get("data_mode") != "historical"
        or metadata.get("authorized_historical") is not True
    ):
        raise ValueError("Operator must explicitly attest authorized historical inputs")
    if metadata.get("corporate_actions_complete") is not True:
        raise ValueError("Operator must attest complete split, bonus and dividend coverage")
    if metadata.get("corporate_actions_reconciled") is not True or not metadata.get(
        "corporate_action_reconciliation_evidence"
    ):
        raise ValueError(
            "Corporate actions must be reconciled against independent evidence; record "
            "corporate_actions_reconciled=true and corporate_action_reconciliation_evidence"
        )
    rights_status = metadata.get("rights_status")
    if rights_status not in {
        "official_authorized",
        "licensed_private",
        "personal_research_only",
        "commercial_permission_required",
        "unknown",
        "blocked",
    }:
        raise ValueError("Metadata must record an explicit rights_status")
    source_metadata = metadata.get("sources", {})
    yahoo_source_groups = [
        group
        for group, entry in source_metadata.items()
        if "yahoo" in str(entry.get("source_url", "")).casefold()
        or "yfinance" in str(entry.get("provider", "")).casefold()
    ]
    if yahoo_source_groups and not (
        rights_status == "licensed_private"
        and metadata.get("competition_submission_permitted") is True
        and metadata.get("competition_permission_evidence")
    ):
        raise ValueError(
            "Yahoo candidate files affect "
            f"{', '.join(sorted(yahoo_source_groups))}; rights_status must be licensed_private, "
            "competition_submission_permitted must be true, and competition_permission_evidence "
            "must reference written provider permission. Obtain that permission or supply an "
            "independently authorized NSE/Nifty source."
        )
    if metadata.get("dividend_basis") != "ex_date_post_action_raw_share":
        raise ValueError("Dividend basis must be ex_date_post_action_raw_share")
    sources = metadata.get("sources", {})
    groups = [
        "prices",
        "benchmark",
        "vix",
        "sessions",
        "actions",
        "dividends",
        "corporate_evidence",
    ]
    for group in groups:
        entry = sources.get(group, {})
        for key in ("source_url", "retrieved_at_utc", "license_or_terms_url", "series"):
            if not entry.get(key):
                raise ValueError(f"Missing {group} provenance field {key}")
        stamp = datetime.fromisoformat(entry["retrieved_at_utc"].replace("Z", "+00:00"))
        offset = stamp.utcoffset()
        if offset is None or offset.total_seconds() != 0:
            raise ValueError(f"{group}: retrieval timestamp must be UTC")
    expected = {"prices": "TCS_NSE_EQ", "benchmark": "NIFTY_50_TRI", "vix": "INDIA_VIX"}
    for group, series in expected.items():
        if sources[group]["series"] != series:
            raise ValueError(f"Incorrect {group} series identity")
    if output.exists():
        raise ValueError("Output directory must not already exist")
    output.mkdir(parents=True)
    raw = output / "raw"
    raw.mkdir()
    inventory = []
    try:
        paths: dict[str, list[Path]] = {}
        for group in groups:
            originals = (
                inputs[group] if group in {"prices", "corporate_evidence"} else [inputs[group]]
            )
            if not originals:
                raise ValueError(f"At least one {group} input is required")
            paths[group] = []
            for index, original in enumerate(originals):
                original = Path(original)
                name = f"{group}_{index:05d}_{original.name}"
                dest = raw / name
                shutil.copyfile(original, dest)
                paths[group].append(dest)
                inventory.append(
                    {
                        **sources[group],
                        "group": group,
                        "original_name": original.name,
                        "stored_as": name,
                        "sha256": fingerprint(dest),
                    }
                )
        (raw / "operator_metadata.json").write_bytes(metadata_path.read_bytes())
        inventory.append(
            {
                "stored_as": "operator_metadata.json",
                "sha256": fingerprint(raw / "operator_metadata.json"),
            }
        )
        (output / "raw_provenance.json").write_text(json.dumps(inventory, indent=2) + "\n")
        prices = ordered(pd.concat([prices_from_export(p) for p in paths["prices"]]), "date")
        benchmark = ordered(series_from_export(paths["benchmark"][0], "tri"), "date")
        vix = ordered(series_from_export(paths["vix"][0], "vix"), "date")
        calendar = read_export(paths["sessions"][0])
        calendar = ordered(calendar[["date"]].assign(date=calendar.date.map(session_date)), "date")
        actions = read_export(paths["actions"][0])[
            ["ex_date", "action_type", "ratio", "source_ref"]
        ]
        dividends = read_export(paths["dividends"][0])[
            ["ex_date", "cash_per_share", "currency", "source_ref"]
        ]
        for frame in (actions, dividends):
            frame["ex_date"] = frame.ex_date.map(session_date)
        prices, dividends = adjust_prices(prices, actions, dividends)
        expected_dates = set(calendar.date)
        if not expected_dates or any(
            set(f.date) != expected_dates for f in (prices, benchmark, vix)
        ):
            raise ValueError("All three series must exactly match the independent session calendar")
        for name, frame in [
            ("prices.csv", prices),
            ("benchmark.csv", benchmark),
            ("india_vix.csv", vix),
            ("sessions.csv", calendar),
            ("dividends.csv", dividends),
            ("corporate_actions.csv", actions),
        ]:
            frame.to_csv(output / name, index=False)
        names = [
            "prices.csv",
            "benchmark.csv",
            "india_vix.csv",
            "sessions.csv",
            "dividends.csv",
            "corporate_actions.csv",
        ]
        manifest = {
            "data_mode": "historical",
            "symbol": "TCS",
            "exchange": "NSE",
            "currency": "INR",
            "timezone": "Asia/Kolkata",
            "frequency": "1d",
            "benchmark_series": "NIFTY_50_TRI",
            "volatility_series": "INDIA_VIX",
            "provider": "Operator-supplied NSE/Nifty exports",
            "rights_status": rights_status,
            "source_reliability_status": metadata.get(
                "source_reliability_status", "operator_attested_authorized_sources"
            ),
            "corporate_action_reconciliation_status": "verified",
            "corporate_action_reconciliation_evidence": metadata[
                "corporate_action_reconciliation_evidence"
            ],
            "cost_evidence_status": metadata.get("cost_evidence_status", "not_attached"),
            "competition_submission_permitted": metadata.get("competition_submission_permitted")
            is True,
            "retrieved_at_utc": max(sources[g]["retrieved_at_utc"] for g in groups),
            "license_or_terms_url": sources["prices"]["license_or_terms_url"],
            "session_calendar_source": sources["sessions"]["source_url"],
            "price_adjustment_basis": "split_bonus_adjusted_ohlc",
            "volume_adjustment_basis": "split_bonus_adjusted_shares",
            "dividend_treatment": "separate_cash",
            "corporate_actions_treatment": "already_adjusted",
            "coverage_start": prices.date.min(),
            "coverage_end": prices.date.max(),
            "raw_provenance_sha256": fingerprint(output / "raw_provenance.json"),
            "files": {name: fingerprint(output / name) for name in names},
        }
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        report = validate_dataset(output).to_dict()
    except (ValueError, KeyError, OSError, pd.errors.ParserError, zipfile.BadZipFile) as exc:
        report = {"ok": False, "ready_for_ps": False, "data_mode": "historical", "error": str(exc)}
        (output / "manifest.json").unlink(missing_ok=True)
    (output / "validation_report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
