# Provider status

`available` means a response was accepted by an adapter. It does not certify accuracy. `cached` and `stale` identify saved responses. Synthetic fixtures have a separate label.

- GDELT article discovery is server-side and uses a short in-memory cache.
- World Bank, FRED/ALFRED and CFTC adapters report provider status separately and can return partial results.
- DeFiLlama snapshots are stored locally in `reports/context.sqlite`, with raw response files under its adjacent ignored `raw/` folder. Normalized content hashes deduplicate records. Refresh interval is 15 minutes. Failed refreshes return explicitly stale data when available.
- Polymarket uses bounded Gamma keyset pages and one read-only batched CLOB request for up to 40 outcome tokens.
- Blockscout lookups are on demand and do not persist address data.
- NSE input readiness is reported by the market data validator.
- Yahoo Finance history is an optional downloader under `scripts/download_yahoo_candidate.py`.
  Its response is quarantined below ignored `data/inbox/`, defaults to unverified rights,
  and has no production API or demo route. yfinance 1.9.0 completed a live 2020–2026
  candidate request; row-level gaps failed readiness. See `docs/YAHOO_RESEARCH.md` for
  manifest fingerprints and exact instrument diagnostics.

## Environment

Copy `.env.example` to an ignored `.env` if desired. The launcher reads process environment variables.

- `FRED_API_KEY` enables FRED/ALFRED.
- `FRED_VINTAGE_DATE` optionally selects a historical FRED vintage.
- `DEFILLAMA_API_KEY` switches supported snapshot calls to DeFiLlama's documented pro host and `x-api-key` header.
- `BLOCKSCOUT_API_KEY` uses Blockscout's multichain API host with Bearer authentication.
- `GEOFLUX_WB_COUNTRIES` configures up to 12 ISO alpha-3 country codes.
- `GEOFLUX_COT_CONTRACTS` configures up to 10 CFTC six-character contract codes.
- `GEOFLUX_CONTEXT_PROVIDERS` is a comma-separated allowlist. `--live-context` enables GDELT, World Bank, CFTC, DeFiLlama and Polymarket, and FRED when its key is present. Provider attempts can still fail due to network access or source availability.
- `GEOFLUX_PUBLIC_SERVING=1` activates rights gates. Historical market data and run reports require a qualifying manifest. DeFiLlama routes are blocked pending terms review.

No provider credentials belong in browser variables.
