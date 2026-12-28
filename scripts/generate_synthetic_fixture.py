#!/usr/bin/env python3
"""Generate deterministic synthetic data for local plumbing/tests only."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/demo")
    parser.add_argument("--sessions", type=int, default=900)
    args = parser.parse_args()
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20261228)
    dates = pd.bdate_range("2020-01-02", periods=args.sessions)
    returns = rng.normal(0.00022, 0.014, len(dates)) + 0.0004 * np.sin(np.arange(len(dates)) / 45.0)
    close = 2800.0 * np.exp(np.cumsum(returns))
    open_ = close * (1 + rng.normal(0.0, 0.004, len(dates)))
    high = np.maximum(open_, close) * (1 + rng.uniform(0.001, 0.012, len(dates)))
    low = np.minimum(open_, close) * (1 - rng.uniform(0.001, 0.012, len(dates)))
    volume = rng.integers(300_000, 2_500_000, len(dates))
    tcs = pd.DataFrame(
        {
            "date": dates.date.astype(str),
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )

    benchmark_returns = returns * 0.75 + rng.normal(0.00015, 0.009, len(dates))
    tri = 10000.0 * np.exp(np.cumsum(benchmark_returns))
    benchmark = pd.DataFrame({"date": dates.date.astype(str), "tri_close": tri})

    vix = np.clip(
        16 + 5 * np.sin(np.arange(len(dates)) / 29.0) + rng.normal(0, 3, len(dates)), 8, 55
    )
    vix_frame = pd.DataFrame({"date": dates.date.astype(str), "close": vix})

    tcs.to_csv(output / "prices.csv", index=False, float_format="%.6f")
    benchmark.to_csv(output / "benchmark.csv", index=False, float_format="%.6f")
    vix_frame.to_csv(output / "india_vix.csv", index=False, float_format="%.6f")
    # The fixture includes explicitly synthetic per-share distribution rows.
    dividend_rows = []
    for index in range(90, len(dates), 90):
        dividend_rows.append(
            {"ex_date": dates[index].date().isoformat(), "cash_per_adjusted_share": 1.5}
        )
    pd.DataFrame(dividend_rows, columns=["ex_date", "cash_per_adjusted_share"]).to_csv(
        output / "dividends.csv", index=False
    )

    manifest = {
        "data_mode": "synthetic",
        "frequency": "1d",
        "symbol": "TCS-SYNTHETIC-FIXTURE",
        "exchange": "NSE-SIMULATED",
        "currency": "INR",
        "timezone": "Asia/Kolkata",
        "provider": "scripts/generate_synthetic_fixture.py",
        "retrieved_at_utc": "not_applicable_synthetic",
        "license_or_terms_url": "not_applicable_synthetic_generated_data",
        "price_adjustment_basis": "synthetic_consistent_share_basis_no_corporate_actions",
        "volume_adjustment_basis": "synthetic_shares_per_session",
        "dividend_treatment": "synthetic_ex_date_accrual_rows",
        "coverage_start": dates[0].date().isoformat(),
        "coverage_end": dates[-1].date().isoformat(),
        "files": {
            name: hashlib.sha256((output / name).read_bytes()).hexdigest()
            for name in ["prices.csv", "benchmark.csv", "india_vix.csv", "dividends.csv"]
        },
        "warning": (
            "Synthetic fixture. Not actual TCS/NSE/India VIX/NIFTY observations. "
            "Do not use for performance claims."
        ),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {args.sessions} synthetic business-day rows in {output.resolve()}")
    print("WARNING: synthetic plumbing fixture only; never use it as market-performance evidence.")


if __name__ == "__main__":
    main()
