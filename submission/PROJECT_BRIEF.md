# GEOFLUX Decision Lab

GEOFLUX is a simulation-only daily TCS/NSE cash-equity decision system. Five frozen
factors contribute equally to a transparent score

| Factor | Purpose |
|---|---|
| Structural trend | EMA alignment and distance from the long-term EMA |
| Short-term momentum | Volatility-normalized 20-session return |
| Relative strength | TCS return relative to NIFTY 50 TRI |
| India VIX regime | Trailing percentile of market stress |
| Gap-Weighted Close Pressure | Close location weighted by overnight gap and relative volume |

A score of at least 0.40, positive trend, VIX percentile below 90 and risk gates permit
a next-open entry. A nonpositive score or sufficiently negative trend schedules an exit.
The stop uses twice ATR20. Planned risk is 0.5% of equity, with cash and volume caps.
The monthly 1% target locks new entries. An 8% daily-close drawdown triggers next-open
liquidation and a run-long halt. Gaps can exceed planned risk.

The deterministic engine records decisions, trades, costs and equity. Its methodology
requires chronological validation, an independently sourced session calendar and a
one-use holdout. The available fixtures are synthetic. Historical results remain
unavailable pending authorized data and the evaluation described in
[BACKTEST_REPORT.md](BACKTEST_REPORT.md).

The reference tariff contains documented historical assumptions. The original GWCP
hypothesis requires ablation and unseen evaluation. Contextual news, globe and on-chain
views have no influence on the score. See [RISK_REPORT.md](RISK_REPORT.md) and
[AI_USAGE_LOG.md](AI_USAGE_LOG.md).
