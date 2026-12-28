from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .models import ValidationIssue, ValidationReport

REQUIRED_FILES = {
    "prices.csv": ["date", "open", "high", "low", "close", "volume"],
    "benchmark.csv": ["date", "tri_close"],
    "india_vix.csv": ["date", "close"],
}
MANIFEST_FIELDS = (
    "data_mode",
    "symbol",
    "exchange",
    "currency",
    "timezone",
    "provider",
    "retrieved_at_utc",
    "license_or_terms_url",
    "price_adjustment_basis",
    "volume_adjustment_basis",
    "dividend_treatment",
    "coverage_start",
    "coverage_end",
    "frequency",
    "files",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(path: Path, required: list[str]) -> tuple[pd.DataFrame | None, list[ValidationIssue]]:
    if not path.exists():
        return None, [ValidationIssue("MISSING_FILE", f"Required file not found: {path.name}")]
    try:
        frame = pd.read_csv(path)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        return None, [ValidationIssue("CSV_READ_ERROR", f"Could not read {path.name}: {exc}")]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        return None, [
            ValidationIssue("MISSING_COLUMN", f"{path.name} is missing columns: {missing}")
        ]
    return frame, []


def _manifest(root: Path) -> tuple[dict[str, Any], list[ValidationIssue]]:
    path = root / "manifest.json"
    if not path.exists():
        return {"data_mode": "unverified"}, [
            ValidationIssue("MISSING_MANIFEST", "manifest.json is required")
        ]
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"data_mode": "unverified"}, [ValidationIssue("INVALID_MANIFEST", str(exc))]
    if not isinstance(manifest, dict):
        return {"data_mode": "unverified"}, [
            ValidationIssue("INVALID_MANIFEST", "manifest.json must be an object")
        ]
    issues = []
    for key in MANIFEST_FIELDS:
        if not manifest.get(key):
            issues.append(
                ValidationIssue("MISSING_MANIFEST_FIELD", f"Missing manifest field: {key}")
            )
    mode = manifest.get("data_mode")
    if mode not in ("historical", "research", "synthetic"):
        issues.append(
            ValidationIssue(
                "INVALID_DATA_MODE", "data_mode must be historical, research, or synthetic"
            )
        )
    expected = {"currency": "INR", "timezone": "Asia/Kolkata", "frequency": "1d"}
    if mode == "historical":
        expected.update(
            symbol="TCS",
            exchange="NSE",
            benchmark_series="NIFTY_50_TRI",
            volatility_series="INDIA_VIX",
        )
        if manifest.get("rights_status") not in {
            "official_authorized",
            "licensed_private",
            "personal_research_only",
            "commercial_permission_required",
            "unknown",
            "blocked",
        }:
            issues.append(
                ValidationIssue("RIGHTS_STATUS", "Historical rights_status is missing or invalid")
            )
    elif mode == "research":
        expected.update(symbol="TCS", exchange="NSE")
        if manifest.get("benchmark_series") != "NIFTY_50_PRICE_INDEX":
            issues.append(
                ValidationIssue(
                    "BENCHMARK_IDENTITY",
                    "Research benchmark must identify its NIFTY 50 price-index series explicitly",
                )
            )
        if manifest.get("volatility_series") != "INDIA_VIX":
            issues.append(
                ValidationIssue(
                    "VIX_IDENTITY", "Research volatility series must identify India VIX"
                )
            )
        try:
            stamp = datetime.fromisoformat(
                str(manifest.get("retrieved_at_utc", "")).replace("Z", "+00:00")
            )
            offset = stamp.utcoffset()
            if offset is None or offset.total_seconds() != 0:
                raise ValueError("timestamp must be UTC")
        except ValueError:
            issues.append(
                ValidationIssue(
                    "INVALID_TIMESTAMP", "retrieved_at_utc must be an ISO UTC timestamp"
                )
            )
    for key, value in expected.items():
        if manifest.get(key) != value:
            issues.append(ValidationIssue("MANIFEST_MISMATCH", f"{key} must be {value}"))
    basis = manifest.get("price_adjustment_basis")
    if mode == "research" and basis != "as_reported_by_yahoo_unadjusted":
        issues.append(
            ValidationIssue(
                "PRICE_BASIS",
                "Research Yahoo prices must be labelled as-reported and unadjusted",
            )
        )
    elif mode != "research" and basis not in (
        "split_bonus_adjusted_ohlc",
        "synthetic_consistent_share_basis_no_corporate_actions",
    ):
        issues.append(
            ValidationIssue("PRICE_BASIS", "Use split/bonus-adjusted OHLC excluding dividends")
        )
    if mode == "historical" and basis != "split_bonus_adjusted_ohlc":
        issues.append(
            ValidationIssue("PRICE_BASIS", "Historical OHLC must use split_bonus_adjusted_ohlc")
        )
    if (
        mode == "historical"
        and manifest.get("volume_adjustment_basis") != "split_bonus_adjusted_shares"
    ):
        issues.append(
            ValidationIssue(
                "VOLUME_BASIS", "Historical volume must use split_bonus_adjusted_shares"
            )
        )
    if mode == "historical" and not manifest.get("session_calendar_source"):
        issues.append(
            ValidationIssue(
                "CALENDAR_PROVENANCE", "Historical data requires session_calendar_source"
            )
        )
    if mode == "historical" and not (root / "sessions.csv").exists():
        issues.append(
            ValidationIssue(
                "MISSING_CALENDAR", "Historical data requires an authorized sessions.csv calendar"
            )
        )
    if mode == "historical":
        inventory_path = root / "raw_provenance.json"
        try:
            if not inventory_path.is_file() or manifest.get("raw_provenance_sha256") != _sha256(
                inventory_path
            ):
                raise ValueError("Missing or changed raw provenance inventory")
            inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
            if not isinstance(inventory, list) or not inventory:
                raise ValueError("Raw provenance inventory must be a nonempty list")
            for entry in inventory:
                name = entry["stored_as"]
                if Path(name).name != name or not (root / "raw" / name).is_file():
                    raise ValueError("Missing raw input")
                if _sha256(root / "raw" / name) != entry["sha256"]:
                    raise ValueError(f"Raw input checksum mismatch: {name}")
        except (ValueError, OSError, KeyError, TypeError) as exc:
            issues.append(ValidationIssue("RAW_PROVENANCE", str(exc)))
    files = manifest.get("files")
    if not isinstance(files, dict):
        issues.append(
            ValidationIssue("INVALID_CHECKSUMS", "files must map filenames to SHA-256 hashes")
        )
    else:
        expected_files = set(REQUIRED_FILES)
        for optional in ("dividends.csv", "corporate_actions.csv", "sessions.csv"):
            if (root / optional).exists():
                expected_files.add(optional)
        for filename in sorted(expected_files):
            file_path = root / filename
            if not file_path.exists() or files.get(filename) != _sha256(file_path):
                issues.append(
                    ValidationIssue(
                        "CHECKSUM_MISMATCH", f"Missing or incorrect SHA-256: {filename}"
                    )
                )
    return manifest, issues


