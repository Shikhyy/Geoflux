# On-Chain Intelligence — Read-Only Product Specification

## 1. Role in GEOFLUX

On-chain data provides an additional view of capital movement and protocol/network activity. It is not automatically evidence of buying/selling intent and is not one of the five Dumroo trading factors. The hackathon core must operate correctly with all on-chain connectors disabled.

## 2. Initial scope

- Ethereum mainnet and Base.
- Public chain data only.
- Address/watchlist inspection, transfers, token balances where reliably sourced, contract metadata, stablecoin issuance/redemption, bridge activity and selected DeFi protocol metrics.
- Initial product is read-only. No wallet connection is required to inspect public addresses.

## 3. Modules

### Chain Overview
Chain ID, block height, latest block time, transaction count, fees/gas and provider freshness. Validate chain identity and reorg handling.

### Capital Flows
Flows between known-labelled entities. Require source confidence and label provenance. Unknown address transfers remain unknown; do not assign exchange/protocol identity from heuristics without a confidence label.

### Wallet Intelligence
Public address overview, token transfers, balances and watchlists. Minimize unnecessary tracking and do not infer a natural person's identity from an address.

### Stablecoins
Supply, mint/burn, chain distribution, transfer flows, peg observations and issuer attestations. Distinguish circulating supply from bridged representation and avoid double counting.

### DeFi Protocols
TVL, fees, revenue, borrow/deposit, utilization, liquidity and protocol metadata. Explain metric definitions and provider differences.

### DEX Liquidity
Pool reserves, fee tier, recent volume, price impact/depth estimates and time range. Avoid implying complete market coverage.

### Bridges
Source/destination chains, token, amount, message/transaction refs, protocol and finalization status. Distinguish initiated, pending, relayed and finalized transfers.

### Contract Intelligence
Verified source presence, proxy pattern, implementation address, admin/owner roles and upgradeability observations. This is not a smart-contract audit or security guarantee.

## 4. Data model

`chain_observation`: chain_id, metric, value, unit, block_number, block_time, source_id, observed_at, ingested_at, quality_status.

`address_label`: chain_id, address, label, label_type, source_url, confidence, valid_from, valid_to, last_verified_at.

`token_transfer`: chain_id, tx_hash, log_index, block_number, block_time, token_address, from_address, to_address, raw_amount, decimals, normalized_amount, source_id, status.

`protocol_metric`: protocol_id, chain_id, metric, value, unit, period_start, period_end, source_id, definition_version.

`bridge_transfer`: bridge_id, source_chain, destination_chain, source_tx, destination_tx, token, amount, state, source_id.

## 5. Provider interfaces

- Etherscan API V2: explorer-style EVM queries; hide API credentials server-side, respect plan/rate limits, validate chain ID and pagination.
- DeFiLlama: protocol/TVL/fees metrics; cache and preserve metric definitions/source timestamps.
- The Graph: query selected maintained subgraphs; pin subgraph/deployment identity and test schema stability.
- A provider outage must produce stale/unavailable status, not fabricated zeros.

## 6. Safety and interpretation

- Never request or store seed phrases/private keys.
- Never sign messages or transactions.
- Never submit token approvals, trades, transfers or contract calls.
- A large transfer does not prove an exchange deposit, sale or investor intent.
- Address labels can be wrong or outdated; expose source and confidence.
- Handle reorgs and finality; do not treat an unfinalized block as immutable.
- Respect chain-provider terms and applicable privacy/legal requirements.

## Current implementation

Current connected views cover bounded DeFiLlama chain/protocol TVL, stablecoin supply, DEX volume and fee snapshots, plus on-demand Blockscout address/token balances and ERC-20 transfer records on Ethereum and Base. Gamma discovery and CLOB book summaries are under the separate Prediction Markets view. Bridge matching, contract verification, persistent wallet watchlists, and complete transfer-history pagination remain unavailable. Public serving of these unreviewed provider records is blocked by the API rights gate. See [on-chain implementation notes](ONCHAIN_INTELLIGENCE.md).
