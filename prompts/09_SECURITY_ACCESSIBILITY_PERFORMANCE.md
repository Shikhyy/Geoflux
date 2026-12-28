# 09 — Security, Accessibility, Performance and Data Governance Review

Read `docs/SECURITY_PRIVACY.md`, `docs/TEST_PLAN.md` and `docs/DATA_CONTRACTS.md`.

Review and fix:

- secrets and provider tokens never reach client bundles/logs;
- API CORS, request bounds, rate limits, path restrictions and error hygiene;
- no arbitrary SQL or file path execution;
- external news/PDF/text prompt-injection handling;
- CSV export formula injection;
- on-chain read-only boundary and no wallet secrets/signing;
- data licence/provenance and market-data entitlements;
- globe reduced-motion, WebGL fallback, keyboard list and screen-reader label;
- table keyboard interactions, contrast, visible focus and semantic markup;
- responsive desktop/tablet/mobile behavior;
- globe geometry memoization, point batching and FPS measurement;
- API latency and error/loading/stale states.

Run backend tests, frontend typecheck/lint/build and a manual browser pass. Produce a security/accessibility report with verified fixes and remaining risks. Do not claim a formal audit or legal compliance.
