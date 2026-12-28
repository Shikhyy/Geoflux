# Local API contracts

The FastAPI OpenAPI description is available at `/docs`. All simulation endpoints operate on the server-configured data directory and local run registry.

| Method and path | Response |
|---|---|
| GET /health | Service status |
| GET /api/v1/strategy | Frozen strategy configuration |
| GET /api/v1/data/status | Validation status and data mode |
| GET /api/v1/backtests | Saved run summaries |
| POST /api/v1/backtests | Run a development, validation or synthetic full-period simulation |
| GET /api/v1/backtests/latest | Latest saved report |
| GET /api/v1/backtests/{id} | Report and provenance manifest |
| GET /api/v1/backtests/{id}/metrics | Report metrics and data mode |
| GET /api/v1/backtests/{id}/trades | Trade ledger with offset and limit |
| GET /api/v1/backtests/{id}/risk-events | Execution and risk events |
| GET /api/v1/decision/latest | Most recent evaluated session from a saved base-strategy run, or unavailable |
| POST /api/v1/diagnostics/ablation | Fixed factor comparisons on development or validation |
| POST /api/v1/diagnostics/slippage | Fixed 5/10/20 bps comparisons on development or validation |
| GET /api/v1/market/tcs | Daily observations excluding historical holdout |
| GET /api/v1/analytics/tcs | Descriptive indicators, correlations and monthly seasonality |
| GET /api/v1/assets | Reference catalogue, optionally filtered by q |
| GET /api/v1/assets/{id} | Reference instrument |
| GET /api/v1/events | Contextual article discoveries or labelled fixtures |
| GET /api/v1/events/{id} | Event detail |
| GET /api/v1/events/{id}/graph | Typed contextual relationships |
| GET /api/v1/macro | Macro observations |
| GET /api/v1/onchain | Read-only contextual observations |
| GET /api/v1/onchain/{chain}/{address} | On-demand Blockscout balance snapshot for Ethereum or Base |
| GET /api/v1/defi/{product} | Bounded DeFiLlama snapshot for chains, protocols, stablecoins, dex or fees |
| GET /api/v1/prediction-markets | Read-only market discovery |
| GET /api/v1/library/{kind} | Typed local research snapshots |
| GET /api/v1/sources | Context source status |

A run request contains `{"split":"development"}` or another allowed split. Final holdout execution is available only through the explicit CLI registration workflow. Provider responses carry data mode and status. A missing source returns an unavailable state. Historical data and final reports require the import and evaluation protocol.

The decision endpoint returns the selected run ID and split. It excludes holdout and diagnostic runs from the terminal decision view. Saving an older development run does not replace a newer evaluated session. DeFi routes return a source URL, local retrieval time, raw response hash, freshness status and rights status. They do not provide block-level wallet or pool data.
