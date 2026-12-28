# GEOFLUX — Global Market Intelligence & 5-Factor Decision Terminal

**GEOFLUX** is a local-first, simulation-only quantitative research and market-intelligence terminal built for **Dumroo Problem 1 (5-Factor Trading Decision System)**.

Its competition core is a deterministic, daily, long-only cash-equity simulator for **TCS on NSE India** with zero look-ahead bias, next-session-open execution, itemized Indian statutory delivery costs, and strict portfolio risk controls. Broader contextual modules (Macro Map, Events & 3D Particle Globe, On-Chain, Prediction Markets, and Quant Lab) operate as strictly isolated extensions that never alter the five-factor competition score.

> **Simulation-only:** GEOFLUX never places real brokerage orders, connects to live trading accounts, uses leverage, or permits short selling.

## Live Demo

- **Web terminal:** [geoflux-demo.vercel.app](https://geoflux-demo.vercel.app)
- **API & OpenAPI docs:** [geoflux-api.vercel.app/docs](https://geoflux-api.vercel.app/docs)

The public deployment runs the clearly labelled **synthetic plumbing fixture** from `data/demo` with local context fixtures. It never publishes the local Yahoo research dataset or the locked holdout. Screenshots below are from the local research-mode workspace (`data/inbox/research`), where the source label states that data is unofficial Yahoo Finance research data.

---

## Key Highlights & Verified Stats

| Metric / Capability | Verified Value |
|---|---|
| **Competition Strategy** | Frozen `v1.1.0` (`5` equally weighted factors, `20%` each, `BUY >= 0.30`) |
| **Instrument & Market** | `TCS` cash equity · `NSE India` · Daily OHLCV (`₹1,000,000` initial capital) |
| **Dataset Coverage (Yahoo Research)** | `2,443` aligned valid sessions (`2017-12-20` → `2026-12-24`; `23` invalid rows dropped, zero interpolation) |
| **Development (`2019–2021`, `728` sessions)** | **+1.8180%** net return · `10` trades · `30.00%` win rate · **-2.3333%** max drawdown · `₹2,686.26` costs |
| **Validation (`2022–2023`, `492` sessions)** | **-1.3483%** net return · `6` trades · `0.00%` win rate · **-3.5287%** max drawdown · `₹1,936.25` costs |
| **Locked Holdout (`2024–2026`, `730` sessions)** | **-2.5943%** net return · `6` trades · **-2.5943%** max DD (vs. TCS Buy & Hold **-26.3933%**) |
| **Automated Test Suite** | **117** Python tests (`pytest`) + **16** Web tests · `ruff`, `mypy`, `tsc`, `eslint`, `next build` passing |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Data["Data & Validation Layer"]
        CSV["Daily OHLCV, Benchmark & VIX CSVs"] --> VAL["Dataset Validator\n(Schema, Alignment, Zero-Fill Check)"]
        EXT["Public Context Providers\n(World Bank, GDELT, DeFiLlama, Polymarket, CFTC, Blockscout)"]
    end

    subgraph Core["Frozen v1.1.0 Competition Core (packages/engine)"]
        FAC["5 Bounded Factors [-1, +1]\n20% Equal Weight"] --> DEC["Close-Time Decision Engine\n(BUY / SELL / STAY OUT + Gates)"]
        DEC --> EXEC["Next-Open Execution & Risk\n(2×ATR20 Stop, 0.5% Risk, 1% Monthly Lock, 8% DD Halt)"]
        EXEC --> LED["Reconciled Cost Ledger & Manifest\n(Brokerage, STT, Exchange, Stamp, SEBI, GST, DP, Slippage)"]
    end

    subgraph API["FastAPI Read-Only Service (apps/api)"]
        R1["/api/v1/backtests, /decision/latest, /market/tcs"]
        R2["/api/v1/quant-lab/* (Walk-Forward, Frontier, Spread, MM Sim)"]
        R3["/api/v1/events, /macro, /defi/*, /onchain/*"]
    end

    subgraph UI["Next.js Institutional Terminal (apps/web)"]
        U1["Decision Lab & Backtest Studio"]
        U2["Market Monitor & Chart Studio"]
        U3["Quant Lab, Macro Map, 3D Globe & Source Health"]
    end

    VAL --> FAC
    LED --> R1
    VAL --> R2
    EXT --> R3
    R1 --> U1
    R1 --> U2
    R2 --> U3
    R3 --> U3
```

---

## Strategy Execution & Risk State Machine

```mermaid
stateDiagram-v2
    [*] --> FLAT
    FLAT --> ENTRY_PENDING: Close Signal BUY (S >= 0.30, F1 > 0, VIX Pctl < 90, Gates Pass)
    ENTRY_PENDING --> LONG: Next Session Open passes Cash, Risk & Gap Checks
    ENTRY_PENDING --> FLAT: Next Open Rejected (Gap / Capital / Risk Gate)
    LONG --> FLAT: Intraday Stop Hit (Open <= Stop -> Gap Fill, else Low <= Stop)
    LONG --> EXIT_PENDING: Close Signal SELL (S <= 0 or F1 < -0.20)
    EXIT_PENDING --> FLAT: Next Session Open Liquidation
    LONG --> HALTED_PENDING_LIQUIDATION: Daily-Close Drawdown >= 8%
    HALTED_PENDING_LIQUIDATION --> HALTED: Next Open Liquidation (New Entries Disabled)
```

---

## The Five Frozen Factors (`v1.1.0`)

Every factor is computed strictly from trailing observations up to session close `t` and bounded to `[-1, +1]`:

| # | Factor | Formula Summary | Weight | Rationale |
|---|---|---|---|---|
| **F1** | **Structural Trend** | `0.5·tanh((EMA50/EMA200 − 1)/0.05) + 0.5·tanh((Close/EMA200 − 1)/0.08)` | `20%` | Separates medium/long trend alignment from price extension |
| **F2** | **Short-Term Momentum** | `tanh(R20 / max(2·Vol20·√20, ε))` | `20%` | Normalizes 20-session return by realized volatility |
| **F3** | **Relative Strength** | `tanh((R63_TCS − R63_Benchmark) / max(0.10, 2·Vol20·√63))` | `20%` | Measures TCS leadership vs. benchmark (with 10% vol floor) |
| **F4** | **India VIX Stress Regime** | `clip((70 − VIX_Pctl252) / 30, −1, +1)` | `20%` | Market-stress proxy; entries separately blocked at `VIX_Pctl >= 90` |
| **F5** | **Gap-Weighted Close Pressure (GWCP)** | `clip(CLV · min(|Gap|/ATR20[t−1], 1) · min(Vol/(2·MedVol20), 1), −1, +1)` | `20%` | Original hypothesis testing gap acceptance vs. rejection on volume |

---

## Problem Statement Alignment (Dumroo Problem 1)

| Official Requirement | GEOFLUX Implementation | Evidence & Verification |
|---|---|---|
| **Five factors & rationale** | F1–F5 bounded to `[-1, +1]`, documented in [STRATEGY_SPEC.md](docs/STRATEGY_SPEC.md) | Factor formulas in Decision Lab + [BACKTEST_REPORT.md](submission/BACKTEST_REPORT.md) |
| **Clear combined decision** | Equal `20%` weights + explicit risk/eligibility gates (`BUY` / `SELL` / `STAY OUT`) | Unit tests (`test_factors.py`, `test_strategy.py`) & Decision Receipts |
| **Reason for each trade** | Stores factor values, weights, score, gates, signal date, fill date & exit reason | Inspectable Decision Receipt & Trade Ledger in Backtest Studio |
| **Entry, exit, position sizing** | Long-only TCS cash equity; next-open entry/exit; integer shares capped by risk, cash & 1% volume | `config/strategy.yaml` + `test_backtest.py` |
| **Profit target & max loss** | `1%` monthly net target entry lockout; `0.5%` planned trade risk; `2×ATR20` stop; `8%` drawdown halt | Conservative gap-through-stop tests & [RISK_REPORT.md](submission/RISK_REPORT.md) |
| **One product, one market** | Enforced `TCS` on `NSE` daily bars only | Config validation in `run_backtest()` |
| **≥ 2 years of daily data** | Requires `>= 504` evaluated sessions + `252` warmup (`2,443` aligned Yahoo sessions loaded) | `validate_dataset()` & `/support` Source Health |
| **Trading costs included** | Brokerage, STT, exchange, stamp duty, SEBI, GST, fixed DP (`₹15.34`/sell) + `5 bps`/side slippage | Reconciled line-item cost ledger (`test_costs.py`) + `10`/`20 bps` sensitivity |
| **Unseen holdout split** | Chronological Development (`2019–2021`), Validation (`2022–2023`), Holdout (`2024–2026`, run once) | Frozen commit `35a5ee5`, SHA-256 manifests in [BACKTEST_REPORT.md](submission/BACKTEST_REPORT.md) |
| **Code + report + demo + live change** | Modular Python engine, FastAPI, Next.js UI, CSV/JSON export & submission docs | [DEMO_SCRIPT.md](submission/DEMO_SCRIPT.md), [JUDGE_QA.md](submission/JUDGE_QA.md), [AI_USAGE_LOG.md](submission/AI_USAGE_LOG.md) |

---

## Use Cases

1. **Systematic Equity Researchers:** Audit factor contributions, run one-factor-removed ablations, test slippage sensitivity (`5 / 10 / 20 bps`), and inspect rolling pre-holdout walk-forward stability without look-ahead leakage.
2. **Risk & Compliance Reviewers:** Verify next-session-open execution, gap-through-stop slippage, itemized Indian statutory delivery charges, monthly target lockouts, and `8%` drawdown circuit breakers via Decision Receipts and CSV/JSON exports.
3. **Portfolio & Quantitative Analysts (Quant Lab):** Explore sample covariance, long-only Markowitz efficient frontiers (`TCS` / `NIFTY` / `CASH`), read-only relative-value spread z-scores & half-life, and educational Avellaneda-Stoikov quote simulation.
4. **Macro & Cross-Asset Analysts:** Monitor World Bank country indicators (`/macro-map`), GDELT event discoveries on a Natural Earth 3D Particle Globe (`/events`), CFTC COT positioning, DeFiLlama snapshots, Polymarket quotes, and Blockscout read-only wallet lookups.

---

## Terminal Screenshots

| Landing & Platform Overview (`/`) | Market Monitor (`/dashboard`) |
|---|---|
| ![Landing](docs/screenshots/01-landing.png) | ![Dashboard](docs/screenshots/02-dashboard.png) |

| Decision Lab (`/decision-lab`) | Backtest Studio (`/backtest-studio`) |
|---|---|
| ![Decision Lab](docs/screenshots/03-decision-lab.png) | ![Backtest Studio](docs/screenshots/04-backtest-studio.png) |

| Quant Lab (`/quant-lab`) | Source Health (`/support`) |
|---|---|
| ![Quant Lab](docs/screenshots/05-quant-lab.png) | ![Source Health](docs/screenshots/06-support.png) |

> Captured at 1920×1080 from the local research-mode terminal. The public Vercel demo uses the synthetic fixture and labels every screen `SYNTHETIC`; market data, backtest runs and context shown in the live demo are not historical results.

---

## Honest Data & Methodological Limitations

- **Unofficial Research Feed:** Empirical runs use Yahoo Finance (`TCS.NS`, `^INDIAVIX`, and `^NSEI`). **`^NSEI` is a price index, not NIFTY 50 TRI**, TCS corporate actions are not independently reconciled, and the stricter competition-readiness validator intentionally marks `ready_for_ps=false` until authorized NSE data is supplied.
- **Cost & Execution Assumptions:** The `2026-12-28` Zerodha retail delivery schedule is applied retrospectively as a reference tariff. Daily OHLC bars cannot observe every intraday drawdown, and opening gaps can exceed the `0.5%` planned risk budget.
- **Holdout Governance:** Strategy `v1.1.0` was frozen at commit `35a5ee5f760f2c47bf357d0158858f32dc5be126` and evaluated **once** on the `2024–2026` holdout (`-2.5943%` vs. TCS Buy & Hold `-26.3933%`). Do not re-run or tune on the holdout.

---

## Quickstart & Local Setup

Requires **Python 3.11+** and **Node.js 22+**.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
cd apps/web && npm ci && cd ../..
```

### Launch with Research Data & Live Public Context
```bash
python3 scripts/build_research_data.py
python3 scripts/start_demo.py --data-dir data/inbox/research --live-context
```
Open **http://127.0.0.1:3000** (API docs at `http://127.0.0.1:8765/docs`).

### Launch with Synthetic Plumbing Fixture Only
```bash
python3 scripts/start_demo.py
```

---

## Verification Commands

```bash
# Python test suite, lint, formatting & typecheck
pytest -q
ruff check packages/engine apps/api scripts
ruff format --check packages/engine apps/api scripts
mypy packages/engine/src apps/api

# Web typecheck, lint, unit tests & production build
cd apps/web
npm run typecheck
npm run lint
npm test
npm run build
```

---

## Submission Documents

- [Project Brief](submission/PROJECT_BRIEF.md)
- [One-Page Proposal](submission/ONE_PAGE_PROPOSAL_TEMPLATE.md)
- [Backtest Evidence Report](submission/BACKTEST_REPORT.md)
- [Risk Report](submission/RISK_REPORT.md)
- [Judge Q&A](submission/JUDGE_QA.md)
- [Demo Script](submission/DEMO_SCRIPT.md)
- [AI Usage Log](submission/AI_USAGE_LOG.md)
- [Data Access Requests](submission/DATA_ACCESS_REQUESTS.md)
