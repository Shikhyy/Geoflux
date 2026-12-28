# Verification log

## Current integration pass

- `python3 -m ruff format apps/api/geoflux_api apps/api/tests packages/engine/src/geoflux_engine packages/engine/tests scripts` completed.
- Ruff check passed for API, tests, scripts and engine sources/tests.
- Mypy passed for 26 API and engine source files.
- Python suite passed: 88 tests. Starlette/FastAPI emitted 534 existing test-time deprecation warnings.
- In `apps/web`, `npm run typecheck`, `npm run lint`, `npm test` and `npm run build` passed. Frontend suite passed 13 tests. Node emitted experimental type-stripping and module-type warnings.
- Live endpoint smoke check through the web research tool reached the Polymarket Gamma keyset endpoint and DeFiLlama chain endpoint. These checks did not execute the GEOFLUX adapter or certify returned datasets.
- Starting the connected demo for a final browser run was denied by the local environment when Uvicorn attempted to bind an API port. No after-change browser run is claimed.
- No NSE, NIFTY or TejHQ market history was downloaded. No historical competition run or holdout was run. No performance numbers were generated.
- Git HEAD remains `2f6f0a25d01032815e7f9711ddb8b28c9bdb1a40`. The working tree is modified and this pass is not committed. No remote push was made.

## Earlier verification

The existing importer was previously checked against synthetic fixtures for legacy and CM-UDiFF formats. That does not verify actual source file versions, access rights, calendar completeness or corporate-action history. See `docs/MARKET_DATA_IMPORT.md` for the inputs required for an authorized import.

## Yahoo candidate and TRI import follow-up (superseded by live run below)

- Added optional `yahoo` extra and deterministic, offline-tested acquisition/normalization for `TCS.NS`, `^NSEI` (price index only) and `^INDIAVIX`. Candidate snapshots and SHA-256 manifests default to unverified rights and false submission permission.
- Added research-only validation requiring a separate NIFTY 50 TRI file and independent session calendar. The integration test confirms aligned rows reach the existing frozen factor function without generating a backtest, performance metrics or holdout access.
- The TRI importer accepts Nifty Indices' `IndexName` CSV label and the `Index Name` display-label variant while still requiring exact NIFTY 50 TRI identity.
- Python suite passed: 99 tests, 534 framework deprecation warnings. Ruff check and format check passed. Mypy passed for 27 engine/API source files.
- Frontend typecheck, lint, 13 tests and production build passed. Node emitted experimental type-stripping and module-type warnings.
- The initial restricted-environment attempt to install yfinance failed because package-index DNS resolution was unavailable. This was later resolved using the official PyPI index; see the live run below.
- No competition dataset, rights evidence, corporate-action reconciliation or holdout was created. The worktree remains uncommitted and no remote was pushed.
- Validation output now reports instrument coverage, source reliability, rights, corporate-action reconciliation, session calendar state, cost-evidence state, holdout-check state and source fingerprint independently. Historical readiness requires action reconciliation evidence.

## Actual yfinance install and live acquisition

- Created the ignored project `.venv` with Python 3.14.0. No pip configuration file was set. Initial DNS lookup for `pypi.org` failed in the restricted shell; the explicitly requested official PyPI install succeeded after the environment granted network access. `./.venv/bin/python -c 'import yfinance as yf; print(yf.__version__)'` reported **1.9.0**.
- Inspected `yfinance.download` 1.9.0's signature. Sequential calls used `interval=1d`, `auto_adjust=False`, `actions=True`, `threads=False`, `group_by=column`, `repair=False`, `keepna=True`, `progress=False`, `timeout=20`, and `multi_level_index=False`.
- Live smoke: all three tickers returned 9 rows from 2026-12-14 through 2026-12-24; no missing OHLCV fields or duplicate dates. The saved smoke files and hashes are verified in `data/inbox/external/yahoo_smoke_20261228_v2/`.
- Live full range: all three tickers returned 1,607 rows from 2020-07-01 through 2026-12-24. Saved raw returned-frame CSVs, normalized files and the 26-row TCS candidate action file were inspected; all manifest hashes recomputed successfully. The full manifest SHA-256 is `886f7487c40d123db5eac230659a1f82845fae20b8e3470bd2752304c3952e53`.
- Candidate quality is failed: TCS has zero-volume rows on 2025-03-18 and 2026-01-15; `^NSEI` has missing OHLC on 2020-11-14 and 2026-01-15; India VIX has missing OHLC on 18 dates. No rows were interpolated or discarded. Full dates and fingerprints are in `docs/YAHOO_RESEARCH.md` and the ignored acquisition manifest.
- Official NIFTY 50 TRI and independent NSE session CSVs were absent. The research validator wrote an unavailable/blocked report, verified all candidate file hashes, and did not calculate factors, performance metrics or backtest results.
- Started the synthetic demo on loopback API port 8011 and web port 3011 after default sandbox bind failed. Uvicorn health returned HTTP 200. CUA reported that browser access is unavailable to this chat, so no browser run is claimed. TestClient integration coverage is in the full test suite.
- The reported 534 Python warnings originate in Starlette/FastAPI (`formparsers`, `starlette._utils`, and `fastapi.routing`); no blanket suppression was added. Node retains experimental type-stripping/module-type warnings.
- Final verification after adding failure-continuation coverage: Python suite passed **106 tests** with one Starlette deprecation warning. Ruff check passed; Ruff format check passed after formatting `apps/api/tests/test_main.py`. Mypy passed for 24 engine/API source files.
- Web checks passed: TypeScript typecheck, ESLint, 13 Node tests, and production Next.js build. Node emitted experimental type-stripping and module-type warnings.
- `git diff --check` passed. The direct loopback health check had returned HTTP 200 during the earlier server run; the server has since exited. CUA reported that browser access is unavailable, so no browser verification is claimed.
- Candidate files and `.venv` are ignored. No market data was committed; no strategy files/configuration were changed; no remote push was made.

