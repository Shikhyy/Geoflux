"""Download Yahoo Finance observations into a rights-unverified research inbox."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from geoflux_engine.yahoo_candidate import download_candidate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Request only the recent two weeks for a provider connectivity smoke test.",
    )
    parser.add_argument(
        "--research-only",
        action="store_true",
        required=True,
        help="Acknowledge that Yahoo data is unverified and not authorized for submission.",
    )
    args = parser.parse_args()
    try:
        manifest = download_candidate(args.out, smoke=args.smoke)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(manifest, indent=2))
    if manifest.get("acquisition_status") != "complete":
        parser.exit(2, "Candidate acquisition is partial; inspect the manifest failure list.\n")
    if manifest.get("candidate_validation_status") != "passed":
        parser.exit(
            2,
            "Candidate observations failed row-level validation; inspect the manifest.\n",
        )


if __name__ == "__main__":
    main()
