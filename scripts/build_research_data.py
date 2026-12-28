"""Build an ignored, explicitly unofficial Yahoo research dataset for GEOFLUX."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from quick_backtest import load

OUT = Path("data/inbox/research")


def main() -> None:
    data = load()
    # Keep the 252 completed sessions before development start for indicators only.
    first = int((data["date"] < "2019-01-01").sum())
    data = data.iloc[max(first - 252, 0) :].reset_index(drop=True)
    if data.empty:
        raise ValueError("No Yahoo research rows available to build the application dataset")
    OUT.mkdir(parents=True, exist_ok=True)
    day = data["date"].dt.strftime("%Y-%m-%d")
    data = data.assign(date=day)
    data[["date", "open", "high", "low", "close", "volume"]].to_csv(OUT / "prices.csv", index=False)
    data[["date", "tri_close"]].to_csv(OUT / "benchmark.csv", index=False)
    data[["date", "india_vix_close"]].rename(columns={"india_vix_close": "close"}).to_csv(
        OUT / "india_vix.csv", index=False
    )
    dividends = data.loc[data["cash_per_adjusted_share"] > 0]
    dividends[["date", "cash_per_adjusted_share"]].rename(columns={"date": "ex_date"}).to_csv(
        OUT / "dividends.csv", index=False
    )
    names = ["prices.csv", "benchmark.csv", "india_vix.csv", "dividends.csv"]
    manifest = {
        "data_mode": "research",
        "symbol": "TCS",
        "exchange": "NSE",
        "currency": "INR",
        "timezone": "Asia/Kolkata",
        "frequency": "1d",
        "provider": (
            "Yahoo Finance via yfinance, unofficial; benchmark is ^NSEI price index, not TRI"
        ),
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "license_or_terms_url": "https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html",
        "rights_status": "unverified",
        "competition_submission_permitted": False,
        "benchmark_series": "NIFTY_50_PRICE_INDEX",
        "price_adjustment_basis": "as_reported_by_yahoo_unadjusted",
        "volume_adjustment_basis": "as_reported_by_yahoo",
        "dividend_treatment": "separate_cash",
        "dividend_source_notes": (
            "Yahoo cash-dividend field as reported; action coverage unverified"
        ),
        "corporate_action_reconciliation_status": "unverified",
        "volatility_series": "INDIA_VIX",
        "coverage_start": str(day.iloc[0]),
        "coverage_end": str(day.iloc[-1]),
        "files": {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in names},
        "limitations": [
            "Yahoo Finance observations are unofficial research data.",
            "^NSEI is a price index, not NIFTY 50 TRI.",
            "Yahoo corporate actions and split/bonus-adjusted share basis are unreconciled.",
            "No missing market values are forward-filled or interpolated.",
        ],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} with {len(data)} sessions: {day.iloc[0]} through {day.iloc[-1]}")
    print("Source: Yahoo Finance, unofficial. ^NSEI is price index, not TRI.")
    print("Rights and corporate-action reconciliation remain unverified.")
    print(f"Start the app: python scripts/start_demo.py --data-dir {OUT}")


if __name__ == "__main__":
    main()
