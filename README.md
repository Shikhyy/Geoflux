# GEOFLUX

GEOFLUX is a local-first market research terminal. Its Dumroo Problem 1 core is a deterministic, daily, long-only TCS/NSE cash-equity simulator. Contextual news, macro, prediction-market and on-chain observations are independent of the five-factor score. No orders are placed.

## Run locally

Use Python 3.11 or newer and Node.js 24.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
python -m geoflux_engine.cli validate --data-dir data/demo
python -m geoflux_engine.cli backtest --data-dir data/demo --split full --out reports/demo
```

The demo contains **synthetic** observations for testing only. It cannot support a historical performance claim.

Start the API in one terminal.

```bash
GEOFLUX_DATA_DIR=data/demo GEOFLUX_CONTEXT_FIXTURE=1 \
  uvicorn apps.api.geoflux_api.main:app --port 8000
```

Start the web app in another terminal.

```bash
cd apps/web
npm ci
npm run dev -- --webpack
```

Open http://localhost:3000. The fixture mode is optional. Without a configured data directory or contextual providers the terminal shows unavailable states. The API documentation is at http://localhost:8000/docs.

## Verification

```bash
python -m ruff check packages/engine apps/api scripts
python -m ruff format --check packages/engine apps/api scripts
python -m mypy packages/engine/src apps/api
cd apps/web
npm run lint
npm run typecheck
npm run build
```

Frontend dependencies must be installed first. See [verification evidence](docs/VERIFICATION_LOG.md) for the actual results in this workspace.

## Historical evaluation

Follow [the authorized import guide](docs/MARKET_DATA_IMPORT.md). Historical runs require an independent session calendar, provenance, matching checksums, adjusted share units and a bounded, documented cost schedule. See [execution costs](docs/EXECUTION_COSTS.md) for reference assumptions. Follow [the backtest protocol](docs/BACKTEST_PROTOCOL.md) and retain the same local run registry. The final holdout requires a committed frozen core and explicit preregistration.

## Documentation

- [Strategy specification](docs/STRATEGY_SPEC.md)
- [Dumroo traceability](docs/PS_ALIGNMENT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Data contracts](docs/DATA_CONTRACTS.md)
- [Context adapters](docs/INTELLIGENCE_DATA.md)
- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md)
- [Submission instructions](docs/DEMO_AND_SUBMISSION.md)
