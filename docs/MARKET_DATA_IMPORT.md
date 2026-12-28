# Authorized historical import

The workspace contains no authorized historical dataset. The included `data/demo` and
`data/research_fixture` are synthetic and cannot support competition results.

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
   Total Returns Index Values, with Date, IndexName and Total Returns Index. Select NIFTY 50.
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
8. `metadata.json` with the actual source URLs, terms, series and UTC retrieval timestamps.
   Start from [the template](examples/import_metadata.template.json). Set the two attestations
   true only after checking authorization and complete action coverage. The importer cannot
   independently establish licensing or the truth of an attestation.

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
Inspect source samples and action adjustments independently before accepting the report.

Prices and volume are adjusted to the final share basis for splits/bonuses only. Cash
dividends remain separate. The engine rejects evaluation if an action occurs after the first
evaluated session, since adjusted units would differ from tradable shares. Select a sufficiently
long dataset whose evaluated period follows the last split/bonus, or implement and validate
a separately versioned point-in-time share ledger. Do not change the frozen strategy to
work around this restriction. Dividend accrual uses ex-date rather than payment date.
