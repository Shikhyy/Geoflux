# GEOFLUX Architecture

## 1. Shape

Use a local-first modular monolith. Keep the strategy engine pure and independent of HTTP, frontend, data-provider SDKs and LLMs.

```text
External providers / user-owned files
  ├── Market: NSE/licensed provider, NIFTY TRI, India VIX
  ├── Macro: FRED/ALFRED, World Bank, BIS, CFTC
  ├── News: GDELT + selected primary sources
  ├── Expectations: Polymarket read-only API
  └── On-chain: Etherscan, DeFiLlama, The Graph
          │
          ▼
Connector layer (fetch, schema validate, rate-limit, retry, provenance)
          │
          ▼
Normalized domain model (events, entities, observations, assets, chain activity)
          │
          ├── Market data store / DuckDB analytical files
          ├── PostgreSQL/PostGIS metadata and event store (later phase)
          └── Evidence relationship tables / query layer
                    │
        ┌───────────┼────────────┬─────────────┐
        ▼           ▼            ▼             ▼
  Decision Lab  Event graph  Research RAG  On-chain analytics
  (pure engine) (typed edges) (source links) (read-only)
        └───────────┬────────────┴─────────────┘
                    ▼
             FastAPI read API
                    ▼
       Next.js institutional terminal
```

## 2. Proposed monorepo

- `packages/engine`: pure factor, decision, risk, execution, backtest and metric calculations.
- `apps/api`: FastAPI; read endpoints and controlled backtest orchestration.
- `apps/web`: Next.js; terminal layout and views.
- `connectors/` (Codex may add): isolated provider adapters, each with fixtures and a freshness contract.
- `docs/`: specifications and source records.

## 3. Storage strategy

### Hackathon / local

- DuckDB for analytical tables and generated backtest outputs.
- CSV/Parquet input files with a manifest.
- JSON run manifests and Decision Receipts.
- Do not add a graph database. Use typed `entities`, `events`, `observations` and `relationships` tables.

### Product expansion

- PostgreSQL for users, workspaces, source registry, event metadata and normalized entity/relationship records.
- PostGIS for event locations, countries, regions and spatial queries.
- DuckDB/Parquet for analytical history and backtests.
- Consider a specialized graph database only if measured traversal workloads justify it.
- Consider a vector index only when semantic retrieval over a real licensed corpus requires it.

## 4. Main domain entities

- `Source`: provider, licence, terms URL, reliability notes, freshness SLA.
- `Observation`: series/asset/value/unit/time/period/source/revision.
- `Event`: normalized event, event type, actual location, mentioned locations, published time, occurrence time, source references.
- `Entity`: country, institution, company, asset, contract, protocol, wallet-label, indicator.
- `Relationship`: typed edge with source evidence, time validity, confidence and status.
- `Decision`: strategy version, factor values, score, gates, action, signal date.
- `OrderSimulation`: intended/filled/cancelled simulation, reference price, fill, slippage and costs.
- `Position`: quantity, entry, stop, marks and cash.
- `BacktestRun`: input/config/code hashes, date split, metrics, run status and holdout status.
- `DecisionReceipt`: reproducible structured explanation for an action.

## 5. Event graph semantics

Allowed edge examples: `REPORTED_BY`, `OCCURRED_IN`, `MENTIONS`, `AFFECTS`, `EXPOSES`, `SUPPLIES_TO`, `REGULATED_BY`, `CORRELATES_WITH`, `CONTRADICTS`, `CONFIRMED_BY`, `TRANSFERRED_TO`.

Do not use a generic `CAUSES` edge based solely on co-occurrence. Causal claims require a separately designed causal inference method and explicit assumptions. Mark inference edges differently from source-verified relationships.

## 6. Service boundaries

- The engine accepts normalized tabular inputs and a versioned config, returning deterministic signals, fills, ledger and metrics.
- Provider adapters fetch and normalize external data; they never write directly into the engine's factor score.
- The API validates requests and returns typed responses; it must not accept arbitrary user SQL or unrestricted filesystem paths.
- The frontend reads typed APIs and presents freshness/quality states; it never computes the authoritative trading score itself.
- Optional LLM services can summarize evidence but cannot alter financial calculations or risk state.

## 7. Failure isolation

If GDELT is unavailable, the Decision Lab still works. If Etherscan is rate-limited, macro/news/market views still work. If market data is stale or incomplete, the Decision Lab disables new signals and reports the reason. Fail closed for the scored trading engine; fail visibly and locally for optional intelligence modules.

## 8. Context provider adapters

FastAPI owns provider requests and returns normalized, bounded records. `intelligence.py` contains event and prediction schemas, with macro adapters in `macro_providers.py`, DeFi snapshot storage in `defi_snapshots.py`, and on-demand Blockscout address lookup in `blockscout.py`. No contextual provider is imported by the deterministic strategy package. Provider snapshots and statuses are exposed through the existing context endpoints. The local DeFi cache uses SQLite and retained raw files. Public-serving rights checks run in the API route layer. See `docs/PROVIDER_STATUS.md` and `docs/DATA_RIGHTS_MATRIX.md`.
