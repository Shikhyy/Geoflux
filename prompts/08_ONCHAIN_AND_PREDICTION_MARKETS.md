# 08 — Read-Only On-Chain and Prediction-Market Modules

Read `docs/ONCHAIN_SPEC.md`, `docs/API_CONTRACTS.md` and `docs/SECURITY_PRIVACY.md`.

## On-chain scope

- Ethereum and Base only initially.
- Etherscan API V2 for supported explorer data; DeFiLlama for protocol metrics; The Graph for selected maintained subgraphs where useful.
- Build provider interfaces, rate limiting, retries, caching, source freshness and chain identity checks.
- Implement Chain Overview, Capital Flows, Wallet Intelligence, Stablecoins, DeFi Protocols, DEX Liquidity, Bridges and Contract Intelligence as read-only modules.
- Use confidence-scored address labels with provenance; unknown remains unknown.
- Account for chain reorg/finality and token decimals/units.
- Prevent double-counting bridged supply or wrapped representations.

## Prediction markets

- Use read-only Polymarket endpoints for market metadata, quotes/order-book data where permitted.
- Show bid/ask, depth, volume/liquidity, last update, question wording and resolution criteria.
- Do not imply a low-liquidity quote is a calibrated probability.

## Absolute safety

No private keys, seed phrases, signing, wallet connect requirement, transaction submission, token approvals or fund movement. Provider credentials are server-side. None of these datasets may enter the five-factor score.

## Acceptance

- Tests for rate limit, stale provider, unknown chain, invalid address, token decimals, label-source confidence, reorg/finality and missing endpoint data.
- UI visibly labels read-only, source and freshness.
