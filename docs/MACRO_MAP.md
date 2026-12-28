# Macro map

The `/macro-map` page is a separate World Bank choropleth. It requests `/api/v1/macro`, selects the latest finite annual observation per country for the selected indicator, and colors the Natural Earth country geometry by the observed value. It does not interpolate missing values or imply a market forecast.

The default demo requires `--live-context` to enable the World Bank provider. It queries the default four countries in `GEOFLUX_WB_COUNTRIES` (India, United States, United Kingdom and China), over the most recent ten years, for the World Bank indicators in `apps/api/geoflux_api/macro_providers.py`. Countries without observations remain neutral. The provider status and retrieval time appear on the page. If no observation is returned, the map shows a direct unavailable state.

Annual macro observations can lag the current date. A colored country means the provider returned an observation, not that the value is current or predictive. Broader country coverage can be configured with up to twelve ISO alpha-3 codes through `GEOFLUX_WB_COUNTRIES`; map join coverage is currently limited to the countries listed in `apps/web/lib/macro-map.ts`.

These observations are contextual product data and never enter the five-factor TCS strategy. Public deployment remains gated on provider terms and data-rights review, as described in [provider status](PROVIDER_STATUS.md).
