# AI usage log

- Codex assisted with repository implementation, testing and documentation in the
  preceding build work. Earlier work included synthetic fixtures and local browser checks.
- In the readiness sprint, Codex inspected the strategy and data contracts, researched
  NSE/Nifty report locations and published tariff sources, implemented import and cost
  reference workflows, and added tests.
- The implementation distinguishes gross DP charges from per-share fees and separates
  IPFT from exchange charges. Historical broker continuity remains an explicit assumption.
- Codex ran the checks recorded in [VERIFICATION_LOG.md](../docs/VERIFICATION_LOG.md).
  It did not evaluate the historical holdout or invent performance numbers.
- Human review is needed for data authorization, actual source files, historical cost
  assumptions and final submission evidence.
