# Verification log

## 2026-12-28 UTC

- `python3 -m ruff format packages/engine apps/api scripts --no-cache` formatted the
  changed Python files. `python3 -m ruff check packages/engine apps/api scripts --no-cache`
  passed.
- `python3 -m mypy packages/engine/src apps/api --cache-dir /tmp/geoflux-mypy-sprint`
  passed for 26 source files.
- `PYTHONPATH=packages/engine/src:. python3 -m pytest -q -p no:cacheprovider`
  passed 54 tests, with 101 dependency deprecation warnings.
- In `apps/web`, `npm run test` passed 3 tests. `npm run lint`,
  `npm run typecheck` and `npm run build` passed.
- The synthetic `data/demo` validation passed structurally with `ready_for_ps: false`.
  A full synthetic backtest, six validation ablations and five sensitivity variants ran
  under `/tmp/geoflux-sprint-*`. These outputs are plumbing evidence only.
- An initial diagnostic invocation pointed at `data/research_fixture`, which contains
  contextual JSON rather than price CSVs, and failed as expected. Repeating with
  `data/demo` succeeded.
- Direct Python requests to the NSE and Nifty report pages failed with DNS resolution
  errors. Web research confirmed the report locations and tariff circulars.
- No historical development, validation or holdout evaluation was run. No holdout
  registration was created.

The importer has unit coverage using synthetic rows. Actual exchange export variants,
entitlement, calendar completeness and historical action adjustments remain unverified
against real source files.
