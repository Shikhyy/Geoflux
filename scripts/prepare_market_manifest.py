#!/usr/bin/env python3
"""Build checksums for locally supplied normalized files and operator metadata."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from geoflux_research.service import sha256


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument(
        "--metadata", type=Path, required=True, help="Operator-supplied JSON metadata"
    )
    args = parser.parse_args()
    metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        parser.error("Metadata must be a JSON object")
    names = ["prices.csv", "benchmark.csv", "india_vix.csv"]
    names += [
        name
        for name in ("dividends.csv", "corporate_actions.csv", "sessions.csv")
        if (args.data_dir / name).exists()
    ]
    for name in names:
        if not (args.data_dir / name).is_file():
            parser.error(f"Missing required input {name}")
    metadata["files"] = {name: sha256(args.data_dir / name) for name in names}
    target = args.data_dir / "manifest.json"
    if target.exists():
        parser.error(
            "manifest.json already exists; preserve the previous manifest before replacing it"
        )
    target.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {target}; run geoflux validate before any historical evaluation.")


if __name__ == "__main__":
    main()
