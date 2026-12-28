# GEOFLUX backtest evidence

## Frozen revision and data

Strategy v1.1.0 was frozen in Git commit `35a5ee5f760f2c47bf357d0158858f32dc5be126`. Strategy config SHA-256: `0920df0ebed4cbd0621c2959ce3bb88ea88469344f1b4457e0a5a82682528285`. Costs config SHA-256: `3bfc919d2caa7e8340c390dda5614554d77a59860d038cfb174a6250ae426f90`.

Data source: **Yahoo Finance, unofficial**. TCS ticker `TCS.NS`; market proxy `^NSEI` is a **price index, not NIFTY 50 TRI**; volatility ticker `^INDIAVIX`. The competition override accepted Yahoo for the empirical run. Redistribution rights and TCS corporate-action completeness remain unverified. Data CSV SHA-256 values:

| Input | SHA-256 |
|---|---|
| `TCS.NS.csv` | `20fdf61403f2ed1e6ad1c3e0c80fdcc55d5656dd4f9aed1428f9ca31bf781b04` |
| `NSEI.csv` | `b1ba4ce369fd7564036f427a8d1d796156d46e8be92dabd19780024065e7a9f3` |
| `INDIAVIX.csv` | `4e99cc490a9fb252e00cd1a01f88b021527a363b9bf6510925fede7375cdcd1b` |

The quick loader aligned all three series on TCS sessions, retained **2,443 of 2,466** TCS-indexed rows, and dropped **23** incomplete, non-finite, non-positive, or invalid-OHLC rows. It did not forward-fill or interpolate price/VIX data. The dataset builder produced 2,202 research rows including 252 prior warmup sessions, 2017-12-20 through 2026-12-24. Structural validation passed; rights and actions are unverified and the dataset is not marked competition-ready by the stricter historical importer.

## Full five-factor results

Cost configuration is the current retail-delivery reference checked 2026-12-28, applied to every year. It is not an effective-dated historical tariff. Slippage baseline is 5 bps per side. Returns include the modeled charges and slippage through execution prices. “Itemized costs” below are the ledger's brokerage/statutory/DP categories; slippage is separately shown because the result schema reports it separately.

| Split | Sessions | Net return | CAGR | Win rate | Trades | Max drawdown | Largest realized loss | Months ≥1% | Itemized costs | Slippage | TCS buy/hold net | Yahoo NIFTY price index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development 2019–2021 | 728 | +1.8180% | +0.6033% | 30.00% | 10 | -2.3333% | -₹5,080.01 (-0.4984% entry equity) | 4 | ₹2,686.26 | ₹1,134.68 | +100.5837% | +60.7973% |
| Validation 2022–2023 | 492 | -1.3483% | -0.6816% | 0.00% | 6 | -3.5287% | -₹5,556.20 (-0.5578% entry equity) | 1 | ₹1,936.25 | ₹823.87 | +3.2708% | +23.2938% |
| Locked holdout 2024–2026 | 730 | -2.5943% | -0.8793% | 0.00% | 6 | -2.5943% | -₹4,931.90 (-0.5000% entry equity) | 0 | ₹1,580.81 | ₹665.99 | -26.3933% | +16.6834% |

The 1% monthly net-profit target was achieved in 4/36 development months, 1/24 validation months, and 0/36 holdout months. The risk halt did not trigger in any split. Stop gaps still caused losses above some nominal stop distances; the largest realized losses are shown above.

## One-factor-removed results

The engine equally reweights the remaining factors for each ablation. The VIX hard gate remains active; excluding structural trend also removes the separate positive-trend entry gate. These are diagnostics only. No strategy change was made after seeing validation or holdout.

