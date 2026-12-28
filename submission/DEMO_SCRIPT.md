# Demo script

## Current verified demo

1. Explain the TCS/NSE daily simulation and the five frozen factors.
2. Open Decision Lab using the labelled synthetic fixture. Show factor weights, score,
   risk gates and the next-session execution date.
3. Open Backtest Studio and inspect a simulated trade, cost breakdown and stop behavior.
4. Show the synthetic validation ablation and sensitivity outputs. State that these
   demonstrate the workflow and carry no historical performance evidence.
5. Explain the missing authorized data and the one-use holdout gate.

## Final demo after historical evaluation

1. Show the validation report, source terms, raw fingerprints and action reconciliation.
2. Show a real signal and the following session's simulated fill and risk sizing.
3. Open the frozen holdout report and show period profit, win rate, drawdown, target
   achievement, largest loss, total costs and both benchmarks.
4. Show validation-only ablation and cost stress outputs. Explain the reference tariff
   assumptions and any gaps or risk halts.
5. Show the frozen revision and run manifest. Keep contextual modules labelled separately.

Use historical values only when the corresponding run outputs exist. See
[BACKTEST_REPORT.md](BACKTEST_REPORT.md) for the commands.