## Submission and receipt review

- Runtime: `.venv` Python 3.14.0, Node.js 24.10.0, npm 11.6.1. `npm ci` completed successfully (394 packages installed).
- Red-team review confirmed the frozen factor formulas/weights and strategy parameters were unchanged. Timing, protective-stop gap precedence, cash/cost reconciliation, monthly lockout, drawdown halt, split-adjusted basis, dividend handling, and ablation behavior are covered by existing regression tests. Historical execution costs remain assumptions; no historical tariff-exactness claim is made.
- Concrete receipt defect fixed: a receipt previously said only `next_session_open`. It now carries `signal_date`, actual `execution_eligible_date` when the next evaluated session exists, and explicit execution status. Regression tests assert the date and final-slice no-next-session behavior. The five factor values, weights, score, gates, action, and reason remain present.
- `./.venv/bin/python -m pytest -q --basetemp /private/tmp/geoflux-final-python`: **107 passed**, one Starlette TestClient deprecation warning.
- Ruff check and format check passed across engine, API, tests, and scripts. Mypy passed for 24 engine/API source files.
- In `apps/web`, `npm run typecheck`, `npm run lint`, `npm test`, and `npm run build` passed; web tests: **13 passed**. Node emitted experimental type-stripping and module-type warnings.
- `python3 scripts/start_demo.py --api-port 8871 --web-port 3111` started successfully using the approved local execution path. `/health` returned HTTP 200 and the web root returned HTTP 200. The UI was not inspected through a browser because browser access is unavailable to this chat. Tests confirm the synthetic warning and that Yahoo candidate data is excluded from ordinary market routes.
- `git diff --check` passed before the final docs edits; it is rerun in the final verification below.
- No authorized source files were found under `data/inbox/source/`. Yahoo remains research-only and invalid for competition use. No empirical evaluation, ablation, or holdout was run. Draft data requests are present in `submission/DATA_ACCESS_REQUESTS.md` and were not sent.
- Current HEAD remains `2f6f0a25d01032815e7f9711ddb8b28c9bdb1a40`; the workspace is dirty (45 tracked files modified, 54 untracked paths), with no remote configured. No commit or push was made. No holdout was registered or consumed.

## v1.1 development/validation freeze candidate

- User approved the single development-only BUY threshold change from 0.40 to 0.30. No factor definition, equal 20% weight, risk limit, exit rule or fill rule changed. `config/strategy.yaml` is version 1.1.0; frozen SHA-256: `0920df0ebed4cbd0621c2959ce3bb88ea88469344f1b4457e0a5a82682528285`.
- `./.venv/bin/python scripts/quick_backtest.py` completed development and validation only. It reported 2,466 TCS-indexed rows, 2,443 kept and 23 dropped; no price/VIX interpolation was performed.
- v1.1 all-five results: development +1.817996%, 10 trades, 30% wins, max drawdown -2.333321%, costs ₹2,686.26; validation -1.348343%, 6 trades, 0% wins, max drawdown -3.528742%, costs ₹1,936.25. Full table, benchmarks, target months, ablations and gate rates are in `submission/BACKTEST_REPORT.md`.
- `./.venv/bin/python -m pytest -q`: 110 passed, one Starlette TestClient deprecation warning. Targeted engine/API Ruff check passed; targeted Ruff format check reported 27 files already formatted; Mypy passed for 27 engine/API source files.
- A bare repository-wide `ruff check` reports 63 issues in the bundled `GEOFLUX_Data_Intelligence_Kit`; these are outside the touched strategy/research engine files. Browser access remains unavailable; no visual browser check is claimed.
- The final holdout has not yet been run. The frozen commit must be recorded before its single run.

