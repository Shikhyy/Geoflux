# AI usage log

## Work performed

- Codex inspected strategy/data contracts and the eight exact-path files in `geoflux_updates.zip`. It extracted them outside the repository and compared by full relative path before integrating requested research-mode changes.
- Codex added the Yahoo research backtest/data path, source and benchmark labels, next-session receipt details, and trade factor display. Yahoo `^NSEI` is shown as a price index, not TRI.
- Codex ran development and validation diagnostics, checked the GWCP/composite distributions, proposed one development-only BUY threshold change (0.40 to 0.30), and waited for the user's approval. The user approved; v1.1 changed no factor formula, weight, risk limit, exit rule, or fill rule.
- Codex ran the locked holdout command once after the frozen strategy commit, then did no parameter changes. The holdout ablations were part of that single command. Development/validation slippage sensitivity was run separately; holdout slippage was not rerun.
- Codex corrected the demo launcher's stale registry reuse by scoping generated research registries to a strategy-config hash. It reran the local API/web smoke check and confirmed the v1.1 development result was served.
- Codex found that `--data-dir` still inherited synthetic context fixtures. Research mode now disables those fixtures; absent providers return `not_connected`. A regression test covers the mode selection.
- Codex updated the project brief, demo script, risk and backtest reports, strategy/status docs and verification log. It did not send data-access requests or push to a remote.

## Errors and rejected assumptions

- The initial restricted-shell package and Yahoo requests failed on DNS. The requested PyPI install and Yahoo backtest then succeeded on the approved network path.
- An early integration exposed Yahoo `^NSEI` through a TRI-shaped field. Codex changed the output labels so it is explicitly price-only.
- The first demo smoke check found an old cached v1.0 run in the reusable registry. Codex added config-fingerprint registry isolation, tested it, and verified the API now reports v1.1 (+1.817996% development).
- The data validator remains `ready_for_ps=false` because source rights, action reconciliation, and independent session calendar evidence are absent. This status was not changed to make the dataset appear stronger.

## Evidence and human decisions

- The user approved the only strategy parameter revision. v1.1 was committed as `35a5ee5f760f2c47bf357d0158858f32dc5be126`.
- Development: +1.8180%, 10 trades, 30% wins, -2.3333% max drawdown. Validation: -1.3483%, 6 trades, 0% wins, -3.5287% max drawdown. Holdout, run once: -2.5943%, 6 trades, 0% wins, -2.5943% max drawdown.
- The holdout command ran against the frozen commit/config and raw-input hashes recorded in `BACKTEST_REPORT.md`. The stricter SQLite holdout registry does not accept research-mode data, so the run is manually fingerprinted and is not marked registry-consumed. No holdout rerun is permitted.
- Yahoo source rights and corporate-action completeness remain unverified. The contest override accepted Yahoo for this empirical run. Current 2026-12-28 cost rates were applied across all years; no historical exactness claim is made.

## Verification

- Latest Python suite: 112 passed, one Starlette TestClient deprecation warning. Targeted engine/API/scripts Ruff check passed; Ruff format check reported 55 files already formatted; Mypy passed for 27 engine/API source files.
- Web: `npm ci` succeeded (394 packages); typecheck, lint, 13 tests and production build passed. Node emitted experimental type-stripping and module-type warnings.
- Whole-repository Ruff reported 63 findings in the bundled `GEOFLUX_Data_Intelligence_Kit`; scoped product checks passed.
- Research dataset build returned 2,202 sessions. Demo API health and data status returned HTTP 200, latest backtest reported v1.1 development metrics, and web root returned HTTP 200. No browser visual inspection was possible.
- No raw Yahoo CSVs were committed. No remote push was made. See [the detailed verification log](../docs/VERIFICATION_LOG.md).

## Human reflection (complete before submission)

- What engineering or modeling decision did I personally make after reviewing the evidence?
- Which limitation most changes how I would present GEOFLUX to judges, and why?
- What would I test next if I had another week and authorized data?
