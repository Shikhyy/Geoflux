# Authorized historical import

The workspace contains no authorized historical dataset. The included `data/demo` and
`data/research_fixture` are synthetic and cannot support competition results.

## TejHQ candidate research

TejHQ documents a keyless raw EOD endpoint at
https://api.tejhq.dev/v1/ohlcv/nse/TCS. Its [data terms](https://tejhq.dev/data-terms)
distinguish personal research from product or client use and state that exchange terms
apply independently. The code licence does not grant data rights. Review both sets of
terms for your intended use before downloading. For permitted personal research only
run the following with the date of the latest completed session substituted.

```bash
python3 scripts/download_tej_tcs.py --to-date YYYY-MM-DD \
  --out data/inbox/external/tej_candidate --personal-research
```

The downloader requires a new output directory, queries monthly, retains original
response bytes and hashes, and rejects rows lacking TCS EQ/ISIN identity or valid
OHLCV. The candidate manifest stays unverified. A failed request leaves an incomplete
manifest and any captured responses for inspection. The candidate is not served by
the API and cannot by itself establish competition readiness. Confirm actual response
schema, independently verify sessions and corporate actions, and obtain licensed
NIFTY TRI and India VIX inputs before any official import. Contact TejHQ and the
exchange for written permission covering a public demo or product use.

## Obtain the files

Use an authorized NSE/Nifty subscription or an export whose terms explicitly permit this
research and the intended demo. Public visibility alone does not establish permission.
Review [NSE's data policy](https://betanseapi.nseindia.com/static/market-data/nse-data-policy)
and the relevant provider agreement. NSE also describes
[paid historical access](https://betanseapi.nseindia.com/static/market-data/eod-historical-data-subscription).
Do not commit or redistribute raw files.

Place the following in a local ignored directory such as `data/inbox/source/`.

1. `prices/` containing **every finalized NSE cash-market session** from 2020-07-01
   through the latest completed session. From [NSE All Reports](https://www.nseindia.com/all-reports),
   use CM Bhavcopy CSV before 2024-07-08 and CM-UDiFF Common Bhavcopy Final ZIP from
   2024-07-08 onward. An authorized multi-session export with the same columns also works.
   Keep the original files. TCS EQ must have ISIN INE467B01029. Supported legacy headers
   include TIMESTAMP, SYMBOL, SERIES, ISIN, OPEN, HIGH, LOW, CLOSE and TOTTRDQTY
   (or TTL_TRD_QNTY). UDiFF requires TradDt, TckrSymb, SctySrs, ISIN, Src, Sgmt,
   OpnPric, HghPric, LwPric, ClsPric and TtlTradgVol.
2. `nifty50_tri.csv` from [Nifty Indices Historical Data](https://www.niftyindices.com/reports/historical-data),
   Total Returns Index Values, with Date, IndexName (or Index Name) and Total Returns Index.
   Select NIFTY 50. The importer accepts both official display-label spellings and rejects
   price-index or differently named series.
   Price index and net total return index are different series.
3. `india_vix.csv` from NSE All Reports, Historical Data - India VIX, Date and Close.
   Confirm the export is India VIX in the source metadata.
4. `sessions.csv` with a date column from an independent authoritative NSE session calendar
   for exactly the same interval. Include special sessions and exclude holidays. Do not infer
   sessions from weekdays or from the price export.
5. `actions.csv` with ex_date,action_type,ratio,source_ref. Normalize TCS split/bonus
   filings from [NSE corporate actions](https://www.nseindia.in/companies-listing/corporate-filings-actions?symbol=TCS&tabIndex=equity).
   Ratio is new shares per old share. Unsupported actions such as rights issues require review.
6. `dividends.csv` with ex_date,cash_per_share,currency,source_ref. Use ex-date and INR
   per post-action raw share. Include ordinary and special dividends. Verify ex-dates against
   exchange filings; [TCS stock information](https://www.tcs.com/investor-relations/stock-information)
   lists record/payment dates, which are not automatically ex-dates. Combine same-day cash
   distributions with references. Header-only action/dividend files require verified absence.
7. Original corporate-action exports or filings supporting items 5 and 6, supplied via
   `--corporate-evidence`. Keep the original evidence alongside the normalized action files.
8. `metadata.json` with actual source URLs, terms, series and UTC retrieval timestamps.
   Start from [the template](examples/import_metadata.template.json). Set authorization,
   corporate-action coverage, independent action reconciliation evidence and competition
   permission only after checking evidence. Record
   an explicit rights status. The importer cannot independently establish licensing or the
   truth of an attestation. Historical runs can be retained for personal research, while
   Problem Statement readiness requires an eligible rights status and an explicit permission
   for the competition submission.

Use ISO dates, DD-MM-YYYY or DD-Mon-YYYY. The normalized action files must use ISO column
names exactly as listed. Export daily data without filling missing values. The source metadata
must identify each of prices, benchmark, vix, sessions, actions, dividends and corporate_evidence.

## Import and verify

From the repository root with the Python package installed

```bash
python3 scripts/import_nse_history.py \
  --prices data/inbox/source/prices/* \
  --benchmark data/inbox/source/nifty50_tri.csv \
  --vix data/inbox/source/india_vix.csv \
  --sessions data/inbox/source/sessions.csv \
  --actions data/inbox/source/actions.csv \
  --dividends data/inbox/source/dividends.csv \
  --corporate-evidence data/inbox/source/filings/* \
  --metadata data/inbox/source/metadata.json \
  --out data/inbox/tcs_nse
python3 -m geoflux_engine.cli validate --data-dir data/inbox/tcs_nse
```

The output must be new. Original bytes are copied to `raw/`, with SHA-256 and provenance
in `raw_provenance.json`. The importer validates identity, dates, finite values, duplicates,
exact calendar alignment and OHLC relationships. It writes `validation_report.json` even
when normalization fails. It never interpolates. A failed import has no usable manifest.
Historical readiness requires an explicit reconciliation evidence reference. Yahoo Finance
source rows are rejected as competition evidence unless the manifest records licensed-private
status, submission permission and written provider permission; otherwise use independently
authorized NSE/Nifty files.
Inspect source samples and action adjustments independently before accepting the report.

Prices and volume are adjusted to the final share basis for splits/bonuses only. Cash
dividends remain separate. The engine rejects evaluation if an action occurs after the first
evaluated session, since adjusted units would differ from tradable shares. Select a sufficiently
long dataset whose evaluated period follows the last split/bonus, or implement and validate
a separately versioned point-in-time share ledger. Do not change the frozen strategy to
work around this restriction. Dividend accrual uses ex-date rather than payment date.

## Yahoo Finance candidate source

The optional yfinance downloader is for local exploration and ingestion testing only. It
is not an authorized substitute for NSE TCS/VIX or Nifty Indices TRI history, and its
manifest is permanently unverified by default. Follow
[the Yahoo research workflow](YAHOO_RESEARCH.md). The candidate is isolated below
`data/inbox/external/`, is ignored by Git, and must not be passed to competition import,
public API or demo assets.
