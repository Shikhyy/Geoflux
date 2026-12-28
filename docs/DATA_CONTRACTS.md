# Data contracts

## Competition inputs

The [market-data import guide](MARKET_DATA_IMPORT.md) defines the normalized CSV schemas, manifest fields, checksums and historical acquisition procedure.

- Prices are TCS daily OHLCV on a common split/bonus-adjusted share basis, excluding cash dividends.
- Benchmark is NIFTY 50 TRI, and volatility is India VIX. Both must match TCS session dates.
- Historical input requires an independently sourced NSE session calendar. Missing, duplicate, non-finite, unordered and incompatible rows fail validation.
- Dividends are separate cash distributions on the same adjusted share basis. Optional split/bonus records document adjustments already applied to the inputs.
- Historical manifests require explicit series identifiers and source metadata. Hashes establish file identity, not the truth of the declared provenance.
- Synthetic fixtures have a separate data mode and cannot pass historical readiness.

## Context observations

[Context adapters](INTELLIGENCE_DATA.md) document provider snapshots and their limits. Every observation includes source, ingestion time, observation and publication times when known, frequency and quality status. Unknown timestamps remain unknown. Context does not enter the strategy.

## Time and freshness

Market dates are NSE session dates in Asia/Kolkata. Service timestamps are UTC. Provider discovery time, publication time and event occurrence time are distinct. A recently fetched observation can describe an older period.
