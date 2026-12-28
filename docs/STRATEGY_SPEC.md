# GEOFLUX Decision Lab — Frozen Strategy Specification v1.1

**Instrument:** TCS equity  
**Market:** NSE India  
**Product:** cash equity, delivery-style, long-only, unleveraged simulation  
**Frequency:** daily OHLCV  
**Initial capital:** ₹1,000,000 (₹10 lakh)  
**Maximum concurrent positions:** 1  
**Shorting/leverage:** prohibited  
**Weights:** 20% per factor  
**Version:** 1.1.0
**Status:** hypotheses and rules to test, not a claim of profitability

### v1.1 revision note

After the v1.0 development run, the BUY score threshold was changed once from 0.40 to
0.30, using development-only gate counts and score distribution. No factor definition,
weight, risk limit, exit rule, or execution rule changed. Validation was rerun after this
revision; the final holdout remains unseen until its single approved run.

## 1. Available information and timing

- A signal for session `t` is calculated after the official daily close for `t` is available.
- An entry or signal-based exit generated at close `t` may execute no earlier than session `t+1` open.
- No same-close execution is allowed.
- Protective stops are active after entry and can trigger intraday using session high/low, with conservative opening-gap handling.
- All rolling calculations use trailing observations only. Never backfill a historical feature with future values.
- Prices, volume, benchmark and VIX must be aligned by exchange session date. Missing required observations make that day's signal unavailable.

## 2. Factor definitions

All factor outputs are bounded to [-1, +1]. `clip(x, -1, +1)` is applied after normalization. Parameters below are fixed in v1.1 and are not tuned on final holdout.

### F1 — Structural Trend

Use EMA(50), EMA(200) and close-to-EMA200 distance:

`F1 = 0.5 * tanh(((EMA50 / EMA200) - 1) / 0.05) + 0.5 * tanh(((Close / EMA200) - 1) / 0.08)`

Rationale: distinguish medium/long trend alignment from price extension. Positive values indicate constructive trend structure; negative values indicate deteriorating structure.

### F2 — Short-Term Momentum

`R20 = Close[t] / Close[t-20] - 1`  
`Vol20 = std(log_return over trailing 20 sessions)`  
`F2 = tanh(R20 / max(2 * Vol20 * sqrt(20), epsilon))`

Rationale: normalize 20-session return by realized volatility so ordinary fluctuations are not treated as equally meaningful across volatility regimes.

### F3 — Relative Strength vs NIFTY 50 TRI

`R63_stock = Close[t] / Close[t-63] - 1`  
`R63_benchmark = TRI[t] / TRI[t-63] - 1`  
`F3 = tanh((R63_stock - R63_benchmark) / max(0.10, 2 * Vol20 * sqrt(63)))`

Rationale: measure whether TCS is leading or lagging the broad Indian equity total-return benchmark. The 10% denominator floor avoids extreme scores from tiny measured volatility.

### F4 — India VIX Stress Regime

Calculate the trailing 252-session percentile rank of the current India VIX close, using only observations up to and including `t`:

`VIX_Pctl = rolling_percentile_rank(VIX[t], previous up-to-252 valid VIX closes)`  
`F4 = clip((70 - VIX_Pctl) / 30, -1, +1)`

Interpretation: low/ordinary VIX percentile is positive; 70th percentile is neutral; 100th percentile is -1. The percentile is a market-stress proxy, not a directional predictor. Entry is separately prohibited at percentile >=90.

### F5 — Gap-Weighted Close Pressure (GWCP), original hypothesis

`CLV = ((Close - Low) - (High - Close)) / max(High - Low, epsilon)`  
`Gap = abs(Open[t] - Close[t-1])`  
`GapWeight = min(Gap / ATR20[t-1], 1)`  
`VolumeWeight = min(Volume[t] / (2 * median(Volume[t-20:t-1])), 1)`  
`F5 = clip(CLV * GapWeight * VolumeWeight, -1, +1)`

Rationale: test whether a meaningful overnight gap accompanied by unusual volume is accepted or rejected by the session close. Positive values reflect a close near the high; negative values reflect a close near the low. This is an original engineering hypothesis, not an established source of alpha. Its value must be assessed through ablation and unseen data.

## 3. Composite score

`S = 0.20*F1 + 0.20*F2 + 0.20*F3 + 0.20*F4 + 0.20*F5`

All five factors must be present and finite. If any required factor is missing, do not renormalize the remaining weights; set the decision to STAY OUT with `DATA_UNAVAILABLE` reason.

## 4. Signal rules

### BUY

Generate a BUY signal at session close only when all are true:

- current position is flat;
- all five factors are available;
- `S >= 0.30`;
- `F1 > 0`;
- India VIX percentile `< 90`;
- monthly target lockout is inactive;
- portfolio drawdown halt is inactive;
- there is enough validated data and no data-quality gate is active.

