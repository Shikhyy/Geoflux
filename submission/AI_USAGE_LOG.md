# AI usage log

## Work performed

- Codex inspected the checkout, frozen factor definitions, execution protocol, data contracts, source status, and the eight exact paths in `geoflux_updates.zip`. Archive files were extracted to `/private/tmp/geoflux_updates_review`, then compared only by full repository-relative path.
- Codex added the Yahoo research backtest and dataset-build scripts, `research` data mode, actual next-session dates in decision receipts, accurate price-index benchmark labelling, and UI source/benchmark labels and trade factor detail.
- Codex ran development and validation backtests, one-factor-removed diagnostics, entry-gate counts, and a development-only factor/score distribution check. No holdout was run. Raw Yahoo caches and datasets remain ignored and were not committed.
- Codex drafted data-access requests, a one-page proposal, judge Q&A, a three-minute demo script, and factual setup/evidence documentation. No emails were sent and no remote repository was pushed.

## Errors and rejected assumptions

- The first restricted-shell pip attempt failed because DNS could not resolve the package index. The requested editable install then succeeded from the official PyPI index through the approved network path.
- The first quick-backtest network attempt failed because DNS could not resolve Yahoo. The same development/validation-only command then succeeded through the approved network path.
- Initial integration labelled `^NSEI` through the engine’s TRI-shaped column. Codex changed research-mode benchmark output and UI labels so Yahoo `^NSEI` is reported as a price index, not TRI.
- The first research-data validation rejected the builder’s inaccurate price-basis string. Codex changed the manifest to say Yahoo OHLC is as-reported and unadjusted, then reran validation. The research dataset is structurally valid but not competition-ready.
- After reviewing development-only score/gate diagnostics, Codex proposed one change: BUY threshold 0.40 to 0.30. The user approved it. Codex changed no factor definition, weight, risk limit, exit rule, or execution rule, then reran development and validation before freezing v1.1.

## Evidence and human decisions

- Yahoo produced 2,466 TCS-indexed rows; 2,443 aligned finite rows were kept and 23 were dropped. No values were interpolated. Yahoo rights remain unverified, and the official TRI/calendar/action evidence remains absent.
- v1.1 development and validation results, ablations, costs, and gate rates are recorded in [BACKTEST_REPORT.md](BACKTEST_REPORT.md). They use Yahoo Finance, unofficial, and 2026-12-28 cost rates applied to every year; they are limited by unverified data rights and corporate-action completeness.
- The five factors and weights were not changed. The user approved the threshold revision. Phase 1 code commit: `f9ffbba` (`Add Yahoo research backtest pipeline`). Raw market data was not committed.
- Human judgement remains necessary for source-use permissions, acceptable data limitations, final claims, and any Git remote destination. The final holdout remains unrun until the v1.1 revision is frozen.

## Verification

The latest full Python run passed 110 tests with one Starlette TestClient deprecation warning. Targeted engine/API Ruff and formatting checks, Mypy, web typecheck/lint, 13 web tests, and production build passed in the prior integration pass. Whole-repository Ruff currently reports 63 issues in the bundled `GEOFLUX_Data_Intelligence_Kit`. The research-mode app returned API health 200, research status with `ready_for_ps=false`, a research decision receipt, and web HTTP 200. Browser access was unavailable, so no visual browser verification or screenshot is claimed. See [VERIFICATION_LOG.md](../docs/VERIFICATION_LOG.md).
