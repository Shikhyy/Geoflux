# GEOFLUX Decision Lab

**Dumroo Problem 1 · Five-Factor Trading Decision System**

GEOFLUX is a local-first, simulation-only research terminal for one narrow task: make an explainable daily decision for long-only TCS cash equity on NSE India. It does not place orders. Its competition strategy is frozen at five equally weighted factors: structural trend, volatility-scaled short-term momentum, relative strength, India VIX stress regime, and Gap-Weighted Close Pressure (GWCP). The relative-strength factor is specified against NIFTY 50 TRI; this Yahoo research run used `^NSEI`, a price-index proxy, and labels it accurately. News, macro, prediction markets, and on-chain observations remain separate context and never enter the score.

## How a decision works

After session close, the engine computes all five bounded factor values and a 20%-each composite score. In v1.1 it can propose BUY only when the score is at least 0.30, trend is positive, VIX percentile is below 90, and the data/risk gates pass. This is the one approved development-only revision from v1.0; development and validation were rerun before freezing. A signal is eligible for the next session open. Position sizing uses a 0.5% planned risk budget, a 2×ATR20 stop, cash limits, and a 1% trailing-volume participation cap. A 1% monthly net target locks new entries; an 8% daily-close drawdown requests next-open liquidation and stops new entries for the run. Stop gaps can exceed planned risk.

GWCP is the original hypothesis: a close’s location within its daily range may help distinguish acceptance from rejection of a meaningful overnight gap when volume is elevated. It is a hypothesis to test with ablation and unseen data, not an established source of alpha.

## Evidence status

The engine and local application are covered by automated tests. A Yahoo Finance, unofficial research run used 2,443 aligned rows after dropping 23 invalid rows, and produced development, validation, and one locked holdout evaluation. Yahoo rights remain unverified, its NIFTY ticker is a price index rather than TRI, and TCS actions remain unreconciled. The contest brief accepted Yahoo for this evaluation; the stricter application validator still marks the dataset not competition-ready. See [the results and limits](BACKTEST_REPORT.md).

## Limitations

Daily OHLC bars cannot reveal every intraday portfolio drawdown or guarantee stop fills. Slippage is modeled, not observed. The reference cost schedule is not proof of exact historical brokerage charges. Claims requiring official-source rights or historically exact costs need separately verified source and tariff evidence.

**Current claim:** GEOFLUX demonstrates a tested five-factor workflow and reports the observed Yahoo research results without a profitability claim. The final holdout was run once and was negative. See [the blocker list](../docs/BLOCKERS.md), [the backtest evidence report](BACKTEST_REPORT.md), and [the risk report](RISK_REPORT.md).