Submit a simulated next-session-open entry. The quantity is determined from close-time information. If the next open makes the entry invalid under the risk/capital limit (e.g., price gaps through the protective stop or above the permitted entry limit), reject/cancel the entry and record why. Do not resize using knowledge of the future open in a way that implies the decision-maker knew it before the order.

### SELL

For an open position, generate a next-session-open exit if either:

- `S <= 0`; or
- `F1 < -0.20`.

The intraday protective stop has precedence over a signal exit. SELL means close the long position; no short position is opened.

### STAY OUT

All other cases. STAY OUT while flat means no position. STAY OUT while invested means maintain the position unless a stop, sell signal or portfolio circuit breaker applies.

## 5. Position sizing and exposure

- Planned risk budget: 0.5% of net liquidation equity at signal close.
- Initial stop distance: 2 × ATR(20), with ATR calculated at signal close.
- Long stop reference: `signal_close - 2 * ATR20`.
- Quantity is integer shares and is capped by (a) risk budget including estimated round-trip costs, (b) cash available including buy-side costs, and (c) 1% of trailing 20-session median daily volume.
- Maximum gross exposure: 100% of available equity/cash. No leverage.
- Maximum concurrent holdings: one.
- No pyramiding, averaging down or additional entry while already invested.
- If no positive quantity can be opened without violating a limit, reject the order and record the gate.

The 0.5% is planned risk, not guaranteed maximum realized loss. Overnight gaps and execution slippage can create realized losses above the budget. The engine must report these honestly.

## 6. Stop execution

For an already-active long stop `StopPrice` on session `t`:

1. If `Open[t] <= StopPrice`, fill at `Open[t]` less sell-side slippage (adverse gap).
2. Else if `Low[t] <= StopPrice`, fill at `StopPrice` less sell-side slippage.
3. Otherwise, remain invested.

A stop is not guaranteed to fill at the stop price. The opening gap rule is mandatory. If a new position opens on session `t`, the stop is active for the remainder of that session using its low, subject to the opening-gap check.

## 7. Targets and limits

- Monthly net profit objective: +1.0% relative to beginning-of-month net liquidation equity.
- On a session close when month-to-date net liquidation equity reaches or exceeds +1.0%, lock out new entries until the next calendar month. Keep managing an existing position normally.
- Planned loss budget per trade: 0.5% of signal-time net liquidation equity.
- Maximum portfolio drawdown: 8% from net-liquidation-equity high-water mark.
- If daily-close drawdown reaches or exceeds 8%, set `HALTED_PENDING_LIQUIDATION`, cancel new entries and liquidate at the next available open. After liquidation, disable new entries for the remainder of that backtest run.
- Daily bars cannot observe every intraday portfolio drawdown. Protective stops are evaluated with OHLC data; portfolio circuit breaker is daily-close based. Document this limitation.

## 8. Costs and slippage

Use the current reference in `config/costs.yaml` or a bounded, effective-dated historical reference schedule. Calculate brokerage, STT, exchange transaction charge, IPFT, stamp duty, SEBI turnover fee, GST on applicable components, fixed DP charge and adverse slippage. Do not assume that a historical charge schedule is identical to the present one. Record the tariff source, effective date, retrieval date and unverified fields in each run manifest. See [execution costs](EXECUTION_COSTS.md) for assumptions.

Base slippage assumption: 5 bps per side. Sensitivity: 10 bps and 20 bps per side. Slippage is an explicit modeling assumption, not an observed fill statistic.

## 9. Trade state machine

States: `FLAT`, `ENTRY_PENDING`, `LONG`, `EXIT_PENDING`, `HALTED_PENDING_LIQUIDATION`, `HALTED`.

- Evaluate stop for any active position using current session OHLC.
- Execute pending signal exits at open before evaluating any new entry.
- Execute a pending entry at open only if cash, stop and risk gates pass.
- Evaluate close-time signal after current session data is complete.
- Enforce monthly target and drawdown state at daily close.
- Never allow simultaneous entry and exit of the same position in the same logical step without a documented order sequence.
- Every state transition must write an event to the execution ledger.

## 10. Factor ablation

Run six fixed comparisons on the same periods and cost assumptions:

1. Full five-factor system.
2. Exclude F1, reweight remaining four equally.
3. Exclude F2, reweight remaining four equally.
4. Exclude F3, reweight remaining four equally.
5. Exclude F4, reweight remaining four equally (retain independent hard VIX gate only if the test protocol pre-registers it; disclose this choice).
6. Exclude F5, reweight remaining four equally.

When F1 is excluded its independent trend entry and exit gates are also removed.
The VIX percentile entry gate is retained in every variant as an independent
stress limit. These choices are recorded with each diagnostic run.

Ablation is a diagnostic, not an optimization loop. Do not select the best variant using the final holdout.

## 11. Required report fields

Profit by month/quarter/year, net cumulative return, CAGR where period permits, win rate, number of trades, largest realized loss, max daily-close drawdown, months target achieved, total costs by category, exposure percentage, average holding period, profit factor, Sharpe (with assumptions), benchmark comparison and all risk-halt events.
