# GEOFLUX Workstream Pods (Codex Execution Model)

These are logical workstreams, not a requirement to use multiple Codex agents. Parallelize only after shared contracts are stable and avoid simultaneous edits to the same files.

## Pod A — Quant Research and Strategy Engine

**Owns:** `packages/engine/`, `config/strategy.yaml`, `config/costs.yaml`, strategy/backtest docs.  
**Mission:** correct, deterministic, explainable TCS/NSE five-factor simulator.  
**Deliverables:** data validation, factors, state machine, costs, trade ledger, benchmarks, metrics, ablation and tests.  
**Cannot do:** add a sixth factor; tune final holdout; invent data or results; introduce live trading.

## Pod B — Terminal Experience and Design System

**Owns:** `apps/web/app/`, `apps/web/components/`, `apps/web/lib/`, UX docs.  
**Mission:** high-density institutional workstation with every navigation item and clear states.  
**Deliverables:** shell, command palette, reusable panels/tables, dashboard, Decision Lab, asset workspace, responsive/accessibility behavior.  
**Cannot do:** fabricate market metrics; claim a provider is live; compute authoritative trading decisions in the browser.

## Pod C — World Pulse and Event-to-Exposure Graph

**Owns:** globe component, `connectors/news/` (to be added), event/entity/relationship models and event specs.  
**Mission:** particle globe built from real licensed/public-domain geography; source-backed deduplicated events; typed exposure graph.  
**Deliverables:** globe, event list, source inspector, location semantics, graph traversal and market-reaction links.  
**Cannot do:** treat a mentioned location as event location; turn co-occurrence into causality; create a hidden trading factor.

## Pod D — On-Chain and Expectations Intelligence

**Owns:** `connectors/onchain/` and `connectors/prediction_markets/` (to be added), on-chain API routes and views.  
**Mission:** read-only Ethereum/Base, stablecoin, DeFi, bridge, DEX and prediction-market context.  
**Deliverables:** normalized provider adapters, freshness, source confidence, chain reorg handling and UI tables.  
**Cannot do:** collect private keys/seed phrases; sign; submit transactions; infer investor intent from transfer alone; affect the five-factor strategy.

## Pod E — Data Governance, QA and Submission

**Owns:** data manifests, test plan, run manifests, source licence review, demo and proposal docs.  
**Mission:** independent reproducibility, data-quality gates, security review, proof of PS compliance and live-finalist readiness.  
**Deliverables:** validation evidence, adversarial tests, runbook, demo script, one-pager and accurate AI log.  
**Cannot do:** hide failed tests, suppress bad periods, relabel synthetic data as historical or make unsupported top-10/profit claims.

## Integration protocol

1. Pod A defines and freezes contracts first.
2. Pods B/C/D consume the typed API contracts; they do not invent parallel data models.
3. Pod E independently verifies outputs and checks provenance/licensing.
4. Merge one vertical slice at a time. Run the full test suite after integration.
