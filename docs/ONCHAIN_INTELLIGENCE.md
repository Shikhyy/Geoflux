# On-chain intelligence

## DeFi and stablecoins

DeFiLlama adapters read chain and protocol TVL, stablecoin circulating units, DEX volume and fees from documented public endpoints. Values remain separated by unit and provider identity. Stablecoin supply retains peg units, symbol, chain and contract where supplied. DEX volume is not pool depth.

The server retains raw response bytes and hashes under ignored local runtime storage, with bounded database snapshots per product. Snapshots cache for 15 minutes. Failed refreshes return explicitly stale data when available. Public serving is blocked until terms have been reviewed.

## Ethereum and Base

Blockscout address lookup is read-only and supports chain IDs 1 and 8453. It keeps token quantities as integer strings and calculates display quantities with decimal arithmetic. It does not infer address ownership or transaction intent. Results are on-demand snapshots, not a watchlist or transfer-history service.

## Prediction markets

Gamma discovery is bounded to two keyset pages. Public CLOB books are requested in one batch for at most 40 outcome tokens. Bid, ask, spread and size are preserved per outcome where returned. Markets are filtered for inactive, closed or expired state. A quote is not an objective probability and may be unreliable at low liquidity.

Wallet labels, bridge-flow matching, contract-source verification, proxy analysis and persistent transfer histories are not implemented. Those views remain unavailable until supported by sourced records.
