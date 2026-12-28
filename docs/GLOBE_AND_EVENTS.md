# World Pulse — Particle Globe and Event Intelligence Specification

## 1. Purpose

World Pulse is a 3D particle-based geographic interface for exploring source-backed global events and their potential market exposures. It is a navigation and research surface, not a visual claim that the globe itself predicts markets.

## 2. Geography and particle construction

- Use a known, licensed/public-domain low-resolution land geometry source (e.g. Natural Earth) and record version/licence in the repository.
- Generate points sampled from land polygons, not a uniform sphere that merely looks like continents.
- Convert longitude/latitude to 3D unit-sphere coordinates:
  - `x = cos(lat) * cos(lon)`
  - `y = sin(lat)`
  - `z = cos(lat) * sin(lon)`
- Use Three.js buffer geometry or instancing to batch particles and minimize draw calls.
- Store stable particle IDs/coordinates; avoid regenerating all points every render.
- Add subtle rotation, depth, atmosphere and hover feedback. Respect reduced motion and low-power device settings.
- If precise country selection is needed, pair particles with a country hit-test layer.
- Do not use proprietary maps or scraped tile assets without rights.

## 3. Event marker semantics

Every marker/cluster must represent a normalized event or event cluster, with:

- event ID;
- event type and normalized summary;
- occurrence time (if known);
- publication time and ingestion time;
- source URL(s) and publisher;
- `location_type`: `event_location`, `mentioned_location`, `source_location`, or `affected_region`;
- coordinates and precision/geocoding confidence;
- evidence quality and corroboration status;
- duplicate/cluster membership;
- related entities and exposure edges.

A story that mentions a country is not sufficient to plot the event as occurring there. GDELT location feeds can include locations mentioned in an article; this distinction must be preserved.

## 4. Clustering and rendering

- Deduplicate exact URLs and near-duplicate story clusters before plotting.
- Cluster dense markers at globe zoom; show count and event-type breakdown.
- Do not size clusters solely by raw article count; adjust for duplicated syndication and source concentration.
- Use marker style/label as well as color to distinguish event types.
- Freshness may affect opacity/pulse but must never imply event certainty.
- Provide filters: time range, event type, region, source quality, asset exposure and confirmed/unconfirmed.
- Provide a synchronized text list and keyboard selection.

## 5. Event-to-exposure graph

The selected event opens:

1. verified event summary with source links;
2. location semantics and confidence;
3. entities and countries involved;
4. possible economic transmission channels (e.g. shipping, energy, trade, rates, regulation);
5. related assets/indicators;
6. observable market reaction (descriptive, time-aligned);
7. contrary/confirming evidence;
8. explicit uncertainty and no-causality warning.

Relationships must be typed and evidence-backed. Distinguish `observed`, `source_verified`, `inferred` and `analyst_note`. Do not label price co-movement as causation.

## 6. Initial ingestion plan

- GDELT for broad discovery and geographic references.
- Primary sources for confirmation: official central banks, ministries, regulators, exchanges, company filings and direct announcements.
- A later commercial news API can be added behind the same adapter interface after licence review.
- Store raw headline, URL and provider metadata; summaries are derivatives and must preserve provenance.
- Rate-limit, cache, retry with backoff and use stable event IDs.

## 7. Performance and privacy

- Target 30–60 FPS on a modern desktop for a few thousand visible points, but measure on the actual device.
- Keep globe rendering separate from data ingestion and event classification.
- Use event IDs rather than embedding source text in 3D objects.
- Do not expose API keys in the browser.
- Do not retain unnecessary personal data from news content; avoid person-level profiling.

## Current implementation

World Pulse uses `world-atlas` 2.0.2 geometry derived from Natural Earth 4.1.0 at 1:110m. GDELT DOC currently supplies article discovery metadata, headline and URL, not verified coordinates. The normalizer preserves reports in deterministic candidate story groups and creates `mentions` edges only for explicit catalogue asset names. It leaves location unknown when evidence is absent. See [event intelligence](EVENT_INTELLIGENCE.md).

The `/events` map renders only coordinates explicitly supplied by a trusted event adapter. With the current GDELT DOC adapter, headline cards can load while the globe has zero markers; the page states that no coordinates were supplied and does not convert headline mentions into event locations. GDELT GEO is not used as a production dependency because its location-mention output is not an event-occurrence feed. The globe remains interactive and the event list remains usable when location data is unavailable.
