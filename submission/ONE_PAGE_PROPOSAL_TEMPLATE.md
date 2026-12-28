# GEOFLUX Decision Lab — Dumroo Problem 1

**Thesis:** An abstention-first, interpretable five-factor trading decision system that prioritizes cost-aware evidence and explicit risk controls over generating frequent trades.

## Product and market

- Product: TCS cash equity
- Market: NSE India
- Frequency: Daily
- Direction: Long-only, unleveraged simulation
- Initial simulated capital: ₹10,00,000

## Five factors

| Factor | Weight | Why it exists | Evidence/ablation result |
|---|---:|---|---|
| Structural trend | 20% | Medium/long direction | [actual result] |
| Short-term momentum | 20% | Recent return normalized by volatility | [actual result] |
| Relative strength vs NIFTY 50 TRI | 20% | Market leadership | [actual result] |
| India VIX stress regime | 20% | Market risk environment | [actual result] |
| Gap-Weighted Close Pressure | 20% | Original hypothesis: acceptance/rejection of a meaningful gap | [actual result] |

## Strategy and risk

- Entry: score ≥0.40, positive structural trend, VIX percentile <90 and all risk/data gates pass; execute next session open.
- Exit: score ≤0, structural trend <-0.20, protective stop or portfolio halt.
- Stop: 2×ATR(20) from signal close, with adverse gap handling.
- Planned trade risk: 0.5% of net liquidation equity.
- Monthly net target: 1.0%; lock new entries after achievement.
- Portfolio max drawdown: 8%; halt and liquidate at next available open.
- Cash-only, maximum 100% exposure, one position.

## Data and evaluation

- Source/licence: [fill from actual manifest]
- Daily coverage: [actual dates and number of sessions]
- Transaction cost schedule: [verified source/effective dates]
- Slippage: [actual assumed basis and sensitivity]
- Development / validation / holdout: [actual split]
- Benchmark: TCS total-return buy-and-hold and NIFTY 50 TRI

## Results (actual data only)

[Net return, monthly/annual profit, win rate, maximum drawdown, largest realized loss, number of trades, total costs, benchmark comparison, target months.] 

## Limitations and omissions

[Explain one-stock scope, daily-bar assumptions, stop execution limitation, data revisions, missing coverage and why news/on-chain are context rather than extra factors.]

## AI log

[State actual AI usage, errors found, rejected suggestions, human modifications and tests performed.]
