from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import subprocess
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import numpy as np
import pandas as pd
import yaml
from geoflux_engine.backtest import run_backtest
from geoflux_engine.costs import (
    load_cost_config,
    load_cost_schedule,
    rates_on_date,
    require_reference_coverage,
)
from geoflux_engine.data import load_market_data, validate_dataset
from geoflux_engine.factors import FACTOR_COLUMNS

from .registry import RunRegistry, utc_now

ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CONFIG = ROOT / "config/strategy.yaml"
DEFAULT_COSTS = ROOT / "config/costs.yaml"
DEFAULT_REGISTRY = Path(os.environ.get("GEOFLUX_REGISTRY", ROOT / "reports/research.sqlite"))
SPLITS = ("development", "validation", "holdout", "full")
FROZEN_STRATEGY_CONFIG_SHA256 = "0920df0ebed4cbd0621c2959ce3bb88ea88469344f1b4457e0a5a82682528285"


def require_frozen_config(path: Path) -> None:
    if sha256(path) != FROZEN_STRATEGY_CONFIG_SHA256:
        raise ValueError(
            "Historical competition runs require the frozen v1.1 strategy configuration"
        )


def read_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a mapping in {path.name}")
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_value(value: Any) -> Any:
    """Convert tabular scalars and missing observations to portable JSON values."""
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, np.generic):
        return json_value(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def split_range(split: str, config: dict[str, Any]) -> tuple[str | None, str | None]:
    settings = config["backtest"]
    if split == "development":
        return None, str(settings["development_end"])
    if split == "validation":
        return str(settings["validation_start"]), str(settings["validation_end"])
    if split == "holdout":
        return str(settings["holdout_start"]), None
    if split == "full":
        return None, None
    raise ValueError("Unknown evaluation split")


def code_fingerprint() -> str:
    digest = hashlib.sha256()
    source = Path(__file__).resolve().parents[1]
    for path in sorted(source.rglob("*.py")):
        digest.update(str(path.relative_to(source)).encode())
        digest.update(bytes.fromhex(sha256(path)))
    return digest.hexdigest()


def git_revision() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def require_committed_core() -> None:
    if not git_revision():
        raise ValueError("Holdout requires a Git commit of the frozen core")
    try:
        changes = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "packages/engine/src", "config"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("Cannot verify the frozen core revision") from exc
    if changes.strip():
        raise ValueError(
            "Commit the frozen core and configuration before registering or running holdout"
        )


def run_fingerprint(data_dir: Path, config_path: Path, costs_path: Path) -> dict[str, Any]:
    names = (
        "prices.csv",
        "benchmark.csv",
        "india_vix.csv",
        "dividends.csv",
        "corporate_actions.csv",
        "sessions.csv",
        "manifest.json",
    )
    inputs = {name: sha256(data_dir / name) for name in names if (data_dir / name).is_file()}
    return {
        "inputs": inputs,
        "git_commit": git_revision(),
        "strategy_sha256": sha256(config_path),
        "costs_sha256": sha256(costs_path),
        "code_sha256": code_fingerprint(),
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }


def _holdout_identity() -> str:
    # A fixed competition identity prevents rerunning the same period with new parameters
    # or a revised dataset under a different fingerprint in this registry.
    return "TCS:NSE:competition-holdout:2024-01-01"


def _fingerprint_digest(fingerprint: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode()).hexdigest()


def check_holdout_coverage(data_dir: Path, config: dict[str, Any], costs_path: Path) -> None:
    dates = pd.read_csv(data_dir / "prices.csv", usecols=["date"], parse_dates=["date"])["date"]
    boundary = pd.Timestamp(config["backtest"]["holdout_start"])
    if int((dates < boundary).sum()) < int(config["backtest"]["warmup_sessions"]):
        raise ValueError("Holdout requires the configured number of prior warm-up sessions")
    if not (dates >= boundary).any():
        raise ValueError("No sessions are available in the final holdout")
    schedule = load_cost_schedule(read_yaml(costs_path))
    if not schedule:
        raise ValueError("Holdout requires an effective-dated cost schedule")
    first = dates[dates >= boundary].min().date().isoformat()
    rates_on_date(first, schedule[0][1], schedule)


def require_executable_share_basis(
    data_dir: Path, start: str | None, end: str | None, warmup: int
) -> None:
    """Adjusted units must equal actual shares throughout the evaluated interval."""
    dates = pd.read_csv(data_dir / "prices.csv", usecols=["date"])["date"]
    candidates = dates[dates >= start] if start else dates.iloc[warmup:]
    if end:
        candidates = candidates[candidates <= end]
    if candidates.empty:
        raise ValueError("No sessions in requested evaluation split")
    actions = pd.read_csv(data_dir / "corporate_actions.csv")
    if not actions.empty and (actions["ex_date"] > str(candidates.min())).any():
        raise ValueError(
            "Adjusted share units differ from tradable shares during evaluation; "
            "use a dataset beginning its evaluated period after the last split/bonus "
            "or implement a separately versioned point-in-time share ledger"
        )


def register_holdout(
    data_dir: Path, config_path: Path, costs_path: Path, registry_path: Path
) -> dict[str, Any]:
    config = read_yaml(config_path)
    if config["backtest"]["holdout_start"] != "2024-01-01":
        raise ValueError("Competition holdout boundary must remain 2024-01-01")
    validation = validate_dataset(data_dir, int(config["backtest"]["minimum_daily_sessions"]))
    if not validation.ready_for_ps:
        raise ValueError("Holdout registration requires validated historical data")
    require_frozen_config(config_path)
    require_committed_core()
    dates = pd.read_csv(data_dir / "prices.csv", usecols=["date"])["date"]
    holdout_dates = dates[dates >= "2024-01-01"]
    if holdout_dates.empty:
        raise ValueError("No sessions are available in the final holdout")
    require_reference_coverage(read_yaml(costs_path), str(holdout_dates.min()), str(dates.max()))
    check_holdout_coverage(data_dir, config, costs_path)
    require_executable_share_basis(
        data_dir, "2024-01-01", None, int(config["backtest"]["warmup_sessions"])
    )
    fingerprint = run_fingerprint(data_dir, config_path, costs_path)
    digest = _fingerprint_digest(fingerprint)
    RunRegistry(registry_path).register(_holdout_identity(), digest)
    return {"fingerprint": digest, "status": "registered", "inputs": fingerprint}


def execute_run(
    data_dir: Path,
    split: str,
    config_path: Path = DEFAULT_CONFIG,
    costs_path: Path = DEFAULT_COSTS,
    registry_path: Path = DEFAULT_REGISTRY,
    *,
    active_factors: list[str] | None = None,
    slippage_bps: float | None = None,
    cost_multiplier: float | None = None,
) -> dict[str, Any]:
    if split not in SPLITS:
        raise ValueError("Unknown evaluation split")
    config = read_yaml(config_path)
    costs_config = read_yaml(costs_path)
    schedule = load_cost_schedule(costs_config) if costs_config.get("schedule") else None
    rates = schedule[0][1].copy() if schedule else load_cost_config(costs_config)
    if slippage_bps is not None:
        if slippage_bps < 0 or not math.isfinite(slippage_bps):
            raise ValueError("Slippage must be finite and non-negative")
        rates["slippage_bps_per_side"] = slippage_bps
        if schedule:
            schedule = [
                (date, {**rate, "slippage_bps_per_side": slippage_bps}) for date, rate in schedule
            ]
    if cost_multiplier is not None:
        if not math.isfinite(cost_multiplier) or cost_multiplier < 1:
            raise ValueError("Cost multiplier must be finite and at least one")

        def stress(rate: dict[str, float]) -> dict[str, float]:
            return {
                key: value
                if key in {"gst_rate", "slippage_bps_per_side"}
                else value * cost_multiplier
                for key, value in rate.items()
            }

        rates = stress(rates)
        if schedule:
            schedule = [(day, stress(rate)) for day, rate in schedule]
    validation = validate_dataset(data_dir, int(config["backtest"]["minimum_daily_sessions"]))
    if not validation.ok:
        raise ValueError(
            "Dataset validation failed: " + "; ".join(i.message for i in validation.issues)
        )
    data, manifest = load_market_data(data_dir)
    mode = str(manifest.get("data_mode", "unverified"))
    if mode not in {"synthetic", "historical", "research"}:
        raise ValueError("Dataset must declare synthetic, research or historical mode")
    if mode == "historical" and not validation.ready_for_ps:
        raise ValueError("Historical dataset is not competition ready")
    if mode == "historical":
        require_frozen_config(config_path)
        start_bound, end_bound = split_range(split, config)
        dates = data["date"]
        evaluated = dates
        if start_bound:
            evaluated = evaluated[evaluated >= pd.Timestamp(start_bound)]
        if end_bound:
            evaluated = evaluated[evaluated <= pd.Timestamp(end_bound)]
        if evaluated.empty:
            raise ValueError("No sessions in requested evaluation split")
        require_reference_coverage(
            costs_config, evaluated.min().date().isoformat(), evaluated.max().date().isoformat()
        )
    if split == "full" and mode != "synthetic":
        raise ValueError("Full historical runs are disabled; choose a chronological split")
    if split == "holdout" and (
        mode != "historical"
        or active_factors is not None
        or slippage_bps is not None
        or cost_multiplier is not None
    ):
        raise ValueError("Holdout requires historical data and the frozen base strategy")
    start, end = split_range(split, config)
    if mode == "historical":
        require_executable_share_basis(
            data_dir, start, end, int(config["backtest"]["warmup_sessions"])
        )
    fingerprint = run_fingerprint(data_dir, config_path, costs_path)
    registry = RunRegistry(registry_path)
    if split == "holdout":
        require_committed_core()
        if start != "2024-01-01":
            raise ValueError("Competition holdout boundary must remain 2024-01-01")
        check_holdout_coverage(data_dir, config, costs_path)
        registry.consume(_holdout_identity(), _fingerprint_digest(fingerprint))
    result = run_backtest(
        data,
        config,
        rates,
        data_mode=mode,
        split=split,
        active_factors=active_factors,
        eval_start=start,
        eval_end=end,
        cost_schedule=schedule,
    )
    created = utc_now()
    run_id = str(uuid4())
    payload = cast(dict[str, Any], json_value(result.to_dict()))
    run_manifest = {
        "run_id": run_id,
        "created_at_utc": created,
        "split": split,
        "data_mode": mode,
        "fingerprint": fingerprint,
        "source_manifest": manifest,
        "dataset_validation": validation.to_dict(),
        "cost_source": costs_config.get("source", {}),
        "cost_rates": rates,
        "cost_multiplier": cost_multiplier,
        "cost_schedule": costs_config.get("schedule"),
        "active_factors": active_factors or FACTOR_COLUMNS,
        "run_kind": "ablation"
        if active_factors is not None
        else (
            "cost_stress"
            if cost_multiplier is not None
            else "slippage"
            if slippage_bps is not None
            else "base"
        ),
        "holdout_status": "consumed" if split == "holdout" else "not_run_by_this_command",
    }
    payload.update(
        run_id=run_id, created_at_utc=created, split=split, manifest=json_value(run_manifest)
    )
    registry.save(run_id, created, payload)
    return payload


def diagnostic_runs(
    data_dir: Path,
    split: str,
    kind: str,
    config_path: Path = DEFAULT_CONFIG,
    costs_path: Path = DEFAULT_COSTS,
    registry_path: Path = DEFAULT_REGISTRY,
) -> list[dict[str, Any]]:
    if split not in {"development", "validation", "full"}:
        raise ValueError("Diagnostics cannot run on the final holdout")
    variants: list[tuple[str, list[str] | None, float | None]]
    if kind == "ablation":
        variants = [("full_five", None, None)] + [
            (f"without_{name}", [other for other in FACTOR_COLUMNS if other != name], None)
            for name in FACTOR_COLUMNS
        ]
    elif kind == "slippage":
        settings = read_yaml(costs_path).get("sensitivity", {})
        bps_values = [5.0, *settings.get("slippage_bps_per_side", [10.0, 20.0])]
        variants = [(f"{bps:g}_bps", None, float(bps)) for bps in bps_values]
    else:
        raise ValueError("Unknown diagnostic")
    output = []
    for name, factors, bps in variants:
        result = execute_run(
            data_dir,
            split,
            config_path,
            costs_path,
            registry_path,
            active_factors=factors,
            slippage_bps=bps,
        )
        output.append(
            {
                "variant": name,
                "run_id": result["run_id"],
                "data_mode": result["data_mode"],
                "metrics": result["metrics"],
            }
        )
    if kind == "slippage":
        for multiplier in settings.get("fee_multipliers", [1.5, 2.0]):
            result = execute_run(
                data_dir,
                split,
                config_path,
                costs_path,
                registry_path,
                cost_multiplier=float(multiplier),
            )
            output.append(
                {
                    "variant": f"fees_x{multiplier:g}",
                    "run_id": result["run_id"],
                    "data_mode": result["data_mode"],
                    "metrics": result["metrics"],
                }
            )
    return output