| Variant | Dev return / DD | Dev trades / win | Val return / DD | Val trades / win | Holdout return / DD | Holdout trades / win |
|---|---:|---:|---:|---:|---:|---:|
| All five | +1.8180% / -2.3333% | 10 / 30.0% | -1.3483% / -3.5287% | 6 / 0.0% | -2.5943% / -2.5943% | 6 / 0.0% |
| Without structural trend | -0.8324% / -2.8104% | 11 / 18.2% | +1.6039% / -1.6246% | 3 / 33.3% | -2.7694% / -3.0183% | 8 / 12.5% |
| Without short-term momentum | +3.7246% / -2.4763% | 7 / 14.3% | -0.5973% / -2.9401% | 6 / 16.7% | -2.5510% / -2.7699% | 7 / 0.0% |
| Without relative strength | +3.8878% / -2.1799% | 7 / 28.6% | +0.8978% / -2.4883% | 4 / 0.0% | -0.4955% / -2.6817% | 6 / 33.3% |
| Without India VIX | -0.5478% / -3.7641% | 12 / 41.7% | -2.8215% / -4.2128% | 8 / 0.0% | -2.2598% / -2.2984% | 5 / 0.0% |
| Without GWCP | +3.5946% / -2.7249% | 9 / 22.2% | -0.9921% / -3.1744% | 6 / 0.0% | -3.3954% / -3.4268% | 9 / 0.0% |

On development and validation, removing relative strength and GWCP raised returns in both periods, while momentum removal helped both. Trend removal hurt development and helped validation; VIX removal hurt returns and increased drawdown in both. On the unseen holdout, removing relative strength improved return most among these variants, but all six variants were evaluated by the one requested holdout command. They are descriptive and do not justify tuning after the holdout.

## Entry-gate pass frequency

| Split | Factor data valid | Score ≥0.30 | Trend positive | VIX percentile <90 | Monthly lockout inactive | Drawdown halt inactive | Flat | All gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Development | 728/728 (100.00%) | 328/728 (45.05%) | 642/728 (88.19%) | 662/728 (90.93%) | 681/728 (93.54%) | 728/728 (100.00%) | 232/728 (31.87%) | 16/728 (2.20%) |
| Validation | 492/492 (100.00%) | 94/492 (19.11%) | 245/492 (49.80%) | 460/492 (93.50%) | 482/492 (97.97%) | 492/492 (100.00%) | 314/492 (63.82%) | 10/492 (2.03%) |
| Holdout | 730/730 (100.00%) | 57/730 (7.81%) | 286/730 (39.18%) | 633/730 (86.71%) | 730/730 (100.00%) | 730/730 (100.00%) | 671/730 (91.92%) | 11/730 (1.51%) |

## Profit by month, quarter, and year

These are the engine's net period returns from daily liquidation equity. Zero-return periods are included. Numbers are percent.

### Development

**Annual**

| Period | Net return |
|---|---:|
| 2019 | -1.2990% |
| 2020 | +1.7467% |
| 2021 | +1.3872% |

**Quarterly**

| Period | Net return |
|---|---:|
| 2019Q1 | -0.4487% |
| 2019Q2 | +0.2099% |
| 2019Q3 | -0.5644% |
| 2019Q4 | -0.5003% |
| 2020Q1 | -0.4053% |
| 2020Q2 | +0.0000% |
| 2020Q3 | +0.7234% |
| 2020Q4 | +1.4271% |
| 2021Q1 | +0.6716% |
| 2021Q2 | +0.4809% |
| 2021Q3 | +1.2451% |
| 2021Q4 | -1.0037% |

**Monthly**

| Period | Net return |
|---|---:|
| 2019-01 | +0.0000% |
| 2019-02 | -0.5345% |
| 2019-03 | +0.0863% |
| 2019-04 | +0.2286% |
| 2019-05 | +0.0000% |
| 2019-06 | -0.0187% |
| 2019-07 | +0.2773% |
| 2019-08 | +0.2905% |
| 2019-09 | -1.1267% |
| 2019-10 | +0.6953% |
| 2019-11 | -0.9044% |
| 2019-12 | -0.2855% |
| 2020-01 | +0.0753% |
| 2020-02 | -0.4803% |
| 2020-03 | +0.0000% |
| 2020-04 | +0.0000% |
| 2020-05 | +0.0000% |
| 2020-06 | +0.0000% |
| 2020-07 | -0.0692% |
| 2020-08 | -0.0908% |
| 2020-09 | +0.8848% |
| 2020-10 | +0.6887% |
| 2020-11 | +0.0548% |
| 2020-12 | +0.6781% |
| 2021-01 | +0.9366% |
| 2021-02 | -0.7910% |
| 2021-03 | +0.5327% |
| 2021-04 | -0.4073% |
| 2021-05 | +0.3104% |
| 2021-06 | +0.5795% |
| 2021-07 | -0.4882% |
| 2021-08 | +1.7730% |
| 2021-09 | -0.0307% |
| 2021-10 | -1.0439% |
| 2021-11 | +0.1405% |
| 2021-12 | -0.0998% |

