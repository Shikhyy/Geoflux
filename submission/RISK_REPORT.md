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

The latest live Yahoo candidate acquisition is not acceptable for a historical claim:
TCS returned two zero-volume placeholders, the Yahoo NIFTY price-index response had two
missing OHLC rows, and India VIX had 18 missing OHLC dates. No values were interpolated.
Yahoo data rights are unverified, and Yahoo `^NSEI` is not the required NIFTY 50 TRI.
The official TRI export, independent session calendar, and reconciled TCS actions are
not available in the local source inbox.

Opening gaps and slippage can exceed planned risk. Daily bars cannot measure all intraday
drawdowns. Costs are reference assumptions, with fixed GST-inclusive DP fees and no
contract-note rounding. Ex-date dividend accrual differs from payment-date cash receipt.
The engine rejects evaluated periods affected by subsequent split/bonus adjustments.
Yahoo `^NSEI` is a price index, not a total-return index. The single final holdout has not
yet been run. Risk-state transitions were not triggered in either development or
validation (`risk_halt_occurred=false` in both), so the 8% portfolio halt remains covered
by tests rather than observed in these samples.
