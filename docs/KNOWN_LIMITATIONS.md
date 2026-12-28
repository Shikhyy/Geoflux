# Known limitations

- No authorized historical TCS, NIFTY 50 TRI and India VIX dataset is bundled. Synthetic fixtures cannot support profitability claims.
- Example costs are not a verified historical tariff. A historical run needs a verified, effective-dated schedule.
- The local holdout registry records consumption in one database. It cannot establish whether an operator previously inspected data or used another registry. Preserve it across runs.
- The importer checks declared adjustment basis and matching files. An independent reviewer must verify the provider's adjustments, source terms, and calendar.
- Daily OHLC cannot establish the path within a session or guarantee a planned loss budget through an overnight gap. The drawdown circuit breaker is evaluated at daily close.
- Context providers vary in coverage and availability. Article discovery does not establish event location or causation. FRED current revisions are not point-in-time historical vintages.
- Contextual modules without a connected source show their data requirements. Chain TVL snapshots do not supply a block-level transaction history or establish investor intent.
- Live provider availability and frontend production builds depend on external connectivity and installed dependencies. Consult the verification log for observed results.