## Final v1.1 evaluation and demo verification

- Frozen strategy revision: `35a5ee5f760f2c47bf357d0158858f32dc5be126`; strategy config SHA-256 `0920df0ebed4cbd0621c2959ce3bb88ea88469344f1b4457e0a5a82682528285`; costs config SHA-256 `3bfc919d2caa7e8340c390dda5614554d77a59860d038cfb174a6250ae426f90`.
- Before the single final `scripts/quick_backtest.py --holdout` call, the frozen commit and hashes of the three cached input CSVs were recorded. The holdout command completed once, 730 sessions through 2026-12-24, -2.594304%, 6 trades, 0% winners, max drawdown -2.594304%, largest realized loss -₹4,931.90, zero 1% target months, itemized costs ₹1,580.81, and slippage ₹665.99. Its hashes and full report are in `submission/BACKTEST_REPORT.md`. No parameter or data changes followed the holdout.
- The quick research path does not consume the SQLite one-use registry: the registry requires the stricter historical-ready data mode and rejects this research dataset. The run was recorded against the frozen commit/config/input fingerprints in the submission report and was not registry-consumed. Do not rerun it.
- Development/validation 5/10/20 bps-per-side sensitivity was run without accessing holdout. Itemized fee ledgers reconcile to category totals; slippage is a separate fill-price friction metric.
- `scripts/build_research_data.py` completed with 2,202 sessions (2017-12-20 through 2026-12-24). `/api/v1/data/status` returned HTTP 200 and reported research mode, `ready_for_ps=false`, rights unverified, and action reconciliation unverified. `/api/v1/backtests/latest` returned the v1.1 development result (+1.817996%, 10 trades). The web root returned HTTP 200.
- The first demo run reused a stale v1.0 cached research result. `scripts/start_demo.py` now scopes research runtime registries by strategy config fingerprint; a regression test covers this behavior, and the fresh smoke check returned v1.1 data.
- Web: `npm ci` completed (394 packages); `npm run typecheck`, `npm run lint`, `npm test` (13 passed) and `npm run build` succeeded. Node emitted experimental type-stripping/module-type warnings and npm reported deprecated ESLint 9.
- Whole-repository `ruff check` reports 63 findings in the bundled `GEOFLUX_Data_Intelligence_Kit`. Scoped product checks passed. No browser screenshots were produced because browser automation is unavailable.
- After adding the config-fingerprint registry regression test, the final Python suite passed **111 tests** with one Starlette deprecation warning. Final scoped Ruff check passed; format check reported **55 files already formatted**; Mypy passed for 27 source files. `git diff --check` passed.
- Research-mode fixture isolation follow-up: `python scripts/start_demo.py --data-dir data/inbox/research` now sets contextual fixtures off. `/api/v1/market/tcs?limit=2` returned `data_mode=research`, provider `Yahoo Finance via yfinance, unofficial; benchmark is ^NSEI price index, not TRI`, and 2 items. `/api/v1/events` and `/api/v1/macro` returned `not_connected` rather than synthetic data. The launcher tests and scoped Ruff passed (final suite rerun below).
- Final rerun after research-mode fixture isolation: Python **112 passed**, one Starlette deprecation warning; scoped Ruff passed, 55 files already formatted, Mypy passed for 27 files, and `git diff --check` passed.

## Macro and events map follow-up

- Fixed routing so `/macro-map` uses its own World Bank choropleth workspace while `/events` retains the interactive Natural Earth globe and event feed.
- Macro map selects the latest finite annual value by country and indicator. Its empty state reports provider status; no values are filled or interpolated. The default map joins the four configured World Bank countries.
- Event map now distinguishes provider unavailable, no stories, stories without coordinates, and located stories. It only draws source-supplied coordinates; the GDELT DOC article adapter does not supply verified event coordinates, so an empty marker layer is an honest state rather than a guessed map.
- `--live-context` now includes World Bank and CFTC. The Yahoo research demo instructions include `--live-context` so real macro/event providers are attempted instead of leaving contextual fixtures disabled.
- Verified: `python3 -m pytest -q` — **112 passed**; `python3 -m ruff check packages/engine apps/api scripts` passed; `python3 -m ruff format --check packages/engine apps/api scripts` passed (56 files); `python3 -m mypy packages/engine/src apps/api` passed (37 source files). Web `npm run lint`, `npm run typecheck`, `npm test` (**15 passed**) and `npm run build` passed.
- A direct external provider request could not complete because this environment failed DNS resolution (`URLError: gaierror(8, 'nodename nor servname provided, or not known')`). Live World Bank and GDELT availability therefore remains unverified here. Browser-level visual inspection was not available. Public deployment remains gated by source terms/data-rights review.
