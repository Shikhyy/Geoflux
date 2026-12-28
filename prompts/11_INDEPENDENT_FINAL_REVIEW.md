# 11 — Independent Final Review / Judge Simulation

Act as a skeptical Dumroo judge and senior quant/code reviewer. Do not add features during the first review pass.

Score the submission against the exact Problem 1 rubric:

- 25: five factors and decision system;
- 25: backtest quality;
- 20: code quality;
- 15: risk management;
- 15: demo and explanation including AI log.

For each category, provide:
- evidence in repository or recorded demo;
- what a judge can independently verify;
- gaps and failure modes;
- conservative score range (not a guarantee);
- highest-value fix still possible.

Specifically attempt to find:
- a hidden sixth factor;
- look-ahead/same-close fills;
- invalid corporate-action or dividend handling;
- stale/revised macro values;
- undercounted statutory costs/slippage;
- unrealistically optimistic stop fills;
- untested monthly-target/drawdown behavior;
- a contaminated holdout;
- performance claims based on synthetic/unauthorized data;
- missing data provenance or licence;
- ungrounded causal claims on the globe;
- on-chain label or wallet privacy errors;
- AI prompt-injection pathways.

Do not inflate the score. End with a submission-readiness verdict: READY / READY WITH DISCLOSED LIMITATIONS / NOT READY, with exact evidence.
