"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, formatNumber, readableName } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";
import { MacroRegime } from "@/components/macro-regime";
import { TerminalDataTable, type DataColumn } from "@/components/terminal-data-table";
import type { EventItem } from "@/components/world-workspace";

type Observation = {
  id: string; title: string; source_id: string; source_url: string;
  observed_at?: string | null; published_at?: string | null; ingested_at?: string;
  quality_status?: string; frequency?: string; unit?: string; value?: number;
  series_id?: string; protocol?: string; metric?: string; chain_id?: number | null; block_number?: number | null;
  vintage_date?: string | null; outcomes?: string[]; outcome_prices?: Array<number | null>;
  period_label?: string; change_from_previous?: number | null; percentile_52w?: number | null;
  values?: Record<string, unknown>;
  liquidity_usd?: number | null; best_bid?: number | null; best_ask?: number | null; volume_usd?: number | null; spread?: number | null;
  resolution_criteria?: string | null;
  [key: string]: unknown;
};
type ContextResult = { items: Observation[]; data_mode: string; source_status: string; as_of?: string };
type Spec = { title: string; endpoint?: string; filter?: (row: Observation) => boolean; description: string; fields: string[]; method: string };
const macro = "/api/v1/macro";
const specs: Record<string, Spec> = {
  "macro-drivers": { title: "Macro Drivers", endpoint: macro, description: "Growth, inflation and policy observations.", fields: ["series_id", "value", "unit", "vintage_date"], method: "Compare like-for-like series and vintages. A change in a series does not establish an asset response." },
  "market-regime": { title: "Market Regime", endpoint: macro, description: "Inspect the observations available for regime research.", fields: ["series_id", "value", "unit"], method: "The descriptive US regime compares monthly unemployment and CPI observations. Revisions can change the result." },
  recaps: { title: "Recaps", endpoint: "/api/v1/events", description: "Recent source discoveries for a research recap.", method: "Discovery timestamps indicate when the source was found. Review the original article before treating it as a confirmed event.", fields: [] },
  calendar: { endpoint: "/api/v1/library/calendar", title: "Calendar", description: "Scheduled releases and their published values.", fields: [], method: "A release surprise requires comparable actual and consensus values, a release time and matching units. A release-calendar feed is required." },
  indicators: { title: "Indicators", endpoint: macro, description: "Source-defined macro series and units.", fields: ["series_id", "value", "unit", "vintage_date"], method: "The Decision Lab uses five frozen daily factors. Its formulas and weights are available in the versioned strategy configuration." },
  correlations: { title: "Correlations", description: "Compare time-aligned market series.", fields: [], method: "Pearson correlation measures linear co-movement over a stated window. A synchronized series and minimum sample count are required." },
  "currency-strength": { endpoint: "/api/v1/library/currency", title: "Currency Strength", description: "Compare currencies against a defined basket.", fields: [], method: "A common base currency and aligned observation dates are needed to compare returns." },
  cot: { endpoint: macro, filter: (row) => row.source_id === "cftc", title: "COT Positioning", description: "Weekly futures positioning by participant category.", fields: ["series_id", "value", "unit", "period_label", "change_from_previous", "percentile_52w"], method: "CFTC legacy futures-only reports describe weekly contract positioning. Net non-commercial positions equal long minus short. Percentiles require 52 consecutive reports." },
  rates: { title: "Interest Rates", endpoint: macro, filter: (row) => row.series_id === "DFF", description: "Policy and market-rate observations.", fields: ["series_id", "value", "unit"], method: "The effective federal funds rate is an overnight US rate. It is distinct from an Indian policy rate or bond yield." },
  bonds: { endpoint: macro, filter: (row) => row.series_id === "DGS2" || row.series_id === "DGS10", title: "Bonds", description: "US Treasury yield observations.", fields: ["series_id", "value", "unit", "vintage_date"], method: "Compare yields with matching maturity and currency. A spread is the difference between the two yields." },
  seasonality: { title: "Seasonality", description: "Calendar-period analysis of the simulated strategy.", fields: [], method: "Inspect monthly and annual returns in a saved backtest. Small samples and repeated comparisons can create misleading patterns." },
  research: { endpoint: "/api/v1/library/bank_research", title: "Bank Research", description: "Public or authorized research publications.", fields: [], method: "Research records need a publication date, original source, author and access rights. No research corpus is connected." },
  "prediction-markets": { title: "Prediction Markets", endpoint: "/api/v1/prediction-markets", description: "Read-only market quotes and resolution terms.", fields: ["outcomes", "outcome_prices", "liquidity_usd", "best_bid", "best_ask", "resolution_criteria"], method: "Outcome prices are market quotes. Liquidity, bid/ask spreads and resolution rules affect interpretation." },
  onchain: { endpoint: "/api/v1/defi/chains", title: "Chain Overview", description: "Chain-level TVL snapshots from DeFiLlama.", fields: ["chain", "tvl_usd"], method: "Chain TVL is a provider-defined snapshot. It does not establish transaction activity or a block-level balance." },
  flows: { endpoint: "/api/v1/library/flows", title: "Capital Flows", description: "Public transfers between labelled entities.", fields: [], method: "A transfer does not establish trading intent. Flow analysis requires transaction references and label provenance." },
  wallets: { endpoint: "/api/v1/library/wallet", title: "Wallet Intelligence", description: "Public address observations.", fields: [], method: "Inspect public balances and transfers with chain and block references. Address labels require independent evidence." },
  stablecoins: { endpoint: "/api/v1/defi/stablecoins", title: "Stablecoins", description: "Stablecoin supply and price snapshots.", fields: ["asset_id", "symbol", "peg_type", "circulating_peg_units", "price_usd", "chain", "address"], method: "Supply is denominated in the stated peg units. Separate native issuance from bridged representations to avoid double counting." },
  defi: { title: "DeFi Protocols", endpoint: "/api/v1/defi/protocols", description: "Protocol metrics from connected sources.", fields: ["protocol_id", "category", "tvl_usd", "chains", "change_1d_pct"], method: "TVL is a provider-defined measure of assets locked in a protocol. Values can change with prices and coverage." },
  "defi-fees": { title: "DeFi Fees", endpoint: "/api/v1/defi/fees", description: "Protocol fee snapshots over stated windows.", fields: ["protocol_id", "fees_24h_usd", "fees_7d_usd", "chains"], method: "Fees are provider estimates and can differ from protocol revenue. Compare the same time windows." },
  dex: { endpoint: "/api/v1/defi/dex", title: "DEX Liquidity", description: "DEX trading-volume observations.", fields: ["protocol_id", "volume_24h_usd", "volume_7d_usd", "chains"], method: "These are exchange-level volume estimates, not pool liquidity or executable depth. Compare like time windows." },
  bridges: { endpoint: "/api/v1/library/bridges", title: "Bridges", description: "Cross-chain transfer observations.", fields: [], method: "Track source and destination references and distinguish initiated, relayed and finalized transfers." },
  contracts: { endpoint: "/api/v1/library/contracts", title: "Contract Intelligence", description: "Public contract metadata and activity.", fields: [], method: "Contract metadata requires chain identity and address. Source verification does not establish safety." },
  opportunities: { title: "Opportunities", description: "Inspect the isolated five-factor simulation.", fields: [], method: "The Decision Lab applies the frozen score and risk gates to TCS. Contextual research does not change the decision." },
};

