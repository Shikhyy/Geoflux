# Test Plan and Acceptance Criteria

## 1. Engine unit tests

- F1/F2/F3/F4/F5 output finite values bounded to [-1,1].
- Factor calculation uses only trailing inputs and is invariant to future rows appended after date t.
- Missing required factor results in STAY OUT, not weight renormalization.
- Score equals 20% weighted sum.
- VIX percentile boundary at 90 blocks entry.
- Buy threshold is inclusive at 0.40; F1 gate is strict `>0`.
- Sell threshold is inclusive at 0; trend exit is strict `<-0.20`.
- No same-close execution.
- Next-session entry and signal exit use the documented fill sequence.
- Stop gap below level fills at open, not the stop price.
- Intraday low through stop fills at stop price before sell-side slippage.
- No short/negative quantity or negative cash.
- Quantity respects planned risk, cash and 1% median-volume cap.
- Monthly target locks entries only; it does not force liquidation.
- Drawdown circuit breaker cancels entries and liquidates next open; halt persists for remainder of run.
- Every fill includes all cost components once.
- No trade opens if data-quality gate fails.

## 2. Data tests

- Duplicate dates, unsorted dates, NaNs, infinities, negative values and invalid OHLC relationships are rejected with reasons.
- Benchmark and VIX date alignment is validated.
- Warm-up requirements are enforced.
- Price adjustment basis and volume basis are present in manifest.
- Data with fewer than two years of valid daily observations fails PS-readiness validation.
- Synthetic data is tagged and cannot be promoted to historical without an explicit manifest replacement.

## 3. Backtest tests

- Same input/config/code version produces identical ledger and metrics.
- No next-day data appears in current-day factor calculations.
- No holdout observations influence development/validation parameter selection.
- Monthly returns reconcile to equity curve.
- Cumulative costs reconcile to cash/equity changes.
- Benchmark date range and total-return basis match.
- Ablation runs differ only by the declared factor removal/reweighting.
- Slippage sensitivity increases costs and cannot improve pre-cost execution economics by accident.

## 4. API tests

- Health endpoint has no secrets.
- Missing data returns unavailable state, not a fake decision.
- Arbitrary path and arbitrary SQL input are rejected/not exposed.
- Report endpoints include data_mode, split, source manifest and run hashes.
- Unavailable provider is isolated and visible.

## 5. Frontend tests

- All navigation items exist and are keyboard accessible.
- Selected, loading, empty, stale, error and synthetic states are distinct.
- `prefers-reduced-motion` disables globe animation.
- Globe has a synchronized text-event fallback.
- No source or quote is represented as verified without source metadata.
- Decision Lab displays exactly five factors and their weights.
- News/on-chain modules cannot mutate the strategy score.
- Charts provide units, source, period and timezone labels.

## 6. Manual review

- Run the demo with synthetic fixture and verify visible warning.
- Run with no data and verify safe empty state.
- Run with a real authorized data folder and inspect manifest, metrics and several trades.
- Review at least one buy, one sell, one stop gap, one STAY OUT and one risk halt.
- Record a short screen capture of the complete flow.
