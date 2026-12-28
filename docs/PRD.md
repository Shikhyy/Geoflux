# GEOFLUX Product Requirements Document (PRD)

**Status:** Product definition v1.0  
**Working name:** GEOFLUX  
**Product category:** Global market-intelligence and research terminal  
**Hackathon track:** Dumroo Problem 1 — 5-Factor Trading Decision System

## 1. Product thesis

GEOFLUX connects global events, macro conditions, market observations, positioning, research and public blockchain data into an evidence-backed market-intelligence workspace. It helps a user move from an event or asset to its potential exposures, observable market reaction, contrary evidence and a reproducible research decision.

**Core workflow:** Event → evidence → entity and exposure graph → market observations → expectations/positioning → research thesis → simulated decision receipt.

GEOFLUX is not a news feed with charts pasted beside it. Its differentiator is the typed, source-backed relationship between events, economies, institutions, assets, indicators and on-chain entities.

## 2. Competition boundary (must remain visible in the product)

The Dumroo Problem 1 scoring core is a deterministic **five-factor** decision system for **one product in one market**. This repository freezes the initial instrument to TCS cash equity on NSE India, daily timeframe, long-only and unleveraged.

The five factors are:

1. Structural trend.
2. Short-term momentum.
3. Relative strength versus NIFTY 50 Total Returns Index.
4. India VIX stress regime.
5. Gap-Weighted Close Pressure (GWCP), the original factor hypothesis.

All five receive equal 20% weights in v1.0. News, macro, AI, COT, prediction markets and on-chain data are contextual modules only. They **must not influence the score, entry, exit or position size** in the competition strategy. Any future sixth factor requires a new strategy version, new protocol and new holdout.

## 3. Target users

- Independent equity and macro researchers.
- Quantitative researchers who need interpretable strategy evidence.
- Digital-asset and DeFi researchers.
- Small investment research teams and family offices.
- Analysts tracking geopolitical and macroeconomic exposures.

## 4. Product principles

1. **Evidence before interpretation:** all material claims link to source observations.
2. **Explainable over opaque:** deterministic calculations for financial decisions.
3. **Freshness is visible:** every data surface shows source and timestamp.
4. **Uncertainty is first-class:** distinguish verified facts, model inference and unknowns.
5. **No fake live data:** fixtures are visibly marked synthetic; missing providers show unavailable states.
6. **Read-only by design:** no real trading, wallet signing, asset transfers or private-key collection.
7. **Composable terminal:** fast search, saved layouts, dense tables, inspectable panels and keyboard navigation.
8. **Competition integrity:** the five-factor core stays isolated from optional product modules.

## 5. Information architecture

Keep every module requested in the user's reference image.

### READ THE MARKET

- **Macro Drivers:** growth, inflation, monetary policy, liquidity, credit, geopolitics, trade and risk drivers; show evidence, direction, affected regions/assets and uncertainty.
- **Market Regime:** transparent rule-based or documented statistical labels for growth/inflation/volatility/liquidity regimes. Show underlying observations and regime history.
- **Recaps:** pre-market, intraday and end-of-day briefings with links, timestamps, market reaction and upcoming catalysts.
- **Events:** normalized and deduplicated event timeline: economic, policy, geopolitical, corporate, regulatory and digital-asset events.
- **Macro Map / World Pulse:** interactive globe made from geographic particles; event clusters, country layers, exposure arcs and source-linked event inspection.

### DATA & POSITIONING

- **Calendar:** actual, consensus, previous and release timestamps; surprise only when all values and definitions are available.
- **Indicators:** searchable technical and macro indicator library with explicit formula, units, timeframes and missing-data policy.
- **Asset Overview:** entity page: price, performance, fundamentals, events, macro exposure, correlations, research and (where relevant) chain links.
- **Correlations:** rolling windows and regime-conditioned correlations, sample counts and warnings about correlation instability.
- **Currency Strength:** a defined currency basket, transparent normalization and pair coverage; no opaque proprietary strength score.
- **COT Positioning:** CFTC report category, contract, report date, positions, net changes and historical percentile. Clearly weekly and limited to covered futures contracts.
- **Interest Rates:** policy rates, market yields, real yields and forward expectations when supported by a source; distinguish observed rates from implied expectations.
- **Bonds:** sovereign yield curves, spreads, duration/credit context and historical changes.
- **Seasonality:** monthly/weekday/quarterly distributions with sample count, confidence intervals and multiple-testing caveats.

