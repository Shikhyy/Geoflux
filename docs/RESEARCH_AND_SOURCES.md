# Research and Technical Sources

This is a source register for Codex and human reviewers. Check each provider's current docs, terms, rate limits and schema before integration. Access to an API does not automatically grant rights to redistribute its data.

## Trading and backtest methodology

- Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253
- Bajgrowicz & Scaillet, *Technical Trading Revisited: False Discoveries, Persistence Tests, and Transaction Costs*: https://doi.org/10.1093/rfs/hhr075
- Bailey & López de Prado, *The Deflated Sharpe Ratio*: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551
- Moskowitz, Ooi & Pedersen, *Time Series Momentum*: https://doi.org/10.1016/j.jfineco.2011.11.003
- NSE reports: https://www.nseindia.com/all-reports
- NSE daily-data report format notes: https://nsearchives.nseindia.com/content/circulars/CMTR53595.pdf
- Zerodha published charges example: https://zerodha.com/charges/ (example broker schedule only; verify effective-date rates before each report)

## Macro, positioning and news

- FRED API: https://fred.stlouisfed.org/docs/api/fred/
- ALFRED vintage data: https://alfred.stlouisfed.org/
- World Bank API: https://datahelpdesk.worldbank.org/knowledgebase/articles/889386-developer-information-overview
- BIS statistics: https://www.bis.org/statistics/
- CFTC Commitments of Traders: https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm
- GDELT Project: https://www.gdeltproject.org/
- GDELT DOC 2.0 API overview: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/

## Prediction markets and on-chain data

- Polymarket API documentation: https://docs.polymarket.com/
- Etherscan API V2 documentation: https://docs.etherscan.io/
- DeFiLlama API documentation: https://defillama.com/docs/api
- The Graph documentation: https://thegraph.com/docs/

## Frontend and Codex implementation references

- Codex project guidance / AGENTS.md: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Codex customization overview: https://learn.chatgpt.com/docs/customization/overview
- Next.js App Router: https://nextjs.org/docs/app
- React Three Fiber: https://r3f.docs.pmnd.rs/
- Three.js docs: https://threejs.org/docs/
- TradingView Lightweight Charts: https://www.tradingview.com/lightweight-charts/
- Lightweight Charts licence/attribution repository: https://github.com/tradingview/lightweight-charts
- Natural Earth data: https://www.naturalearthdata.com/

## Source-use caveats

- News location feeds can include mentioned locations; event occurrence must be validated.
- Macro series may be revised; use ALFRED/vintages where a real-time historical view matters.
- COT is weekly and only covers specific futures contracts.
- Prediction-market quotes can be illiquid and resolution rules matter.
- Wallet labels are uncertain and can change; a transfer does not prove economic intent.
- The Lightweight Charts library requires attribution when used; it does not bundle a market data entitlement.
- NSE reports have changed formats; the legacy CSV bhavcopy entry is marked discontinued from 8 July 2024. Use the current report format and confirm terms.
