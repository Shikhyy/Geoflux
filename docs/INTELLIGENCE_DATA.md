# Contextual data adapters

Context is independent of the five-factor competition engine. No contextual
observation is used in the score, position size, execution, or risk state.

## Local modes

The default is disconnected. Responses include `items`, `data_mode`,
`source_status`, and `as_of`. Missing data is represented by an empty list and
a status, never by invented observations.

For an explicitly synthetic UI demonstration, start the API with
`GEOFLUX_CONTEXT_FIXTURE=1`. Files in `data/context/` describe fictional
examples using example.org links. They are not market observations, news
reports, or evidence of exposure. The fixture mode takes precedence over
provider configuration and labels each record `synthetic`.

To opt in to public provider requests, set
`GEOFLUX_CONTEXT_PROVIDERS=gdelt,fred,defillama,polymarket` before starting
the API. Enable only the providers you intend to use. FRED additionally
requires `FRED_API_KEY`. Requests occur on demand. A successful result is
cached in process for five minutes. A failed refresh may return the previous
result marked stale. Restarting the process clears the cache.

## Sources and interpretation

| Provider | Implemented | Limitations |
|---|---|---|
| [GDELT DOC](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) | Recent economy-related article discovery, URL deduplication and headline similarity grouping | Discovery time is not publication or occurrence time. No location is inferred from an article. Story groups are candidates, not verified events. |
| [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html) | DFF, UNRATE and CPIAUCSL observations, native units and vintage dates | Default queries return current revisions. Observation dates are period labels, not release timestamps. No point-in-time historical claim is made. |
| [DefiLlama](https://docs.llama.fi/pro-api) | Aave V3 aggregate TVL snapshot in USD from the public TVL endpoint | The scalar response supplies no block, chain or observation timestamp. It cannot establish capital flows or investor intent. |
| [Polymarket discovery](https://docs.polymarket.com/market-data/discover-markets) | Open market questions, outcome prices, liquidity, bid/ask and resolution criteria when supplied | Prices are market quotes, not calibrated probabilities. Missing fields remain null. No execution is provided. |

Each item carries source identity, source URL, ingestion time, observation and
publication times when supplied, frequency and quality status. Provider
snapshots with no observation time retain a null timestamp. Inferred
relationships are explicitly labelled and require evidence references; the
included relationship is synthetic and illustrative only.

Provider access, terms, attribution and redistribution rights must be checked
for the intended deployment. Provider availability and credentials vary.
The adapter tests use local payloads and do not establish live availability.

## Descriptive macro regime

The market-regime view compares the latest US unemployment change over three
months with the change in annualized three-month CPI inflation against the
preceding three months. A 0.1 percentage-point threshold distinguishes stable
from directional changes. It requires seven consecutive aligned monthly
observations for both series. This is a descriptive current-revision view and
does not affect the competition strategy.
