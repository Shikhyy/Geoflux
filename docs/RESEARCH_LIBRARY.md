# Local research library

The research library reads authorized local snapshots. It does not fetch data or
alter the competition strategy. Set `GEOFLUX_RESEARCH_DIR` to a directory of
JSON files before starting the API. Each supported kind uses `<kind>.json`.
Without configuration the API reports `not_configured`. Missing files and
invalid snapshots produce an empty response with an explicit status. An invalid
record rejects the whole snapshot.

For a clearly labelled synthetic demonstration, set
`GEOFLUX_CONTEXT_FIXTURE=1`. This selects `data/research_fixture/` and takes
precedence over the local directory. These records are fictional interface
fixtures, including their values and identifiers.

## Snapshot format

```json
{
  "data_mode": "user_supplied",
  "items": [
    {
      "id": "source-record-id",
      "title": "Source observation title",
      "source_id": "source-name",
      "source_url": "https://example.org/source-record",
      "observed_at": "2025-01-15T09:00:00Z",
      "published_at": null,
      "ingested_at": "2025-01-15T10:00:00Z",
      "quality_status": "provisional",
      "frequency": "daily",
      "values": {
        "base": "USD",
        "quote": "INR",
        "rate": 80.0,
        "change_pct": null,
        "change_period": null
      }
    }
  ]
}
```

The example is a format illustration, not a market observation. Supply source
references, actual observation/ingestion timestamps and the original
publication timestamp when known. Timestamps must include a timezone and are
returned in UTC. Use `synthetic` as the file mode for synthetic observations.
The library does not independently verify user-supplied data. Quality may be
`provisional` or `stale` for user-supplied records. It does not infer freshness
or publication dates from the file modification time.

## Values by kind

Required fields are listed first. Optional fields may be null.

| Kind | Required | Optional |
|---|---|---|
| calendar | release_at, country, indicator, unit | actual, consensus, previous |
| cot | report_date, contract, category, long_contracts, short_contracts | open_interest |
| bonds | issuer, maturity, yield_pct, currency, instrument | none |
| currency | base, quote, rate | change_pct, change_period |
| bank_research | institution, summary | author, topics |
| chain | chain_id, chain_name, metric, value, unit | block_number |
| flows | chain_id, transaction_ref, asset, amount | from_label, to_label, label_source, label_confidence |
| wallet | chain_id, public_address, asset, balance | block_number |
| stablecoins | asset, circulating_supply, supply_unit | chain_id, peg_usd |
| dex | chain_id, protocol, pool | liquidity_usd, volume_usd, volume_period |
| bridges | protocol, source_chain_id, destination_chain_id, asset, amount, state | transaction_ref |
| contracts | chain_id, public_address | name, symbol, decimals |

Bridge state is one of `initiated`, `pending`, `relayed`, `finalized`, or
`unknown`. Contract records are reference metadata only. Flow labels describe
the supplied source's attribution and do not establish trading intent. Use
only research summaries and data you are authorized to display.

The exact typed schemas live in
`apps/api/geoflux_api/research_library.py`. The API returns the items alongside
`data_mode`, `source_status`, and `as_of`. An empty valid snapshot is distinct
from an unavailable file.
