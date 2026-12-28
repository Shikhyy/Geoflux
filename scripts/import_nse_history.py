"""Import authorized operator-supplied NSE and Nifty exports."""

import argparse
from pathlib import Path

from geoflux_engine.nse_import import import_history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prices", type=Path, nargs="+", required=True)
    parser.add_argument("--corporate-evidence", type=Path, nargs="+", required=True)
    for name in ("benchmark", "vix", "sessions", "actions", "dividends", "metadata", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    inputs = {
        name: getattr(args, name)
        for name in (
            "prices",
            "benchmark",
            "vix",
            "sessions",
            "actions",
            "dividends",
            "corporate_evidence",
        )
    }
    report = import_history(inputs, args.metadata, args.out)
    print(f"Validation report: {args.out / 'validation_report.json'}")
    if not report.get("ready_for_ps"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
