# GEOFLUX backtest evidence

## v1.1 development and validation: Yahoo research mode

This is an actual run of `scripts/quick_backtest.py` on **Yahoo Finance, unofficial** daily data. The task override accepts this source for the empirical run; source rights and corporate-action completeness remain unverified. Yahoo `^NSEI` is a **price index, not NIFTY 50 TRI**. The current reference cost rates checked 2026-12-28 were applied to every year; these are not historical effective-dated tariffs. No holdout has been run.

The loader joined TCS, `^NSEI`, and India VIX sessions, retained **2,443 of 2,466** TCS-indexed rows, and dropped **23** incomplete/non-finite/non-positive/invalid-OHLC rows. It did not fill or interpolate missing values. `scripts/build_research_data.py` retained 2,202 rows (including the 252-session warmup) from 2017-12-20 through 2026-12-24. The research dataset says rights and corporate-action reconciliation are unverified; validation `ok=true` is structural only and `ready_for_ps=false`.

### Full five-factor results

| Split | Sessions | Net return | CAGR | Win rate | Trades | Max drawdown | Largest realized loss | Target months | Total costs | TCS buy/hold net | Yahoo NIFTY price index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development 2019–2021 | 728 | +1.8180% | +0.6033% | 30.00% | 10 | -2.3333% | -₹5,080.01 (-0.4984% entry equity) | 4 | ₹2,686.26 | 100.5837% | 60.7973% |
| Validation 2022–2023 | 492 | -1.3483% | -0.6816% | 0.00% | 6 | -3.5287% | -₹5,556.20 (-0.5578% entry equity) | 1 | ₹1,936.25 | 3.2708% | 23.2938% |

### One-factor-removed diagnostics

These variants remove one factor and equally reweight the remaining factors. The independent India VIX hard gate remains active; the trend gate is removed with structural trend. A difference here is descriptive evidence only, not an optimization selection.

| Variant | Dev return | Dev DD | Dev trades / win rate | Val return | Val DD | Val trades / win rate |
|---|---:|---:|---:|---:|---:|---:|
| All five | +1.8180% | -2.3333% | 10 / 30.0% | -1.3483% | -3.5287% | 6 / 0.0% |
| Without structural trend | -0.8324% | -2.8104% | 11 / 18.2% | +1.6039% | -1.6246% | 3 / 33.3% |
| Without short-term momentum | +3.7246% | -2.4763% | 7 / 14.3% | -0.5973% | -2.9401% | 6 / 16.7% |
| Without relative strength | +3.8878% | -2.1799% | 7 / 28.6% | +0.8978% | -2.4883% | 4 / 0.0% |
| Without India VIX | -0.5478% | -3.7641% | 12 / 41.7% | -2.8215% | -4.2128% | 8 / 0.0% |
| Without GWCP | +3.5946% | -2.7249% | 9 / 22.2% | -0.9921% | -3.1744% | 6 / 0.0% |

The two-slice diagnostic suggests no clear benefit from GWCP or relative strength: removing either improved return in both periods, though these are small samples. Momentum removal helped development and validation. Trend removal hurt development and helped validation. VIX removal hurt return and increased drawdown in both periods, while adding trades. These descriptive ablations are not a basis for another strategy change.

### Development entry-gate frequency

| Gate | Pass sessions | Evaluated | Pass rate |
|---|---:|---:|---:|
| All five factors valid | 728 | 728 | 100.00% |
| Composite score ≥ 0.30 | 328 | 728 | 45.05% |
| Structural trend positive | 642 | 728 | 88.19% |
| VIX percentile below 90 | 662 | 728 | 90.93% |
| Monthly lockout inactive | 681 | 728 | 93.54% |
| Drawdown halt inactive | 728 | 728 | 100.00% |
| Position currently flat | 232 | 728 | 31.87% |
| All entry gates together | 16 | 728 | 2.20% |

Validation all-gates pass: 10/492 sessions (2.03%). Validation gate counts: score 94/492 (19.11%), trend 245/492 (49.80%), VIX 460/492 (93.50%), monthly lockout inactive 482/492, drawdown halt inactive 492/492, flat 314/492.

The development-only GWCP distribution had 447/728 values within ±0.05 (61.4%), with median -0.0006 and 90th percentile 0.0860. Composite score median was 0.2683 and 90th percentile 0.5275. The user approved one development-only change from 0.40 to 0.30; v1.1 development and validation results above were rerun with that threshold.

## Still not evaluated

- Monthly/quarterly/yearly returns exist in the ignored per-split JSON outputs under `reports/quick/`; a consolidated final report will be generated after the strategy decision and robustness pass.
- Slippage sensitivity at 5/10/20 bps per side has not yet been run.
- Official NIFTY 50 TRI comparison, authorized TCS total-return basis, and historical cost reconciliation are unavailable.
- Final chronological holdout is **not run and not registered**.

## Reproduce development and validation

From the repository root with dependencies installed:

```bash
python scripts/quick_backtest.py
```

Outputs go to ignored `reports/quick/`. The command does not run the holdout. Do not run `--holdout` until the strategy decision is approved or declined, the whole core/config is reviewed and frozen, and the holdout is preregistered. See [the data request drafts](DATA_ACCESS_REQUESTS.md) and [remaining blockers](../docs/BLOCKERS.md).
