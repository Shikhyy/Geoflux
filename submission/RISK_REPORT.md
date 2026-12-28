# Risk report

## Frozen controls

The simulation is long-only TCS cash equity on NSE daily bars. Five equally weighted
factors produce the score. A close signal can execute at the next open. The entry gate
requires score ≥0.30 in v1.1, positive structural trend and VIX percentile below 90.

Planned risk is 0.5% of signal-time equity with a stop two ATR20 below the signal close.
Sizing also respects cash and 1% of trailing median volume. The 1% monthly net objective
locks new entries until the next month. An 8% daily-close drawdown triggers next-open
liquidation and a run-long halt.

## v1.1 research evidence and limits

Automated tests cover timing, gaps, cost reconciliation, cash constraints, targets and
halts using synthetic data. The completed Yahoo Finance, unofficial v1.1 research run
reported development maximum drawdown -2.3333%, largest closed-trade loss -₹5,080.01,
and four months reaching the 1% net target. Validation reported -3.5287% maximum
drawdown, largest closed-trade loss -₹5,556.20, and one month reaching the target.
These are observed outputs of the stated research run, not guarantees or authorization
claims.

The Yahoo research loader retained 2,443 of 2,466 aligned TCS-indexed rows and dropped
23 invalid rows without interpolation. Yahoo data rights and revised-data vintage are
unverified, and Yahoo `^NSEI` is a price index rather than TRI. An official TRI export,
independent session calendar, and reconciled TCS actions are not available locally.
The task override accepted Yahoo for this empirical run; these gaps still limit broader
authorization and exactness claims.

Opening gaps and slippage can exceed planned risk. Daily bars cannot measure all intraday
drawdowns. Costs are reference assumptions, with fixed GST-inclusive DP fees and no
contract-note rounding. Ex-date dividend accrual differs from payment-date cash receipt.
The engine rejects evaluated periods affected by subsequent split/bonus adjustments.
Yahoo `^NSEI` is a price index, not a total-return index. The holdout was run once and
reported -2.5943%, six trades, 0% wins, -2.5943% maximum drawdown, largest realized loss
-₹4,931.90, and zero months at the 1% target. The risk halt was not triggered in any
split (`risk_halt_occurred=false`), so the 8% portfolio halt remains covered by tests
rather than observed in these samples. See [the complete backtest report](BACKTEST_REPORT.md).