function display(value: unknown): string {
  if (value == null || value === "") return "Unknown";
  if (Array.isArray(value)) return value.map(display).join(" · ");
  if (typeof value === "number") return formatNumber(value, 3);
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function fieldVal(row: Observation, key: string): unknown {
  return row.values?.[key] ?? row[key];
}

function numVal(row: Observation, key: string): number | null {
  const v = fieldVal(row, key);
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

function strVal(row: Observation, key: string): string | null {
  const v = fieldVal(row, key);
  if (v == null || v === "") return null;
  if (Array.isArray(v)) return v.join(", ");
  return String(v);
}

function columnsForModule(module: string): DataColumn<Observation>[] {
  if (["macro-drivers", "market-regime", "indicators", "rates", "bonds"].includes(module)) {
    return [
      { key: "title", label: "Observation", value: row => row.title },
      { key: "series", label: "Series", value: row => strVal(row, "series_id") ?? row.source_id },
      { key: "value", label: "Value", numeric: true, value: row => numVal(row, "value"), render: row => formatNumber(numVal(row, "value"), 2) },
      { key: "unit", label: "Unit", value: row => strVal(row, "unit") },
      { key: "observed", label: "Observed", value: row => row.observed_at?.slice(0, 10) ?? strVal(row, "vintage_date") },
    ];
  }
  if (module === "cot") {
    return [
      { key: "title", label: "Contract", value: row => row.title },
      { key: "period", label: "Report", value: row => strVal(row, "period_label") ?? row.observed_at?.slice(0, 10) },
      { key: "value", label: "Net", numeric: true, value: row => numVal(row, "value"), render: row => formatNumber(numVal(row, "value"), 0) },
      { key: "change", label: "WoW Δ", numeric: true, value: row => numVal(row, "change_from_previous"), render: row => formatNumber(numVal(row, "change_from_previous"), 0) },
      { key: "pctl", label: "52w Pctl", numeric: true, value: row => numVal(row, "percentile_52w"), render: row => numVal(row, "percentile_52w") != null ? `${formatNumber(numVal(row, "percentile_52w"), 1)}%` : "—" },
    ];
  }
  if (module === "prediction-markets") {
    return [
      { key: "title", label: "Market", value: row => row.title },
      {
        key: "quote",
        label: "Implied Quote",
        value: row => (row.outcomes ?? []).map((o, i) => `${o}: ${formatNumber((row.outcome_prices?.[i] ?? null) !== null ? Number(row.outcome_prices?.[i]) * 100 : null, 1)}%`).join(" · "),
      },
      { key: "liquidity", label: "Liquidity ($)", numeric: true, value: row => row.liquidity_usd ?? null, render: row => formatNumber(row.liquidity_usd, 0) },
      { key: "spread", label: "Bid / Ask", value: row => row.best_bid != null || row.best_ask != null ? `${formatNumber(row.best_bid, 3)} / ${formatNumber(row.best_ask, 3)}` : "—" },
      { key: "quality", label: "Status", value: row => row.quality_status },
    ];
  }
  if (module === "defi") {
    return [
      { key: "title", label: "Protocol", value: row => row.title },
      { key: "category", label: "Category", value: row => strVal(row, "category") },
      { key: "tvl", label: "TVL ($)", numeric: true, value: row => numVal(row, "tvl_usd"), render: row => formatNumber(numVal(row, "tvl_usd"), 0) },
      { key: "chg", label: "1d Δ%", numeric: true, value: row => numVal(row, "change_1d_pct"), render: row => formatNumber(numVal(row, "change_1d_pct"), 2) },
      { key: "chains", label: "Chains", value: row => strVal(row, "chains") },
    ];
  }
  if (module === "defi-fees") {
    return [
      { key: "title", label: "Protocol", value: row => row.title },
      { key: "f24", label: "24h Fees ($)", numeric: true, value: row => numVal(row, "fees_24h_usd"), render: row => formatNumber(numVal(row, "fees_24h_usd"), 0) },
      { key: "f7d", label: "7d Fees ($)", numeric: true, value: row => numVal(row, "fees_7d_usd"), render: row => formatNumber(numVal(row, "fees_7d_usd"), 0) },
      { key: "chains", label: "Chains", value: row => strVal(row, "chains") },
    ];
  }
  if (module === "dex") {
    return [
      { key: "title", label: "DEX", value: row => row.title },
      { key: "v24", label: "24h Vol ($)", numeric: true, value: row => numVal(row, "volume_24h_usd"), render: row => formatNumber(numVal(row, "volume_24h_usd"), 0) },
      { key: "v7d", label: "7d Vol ($)", numeric: true, value: row => numVal(row, "volume_7d_usd"), render: row => formatNumber(numVal(row, "volume_7d_usd"), 0) },
      { key: "chains", label: "Chains", value: row => strVal(row, "chains") },
    ];
  }
  if (module === "stablecoins") {
    return [
      { key: "title", label: "Stablecoin", value: row => row.title },
      { key: "symbol", label: "Symbol", value: row => strVal(row, "symbol") },
      { key: "peg", label: "Peg", value: row => strVal(row, "peg_type") },
      { key: "price", label: "Price ($)", numeric: true, value: row => numVal(row, "price_usd"), render: row => formatNumber(numVal(row, "price_usd"), 4) },
      { key: "supply", label: "Circulating", numeric: true, value: row => numVal(row, "circulating_peg_units"), render: row => formatNumber(numVal(row, "circulating_peg_units"), 0) },
    ];
  }
  if (module === "onchain") {
    return [
      { key: "title", label: "Chain", value: row => strVal(row, "chain") ?? row.title },
      { key: "tvl", label: "TVL ($)", numeric: true, value: row => numVal(row, "tvl_usd") ?? numVal(row, "value"), render: row => formatNumber(numVal(row, "tvl_usd") ?? numVal(row, "value"), 0) },
      { key: "source", label: "Source", value: row => row.source_id },
      { key: "observed", label: "Observed", value: row => row.observed_at?.slice(0, 10) },
    ];
  }
  if (module === "calendar") {
    return [
      { key: "title", label: "Release", value: row => row.title },
      { key: "country", label: "Country", value: row => strVal(row, "country") },
      { key: "actual", label: "Actual", numeric: true, value: row => numVal(row, "actual"), render: row => formatNumber(numVal(row, "actual"), 2) },
      { key: "consensus", label: "Consensus", numeric: true, value: row => numVal(row, "consensus"), render: row => formatNumber(numVal(row, "consensus"), 2) },
      { key: "previous", label: "Previous", numeric: true, value: row => numVal(row, "previous"), render: row => formatNumber(numVal(row, "previous"), 2) },
    ];
  }
  if (module === "currency-strength") {
    return [
      { key: "title", label: "Pair", value: row => `${strVal(row, "base") ?? ""}/${strVal(row, "quote") ?? ""}`.replace(/^\/$/, row.title) },
      { key: "rate", label: "Rate", numeric: true, value: row => numVal(row, "rate"), render: row => formatNumber(numVal(row, "rate"), 4) },
      { key: "chg", label: "Change %", numeric: true, value: row => numVal(row, "change_pct"), render: row => formatNumber(numVal(row, "change_pct"), 2) },
      { key: "period", label: "Window", value: row => strVal(row, "change_period") },
    ];
  }
  return [
    { key: "title", label: "Observation", value: row => row.title },
    { key: "source", label: "Source", value: row => row.source_id },
    { key: "observed", label: "Observed", value: row => row.observed_at },
    { key: "quality", label: "Quality", value: row => row.quality_status },
  ];
}

export function ContextWorkspace({ module }: { module: string }) {
  const spec = specs[module];
  const [result, setResult] = useState<ContextResult | null>(null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<string>("");
  useEffect(() => {
    let active = true;
    if (spec?.endpoint) apiRequest<ContextResult>(spec.endpoint).then((data) => { if (active) setResult(data); })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [spec]);
  if (!spec) return <EmptyState title="Module unavailable" description="No data contract is configured for this module." />;
  const rows = (result?.items ?? []).filter((row) => !spec.filter || spec.filter(row));
  const item = rows.find((row) => row.id === selected) ?? rows[0];
  const columns = columnsForModule(module);
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">RESEARCH / {spec.title.toUpperCase()}</div><h1>{spec.title}</h1><p>{spec.description}</p></div></div>
    {module === "market-regime" && <MacroRegime />}
    {result?.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Demonstration only</div>}
    {spec.endpoint && <Panel title="Source observations" eyebrow={`${result?.source_status ?? "SOURCE STATUS"}`.toUpperCase()}>
      {error ? <EmptyState title="Source unavailable" description={error} /> : !result ? <p role="status">Loading observations…</p> : !rows.length ? <EmptyState title="No observations available" description={`Source status: ${readableName(result.source_status)}. Connect the relevant provider to populate this view.`} /> :
        <TerminalDataTable rows={rows} rowKey={row => row.id} selected={item?.id ?? ""} onSelect={row => setSelected(row.id)} columns={columns} />}
      {item && <div className="trade-detail"><h3 className="subheading">{item.title}</h3><div className="gate-list">
        {[...new Set([...spec.fields, ...Object.keys(item.values ?? {}), "published_at", "ingested_at", "frequency"])].map((field) => <div key={field}><span>{readableName(field)}</span><b>{display(item.values?.[field] ?? item[field as keyof Observation])}</b></div>)}
      </div>{/^https?:\/\//i.test(item.source_url) && <a className="quiet-button" href={item.source_url} target="_blank" rel="noreferrer">Open source ↗</a>}</div>}
    </Panel>}
    <Panel title="Research method" eyebrow="INTERPRETATION"><p className="detail-text">{spec.method}</p>
      {!spec.endpoint && <p className="notice">No provider for this specific view is connected.</p>}
      {module === "seasonality" && <Link href="/backtest-studio" className="quiet-button">Inspect backtest periods →</Link>}
      {module === "defi" && <Link href="/defi-fees" className="quiet-button">Inspect protocol fees →</Link>}
      {(module === "opportunities" || module === "indicators") && <Link href="/decision-lab" className="quiet-button">Open Decision Lab →</Link>}
    </Panel>
  </div>;
}

type AddressResult = {
  chain: string; chain_id: number; address: string; native_balance: string | null;
  native_symbol: string | null; retrieved_at: string; tokens: Array<{
    contract_address?: string; name?: string; symbol?: string; raw_balance?: string;
    normalized_balance?: string | null; decimals?: number | null;
  }>; transfers: Array<{ transaction_hash?: string; timestamp?: string; from_address?: string;
    to_address?: string; symbol?: string; quantity?: string | null; raw_quantity?: string;
    block_number?: number | null; chain_id?: number }>;
};

export function WalletLookup() {
  const [chain, setChain] = useState("ethereum");
  const [address, setAddress] = useState("");
  const [result, setResult] = useState<AddressResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function lookup(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setResult(null);
    try { setResult(await apiRequest<AddressResult>(`/api/v1/onchain/${chain}/${encodeURIComponent(address.trim())}`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Explorer unavailable."); }
    finally { setBusy(false); }
  }
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">ON-CHAIN / READ ONLY</div><h1>Wallet Intelligence</h1><p>Look up public address balances through Blockscout.</p></div></div>
    <Panel title="Address lookup" eyebrow="PUBLIC EXPLORER SNAPSHOT">
      <form className="control-row" onSubmit={lookup}>
        <label>Chain <select value={chain} onChange={event => setChain(event.target.value)}><option value="ethereum">Ethereum · 1</option><option value="base">Base · 8453</option></select></label>
        <label>Address <input required minLength={42} maxLength={42} pattern="0x[0-9a-fA-F]{40}" value={address} onChange={event => setAddress(event.target.value)} placeholder="0x…" /></label>
        <button className="quiet-button" disabled={busy}>{busy ? "Checking…" : "Inspect address"}</button>
      </form>
      <p className="detail-text">The lookup does not identify an owner. Token balances include raw units and a decimal-adjusted display value.</p>
      {error && <EmptyState title="Explorer unavailable" description={error} />}
      {result && <><div className="notice">SNAPSHOT · Retrieved {result.retrieved_at}</div>
        <div className="gate-list"><div><span>Chain</span><b>{result.chain} · {result.chain_id}</b></div><div><span>Native balance</span><b>{result.native_balance ?? "Unknown"} {result.native_symbol ?? ""}</b></div><div><span>Address</span><b>{result.address}</b></div></div>
        <TerminalDataTable rows={result.tokens} rowKey={row => row.contract_address ?? `${row.symbol}-${row.name}`} columns={[
          { key: "token", label: "Token", value: row => row.name ?? row.symbol ?? "Unknown token" },
          { key: "symbol", label: "Symbol", value: row => row.symbol },
          { key: "balance", label: "Display balance", value: row => row.normalized_balance },
          { key: "raw", label: "Raw units", value: row => row.raw_balance },
          { key: "contract", label: "Contract", value: row => row.contract_address },
        ]} />
        <h3 className="subheading">Recent ERC-20 transfers · indexed records</h3>
        <TerminalDataTable rows={result.transfers} rowKey={row => row.transaction_hash ?? `${row.block_number}-${row.raw_quantity}`} columns={[
          { key: "time", label: "Time", value: row => row.timestamp },
          { key: "asset", label: "Asset", value: row => row.symbol },
          { key: "amount", label: "Amount", value: row => row.quantity },
          { key: "from", label: "From", value: row => row.from_address },
          { key: "to", label: "To", value: row => row.to_address },
          { key: "block", label: "Block", value: row => row.block_number },
        ]} />
      </>}
    </Panel>
  </div>;
}

export function EventDetail({ id }: { id: string }) {
  const [item, setItem] = useState<EventItem | null>(null);
  const [mode, setMode] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<{ item: EventItem; data_mode: string }>(`/api/v1/events/${encodeURIComponent(id)}`).then((result) => { if (active) { setItem(result.item); setMode(result.data_mode); } })
      .catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [id]);
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">WORLD PULSE / EVENT</div><h1>{item?.title ?? "Event detail"}</h1></div><Link href="/events" className="quiet-button">Event stream →</Link></div>
    {mode === "synthetic" && <p className="notice">SYNTHETIC EVENT FIXTURE</p>}
    <Panel title="Source evidence" eyebrow="EVENT RECORD">
      {error ? <EmptyState title="Event unavailable" description={error} /> : !item ? <p role="status">Loading event…</p> : <>
        <div className="gate-list">{[["Source", item.source_id], ["Location type", item.location_type], ["Location confidence", item.location_confidence], ["Published", item.published_at], ["Ingested", item.ingested_at], ["Quality", item.quality_status]].map(([key, value]) => <div key={String(key)}><span>{key}</span><b>{value ?? "Unknown"}</b></div>)}</div>
        {item.cluster_sources?.length ? <><h3 className="subheading">Related source reports · {item.publisher_count ?? item.cluster_sources.length} publishers</h3><div className="monitor-events">{item.cluster_sources.map(source => <a key={source.id} href={source.source_url} target="_blank" rel="noreferrer"><span>{source.publisher ?? "Publisher unavailable"}</span><strong>{source.title}</strong><small>{source.published_at ?? source.discovered_at ?? "Timestamp unavailable"}</small></a>)}</div></> : null}
        {item.source_url && /^https?:\/\//i.test(item.source_url) && <a className="quiet-button" href={item.source_url} target="_blank" rel="noreferrer">Open original source ↗</a>}
        {!!item.cluster_sources?.length && <div>
          <h3 className="subheading">Candidate story sources</h3>
          <p className="detail-text">{item.cluster_sources.length} articles · {item.publisher_count ?? 0} identified publishers. Similar headlines do not establish independent corroboration.</p>
          {item.cluster_sources.map(source => <div className="gate-list" key={source.id}>
            <div><span>{source.title}</span><b>{source.publisher ?? "Publisher unknown"}</b></div>
            <p className="detail-text">Published {source.published_at ?? "unknown"} · Discovered {source.discovered_at ?? "unknown"}</p>
            {/^https?:\/\//i.test(source.source_url) && <a className="quiet-button" href={source.source_url} target="_blank" rel="noreferrer">Read source ↗</a>}
          </div>)}
        </div>}
      </>}
    </Panel>
    <Panel title="Exposure graph" eyebrow="TYPED RELATIONSHIPS">
      {item?.relationships?.length ? item.relationships.map((edge, index) => <div className="gate-list" key={index}><div><span>{readableName(edge.relationship_type ?? "relationship")} → {edge.target_id ?? "Unknown"}</span><b>{edge.epistemic_status ?? "Unclassified"}</b></div>
        {edge.rationale && <p className="detail-text">{edge.rationale}</p>}
        {edge.evidence_url && /^https?:\/\//i.test(edge.evidence_url) && <a className="quiet-button" href={edge.evidence_url} target="_blank" rel="noreferrer">Relationship evidence ↗</a>}
        {edge.target_id?.toUpperCase() === "TCS" && <Link href="/assets/tcs" className="quiet-button">Open TCS overview →</Link>}
      </div>) : <p className="detail-text">No source-backed relationships recorded.</p>}
      <p className="detail-text">Relationships and co-movement do not establish causation.</p>
    </Panel>
  </div>;
}