### Validation

**Annual**

| Period | Net return |
|---|---:|
| 2022 | -1.8463% |
| 2023 | +0.5073% |

**Quarterly**

| Period | Net return |
|---|---:|
| 2022Q1 | -0.9508% |
| 2022Q2 | -0.4774% |
| 2022Q3 | +0.0000% |
| 2022Q4 | -0.4289% |
| 2023Q1 | -0.4812% |
| 2023Q2 | +0.0000% |
| 2023Q3 | -0.0143% |
| 2023Q4 | +1.0077% |

**Monthly**

| Period | Net return |
|---|---:|
| 2022-01 | -0.3951% |
| 2022-02 | -0.5578% |
| 2022-03 | +0.0000% |
| 2022-04 | -0.4774% |
| 2022-05 | +0.0000% |
| 2022-06 | +0.0000% |
| 2022-07 | +0.0000% |
| 2022-08 | +0.0000% |
| 2022-09 | +0.0000% |
| 2022-10 | +0.0000% |
| 2022-11 | +0.0000% |
| 2022-12 | -0.4289% |
| 2023-01 | +0.0642% |
| 2023-02 | -0.1678% |
| 2023-03 | -0.3778% |
| 2023-04 | +0.0000% |
| 2023-05 | +0.0000% |
| 2023-06 | +0.0000% |
| 2023-07 | -0.4086% |
| 2023-08 | -0.2389% |
| 2023-09 | +0.6363% |
| 2023-10 | -0.5551% |
| 2023-11 | +0.4398% |
| 2023-12 | +1.1268% |

### Locked holdout

**Annual**

| Period | Net return |
|---|---:|
| 2024 | -2.4766% |
| 2025 | +0.0536% |
| 2026 | -0.1742% |

**Quarterly**

| Period | Net return |
|---|---:|
| 2024Q1 | -0.4762% |
| 2024Q2 | -0.4247% |
| 2024Q3 | -0.9569% |
| 2024Q4 | -0.6412% |
| 2025Q1 | +0.0536% |
| 2025Q2 | +0.0000% |
| 2025Q3 | +0.0000% |
| 2025Q4 | +0.0000% |
| 2026Q1 | +0.0000% |
| 2026Q2 | +0.0000% |
| 2026Q3 | +0.0000% |
| 2026Q4 | -0.1742% |

**Monthly**

| Period | Net return |
|---|---:|
| 2024-01 | +0.0000% |
| 2024-02 | +0.0000% |
| 2024-03 | -0.4762% |
| 2024-04 | -0.4247% |
| 2024-05 | +0.0000% |
| 2024-06 | +0.0000% |
| 2024-07 | +0.2270% |
| 2024-08 | -0.3766% |
| 2024-09 | -0.8077% |
| 2024-10 | +0.0000% |
| 2024-11 | +0.0000% |
| 2024-12 | -0.6412% |
| 2025-01 | +0.0536% |
| 2025-02 | +0.0000% |
| 2025-03 | +0.0000% |
| 2025-04 | +0.0000% |
| 2025-05 | +0.0000% |
| 2025-06 | +0.0000% |
| 2025-07 | +0.0000% |
| 2025-08 | +0.0000% |
| 2025-09 | +0.0000% |
| 2025-10 | +0.0000% |
| 2025-11 | +0.0000% |
| 2025-12 | +0.0000% |
| 2026-01 | +0.0000% |
| 2026-02 | +0.0000% |
| 2026-03 | +0.0000% |
| 2026-04 | +0.0000% |
| 2026-05 | +0.0000% |
| 2026-06 | +0.0000% |
| 2026-07 | +0.0000% |
| 2026-08 | +0.0000% |
| 2026-09 | +0.0000% |
| 2026-10 | +0.0000% |
| 2026-11 | +0.0000% |
| 2026-12 | -0.1742% |

