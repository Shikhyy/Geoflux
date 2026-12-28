# Demo and Submission Plan

## 1. Six-minute demo structure

1. **Problem and scope (30 sec):** Explain TCS/NSE, daily bars and the five-factor decision problem.
2. **Data provenance (45 sec):** Show source, licence/terms, dates, adjustment basis, data-quality validation and warm-up.
3. **Decision Lab (60 sec):** Pick a historical signal; show five factor values, weights, score and risk gates.
4. **Trade lifecycle (60 sec):** Show next-session entry, position size, protective stop, costs and exit reason.
5. **Backtest evidence (90 sec):** Show monthly/yearly net results, win rate, maximum drawdown, target status and benchmark comparison. Use only actual results.
6. **Ablation and robustness (45 sec):** Show whether the custom factor helps and how results change at 10/20 bps slippage.
7. **World Pulse / event-to-exposure (45 sec):** Show one source-backed event cluster and related exposures; state clearly that this is contextual, not a sixth factor.
8. **Limitations and AI log (25 sec):** Explain what was omitted, what AI got wrong and what was changed.

If the backtest is weak, do not hide it. Explain what failed, what the evidence says and why no target was forced.

## 2. One-page proposal structure

- Project name and one-sentence thesis.
- Product/market/timeframe.
- Five factors with rationale and formula summary.
- Entry/exit/position sizing and risk limits.
- Dataset period, source, cost model and holdout split.
- Results: actual metrics only.
- Original GWCP factor and ablation result.
- Limitations and what was left out.
- AI usage log summary.

## 3. Final submission checklist

- [ ] One product and one market are clearly named.
- [ ] At least two years of daily source data are validated.
- [ ] Exactly five factors in v1.0; formula and rationale shown.
- [ ] BUY/SELL/STAY OUT behavior shown.
- [ ] Entry, exit, stop, quantity and cash constraints documented.
- [ ] Profit target, per-trade risk and portfolio drawdown enforcement tested.
- [ ] Transaction costs and slippage included.
- [ ] Benchmark and corporate-action basis documented.
- [ ] Unseen holdout reserved and run only after freeze.
- [ ] Required metrics are computed from actual data.
- [ ] Repository runs from documented clean setup.
- [ ] Demo video and one-page proposal ready.
- [ ] AI log is accurate and complete.
- [ ] No credentials or raw restricted data committed.
- [ ] No live order or wallet transaction functionality.

## Local demonstration and submission

Install the Python and web dependencies using the commands in the root README. For a clearly labelled local demonstration, start the API with `GEOFLUX_DATA_DIR=data/demo GEOFLUX_CONTEXT_FIXTURE=1` and start the web app with `npm run dev`. Run the synthetic full-period simulation using the CLI in the README. This demonstrates plumbing only.

For a real submission, follow [MARKET_DATA_IMPORT.md](MARKET_DATA_IMPORT.md). Freeze the strategy, source manifest, tariff and code revision. Run development and validation first, then register and run the final holdout once. Include the resulting report, metrics, execution ledger, decision receipts, run manifest and diagnostic reports. Attach the actual source and cost evidence, [project brief](../submission/PROJECT_BRIEF.md), [AI usage log](../submission/AI_USAGE_LOG.md) and a recording following [the demo script](../submission/DEMO_SCRIPT.md). Do not submit synthetic results as historical evidence.
