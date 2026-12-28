# 04 — Independent Quant/Data Red-Team Validation

Do not add features. Attempt to falsify the engine.

Test at minimum:

- one-row future-data perturbation does not alter any past factor or signal;
- split boundary warm-up does not create pre-evaluation trades;
- gaps through a stop use the open, not the stop price;
- intraday stop and pending signal exit precedence is deterministic;
- a next-open gap through the planned risk budget rejects the entry or records the explicit risk exception according to the frozen contract;
- transaction costs are not double-charged in net liquidation equity and realized trade P&L;
- dividends accrue only to shares held before ex-date open and are not double-counted;
- monthly target blocks new entries but does not liquidate existing holdings;
- 8% drawdown triggers next-open liquidation and a persistent halt;
- cash never becomes negative and exposure never exceeds 100%;
- no short position can be represented;
- invalid/missing VIX or benchmark data disables the signal;
- final holdout cannot influence configuration changes.

Add regression tests for every discovered defect. Run full tests, type/lint checks and a clean CLI run. Produce a red-team report with severity, evidence, fix and residual limitation. Do not mark a defect as fixed without a test.
