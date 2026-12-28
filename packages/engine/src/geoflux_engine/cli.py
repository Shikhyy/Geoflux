from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd
from geoflux_research.registry import RunRegistry
from geoflux_research.service import (
    DEFAULT_CONFIG,
    DEFAULT_COSTS,
    DEFAULT_REGISTRY,
    SPLITS,
    diagnostic_runs,
    execute_run,
    read_yaml,
    register_holdout,
    sha256,
)

from .data import validate_dataset


def write_report(payload: dict[str, Any], output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8"
    )
    for key, filename in (
        ("equity_curve", "equity_curve.csv"),
        ("trades", "trades.csv"),
        ("decisions", "decisions.csv"),
        ("execution_events", "execution_events.csv"),
    ):
        pd.DataFrame(payload.get(key, [])).to_csv(output / filename, index=False)
    (output / "metrics.json").write_text(
        json.dumps(
            {
                "data_mode": payload["data_mode"],
                "metrics": payload["metrics"],
                "costs_summary": payload["costs_summary"],
            },
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )
    manifest = dict(payload["manifest"])
    manifest["output_hashes"] = {
        name: sha256(output / name)
        for name in (
            "report.json",
            "equity_curve.csv",
            "trades.csv",
            "decisions.csv",
            "execution_events.csv",
            "metrics.json",
        )
    }
    (output / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(prog="geoflux", description="GEOFLUX simulation research")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "backtest", "ablate", "sensitivity", "register-holdout", "history"):
        command = commands.add_parser(name)
        command.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
        command.add_argument("--cost-config", type=Path, default=DEFAULT_COSTS)
        command.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
        if name != "history":
            command.add_argument("--data-dir", type=Path, required=True)
        if name == "backtest":
            command.add_argument("--split", choices=SPLITS, default="development")
            command.add_argument("--out", type=Path, default=Path("reports/latest"))
        if name in ("ablate", "sensitivity"):
            command.add_argument(
                "--split", choices=("development", "validation", "full"), default="validation"
            )
            command.add_argument("--out", type=Path, default=Path(f"reports/{name}"))
    args = parser.parse_args()
    try:
        if args.command == "validate":
            config = read_yaml(args.config)
            report = validate_dataset(
                args.data_dir, int(config["backtest"]["minimum_daily_sessions"])
            )
            print(json.dumps(report.to_dict(), indent=2))
            raise SystemExit(0 if report.ok else 2)
        if args.command == "history":
            print(json.dumps(RunRegistry(args.registry).history(), indent=2))
        elif args.command == "register-holdout":
            print(
                json.dumps(
                    register_holdout(args.data_dir, args.config, args.cost_config, args.registry),
                    indent=2,
                )
            )
        elif args.command == "backtest":
            payload = execute_run(
                args.data_dir, args.split, args.config, args.cost_config, args.registry
            )
            write_report(payload, args.out)
            print(
                json.dumps(
                    {
                        "run_id": payload["run_id"],
                        "data_mode": payload["data_mode"],
                        "report": str(args.out / "report.json"),
                        "warnings": payload["warnings"],
                    },
                    indent=2,
                )
            )
        else:
            kind = "ablation" if args.command == "ablate" else "slippage"
            rows = diagnostic_runs(
                args.data_dir, args.split, kind, args.config, args.cost_config, args.registry
            )
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / f"{kind}.json").write_text(
                json.dumps(rows, indent=2, allow_nan=False), encoding="utf-8"
            )
            print(json.dumps(rows, indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
