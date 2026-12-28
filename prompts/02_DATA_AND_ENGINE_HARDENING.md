# 02 — Harden the Data Contract and Five-Factor Engine

Implement the P0 data and quant engine against `docs/DATA_CONTRACTS.md` and `docs/STRATEGY_SPEC.md`.

## Required work

1. Review the starter engine carefully; do not assume it is correct because tests pass.
2. Harden CSV parsing: required columns, numeric coercion, dates, duplicates, timezone/session semantics, OHLC invariants, positive prices, non-negative volume, auxiliary-series alignment and manifests.
3. Validate exact symbol/exchange/currency and adjustment basis from the manifest. Refuse incompatible input rather than silently normalizing.
4. Implement the five factor formulas exactly; all values bounded to [-1,1]. Missing factor -> STAY OUT; do not renormalize core weights.
5. Add an explicit scoring trace containing each factor value, weight and contribution.
6. Implement the exact signal rules, no same-close fills, next-session-open execution, cash-only long state machine, one position, stop gap behavior and trade ledger.
7. Add dividend accrual only when a correctly normalized `dividends.csv` is present; avoid double-counting if the OHLC series already includes distributions.
8. Ensure all fee components are applied exactly once and the run manifest records tariff source/effective dates. Do not present the example cost YAML as verified for every historical date.
9. Ensure synthetic data is impossible to mistake for historical data in CLI output, API responses and reports.
10. Add tests for every branch, especially stop gaps, entry rejection, monthly lockout, drawdown liquidation and data gaps.

## Acceptance

- Run `pytest -q`.
- Run CLI validate on synthetic fixture and show explicit synthetic warning.
- Run a synthetic backtest and verify no same-close execution, cost reconciliation and benchmark labels.
- No performance result from synthetic fixtures may be used in docs as a strategy claim.
- Do not modify final holdout dates or thresholds to improve results.

If an existing behavior violates the spec, fix the code and add a regression test. If the spec itself is inconsistent, document it and request a decision instead of silently changing it.
