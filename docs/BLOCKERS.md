# Remaining blockers and limits

| Item | Current status | What remains |
|---|---|---|
| Competition empirical run | Completed under the task override | Yahoo Finance, unofficial, was accepted for this run. Keep source labels and `^NSEI` price-index wording visible |
| Data rights / revision vintage | Unverified | Confirm Yahoo terms and vintage suitability before broader redistribution or claims beyond this competition brief |
| NIFTY 50 TRI | Not supplied | Yahoo `^NSEI` is a price index. Supply official TRI data if a total-return comparison is required |
| TCS corporate actions | Not independently reconciled | Obtain authoritative split, bonus and dividend history for exact total-return/executable-share claims |
| Historical execution costs | Reference-only | Current 2026-12-28 retail delivery rates were applied to every year as explicitly allowed. Exact historical tariffs are not established |
| Holdout registry | Not consumed | One holdout ran once against the frozen v1.1 commit and recorded data/config hashes. The stricter SQLite registry excludes research mode, so the run is documented manually; do not rerun |
| Git revision | v1.1 strategy frozen | Commit `35a5ee5f760f2c47bf357d0158858f32dc5be126`. Other workspace edits exist outside the frozen strategy commit. No remote push was made |
| Whole-repository Ruff | Fails on bundled kit | 63 Ruff findings in `GEOFLUX_Data_Intelligence_Kit`; scoped engine/API/scripts checks pass |
| Browser inspection | Unavailable | Demo API and web HTTP smoke checks passed. No visual browser inspection or screenshot is claimed |
| Context provider records | Mixed | Provider adapters are implemented, but unavailable or demonstrative sources must remain labeled as such |

The current empirical performance and full period tables are in `submission/BACKTEST_REPORT.md`. These results are observations from this code and dataset, not a profitability claim. Do not re-run the final holdout or change the strategy based on its results.

For official-source import, retain original files under ignored `data/inbox/source/`, verify licensing, and reconcile instrument identity, dates, session calendar and actions. The existing import contract and access-request drafts are in `docs/MARKET_DATA_IMPORT.md` and `submission/DATA_ACCESS_REQUESTS.md`.
