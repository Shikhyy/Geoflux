# Yahoo Finance candidate data (research only)

GEOFLUX has an optional downloader built on the [yfinance project](https://github.com/ranaroussi/yfinance).
The package license covers the Python code, not market-data rights. Yahoo ticker output
is a candidate source with `rights_status=unverified` and submission permission false.
Do not serve these files, commit them, use them in demo assets, submit them, or call the
result competition-ready. Check [Yahoo's terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html)
and obtain explicit exchange/provider permission before any judge-facing or public use.

The downloader requests `TCS.NS`, `^NSEI` and `^INDIAVIX` in sequence, daily, from
2020-07-01 up to (exclusive) the current Asia/Kolkata date. `^NSEI` is the NIFTY 50
price index; it is not the frozen factor's NIFTY 50 TRI. TRI must be separately exported
from the official Nifty Indices [Total Returns Index Values](https://www.niftyindices.com/reports/historical-data)
section. That page has a dedicated Total Returns Index Values CSV table. Import checks
the exact `NIFTY 50` series and does not fill missing sessions.

## Candidate acquisition

Run from the repository root. Files are written under ignored `data/inbox/`:

```bash
python3 -m pip install -e '.[dev,yahoo]'
python3 scripts/download_yahoo_candidate.py \
  --out data/inbox/external/yahoo_smoke_YYYYMMDD --research-only --smoke
python3 scripts/download_yahoo_candidate.py \
  --out data/inbox/external/yahoo_candidate_$(date +%Y%m%d) \
  --research-only
cat data/inbox/external/yahoo_candidate_YYYYMMDD/acquisition_manifest.json
```

Use a concrete directory name in place of `YYYYMMDD` when inspecting. The acquisition
smoke mode requests the recent 14 calendar days and validates all three ticker responses;
the full acquisition then requests from 2020-07-01. Keep the smoke and full outputs separate.
The acquisition
manifest records each ticker, request parameters, timestamps, actual returned date range,
row count, yfinance version, SHA-256 hashes, rights status and known limits. The `raw/`
files preserve the DataFrames returned by yfinance as CSV snapshots, not the original
HTTP wire payload. TCS raw OHLC, adjusted close, volume, dividends and splits remain in
separate columns. No auto-adjustment or repair is requested. An empty Yahoo action series
is explicitly not treated as proof that no corporate actions occurred. All action rows
remain unreconciled until matched against independently sourced exchange evidence.

## Verified local acquisition on 2026-12-28

The project `.venv` was created with Python 3.14.0 and installed from the official PyPI
index with `pip install -e '.[dev,yahoo]'`. The installed yfinance version was 1.9.0.
`yfinance.download()` accepted the explicit request parameters recorded in the manifests.

The live smoke request returned 9 rows per ticker, from 2026-12-14 through 2026-12-24.
TCS, `^NSEI` and `^INDIAVIX` each had zero missing OHLCV fields and no duplicate dates.
Its files are in the ignored directory `data/inbox/external/yahoo_smoke_20261228_v2/`.

The full-range request returned 1,607 rows per ticker from 2020-07-01 through
2026-12-24. Acquisition completed, but row-level validation failed and the files remain
research-only:

| Series | Ticker | Rows | Observed issue |
|---|---|---:|---|
| TCS | `TCS.NS` | 1,607 | Zero-volume placeholder rows on 2025-03-18 and 2026-01-15 |
| NIFTY 50 price-index cross-check | `^NSEI` | 1,607 | Missing OHLC on 2020-11-14 and 2026-01-15; this is not TRI |
| India VIX | `^INDIAVIX` | 1,607 | Missing OHLC on 18 dates, listed in the validation report |

Yahoo returned 26 TCS dividend action rows and no split rows in this response. That does
not certify complete action coverage; reconciliation remains unresolved. The raw and
normalized file hashes are in the manifest. All listed file hashes were recomputed and
matched. The full acquisition manifest SHA-256 is
`886f7487c40d123db5eac230659a1f82845fae20b8e3470bd2752304c3952e53` at
`data/inbox/external/yahoo_candidate_20261228_verified/acquisition_manifest.json`.

No official NIFTY 50 TRI CSV or independent NSE session calendar was available locally.
The research validator therefore wrote a blocked report and did not calculate factors.
The report SHA-256 is `854ac89b70713d73c59df7c9d664de8f6b308499f5c95448b565473d88a2f1db` at
`data/inbox/external/yahoo_candidate_20261228_verified/research_validation_final/research_validation_report.json`.
No Yahoo data is used by the application demo or ordinary API routes.

If Yahoo blocks or rate-limits the request, the downloader stops after bounded retries;
it does not work around access controls. It retains any successful earlier ticker files and
an acquisition manifest marked `failed` or `partial`. No files or observation counts should
be claimed as a complete acquisition until status is `complete` and the manifest is inspected.

## Research-only pipeline smoke test

Obtain these two independent files first:

1. `nifty50_tri.csv`, exported from the official Nifty Indices page's Total Returns Index
   Values section, selecting exactly NIFTY 50.
2. `sessions.csv`, an independently authorized NSE session calendar for the same date
   range, including special sessions. Do not derive it from Yahoo trading dates.

Then run:

```bash
python3 scripts/validate_yahoo_research.py \
  --candidate data/inbox/external/yahoo_candidate_YYYYMMDD \
  --tri data/inbox/source/nifty50_tri.csv \
  --sessions data/inbox/source/sessions.csv
```

The workflow checks exact alignment, writes a machine-readable research validation report,
and, only when aligned, calculates factor columns through the existing frozen factor code.
Its files stay inside the ignored candidate directory. It never invokes a backtest, creates
performance metrics or touches the holdout registry. Its report always says
`RESEARCH ONLY — NOT AUTHORIZED FOR SUBMISSION`, even if the rows align. Unresolved Yahoo
corporate actions, source rights and independently authorized TCS/VIX inputs continue to
block competition use.

## Competition import remains separate

Only use `scripts/import_nse_history.py` with authorized NSE TCS cash OHLCV, official
NIFTY 50 TRI, India VIX, an independent NSE calendar, reconciled TCS actions/dividends,
original evidence and metadata that reflects actual rights. See
[the complete import contract](MARKET_DATA_IMPORT.md). Candidate Yahoo files are not an
input substitute for those authorized files.

## Synthetic visual demo

The synthetic UI demo is a separate workflow and must not read candidate files:

```bash
python3 scripts/start_demo.py
```
