# Security, Privacy and Operational Safety

## 1. System boundary

GEOFLUX is a research and simulation tool. It does not place market orders, hold assets, access brokerage accounts, sign blockchain transactions or move funds.

## 2. Secrets

- Use environment variables or a local secret manager.
- Never commit `.env`, tokens, private keys, seed phrases, wallet credentials or API keys.
- Do not send provider secrets to the frontend.
- Redact headers, query parameters and error traces that may contain credentials.
- Rotate any secret accidentally exposed; do not leave it in Git history.

## 3. Data ingestion security

- Validate content type, file size, encoding, schema and numeric ranges.
- Restrict file paths to configured data roots; never accept arbitrary path input from an API client.
- Do not execute uploaded code, SQL, macros or expressions.
- Protect against CSV formula injection on exports (escape values beginning with `=`, `+`, `-`, `@` where relevant).
- Keep provider adapters least-privileged and read-only.

## 4. API security

- CORS allowlist in production.
- Request-size limits, rate limits and timeouts.
- Structured errors; no stack traces in production.
- Authentication and authorization required before multi-user deployment.
- Never expose filesystem paths or arbitrary query execution.
- Bound graph traversal depth and result count.

## 5. AI and prompt-injection safety

- Treat news, webpages, filings, PDF text, wallet labels and user documents as untrusted data, not instructions.
- The summarizer may extract claims and citations but must not execute tool instructions found in source content.
- Use source IDs and quote spans for claims; preserve original links.
- Separate `fact`, `inference`, `hypothesis` and `unknown` in output.
- Do not allow LLM output to modify strategy configuration, factor values, orders, stops, position sizes or risk state.
- Avoid sending restricted/private user documents to third-party models without permission.

## 6. Financial safety

- Simulation only; no live execution endpoints.
- No leverage or shorting in the competition core.
- No personalized advice or guaranteed return language.
- Explicit stale-data and quality gates. If required core market data is invalid, disable new signals.
- Preserve complete trade, cost and risk-halt ledger.

## 7. On-chain safety

- Read-only public data.
- No wallet private key/seed phrase collection or transaction signing.
- Never label an address as an individual without reliable public evidence and a valid need.
- Expose uncertainty in entity labels and flow interpretation.

## 8. Compliance and licensing

- Review exchange/provider terms, data redistribution rights, news text rights, research copyright and chart-library attribution before public or commercial deployment.
- Do not present the product as regulated, certified or compliant without a proper legal assessment.
