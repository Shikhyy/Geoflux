# Backtest and Evaluation Protocol

## 1. Purpose

Produce a reproducible evaluation that can be independently inspected. A large return number is not a success if timing, data, costs or splits are invalid.

## 2. Proposed chronological split

Use the following only if source data coverage and quality support it:

| Slice | Dates | Permitted use |
|---|---|---|
| Development | Through 2021-12-31 | Implementation, exploratory checks and parameter decisions with an experiment log |
| Validation | 2022-01-01 to 2023-12-31 | Validate stability and freeze all v1.1 choices before final test |
| Final holdout | 2024-01-01 to latest complete available session | One final evaluation, no tuning |

Include at least 252 prior trading sessions for factor warm-up before each reported slice. Warm-up observations may calculate features but must not count as evaluated returns/trades in that slice unless the protocol explicitly states otherwise.

The historical dataset must contain at least 504 evaluated sessions plus the
252-session warm-up. Individual chronological slices may contain fewer than
504 sessions and report their actual coverage. A missing or empty slice fails.

Minimum PS requirement is at least two years of daily data. The longer split above is a stronger target, not a claim that data has already been obtained. If valid history is insufficient, fail the requested split and report the actual coverage; do not silently move the holdout.

## 3. Holdout governance

Before running final holdout:

- freeze strategy config and commit;
- record git commit hash;
- hash config, data manifest and input files;
- store the pre-registration timestamp;
- ensure the holdout has not been used in any parameter selection.

After the holdout report is viewed, mark it `CONSUMED`. A changed strategy cannot be re-evaluated on the same period and described as unseen. Find a new untouched period or clearly downgrade the result to exploratory.

## 4. Execution assumptions

- Close-time signals fill no earlier than next session open.
- Apply adverse slippage to execution price: buy = open × (1 + bps/10,000); sell = reference fill × (1 - bps/10,000).
- Stops use OHLC conservative rules in `STRATEGY_SPEC.md`.
- Do not fill at a price outside the observed daily high/low except where a next-open gap rule explicitly uses the open.
- Do not permit negative cash or leverage.
- Apply dividends/corporate actions consistently to position units and benchmark returns.
- If a session is missing from a required series, do not forward-fill market prices/volume/VIX to manufacture a signal. A documented stale-value policy may be used only for low-frequency macro context, not for the daily core without approval.

## 5. Corporate actions and price basis

The input manifest must explain how splits/bonus issues and dividends are represented. Price, volume, quantity and dividend-per-share units must be mutually consistent. Do not mix raw OHLC with adjusted close. The data adapter must record the vendor's adjustment convention and test for abnormal discontinuities. For total-return comparisons, use an authorized NIFTY 50 TRI series and a consistent dividend treatment for TCS.

## 6. Costs

Costs are charged on every side and included in equity/trade P&L. Maintain a line-item cost ledger. Use a base tariff plus at least two slippage sensitivity runs (10 and 20 bps/side). The exact tariff must be verified against the selected broker/exchange/statutory source and its effective date; do not reuse a current rate as if it applied to all historical years.

## 7. Metrics

- Net return: after all modeled costs and distributions.
- CAGR: based on elapsed calendar years; state if sample is too short.
- Win rate: winning closed trades divided by all closed trades; disclose whether breakeven trades count as wins or losses (default: not wins).
- Largest realized loss: worst closed-trade net P&L in currency and percent of equity at entry.
- Maximum drawdown: maximum peak-to-trough of daily net liquidation equity.
- Profit by period: monthly, quarterly and yearly net returns.
- Exposure: days invested divided by evaluated trading sessions.
- Sharpe: annualized using daily excess returns and 252 sessions; disclose risk-free-rate assumption (default 0 for a transparent descriptive metric, not a claim of precise risk-adjusted alpha).
- Profit factor: gross winning trade P&L / absolute gross losing trade P&L; define behavior if no losing trades.
- Costs: total and per-category, and as a fraction of gross P&L.

## 8. Benchmarks

1. TCS buy-and-hold total-return benchmark, including corporate-action and dividend treatment.
2. NIFTY 50 TRI as broad-market context.

Compare equivalent periods, initial capital, reinvestment assumptions and data availability. Do not compare a strategy net of costs against an inconsistent gross price-only benchmark without a clear label.

## 9. Required robustness work

- Factor ablation (six variants, same dates and costs).
- Slippage sensitivity at 5/10/20 bps per side.
- Cost sensitivity with tariff assumptions stated.
- Trade count and exposure comparison, not return alone.
- Parameter perturbation only on development/validation; document how many variants were tried.
- Data-quality perturbation and missing-data tests.
- Optional rolling walk-forward analysis, distinct from the final holdout claim.

## 10. Reproducibility manifest

Every run writes JSON containing:

- run ID and created-at timestamp;
- strategy version and config SHA-256;
- git commit;
- data file checksums and manifest;
- source, licence, retrieval time and timezone;
- date range and split;
- rows/sessions loaded, removed and rejected with reasons;
- cost configuration and effective dates;
- slippage assumption;
- code/library versions;
- metrics and output file hashes;
- holdout status (not-run / consumed / exploratory);
- data-mode flag (`synthetic`, `historical`, `cached` etc.).
