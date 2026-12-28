# GEOFLUX

GEOFLUX is a local-first market research terminal. Its Dumroo Problem 1 core is a deterministic, daily, long-only TCS/NSE cash-equity simulator. Contextual news, macro, prediction-market and on-chain observations are independent of the five-factor score. No orders are placed.

## Run locally

For a connected, clearly labelled synthetic demo, start both services with

```bash
python3 scripts/start_demo.py
```

Open http://127.0.0.1:3000. The launcher uses API port 8765 and an isolated demo
run registry; research registries are scoped to the strategy config fingerprint so an
old result cannot silently survive a strategy revision. Ctrl-C stops both services.
Stop any previous GEOFLUX dev server first.
Use `--web-port` and `--api-port` to select different ports when needed. Install the
Python and Node dependencies below before launching. Next.js needs free disk space
for its build cache. If it reports `ENOSPC`, free disk space before restarting.

To request public contextual observations, run

```bash
python3 scripts/start_demo.py --live-context
```

This keeps TCS prices synthetic and attempts public contextual providers: GDELT,
DeFiLlama, Polymarket, World Bank and CFTC. FRED is enabled when `FRED_API_KEY` is
configured. Blockscout wallet and token lookups are on-demand. Provider access depends
on network availability, credentials where required, and applicable terms. Local
research snapshots can be supplied through `GEOFLUX_RESEARCH_DIR` as described in
[the data guide](docs/INTELLIGENCE_DATA.md). The source-health page reports unavailable
providers. Context providers do not change the five-factor score. Historical TCS data
requires the separate [authorized import](docs/MARKET_DATA_IMPORT.md); the synthetic
demo cannot be used for competition evaluation.

## Clean local setup

Use Python 3.11 or newer and Node.js 24. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
cd apps/web
npm ci
cd ../..
python scripts/start_demo.py
```

Open http://127.0.0.1:3000. The local app uses **synthetic** observations for workflow demonstration only; it cannot support a historical performance claim. The dashboard and asset view label fixture data. Stop both services with Ctrl-C.

For checks after setup:

```bash
source .venv/bin/activate
python -m pytest -q
python -m geoflux_engine.cli validate --data-dir data/demo
python -m geoflux_engine.cli backtest --data-dir data/demo --split full --out reports/demo
```

## Screenshots

No browser screenshots are included in this checkout. Browser automation was unavailable during the latest verification, so screenshots were not captured or represented as verified UI evidence. The synthetic demo can be opened locally using the command above.

Yahoo Finance history is an optional, quarantined research candidate. It is not an
authorized competition feed; its NIFTY ticker is the price index, not TRI. Keep it
separate from the synthetic demo and official importer. See
[Yahoo candidate workflow](docs/YAHOO_RESEARCH.md) for commands and limits.

## Reproduce Yahoo research results

This run uses Yahoo Finance, labelled **unofficial**, and the Yahoo `^NSEI` price index
rather than NIFTY 50 TRI. The competition brief accepted Yahoo for empirical evaluation.
The run applies the 2026-12-28 cost reference to every year; it does not claim exact
historical tariffs. It never interpolates missing market rows. Raw yfinance caches,
research data and reports remain under ignored runtime paths.

The no-argument launcher intentionally starts the synthetic workflow demo. The commands
above build and start Yahoo research mode. Research mode disables contextual fixture
feeds; providers without configured real sources show as unavailable.

```bash
source .venv/bin/activate
python -m pip install -e '.[dev]' yfinance
python scripts/quick_backtest.py
python scripts/build_research_data.py
python scripts/start_demo.py --data-dir data/inbox/research
```

`quick_backtest.py` runs development and validation with the full five-factor strategy
and one-factor-removed variants. It does not run the holdout unless `--holdout` is
explicitly passed. The frozen v1.1 holdout command already ran once; **do not run it
again**. The single-run result and input fingerprints are in
[the backtest report](submission/BACKTEST_REPORT.md).

For a manual two-terminal setup, start the API in one terminal.

```bash
GEOFLUX_DATA_DIR=data/demo GEOFLUX_CONTEXT_FIXTURE=1 \
  uvicorn apps.api.geoflux_api.main:app --port 8765
```

Start the web app in another terminal.

```bash
cd apps/web
npm ci
NEXT_PUBLIC_GEOFLUX_API_BASE=http://127.0.0.1:8765 npm run dev -- --webpack
```

Open http://localhost:3000. The fixture mode is optional. Without a configured data directory or contextual providers the terminal shows unavailable states. The API documentation is at http://127.0.0.1:8765/docs. The launcher also seeds a synthetic decision for the dashboard.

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
