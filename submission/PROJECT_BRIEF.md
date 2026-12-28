# GEOFLUX Decision Lab — Dumroo Problem 1

GEOFLUX is a local-first, simulation-only decision terminal for daily long-only TCS cash equity on NSE India. Its scored strategy has exactly five equally weighted factors: structural trend, short-term momentum, relative strength, India VIX regime and Gap-Weighted Close Pressure (GWCP). The frozen relative-strength definition names NIFTY 50 TRI; this Yahoo research run supplied `^NSEI`, a price-index proxy, and labels it accurately. News, macro, globe, prediction-market and on-chain modules remain contextual and do not enter the strategy score.

The frozen v1.1.0 BUY threshold is 0.30. Signals are calculated after close and can execute no earlier than the next open. Risk controls include 0.5% planned trade risk, a 2×ATR20 stop, cash and volume limits, a 1% monthly entry lockout and an 8% daily-close drawdown halt. Opening gaps may exceed planned risk.

## Results

Using Yahoo Finance, unofficial, and the task-approved research mode, development returned +1.8180% (10 trades, 30% wins, -2.3333% maximum drawdown), validation returned -1.3483% (6 trades, 0% wins, -3.5287% maximum drawdown), and the single holdout returned -2.5943% (6 trades, 0% wins, -2.5943% maximum drawdown). The holdout was run once against frozen commit `35a5ee5f760f2c47bf357d0158858f32dc5be126`; data and configuration fingerprints are recorded in [the full report](BACKTEST_REPORT.md).

The benchmark ticker `^NSEI` is a price index, not NIFTY 50 TRI. The run dropped 23 invalid rows from 2,466 TCS-indexed rows and did not interpolate prices or VIX. TCS action completeness and Yahoo rights remain unverified. The current 2026-12-28 cost reference was applied to all years; it is not a historical exact-cost claim. The stricter data validator therefore reports `ready_for_ps=false` even though this competition brief accepted Yahoo for empirical evaluation.

GWCP is an original hypothesis, not established alpha. Factor ablations and slippage sensitivity are in the report. No post-holdout tuning was performed. The demo shows actual v1.1 research results and labels the source. See the [risk report](RISK_REPORT.md), [AI usage log](AI_USAGE_LOG.md), and [demo script](DEMO_SCRIPT.md).
