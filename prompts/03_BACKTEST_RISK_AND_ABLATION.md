# 03 — Backtest Protocol, Risk Controls, Benchmarks and Ablation

Build a defensible evaluation layer. Read `docs/BACKTEST_PROTOCOL.md` and `docs/STRATEGY_SPEC.md`.

## Implement

1. Split-aware runner with development, validation and final holdout dates. Indicators may use prior warm-up observations, but no position/return is carried into a new evaluation slice unless explicitly configured.
2. Strict min-history checks for each evaluated slice and a separate warm-up requirement.
3. Daily net-liquidation equity, monthly/annual returns, total return, CAGR, win rate, largest realized loss, max drawdown, Sharpe assumptions, profit factor, costs by category, exposure, target achievement and benchmark comparisons.
4. TCS buy-and-hold total-return benchmark only when corporate-action/dividend basis is known; otherwise call it price-only and warn. NIFTY 50 TRI comparison must use an authorized TRI series.
5. Factor ablation: full five-factor plus one variant for each factor excluded, remaining active factors reweighted equally. Keep the independently pre-registered VIX hard risk gate active in all variants and explain that this isolates the continuous F4 score contribution, not the operational safety gate.
6. Cost/slippage sensitivity at configured 5/10/20 bps per side. Include costs on every buy and sell and report totals.
7. Reproducibility manifest with input hashes, config hashes, code commit, library versions, date ranges, data source/licence, split, cost source and holdout status.
8. A guard/report convention that marks final holdout `consumed` after first inspection; do not permit repeat tuning on the same holdout.

## Acceptance

- Independent tests prove no look-ahead and no same-close fills.
- Monthly returns reconcile with the equity curve and beginning-of-month equity.
- Cost ledger reconciles to cash/equity movement.
- Benchmarks use equivalent dates and documented return basis.
- Ablation variants differ only by the named factor exclusion and equal reweighting.
- Run results are deterministic for identical inputs/config/code.
- Never invent or optimize for performance. A weak result is still a valid honest result.
