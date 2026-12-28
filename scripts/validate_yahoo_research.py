"""Validate Yahoo candidate files and optionally smoke-test factors; never backtest."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

# Keep this repository script runnable from a clean checkout before the engine
# has been installed editable. Subprocess smoke tests use the same entry point.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "engine" / "src"))

from geoflux_engine.factors import calculate_factors  # noqa: E402
from geoflux_engine.nse_import import ordered, series_from_export, session_date  # noqa: E402


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_candidate(path: Path, label: str, errors: list[str]) -> pd.DataFrame:
    if not path.is_file():
        errors.append(f"Missing {label} normalized file: {path.name}")
        return pd.DataFrame()
    frame = pd.read_csv(path, dtype={"date": str})
    if "date" not in frame:
        errors.append(f"{label} is missing date")
        return pd.DataFrame()
    if frame.date.duplicated().any():
        errors.append(f"{label} has duplicate dates")
    if not frame.date.is_monotonic_increasing:
        errors.append(f"{label} dates are not ordered")
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--tri", type=Path)
    parser.add_argument("--sessions", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--config", type=Path, default=Path("config/strategy.yaml"))
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    output = (args.out or candidate / "research_validation").resolve()
    if not output.is_relative_to(candidate):
        parser.error("Research output must remain inside the ignored candidate directory")
    if output.exists():
        parser.error(f"Output already exists: {output}")

    manifest_path = candidate / "acquisition_manifest.json"
    if not manifest_path.is_file():
        parser.error("Candidate acquisition_manifest.json is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("research_only") is not True or manifest.get("rights_status") != "unverified":
        parser.error("Candidate must retain research_only=true and rights_status=unverified")
    if manifest.get("competition_submission_permitted") is not False:
        parser.error("Candidate competition permission must remain false")

    errors: list[str] = []
    instrument_meta = manifest.get("instruments", {})
    files_verified: dict[str, bool] = {}
    for key in ("tcs", "nifty_price_index", "india_vix"):
        info = instrument_meta.get(key)
        if not isinstance(info, dict):
            errors.append(f"Missing instrument manifest entry: {key}")
            continue
        for file_key, hash_key in (
            ("raw_file", "raw_sha256"),
            ("normalized_file", "normalized_sha256"),
        ):
            relative = info.get(file_key)
            source = (candidate / str(relative)).resolve()
            if not source.is_relative_to(candidate) or not source.is_file():
                errors.append(f"Missing or unsafe {key} file: {relative}")
                files_verified[str(relative)] = False
                continue
            valid = digest(source) == info.get(hash_key)
            files_verified[str(relative)] = valid
            if not valid:
                errors.append(f"SHA-256 mismatch: {relative}")
        if key == "tcs" and info.get("action_file"):
            relative = str(info["action_file"])
            action_path = (candidate / relative).resolve()
            valid = action_path.is_relative_to(candidate) and action_path.is_file()
            if valid:
                valid = digest(action_path) == info.get("action_sha256")
            files_verified[relative] = bool(valid)
            if not valid:
                errors.append(f"Missing or mismatched TCS action file: {relative}")

    prices = _read_candidate(candidate / "tcs.csv", "TCS Yahoo", errors)
    vix = _read_candidate(candidate / "india_vix.csv", "India VIX Yahoo", errors)
    tri = pd.DataFrame()
    sessions = pd.DataFrame()
    if args.tri:
        tri = ordered(series_from_export(args.tri, "tri"), "date")
    else:
        errors.append("Official NIFTY 50 TRI is unavailable; supply --tri with the official CSV")
    if args.sessions:
        session_file = pd.read_csv(args.sessions, dtype=str, keep_default_na=False)
        if "date" not in session_file:
            errors.append("Independent sessions file has no date column")
        else:
            sessions = ordered(pd.DataFrame({"date": session_file.date.map(session_date)}), "date")
    else:
        errors.append("Independent NSE session calendar is unavailable; supply --sessions")
    if bool(args.tri) != bool(args.sessions):
        errors.append("Supply both --tri and --sessions, or neither")

    expected = set(sessions.date) if not sessions.empty else set()

    def series_status(
        frame: pd.DataFrame, columns: tuple[str, ...], *, require_traded_volume: bool = False
    ) -> dict[str, Any]:
        if frame.empty or "date" not in frame:
            return {"rows": int(len(frame)), "available": False}
        valid_dates = set(frame.date)
        item: dict[str, Any] = {
            "rows": int(len(frame)),
            "first": str(frame.date.min()),
            "last": str(frame.date.max()),
            "duplicate_dates": int(frame.date.duplicated().sum()),
            "missing_sessions": sorted(expected - valid_dates) if expected else None,
            "unexpected_dates": sorted(valid_dates - expected) if expected else None,
            "weekend_dates": [str(day) for day in frame.date if pd.Timestamp(day).day_of_week >= 5],
        }
        if set(columns).issubset(frame.columns):
            numbers = frame[list(columns)].apply(pd.to_numeric, errors="coerce")
            values = numbers.to_numpy(dtype=float)
            valid = np.isfinite(values).all(axis=1)
            if columns == ("tri_close",):
                valid &= values[:, 0] > 0
            else:
                valid &= (values[:, :4] > 0).all(axis=1)
                valid &= values[:, 4] > 0 if require_traded_volume else values[:, 4] >= 0
                valid &= np.isclose(values[:, 4], np.round(values[:, 4]), rtol=0, atol=1e-8)
            item["invalid_numeric_dates"] = frame.loc[~valid, "date"].tolist()
            item["missing_value_counts"] = numbers.isna().sum().astype(int).to_dict()
        else:
            item["invalid_numeric_dates"] = frame.date.tolist()
            item["missing_columns"] = sorted(set(columns) - set(frame.columns))
        item["exact_calendar_match"] = bool(
            expected and valid_dates == expected and len(frame) == len(expected)
        )
        return item

    tcs_status = series_status(
        prices, ("open", "high", "low", "close", "volume"), require_traded_volume=True
    )
    vix_status = series_status(vix, ("open", "high", "low", "close", "volume"))
    tri_status = series_status(tri, ("tri_close",))
    index_path = candidate / "nifty_price_index.csv"
    price_index = (
        pd.read_csv(index_path, dtype={"date": str}) if index_path.is_file() else pd.DataFrame()
    )
    price_index_status = series_status(price_index, ("open", "high", "low", "close", "volume"))
    price_index_status["series_role"] = "price-index cross-check only; never TRI"

    current_day = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    current_session_dates = [
        day
        for frame in (prices, vix)
        if not frame.empty
        for day in frame.date
        if day >= current_day
    ]
    for key in ("tcs", "india_vix"):
        info = instrument_meta.get(key, {})
        if info.get("invalid_price_observation_dates"):
            errors.append(f"Yahoo {key} has invalid price observations")
        if info.get("duplicate_sessions"):
            errors.append(f"Yahoo {key} has duplicate sessions")
    if current_session_dates:
        errors.append("Potentially incomplete current-session observations are present")

    aligned = bool(expected) and all(
        item.get("exact_calendar_match")
        and not item.get("invalid_numeric_dates")
        and not item.get("duplicate_dates")
        for item in (tcs_status, vix_status, tri_status)
    )
    checksums_ok = bool(files_verified) and all(files_verified.values())
    factors_completed = aligned and checksums_ok and not errors and not current_session_dates
    manifest_hashes = {
        key: value.get("normalized_sha256")
        for key, value in instrument_meta.items()
        if isinstance(value, dict)
    }
    report: dict[str, Any] = {
        "status": "RESEARCH ONLY — NOT AUTHORIZED FOR SUBMISSION",
        "competition_ready": False,
        "rights_status": "unverified",
        "competition_submission_permitted": False,
        "provider": manifest.get("provider"),
        "source_reliability_status": "candidate_unverified",
        "acquisition_status": manifest.get("acquisition_status"),
        "candidate_validation_status": manifest.get("candidate_validation_status"),
        "candidate_manifest_sha256": digest(manifest_path),
        "dataset_fingerprint": hashlib.sha256(
            json.dumps(manifest_hashes, sort_keys=True).encode()
        ).hexdigest(),
        "saved_file_checksums_verified": checksums_ok,
        "files_verified": files_verified,
        "validation_errors": errors,
        "inputs": {
            "tri_file": str(args.tri) if args.tri else None,
            "tri_sha256": digest(args.tri) if args.tri else None,
            "sessions_file": str(args.sessions) if args.sessions else None,
            "sessions_sha256": digest(args.sessions) if args.sessions else None,
        },
        "instrument_coverage": {
            "tcs": tcs_status,
            "nifty_50_tri": tri_status,
            "india_vix": vix_status,
            "nifty_price_index": price_index_status,
            "independent_session_rows": int(len(sessions)),
        },
        "session_alignment_passed": aligned,
        "potentially_incomplete_current_dates": current_session_dates,
        "corporate_action_reconciliation": "unresolved; Yahoo actions are candidate evidence only",
        "cost_evidence_status": "not evaluated",
        "holdout_registration_status": "not accessed or changed",
        "performance_metrics_generated": False,
        "backtest_or_holdout_run": False,
    }
    output.mkdir(parents=True)
    if factors_completed:
        factor_input = prices[["date", "open", "high", "low", "close", "volume"]].merge(
            tri[["date", "tri_close"]], on="date", how="inner", validate="one_to_one"
        )
        factor_input = factor_input.merge(
            vix[["date", "close"]].rename(columns={"close": "india_vix_close"}),
            on="date",
            how="inner",
            validate="one_to_one",
        )
        config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
        factors = calculate_factors(factor_input, config)
        factor_path = output / "research_factors.csv"
        factors.to_csv(factor_path, index=False, float_format="%.10g")
        report["factor_smoke"] = {
            "completed": True,
            "rows": len(factors),
            "file": factor_path.name,
            "sha256": digest(factor_path),
            "note": (
                "Frozen factor implementation only; no trades or performance metrics generated."
            ),
        }
    else:
        report["factor_smoke"] = {
            "completed": False,
            "reason": (
                "Provider checksums, numeric values, TRI and exact independent sessions must pass."
            ),
        }
    report_path = output / "research_validation_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": report["status"],
                "report": str(report_path),
                "saved_file_checksums_verified": checksums_ok,
                "session_alignment_passed": aligned,
                "factor_smoke": report["factor_smoke"],
                "validation_errors": errors,
            },
            indent=2,
        )
    )
    if not factors_completed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
