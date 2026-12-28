# Data source catalog

This catalog describes current connectors. A successful HTTP response means the provider returned data, not that its contents or intended display rights have been certified.

| Source | Product | Connector | Rights and limits |
|---|---|---|---|
| NSE | TCS cash equity, India VIX and sessions | Local CSV/ZIP importer supports legacy cash bhavcopy and CM-UDiFF, NIFTY 50 TRI, VIX, actions, dividends and an independent supplied calendar | Source files and applicable terms must be obtained and retained locally. No authorized historical package is present |
| TejHQ | Candidate TCS EOD | Monthly raw API downloader with per-response SHA-256 and private candidate manifest | Candidate research only. TejHQ states its code licence does not cover exchange data and product use needs separate permission |
| Yahoo Finance via yfinance | Candidate TCS OHLCV, NIFTY price index and India VIX | Optional sequential downloader, returned-frame CSV snapshots, manifest and SHA-256; no adjustment/repair | `unverified`, competition permission false. NIFTY symbol is price index, not TRI. Candidate is not served or used in competition evaluation |
| NIFTY Indices | NIFTY 50 TRI | Source-file importer requires Total Returns Index identity | Obtain a permitted export or subscription. Price index is rejected |
| GDELT | Article discovery | Backend DOC API, headline/URL metadata, retrieval time, duplicate removal and conservative story grouping | Article text is not stored. Publisher terms remain relevant. Current response does not provide verified event coordinates |
| World Bank | Macro indicators | Paginated country/indicator observations for bounded country list | Values are annual or indicator-specific and can be revised |
| FRED/ALFRED | US macro and Treasury yields | Server key, optional specific vintage | Current revised values are descriptive unless a point-in-time vintage is selected |
| CFTC | Legacy Futures Only COT | Weekly contracts via public Socrata dataset | Contract coverage is configured, not inferred |
| DeFiLlama | Chain/protocol TVL, stablecoin supply, DEX volume and fees | Bounded snapshots, local raw retention, hashes, 15-minute cache and stale fallback | Review terms before public serving. Pro plans use documented key header and host |
| Blockscout | Ethereum and Base address balances | On-demand address and token balance snapshots, chain IDs preserved, integer raw units retained | Explorer availability and key requirements vary. No owner labels are inferred |
| Polymarket | Active markets and book summaries | Gamma keyset pages and bounded CLOB batch request | Read-only. Quotes are snapshots, not objective probabilities. Review jurisdiction and display terms |
| Natural Earth | Globe geography | Existing world-atlas country geometry derives from Natural Earth 4.1.0, 1:110m | Public-domain data. Version and package source are in THIRD_PARTY_NOTICES.md |

Provider timestamps, hashes and source links are preserved where implemented. Caches and candidate snapshots live under ignored runtime paths. Yahoo candidate snapshots are present locally under ignored `data/inbox/external/`; no market data is committed.
