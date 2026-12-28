# Codex Prompt Index

Run prompts in order. Each prompt is scoped to a specific stage and should end with tests, changed files, unresolved issues and next steps.

| Prompt | Purpose |
|---|---|
| `00_MASTER_ORCHESTRATOR.md` | Load constraints, audit repo, create phased plan; no premature coding |
| `01_REPOSITORY_AUDIT.md` | Inspect starter implementation, reconcile docs and code |
| `02_DATA_AND_ENGINE_HARDENING.md` | Data contracts, factor correctness, deterministic engine |
| `03_BACKTEST_RISK_AND_ABLATION.md` | Exact execution, risk limits, costs, benchmark and factor ablation |
| `04_ENGINE_VALIDATION_REDTEAM.md` | Leakage, edge cases, adversarial tests and independent checks |
| `05_TERMINAL_FRONTEND.md` | Complete institutional terminal UX and module views |
| `06_PARTICLE_GLOBE.md` | Particle Earth, event clusters, reduced-motion and fallbacks |
| `07_EVENT_GRAPH_AND_NEWS.md` | Source-backed news, entities, relationships and evidence inspector |
| `08_ONCHAIN_AND_PREDICTION_MARKETS.md` | Read-only chain and prediction-market connectors |
| `09_SECURITY_ACCESSIBILITY_PERFORMANCE.md` | Security, privacy, accessibility and performance hardening |
| `10_DEMO_AND_SUBMISSION.md` | Reproducible reports, proposal, demo and AI log |
| `11_INDEPENDENT_FINAL_REVIEW.md` | Independent PS compliance and release gate |

See `docs/WORKSTREAM_PODS.md` for logical ownership boundaries. Parallel pods should not edit shared contracts simultaneously.