def load_market_data(data_dir: str | Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    root = Path(data_dir)
    report = validate_dataset(root)
    if not report.ok:
        raise ValueError(
            "Input data contract failed: " + "; ".join(i.message for i in report.issues)
        )
    manifest, _ = _manifest(root)
    prices = pd.read_csv(root / "prices.csv", parse_dates=["date"])
    benchmark = pd.read_csv(root / "benchmark.csv", parse_dates=["date"])
    vix = pd.read_csv(root / "india_vix.csv", parse_dates=["date"]).rename(
        columns={"close": "india_vix_close"}
    )
    merged = prices.merge(
        benchmark[["date", "tri_close"]], on="date", how="left", validate="one_to_one"
    )
    merged = merged.merge(
        vix[["date", "india_vix_close"]], on="date", how="left", validate="one_to_one"
    )
    dividends_path = root / "dividends.csv"
    if dividends_path.exists():
        dividends = pd.read_csv(dividends_path, parse_dates=["ex_date"]).rename(
            columns={"ex_date": "date"}
        )
        merged = merged.merge(
            dividends[["date", "cash_per_adjusted_share"]],
            on="date",
            how="left",
            validate="one_to_one",
        )
        merged["cash_per_adjusted_share"] = merged["cash_per_adjusted_share"].fillna(0.0)
    else:
        merged["cash_per_adjusted_share"] = 0.0
    merged.attrs["dividends_available"] = dividends_path.exists()
    merged.attrs["data_mode"] = manifest["data_mode"]
    return merged, manifest


def validate_dataset(data_dir: str | Path, minimum_sessions: int = 504) -> ValidationReport:
    root = Path(data_dir)
    manifest, issues = _manifest(root)
    warnings: list[str] = []
    if (
        manifest.get("data_mode") == "historical"
        and manifest.get("competition_submission_permitted") is not True
    ):
        warnings.append(
            "Competition submission rights are not attested. Historical data may be used "
            "only within its recorded terms."
        )
    frames: dict[str, pd.DataFrame] = {}
    for filename, columns in REQUIRED_FILES.items():
        frame, errors = _read_csv(root / filename, columns)
        issues.extend(errors)
        if frame is None:
            continue
        frames[filename] = frame
        raw_dates = frame["date"].astype(str)
        dates = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="coerce")
        invalid = dates.isna() | ~raw_dates.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
        if invalid.any():
            issues.append(
                ValidationIssue(
                    "INVALID_DATE", f"{filename} has invalid ISO dates", int(invalid.sum())
                )
            )
        if dates.duplicated().any():
            issues.append(
                ValidationIssue(
                    "DUPLICATE_DATE",
                    f"{filename} contains duplicate dates",
                    int(dates.duplicated().sum()),
                )
            )
        if not dates.is_monotonic_increasing:
            issues.append(
                ValidationIssue("UNSORTED_DATE", f"{filename} must be ordered by session date")
            )
        for column in columns[1:]:
            values = pd.to_numeric(frame[column], errors="coerce")
            invalid_values = ~np.isfinite(values) | (
                values < 0 if column == "volume" else values <= 0
            )
            if column == "volume":
                invalid_values |= values.mod(1).ne(0)
            if invalid_values.any():
                issues.append(
                    ValidationIssue(
                        "INVALID_NUMBER", f"{filename}: invalid {column}", int(invalid_values.sum())
                    )
                )
            frame[column] = values
        frame["date"] = dates
    prices = frames.get("prices.csv")
    mode = str(manifest.get("data_mode", "unverified"))
    if prices is None:
        return ValidationReport(mode, 0, None, None, 0, minimum_sessions, issues, warnings)
    invalid_ohlc = (
        (prices["low"] > prices[["open", "close"]].min(axis=1))
        | (prices["high"] < prices[["open", "close"]].max(axis=1))
        | (prices["low"] > prices["high"])
    )
    if invalid_ohlc.any():
        issues.append(
            ValidationIssue(
                "INVALID_OHLC",
                "prices.csv has inconsistent OHLC relationships",
                int(invalid_ohlc.sum()),
            )
        )
    valid_dates = prices["date"].dropna()
    jumps = prices["close"].pct_change(fill_method=None).abs() > 0.30
    if jumps.any():
        warnings.append(
            f"{int(jumps.sum())} large adjusted close changes require corporate-action review."
        )
    sessions = int(valid_dates.nunique())
    start = valid_dates.min().date().isoformat() if sessions else None
    end = valid_dates.max().date().isoformat() if sessions else None
    if start != manifest.get("coverage_start") or end != manifest.get("coverage_end"):
        issues.append(
            ValidationIssue("COVERAGE_MISMATCH", "Manifest coverage must match price dates")
        )
    for filename in ("benchmark.csv", "india_vix.csv"):
        if filename in frames:
            missing = set(valid_dates) - set(frames[filename]["date"].dropna())
            if missing:
                issues.append(
                    ValidationIssue(
                        "MISSING_SESSION",
                        f"{filename} lacks {len(missing)} TCS sessions",
                        len(missing),
                        sorted(d.date().isoformat() for d in missing)[:20],
                    )
                )
    calendar_path = root / "sessions.csv"
    if calendar_path.exists():
        calendar, errors = _read_csv(calendar_path, ["date"])
        issues.extend(errors)
        if calendar is not None:
            raw = calendar["date"].astype(str)
            dates = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce")
            if (
                dates.isna().any()
                or dates.duplicated().any()
                or not dates.is_monotonic_increasing
                or not raw.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all()
            ):
                issues.append(
                    ValidationIssue(
                        "INVALID_CALENDAR", "sessions.csv must have unique ordered ISO dates"
                    )
                )
            missing = set(dates.dropna()) - set(valid_dates)
            extra = set(valid_dates) - set(dates.dropna())
            if missing or extra:
                issues.append(
                    ValidationIssue(
                        "CALENDAR_MISMATCH",
                        f"Price sessions differ from calendar: "
                        f"{len(missing)} missing, {len(extra)} extra",
                        len(missing) + len(extra),
                    )
                )
    actions_path = root / "corporate_actions.csv"
    if mode == "historical" and not actions_path.exists():
        issues.append(
            ValidationIssue("MISSING_ACTIONS", "Historical data requires corporate_actions.csv")
        )
    if actions_path.exists():
        actions, errors = _read_csv(actions_path, ["ex_date", "action_type", "ratio", "source_ref"])
        issues.extend(errors)
        if actions is not None:
            dates = pd.to_datetime(actions["ex_date"], format="%Y-%m-%d", errors="coerce")
            ratios = pd.to_numeric(actions["ratio"], errors="coerce")
            invalid = (
                dates.isna()
                | ~dates.isin(valid_dates)
                | ~np.isfinite(ratios)
                | (ratios <= 0)
                | ~actions["action_type"].isin(["split", "bonus"])
                | actions["source_ref"].isna()
            )
            if invalid.any() or dates.duplicated().any():
                issues.append(
                    ValidationIssue(
                        "INVALID_CORPORATE_ACTION",
                        "Invalid, duplicate, or unaligned corporate action",
                    )
                )
        if manifest.get("corporate_actions_treatment") != "already_adjusted":
            issues.append(
                ValidationIssue(
                    "CORPORATE_ACTION_BASIS",
                    "Corporate actions must already be reflected in OHLC and volume",
                )
            )
    action_reconciliation = str(
        manifest.get("corporate_action_reconciliation_status", "unverified")
    )
    if mode == "historical" and action_reconciliation != "verified":
        issues.append(
            ValidationIssue(
                "ACTION_RECONCILIATION",
                "Historical corporate actions are not reconciled against independent evidence",
            )
        )
    dividends_path = root / "dividends.csv"
    if not dividends_path.exists() and manifest.get("dividend_treatment") == "separate_cash":
        issues.append(ValidationIssue("MISSING_DIVIDENDS", "separate_cash requires dividends.csv"))
    if dividends_path.exists():
        dividends, errors = _read_csv(dividends_path, ["ex_date", "cash_per_adjusted_share"])
        issues.extend(errors)
        if dividends is not None:
            dates = pd.to_datetime(dividends["ex_date"], format="%Y-%m-%d", errors="coerce")
            amounts = pd.to_numeric(dividends["cash_per_adjusted_share"], errors="coerce")
            invalid = (
                dates.isna() | ~dates.isin(valid_dates) | ~np.isfinite(amounts) | (amounts < 0)
            )
            if invalid.any() or dates.duplicated().any():
                issues.append(
                    ValidationIssue("INVALID_DIVIDENDS", "Invalid or duplicate dividend rows")
                )
            if mode == "historical" and (
                "currency" not in dividends
                or "source_ref" not in dividends
                or not dividends["currency"].eq("INR").all()
                or dividends["source_ref"].isna().any()
            ):
                issues.append(
                    ValidationIssue(
                        "DIVIDEND_PROVENANCE",
                        "Historical dividends require INR currency and source_ref",
                    )
                )
            if manifest.get("dividend_treatment") not in (
                "separate_cash",
                "synthetic_ex_date_accrual_rows",
            ):
                issues.append(
                    ValidationIssue(
                        "DIVIDEND_BASIS", "Separate dividends require separate_cash treatment"
                    )
                )
    if sessions < minimum_sessions + 252:
        warnings.append(
            f"Only {sessions} daily rows; {minimum_sessions} evaluated sessions "
            "plus 252 warm-up sessions are needed for PS readiness."
        )
    if mode == "synthetic":
        warnings.append(
            "SYNTHETIC DATA: plumbing/demo only; not valid evidence of market strategy performance."
        )
    if not dividends_path.exists():
        warnings.append("No dividends.csv; TCS buy-and-hold cannot be verified as total return.")
    calendar_codes = {"INVALID_CALENDAR", "CALENDAR_MISMATCH", "MISSING_CALENDAR"}
    calendar_status = (
        "missing"
        if not calendar_path.exists()
        else "failed"
        if any(issue.code in calendar_codes for issue in issues)
        else "validated"
    )
    benchmark_series = str(manifest.get("benchmark_series", "NIFTY_50_TRI"))
    benchmark_key = (
        "nifty_50_price_index_rows"
        if benchmark_series == "NIFTY_50_PRICE_INDEX"
        else "nifty_50_tri_rows"
    )
    instrument_coverage = {
        "tcs": {"rows": int(len(prices)), "first": start, "last": end},
        benchmark_key: int(len(frames.get("benchmark.csv", []))),
        "benchmark_series": benchmark_series,
        "india_vix_rows": int(len(frames.get("india_vix.csv", []))),
        "session_calendar_rows": (
            int(len(pd.read_csv(calendar_path))) if calendar_path.exists() else 0
        ),
    }
    return ValidationReport(
        mode,
        len(prices),
        start,
        end,
        sessions,
        minimum_sessions,
        issues,
        warnings,
        rights_status=manifest.get("rights_status"),
        competition_submission_permitted=manifest.get("competition_submission_permitted") is True,
        instrument_coverage=instrument_coverage,
        source_reliability_status=str(manifest.get("source_reliability_status", "unverified")),
        corporate_action_reconciliation_status=action_reconciliation,
        session_calendar_status=calendar_status,
        cost_evidence_status=str(manifest.get("cost_evidence_status", "not_attached")),
        dataset_fingerprint=manifest.get("raw_provenance_sha256"),
        source_retrieved_at_utc=manifest.get("retrieved_at_utc"),
    )
