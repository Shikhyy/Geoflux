# Risk report

## Frozen controls

The simulation is long-only TCS cash equity on NSE daily bars. Five equally weighted
factors produce the score. A close signal can execute at the next open. The entry gate
requires score ≥0.40, positive structural trend and VIX percentile below 90.

Planned risk is 0.5% of signal-time equity with a stop two ATR20 below the signal close.
Sizing also respects cash and 1% of trailing median volume. The 1% monthly net objective
locks new entries until the next month. An 8% daily-close drawdown triggers next-open
liquidation and a run-long halt.

## Evidence and limits

Automated tests cover timing, gaps, cost reconciliation, cash constraints, targets and
halts using synthetic data. Historical largest loss, drawdown, monthly target achievement
and risk transitions remain unavailable until the authorized evaluation runs.

Opening gaps and slippage can exceed planned risk. Daily bars cannot measure all intraday
drawdowns. Costs are reference assumptions, with fixed GST-inclusive DP fees and no
contract-note rounding. Ex-date dividend accrual differs from payment-date cash receipt.
The engine rejects evaluated periods affected by subsequent split/bonus adjustments.
The benchmark is a total-return index; it is not an executable TCS position.