## Slippage sensitivity (development and validation only)

The baseline is 5 bps per side; 10 and 20 bps were rerun on development and validation only. The final holdout was not rerun at alternate costs. Itemized ledger costs do not include the separate slippage metric.

| Split | Slippage bps per side | Net return | Max drawdown | Trades | Itemized ledger costs | Slippage estimate |
|---|---:|---:|---:|---:|---:|---:|
| Development | 5 | +1.8180% | -2.3333% | 10 | ₹2,686.26 | ₹1,134.68 |
| Development | 10 | +1.7427% | -2.3231% | 10 | ₹2,637.00 | ₹2,225.23 |
| Development | 20 | +1.4792% | -2.3151% | 10 | ₹2,539.19 | ₹4,275.08 |
| Validation | 5 | -1.3483% | -3.5287% | 6 | ₹1,936.25 | ₹823.87 |
| Validation | 10 | -1.3943% | -3.5001% | 6 | ₹1,884.57 | ₹1,601.45 |
| Validation | 20 | -1.5056% | -3.5104% | 6 | ₹1,794.18 | ₹3,040.48 |

## Transaction-cost reconciliation

The backtest ledger charges each fill once. The split ledger totals equal the sum of the listed categories (within floating-point precision); slippage is separately computed from the fill-price adjustment and included in performance, not duplicated as a fee line. Brokerage is ₹0 under the chosen retail delivery tariff. DP is ₹15.34 per sell order, not per share.

| Split | Brokerage | STT | Exchange | IPFT | Stamp | SEBI | GST | DP | Itemized total | Slippage | All modeled friction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development | ₹0.00 | ₹2,269.42 | ₹69.67 | ₹0.00 | ₹178.56 | ₹2.27 | ₹12.95 | ₹153.40 | ₹2,686.26 | ₹1,134.68 | ₹3,820.94 |
| Validation | ₹0.00 | ₹1,647.82 | ₹50.59 | ₹0.00 | ₹134.75 | ₹1.65 | ₹9.40 | ₹92.04 | ₹1,936.25 | ₹823.87 | ₹2,760.13 |
| Holdout | ₹0.00 | ₹1,332.02 | ₹40.89 | ₹0.00 | ₹106.92 | ₹1.33 | ₹7.60 | ₹92.04 | ₹1,580.81 | ₹665.99 | ₹2,246.80 |

## Locked final holdout record

The exact command `python scripts/quick_backtest.py --holdout` was run once after the v1.1 freeze. The base strategy returned -2.5943% over 730 sessions (2024-01-02 through 2026-12-24): six trades, 0% win rate, -2.5943% max drawdown, largest realized loss -₹4,931.90 (-0.5000% of entry equity), zero months at the 1% target, itemized costs ₹1,580.81 plus estimated slippage ₹665.99. TCS buy-and-hold was -26.3933%; Yahoo `^NSEI` price index was +16.6834% over the same dates. This is one observed sample and is not evidence of future performance.

The run used frozen strategy commit `35a5ee5f760f2c47bf357d0158858f32dc5be126` and the hashes above. The research-mode quick script is not integrated with the stricter SQLite holdout registry, which rejects datasets not marked competition-ready. Therefore this is a manually fingerprinted single run, not a registry-consumed holdout. No parameters were changed after seeing it. The raw CSVs and generated outputs are ignored and are not committed.

## Remaining evidence limits

Yahoo source rights and revised-data vintage are unverified; the Yahoo NIFTY series is not TRI; TCS actions are not independently reconciled. Today's tariff snapshot is applied to all years and has no historical rate schedule. Results are sensitive to a small number of trades and should not be represented as independently audited or historically exact. The TCS and index benchmarks use the first/last close convention; they are comparison series, not executable same-strategy portfolios.

## Reproduction

From the repository root, install project dependencies plus the optional Yahoo client, then run:

```bash
python scripts/quick_backtest.py
```

The one-time holdout command already ran once; do not repeat it. Outputs are under ignored `reports/quick/`. Development/validation ablation and slippage checks can be repeated without accessing holdout. See `docs/STRATEGY_SPEC.md`, `docs/BACKTEST_PROTOCOL.md`, and `docs/BLOCKERS.md`.
