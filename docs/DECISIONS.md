# Engineering decisions

| Decision | Reason |
|---|---|
| Keep the engine independent of contextual providers | Preserve the frozen five-factor competition contract. |
| Use SQLite for local run records and holdout registration | A single local file supports durable records without another service. Preserve and back up the registry. |
| Require adjusted OHLC and volume plus separate dividends | Avoid applying split adjustments or cash distributions twice. |
| Use an independent session calendar for historical input | Identical omissions across all three market series cannot otherwise be detected. |
| Reserve the 2024 onward holdout for a registered, committed run | Avoid accidental repeated evaluation. Registration fingerprints inputs, code, configuration and runtime versions. |
| Restrict diagnostics to development and validation for historical data | Ablation and slippage sensitivity must not drive holdout selection. |
| Start the TCS and TRI benchmarks at the first evaluation close | TRI is close-only. Benchmark entry is a comparison convention, distinct from strategy next-open execution. |
| Use explicit source opt-in for contextual observations | Default operation remains local and unavailable sources remain visible. |
| Keep intelligence separate from financial calculations | Context never alters the score, gates, sizing, or execution. |
