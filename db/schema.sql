-- GEOFLUX product-expansion PostgreSQL schema reference.
-- The hackathon scoring engine uses local CSV/DuckDB files first; Codex must not
-- introduce a running PostgreSQL/PostGIS dependency until a product phase needs it.

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    name TEXT NOT NULL,
    source_url TEXT,
    terms_url TEXT,
    license_name TEXT,
    redistribution_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    freshness_seconds INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    canonical_name TEXT NOT NULL,
    ticker TEXT,
    country_code TEXT,
    chain_id BIGINT,
    address TEXT,
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_entities_type_name ON entities(entity_type, canonical_name);
CREATE INDEX IF NOT EXISTS idx_entities_chain_address ON entities(chain_id, address);

CREATE TABLE IF NOT EXISTS observations (
    id TEXT PRIMARY KEY,
    entity_id TEXT REFERENCES entities(id),
    series_id TEXT NOT NULL,
    value NUMERIC NOT NULL,
    unit TEXT NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    published_at TIMESTAMPTZ,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_id TEXT NOT NULL REFERENCES sources(id),
    quality_status TEXT NOT NULL,
    revision_id TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_observations_series_time ON observations(series_id, observed_at DESC);
CREATE INDEX IF NOT EXISTS idx_observations_entity_time ON observations(entity_id, observed_at DESC);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    occurred_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_id TEXT REFERENCES sources(id),
    source_url TEXT NOT NULL,
    cluster_id TEXT,
    quality_status TEXT NOT NULL,
    event_location GEOGRAPHY(POINT, 4326),
    event_location_confidence NUMERIC,
    location_type TEXT NOT NULL CHECK (location_type IN ('event_location','mentioned_location','source_location','affected_region','unknown')),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_events_published ON events(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_events_cluster ON events(cluster_id);
CREATE INDEX IF NOT EXISTS idx_events_location ON events USING GIST(event_location);

CREATE TABLE IF NOT EXISTS relationships (
    id TEXT PRIMARY KEY,
    from_entity_id TEXT REFERENCES entities(id),
    to_entity_id TEXT REFERENCES entities(id),
    event_id TEXT REFERENCES events(id),
    relationship_type TEXT NOT NULL,
    epistemic_status TEXT NOT NULL CHECK (epistemic_status IN ('observed','source_verified','inferred','analyst_note','contradicted')),
    confidence NUMERIC,
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    evidence_source_id TEXT REFERENCES sources(id),
    evidence_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_relationships_from ON relationships(from_entity_id);
CREATE INDEX IF NOT EXISTS idx_relationships_to ON relationships(to_entity_id);
CREATE INDEX IF NOT EXISTS idx_relationships_event ON relationships(event_id);

CREATE TABLE IF NOT EXISTS backtest_runs (
    id TEXT PRIMARY KEY,
    strategy_name TEXT NOT NULL,
    strategy_version TEXT NOT NULL,
    symbol TEXT NOT NULL,
    exchange TEXT NOT NULL,
    split_name TEXT NOT NULL,
    data_mode TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    config_sha256 TEXT NOT NULL,
    data_manifest_sha256 TEXT NOT NULL,
    code_commit TEXT,
    holdout_status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES backtest_runs(id),
    signal_date DATE NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('BUY','SELL','STAY OUT')),
    reason_code TEXT NOT NULL,
    composite_score NUMERIC,
    factor_values JSONB NOT NULL,
    gates JSONB NOT NULL,
    execution_eligible_date DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS simulated_trades (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES backtest_runs(id),
    entry_signal_date DATE NOT NULL,
    entry_date DATE NOT NULL,
    exit_date DATE,
    quantity BIGINT NOT NULL CHECK (quantity > 0),
    entry_price NUMERIC NOT NULL,
    exit_price NUMERIC,
    stop_price NUMERIC NOT NULL,
    gross_pnl NUMERIC,
    dividends_received NUMERIC NOT NULL DEFAULT 0,
    net_pnl NUMERIC,
    entry_costs JSONB NOT NULL,
    exit_costs JSONB,
    exit_reason TEXT
);

CREATE TABLE IF NOT EXISTS chain_observations (
    id TEXT PRIMARY KEY,
    chain_id BIGINT NOT NULL,
    metric TEXT NOT NULL,
    value NUMERIC NOT NULL,
    unit TEXT NOT NULL,
    block_number BIGINT,
    block_time TIMESTAMPTZ,
    source_id TEXT NOT NULL REFERENCES sources(id),
    observed_at TIMESTAMPTZ NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    quality_status TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS address_labels (
    id TEXT PRIMARY KEY,
    chain_id BIGINT NOT NULL,
    address TEXT NOT NULL,
    label TEXT NOT NULL,
    label_type TEXT NOT NULL,
    confidence NUMERIC,
    source_id TEXT NOT NULL REFERENCES sources(id),
    source_url TEXT,
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    last_verified_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_address_labels_chain_address_source
    ON address_labels(chain_id, address, source_id);
