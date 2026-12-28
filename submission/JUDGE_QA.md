# Judge Q&A

### What is the scored scope?

Daily, long-only TCS cash-equity simulation on NSE India. GEOFLUX does not place orders or move money.

### What are the five factors?

Structural trend, short-term momentum, relative strength, India VIX stress regime and Gap-Weighted Close Pressure. Each contributes 20%. The relative-strength specification uses NIFTY 50 TRI; this Yahoo research run used `^NSEI`, the price-index proxy, and labels it as such. News, macro, prediction-market and on-chain data do not affect the score.

### What is GWCP?

An original, unproven hypothesis: the close’s location within the day’s range, weighted by overnight gap and relative volume, may indicate acceptance or rejection of that gap. The report includes factor ablation and unseen-period observations; those do not establish alpha.

### Does a signal fill at the same close?

No. Signals are produced after a session close and are eligible at the next session open. Decision receipts expose both dates when the next session exists in the evaluated data.

### What risk controls are implemented?

Cash-only sizing; 0.5% planned trade risk; a 2×ATR20 protective stop; a 1% trailing-volume cap; a 1% monthly net target that locks new entries; and an 8% daily-close drawdown halt with next-open liquidation. Gaps and slippage can make realized loss exceed planned risk.

### What did the backtest show?

Development returned +1.8180% with 10 trades; validation returned -1.3483% with 6 trades; the one-time holdout returned -2.5943% with 6 trades and 0% wins. Full month/quarter/year results, ablations, benchmarks, costs and slippage sensitivity are in `BACKTEST_REPORT.md`. These are observed Yahoo research results, not a profitability claim.

### What are the data and cost limits?

Yahoo Finance is labeled unofficial. `^NSEI` is a price index, not TRI. The loader dropped 23 invalid rows and did not interpolate prices or VIX. Yahoo rights and TCS corporate-action completeness are unverified. A current 2026-12-28 retail cost reference was applied to all years, not historical exact rates.

### Was the holdout registered and rerun?

The command ran exactly once after frozen v1.1 commit `35a5ee5f760f2c47bf357d0158858f32dc5be126`, with config and data hashes recorded in the report. The stricter SQLite holdout registry rejects research-mode data, so it is a manually fingerprinted run rather than registry-consumed. It must not be repeated.

### What has been verified?

The Python suite passed 117 tests; scoped Ruff, formatting and Mypy passed. Web typecheck, lint, 16 tests and production build passed. Research API and web HTTP smoke checks returned 200 and served the v1.1 development result. Whole-repository Ruff reports 63 findings in the bundled intelligence kit. No browser screenshot or visual inspection is claimed.
