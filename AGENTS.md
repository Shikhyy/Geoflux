# GEOFLUX — Codex Project Instructions

## Mission and priority

Build GEOFLUX as a professional global market-intelligence terminal. The scored Dumroo deliverable is **Problem 1: 5-Factor Trading Decision System**. The deterministic TCS/NSE cash-equity simulator is the source of truth. News, macro, globe, prediction-market and on-chain features are contextual product extensions and must not alter the five-factor score unless the user explicitly versions a new strategy and defines a new competition scope.

## Required workflow

1. Read `docs/PS_ALIGNMENT.md`, `docs/STRATEGY_SPEC.md`, `docs/BACKTEST_PROTOCOL.md`, and the relevant module spec before coding.
2. Inspect the existing repository and report a short plan. Do not overwrite working code blindly.
3. Implement small vertical slices. Add/update tests with every behavior change.
4. Run format/lint/type checks and all relevant tests. Report commands and results accurately.
5. Update docs when a contract, calculation, UI behavior, data assumption or limitation changes.
6. Never claim a feature is complete unless it works end-to-end and has tests or an explicit manual verification record.

## Financial correctness — absolute rules

- Simulation only. Never implement brokerage order placement, exchange execution, real-money trading, leveraged positions, short selling, wallet signing or fund transfers.
- One traded instrument: TCS equity. One market: NSE India. Daily bars only for the competition strategy.
- Exactly five frozen factors: structural trend, short-term momentum, relative strength vs NIFTY 50 TRI, India VIX stress regime, and Gap-Weighted Close Pressure (GWCP).
- The five factor values must be bounded to [-1, +1], use only information available by the signal close, have documented missing-data behavior, and retain versioned definitions.
- Weighted score is 20% each. Do not add news, AI, on-chain, sentiment, or other hidden factors.
- A close-generated signal may execute no earlier than the next session open. Never use same-close fills.
- Include realistic, configurable costs and slippage on every simulated fill. Costs must be calculated once and reconciled in the ledger.
- Mark equity daily. Enforce planned trade risk, cash-only exposure, monthly target entry lockout, protective stop, and portfolio drawdown halt as specified in `docs/STRATEGY_SPEC.md`.
- Handle opening gaps through protective stops conservatively. Never guarantee the planned risk cap against gaps.
- No look-ahead, survivorship, corporate-action, revised-data-vintage or train/test leakage. If data cannot support a claim, say so.
- Do not optimize or tune on the final holdout. Do not silently alter the locked holdout after seeing results.
- Synthetic fixtures are for plumbing/tests only. Label them everywhere; never represent them as historical market data.
- Performance must be computed from actual supplied data and code. Never invent returns, win rates, drawdowns, number of trades or market observations.

## Product and UX rules

- Preserve all user-requested navigation modules in `docs/PRD.md`.
- Desktop-first institutional terminal density, responsive fallback, keyboard navigation, accessible contrast and reduced-motion support.
- Do not copy Bloomberg, HexBrain, Omnipair or the supplied screenshot's exact visual theme, assets, branding or layouts.
- Use a distinct restrained graphite/neutral palette with restrained amber/cyan/green/red semantic accents; avoid decorative gradients, giant SaaS cards and gratuitous rounded surfaces.
- The particle globe must be a real geographic projection built from licensed/public-domain geometry, not random dots pretending to be continents.
- Event markers must distinguish actual event location, mentioned location, publisher location and inferred affected region. Show source, publication time, ingestion time and location confidence.
- News clustering/deduplication must not imply that article mentions equal event occurrence or causality.
- Show timestamps, timezone, data source, freshness and stale/unavailable status. Never display fabricated values as live.
- On-chain functionality is read-only. No private keys, seed phrases, wallet signing or transaction submission.
- AI summaries must be source-grounded and distinguish fact, inference and uncertainty. Deterministic financial calculations must never depend on an LLM response.

## Engineering rules

- Prefer a modular monolith and simple local-first setup. Do not add Kafka, Kubernetes, Neo4j, ClickHouse or a vector database without a demonstrated requirement.
- Keep pure strategy/backtest logic separate from FastAPI, UI, provider adapters and LLM integrations.
- Type Python and TypeScript. Validate external data at boundaries. Use explicit UTC timestamps internally and explicit exchange timezone for market dates.
- Make provider adapters replaceable; put secrets in environment variables. Never commit `.env`.
- Do not download or commit datasets unless the licence allows it. Store raw data under ignored `data/inbox/` and keep manifests/reproducible scripts.
- For UI charts, follow TradingView Lightweight Charts attribution requirements if that library is used.
- Use `AGENTS.md` for durable rules; keep detailed instructions in `docs/` and task prompts in `prompts/`.

## Completion report format

At the end of each task, report:
1. What changed.
2. Files changed.
3. Commands/tests run and their real results.
4. Known limitations and unverified assumptions.
5. The next smallest useful task.

Do not state that tests passed if they were not run. Do not state that external data is live if it is fixture/cached data.
