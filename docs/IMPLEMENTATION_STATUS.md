# Implementation status

## Dumroo Problem 1

The deterministic TCS/NSE five-factor engine is implemented and runs end-to-end on labelled Yahoo research data. Strategy v1.1.0 is frozen in commit `35a5ee5f760f2c47bf357d0158858f32dc5be126`. A single chronological holdout command completed once against this commit and its recorded config/data hashes; results are in `submission/BACKTEST_REPORT.md`.

| Area | Status | Evidence / limit |
|---|---|---|
| Five-factor strategy | Frozen v1.1.0 | Five factors, equal 20% weights, approved score threshold 0.30; only that threshold changed from v1.0 after development diagnostics |
| Daily engine and risk controls | Implemented and tested | Close signals, next-open eligibility, costs, cash-only sizing, stops, monthly entry lockout and drawdown halt; stop gaps can exceed planned risk |
| Yahoo research history | Used for empirical runs | 2,443 aligned valid rows of 2,466; 23 invalid rows dropped; no price/VIX interpolation. Source rights, revision vintage and TCS actions remain unverified |
| NIFTY comparison | Labeled accurately | Yahoo `^NSEI` is a price index, not NIFTY 50 TRI |
| Backtest evidence | Generated | Development, validation, one holdout, buy/hold comparisons, factor ablations, slippage sensitivity, costs and risk metrics in the submission report |
| Cost model | Reconciled as an assumption | Current 2026-12-28 Zerodha delivery reference applied to all years; DP is fixed ₹15.34 per sell order. Historical exactness is not claimed |
| Research demo | Smoke-tested | 2,202-row research mode, v1.1 API response and web HTTP 200. API says rights unverified and `ready_for_ps=false` under the stricter importer |
| Web checks | Passed | Typecheck, lint, 16 tests and production build; map selector/state and CSV export coverage included |
| Python checks | Passed for scoped product code | 117 tests; engine/API/scripts Ruff, formatting and Mypy passed. Whole-repo Ruff reports 63 issues in the bundled intelligence kit |
| Git / remote | Local frozen commit exists | No remote push. Workspace still contains other user changes outside the v1.1 frozen strategy commit |
| Macro map | Implemented; live source not verified here | `/macro-map` displays latest annual World Bank observations for the default four countries when started with `--live-context`; no interpolation, missing values remain neutral |
| Events map | Interactive; location data unavailable from current adapter | `/events` shows the source-backed feed and only maps adapter-supplied coordinates. GDELT DOC currently supplies no verified coordinates, so no event pins are claimed |
| Context modules | Separate from score | News, macro, globe, prediction-market and on-chain outputs do not change the five-factor score; some external records remain unavailable or demonstrative |
| Public deployment | Not cleared | Provider terms and public display rights still require review; live provider connectivity could not be verified in this restricted environment |

## Remaining limitations

The empirical run is unofficial Yahoo research evidence. Yahoo data rights and revised-data vintage were not independently confirmed, TCS corporate actions were not independently reconciled, and the official NIFTY 50 TRI is absent. The contest-specific instruction accepted Yahoo for this run, with the index correctly labeled as price-only. Cost rates are a current reference snapshot applied retrospectively. The research dataset does not satisfy the stricter historical-source readiness gate.

The research-mode quick script does not consume the SQLite one-use registry because that registry requires the stricter competition-ready historical mode. The holdout was run once after freezing, with fingerprints recorded in the report, but is not marked consumed in that registry. Do not run the holdout command again.