### RESEARCH & EXPECTATIONS

- **Bank Research:** searchable public/licensed reports, company filings, central-bank publications and earnings transcripts. Store source metadata and user-owned documents; do not scrape or redistribute paywalled content without rights.
- **Prediction Markets:** read-only contracts, current quote, bid/ask, depth/liquidity, last update, market rules and resolution source. Label prices as market-implied indications, not facts or calibrated probabilities.

### ON-CHAIN INTELLIGENCE

- **Chain Overview:** chain health, blocks, transactions, gas/fees and activity.
- **Capital Flows:** labelled inflows/outflows across exchanges, protocols and bridges; never infer intent from a transfer alone.
- **Wallet Intelligence:** read-only watchlists, public balances, token transfers, entity labels, history and confidence.
- **Stablecoins:** supply, mint/burn, chain distribution, peg observations and issuer disclosures.
- **DeFi Protocols:** TVL, fees, revenue, borrows, utilization, liquidity and protocol metadata.
- **DEX Liquidity:** pools, reserves, depth, volume, fees and time window.
- **Bridges:** source/destination chain, asset, amount, transaction references and bridge status.
- **Contract Intelligence:** verified source availability, proxy/upgrade pattern, admin roles and disclosed risks; no claim of a complete security audit.

Initial chain coverage: Ethereum and Base. Expand only after the ingestion model, labels and quality controls work.

### ACT

- **Dashboard:** customizable workspace of saved panels and watchlists.
- **Opportunities:** research candidates and deterministic Decision Lab outputs. Show why a candidate qualifies, risks, contrary evidence and data quality.
- **Assets:** searchable asset/entity watchlists and notes.
- **Support:** data-source health, connector diagnostics, known limitations and issue reporting.

## 6. Hackathon MVP versus product roadmap

### P0 — judged core (must work end-to-end)

- TCS/NSE daily data ingestion and data validation.
- Five frozen factors and their documented formulas.
- Buy / sell / stay-out engine.
- Entry, next-session execution, protective stop, position size, cash cap and risk policy.
- Transaction-cost-aware backtest and benchmark.
- Development/validation/final holdout separation.
- Required performance metrics and factor ablation.
- Decision receipts and reproducible run manifest.
- Demo and one-page design/limitations/AI log.

### P1 — terminal experience that strengthens the demo

- Institutional terminal shell with all navigation modules.
- Asset Overview for TCS.
- Macro/market regime context with visibly sourced observations.
- Events feed with provenance and confidence.
- Working particle globe with event clustering and source inspection.
- Exposure graph linking event → country/sector/economic channel → asset.
- Decision Lab interface and audit receipts.

### P2 — broader intelligence platform

- Public research ingestion and evidence-grounded summaries.
- Currency strength, COT, rates, bonds and robust seasonality.
- Read-only prediction-market module.
- Ethereum/Base on-chain intelligence modules.
- Saved workspaces, user watchlists, alerts and personalization.

### P3 — commercial hardening

- Auth and workspace tenancy.
- Provider entitlements/licensing and data-retention policy.
- Monitoring, observability, rate limiting and billing.
- More markets/assets/chains after quality gates.
- Optional paid research connectors only with appropriate rights.

## 7. Non-goals

- No live execution, brokerage integration or personalized investment advice.
- No custody, wallet signing, private key or seed phrase handling.
- No claim that news caused a price movement without a rigorous causal design.
- No auto-generated investment recommendation presented as certainty.
- No public redistribution of restricted market data or paywalled research.
- No machine-learning/RL policy in the hackathon scoring core.

## 8. Success criteria

### Hackathon

- All mandatory Problem 1 requirements demonstrably satisfied.
- At least two years of valid daily data.
- Reproducible backtest with transaction costs.
- Untouched chronological final holdout.
- Factor contribution evidence and limitations.
- Deterministic risk controls and tests.
- Demo is understandable without trusting a narrated performance claim.

### Product

- User can open a world event, inspect its sources and identify related assets/exposures.
- User can open an asset and see price, related events, macro/positioning context and relevant on-chain links.
- Every observation has source, unit, observed/published/ingested time and quality state.
- Every strategy decision has a reproducible receipt.
- Optional modules can fail independently without corrupting the decision engine.
