# Dumroo Problem 1 — Exact Problem-Statement Traceability

**Chosen problem:** Finance — 5-Factor Trading Decision System.  
**Rule:** every row below must be implemented and demonstrated. Broader GEOFLUX modules are extensions, not substitutes.

| Official requirement | GEOFLUX implementation | Evidence required | Gate |
|---|---|---|---|
| Pick five factors and explain why | Five frozen factors with formulas and rationale in `STRATEGY_SPEC.md` | Factor table, score trace and ablation | P0 |
| Combine factors into a clear decision | Equal-weight score plus explicit risk/eligibility gates; BUY / SELL / STAY OUT | Unit tests and Decision Receipts | P0 |
| Give reason for each trade | Store factor values, weights, score, gates, signal date, execution date and exit reason | Inspectable receipt per decision/trade | P0 |
| Specify strategy, entry, exit, position sizing | Long-only TCS cash equity; next-session entry; next-open signal exits; stop rule; share sizing and exposure cap | Strategy config, trade ledger, tests | P0 |
| Profit target and maximum loss per trade/overall | 1% monthly net target locks new entries; 0.5% planned risk budget; 8% daily-close drawdown circuit breaker | Risk state transitions and tests | P0 |
| One product and one market | TCS equity on NSE India only in competition core | Config validation and report header | P0 |
| At least two years of daily data | Require ≥504 valid trading sessions after warmup, or explain the actual session count and fail if insufficient | Data validation report | P0 |
| Include trading costs | Configurable brokerage, STT, exchange, stamp duty, SEBI fee, GST, DP charge and slippage, each side where applicable | Cost ledger reconciles to equity | P0 |
| Hold data unseen until final test | Chronological development/validation/holdout; proposed 2016–2021 / 2022–2023 / 2024 onward if data supports | Run manifest, config hash, split report | P0 |
| Working code with setup instructions | Python engine, API and web terminal | Clean-machine setup and tests | P0 |
| Backtest report: profit by period, win rate, largest drawdown, target results | Metrics and monthly/yearly tables | Generated report from actual data | P0 |
| Short demo | Walk through factor score, BUY/SELL/STAY OUT, risk gate, costs and out-of-sample report | Recorded demo and script | P0 |
| One page: design, limits, omissions and AI log | Submission brief and actual AI usage log | Final one-pager | P0 |
| Explain code and make a small change live | Modular engine, config-driven thresholds and tests | Prepared live-change exercise | P0 |

## Scope guardrail

The following do not count toward the five factors and must not secretly affect them: global news, Macro Map, news sentiment, bank research, prediction markets, COT positioning, currency strength, on-chain wallet flows, stablecoins, DeFi metrics and LLM-generated analysis. They can appear in the terminal as independent context.

## Acceptance definition

The project is not PS-complete merely because a UI exists. It is complete only when a reviewer can:

1. supply a compatible folder containing the documented daily data;
2. run validation and see every issue clearly;
3. run the frozen strategy with explicit transaction costs;
4. reproduce the same trade ledger and metrics from the same inputs/config;
5. inspect the required report and an individual Decision Receipt;
6. verify that the holdout split was not used for tuning; and
7. run the test suite, including timing, costs, stop-gap and risk-limit tests.

## What “beyond the PS” means

- Factor ablation and cost sensitivity, not merely one aggregate backtest.
- Benchmark against TCS total-return buy-and-hold and NIFTY 50 TRI.
- Reproducible run manifests and decision receipts.
- A polished institutional terminal interface.
- Event-to-exposure graph and particle globe.
- Read-only on-chain context.
- Explicit data freshness, quality, source licensing and uncertainty.
