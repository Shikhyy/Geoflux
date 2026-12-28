# Build GEOFLUX with Codex — Start Here

This repository is deliberately split into **competition core** and **product expansion**. Do not ask Codex to build everything in one prompt; that tends to produce impressive-looking but untested UI and a weak backtest.

## 0. Open the repository

Unzip the archive, open the `geoflux-codex-buildpack` folder in Codex, and verify that Codex has loaded the root `AGENTS.md`. Codex supports repository guidance through `AGENTS.md`; see the official guide: https://learn.chatgpt.com/docs/agent-configuration/agents-md

## 1. First prompt — audit only

Paste `prompts/00_MASTER_ORCHESTRATOR.md` first. It tells Codex not to start coding before inspecting the repository and confirming the constraints. Then run `prompts/01_REPOSITORY_AUDIT.md`.

## 2. Build in this order

1. **Audit and plan:** prompt 01. See [`CODEX_PROMPTS_INDEX.md`](CODEX_PROMPTS_INDEX.md) for the full sequence and [`docs/IMPLEMENTATION_STATUS.md`](docs/IMPLEMENTATION_STATUS.md) for what is and is not implemented.
2. **Strategy and data contract:** read the specs and prompt 02.
3. **Backtest and risk engine:** prompt 03.
4. **Validation, leakage and adversarial tests:** prompt 04.
5. **Terminal shell and all navigation modules:** prompt 05.
6. **Particle globe:** prompt 06.
7. **News/event graph and evidence receipts:** prompt 07.
8. **Read-only on-chain intelligence:** prompt 08.
9. **Security, accessibility and performance:** prompt 09.
10. **Demo, documentation and submission package:** prompt 10.
11. **Independent red-team review:** prompt 11.

Only move forward when the prior stage's acceptance criteria pass. If Codex discovers that an assumption is wrong, stop and update the spec before implementing a workaround.

## 3. Local commands

### Python

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
python -m geoflux_engine.cli validate --data-dir data/demo
python -m geoflux_engine.cli backtest --data-dir data/demo --config config/strategy.yaml --out reports/demo
```

### API

```bash
uvicorn apps.api.geoflux_api.main:app --reload --port 8000
```

### Web

```bash
cd apps/web && npm install && npm run dev
```

## 4. Add real market data

Follow `docs/DATA_CONTRACTS.md`. Put authorized files in `data/inbox/tcs_nse/`. Do not use synthetic fixtures for performance claims. Ensure all files align on trading sessions, price-adjustment basis, volume basis, currency, units, source and timestamps. The loader must reject ambiguous or incompatible data rather than silently coerce it.

Minimum files:

- `prices.csv`: TCS daily OHLCV, using the documented split/bonus-adjusted price basis.
- `benchmark.csv`: NIFTY 50 Total Returns Index observations.
- `india_vix.csv`: India VIX daily close.
- Optional `dividends.csv` and `corporate_actions.csv` if the data provider's adjusted series does not already incorporate the required treatment.
- `manifest.json`: source, download time, timezone, licence, adjustment basis, missing sessions and checksums.

The competition requires at least two years of daily data. The proposed longer split is a target if valid data is available; never imply the archive already contains it.

## 5. Critical strategy freeze

The strategy is defined in `docs/STRATEGY_SPEC.md` and `config/strategy.yaml`. The five weights are 20% each. Before unsealing final holdout data, record the config hash, code commit, data-manifest hash and test date. If the holdout has been inspected, mark it consumed; a changed strategy requires a new unseen period to make a fresh unbiased claim.

## 6. Use AI honestly

The project includes an AI log template in `docs/AI_USAGE_LOG_TEMPLATE.md`. Record actual prompts/tasks, AI errors, rejected suggestions, human changes and tests. Never claim an AI review that did not happen.

## 7. What Codex must not do

- Do not add news sentiment, on-chain flows, an LLM score or another signal as a sixth factor.
- Do not hardcode a backtest answer or performance metric.
- Do not fabricate live prices, news, COT positions, prediction-market probabilities or chain activity.
- Do not silently remove bad rows; quarantine/report them.
- Do not store secrets in the repository.
- Do not add live trading, wallet signing, leveraged products or short selling.
- Do not claim top-10 selection, profitability or regulatory compliance.
