"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, formatNumber, readableName } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";
import { MacroRegime } from "@/components/macro-regime";
import type { EventItem } from "@/components/world-workspace";

type Observation = {
  id: string; title: string; source_id: string; source_url: string;
  observed_at?: string | null; published_at?: string | null; ingested_at?: string;
  quality_status?: string; frequency?: string; unit?: string; value?: number;
  series_id?: string; protocol?: string; metric?: string; chain_id?: number | null; block_number?: number | null;
  vintage_date?: string | null; outcomes?: string[]; outcome_prices?: Array<number | null>;
  values?: Record<string, unknown>;
  liquidity_usd?: number | null; best_bid?: number | null; best_ask?: number | null; resolution_criteria?: string | null;
};
type ContextResult = { items: Observation[]; data_mode: string; source_status: string; as_of?: string };
type Spec = { title: string; endpoint?: string; filter?: (row: Observation) => boolean; description: string; fields: string[]; method: string };
const macro = "/api/v1/macro", chain = "/api/v1/onchain";
const specs: Record<string, Spec> = {
  "macro-drivers": { title: "Macro Drivers", endpoint: macro, description: "Growth, inflation and policy observations.", fields: ["series_id", "value", "unit", "vintage_date"], method: "Compare like-for-like series and vintages. A change in a series does not establish an asset response." },
  "market-regime": { title: "Market Regime", endpoint: macro, description: "Inspect the observations available for regime research.", fields: ["series_id", "value", "unit"], method: "The descriptive US regime compares monthly unemployment and CPI observations. Revisions can change the result." },
  recaps: { title: "Recaps", endpoint: "/api/v1/events", description: "Recent source discoveries for a research recap.", method: "Discovery timestamps indicate when the source was found. Review the original article before treating it as a confirmed event.", fields: [] },
  calendar: { endpoint: "/api/v1/library/calendar", title: "Calendar", description: "Scheduled releases and their published values.", fields: [], method: "A release surprise requires comparable actual and consensus values, a release time and matching units. A release-calendar feed is required." },
  indicators: { title: "Indicators", endpoint: macro, description: "Source-defined macro series and units.", fields: ["series_id", "value", "unit", "vintage_date"], method: "The Decision Lab uses five frozen daily factors. Its formulas and weights are available in the versioned strategy configuration." },
  correlations: { title: "Correlations", description: "Compare time-aligned market series.", fields: [], method: "Pearson correlation measures linear co-movement over a stated window. A synchronized series and minimum sample count are required." },
  "currency-strength": { endpoint: "/api/v1/library/currency", title: "Currency Strength", description: "Compare currencies against a defined basket.", fields: [], method: "A common base currency and aligned observation dates are needed to compare returns." },
  cot: { endpoint: "/api/v1/library/cot", title: "COT Positioning", description: "Weekly futures positioning by participant category.", fields: [], method: "Use report dates and contract definitions. Net positioning is long contracts minus short contracts for the selected category." },
  rates: { title: "Interest Rates", endpoint: macro, filter: (row) => row.series_id === "DFF", description: "Policy and market-rate observations.", fields: ["series_id", "value", "unit"], method: "The effective federal funds rate is an overnight US rate. It is distinct from an Indian policy rate or bond yield." },
  bonds: { endpoint: "/api/v1/library/bonds", title: "Bonds", description: "Yield curves and fixed-income context.", fields: [], method: "Compare yields with matching maturity and currency. A spread is the difference between the two yields." },
  seasonality: { title: "Seasonality", description: "Calendar-period analysis of the simulated strategy.", fields: [], method: "Inspect monthly and annual returns in a saved backtest. Small samples and repeated comparisons can create misleading patterns." },
  research: { endpoint: "/api/v1/library/bank_research", title: "Bank Research", description: "Public or authorized research publications.", fields: [], method: "Research records need a publication date, original source, author and access rights. No research corpus is connected." },
  "prediction-markets": { title: "Prediction Markets", endpoint: "/api/v1/prediction-markets", description: "Read-only market quotes and resolution terms.", fields: ["outcomes", "outcome_prices", "liquidity_usd", "best_bid", "best_ask", "resolution_criteria"], method: "Outcome prices are market quotes. Liquidity, bid/ask spreads and resolution rules affect interpretation." },
  onchain: { endpoint: "/api/v1/library/chain", title: "Chain Overview", description: "Chain-level observations with provenance.", fields: [], method: "Chain overview requires chain identity, block height and observation time. Protocol TVL alone does not establish chain activity." },
  flows: { endpoint: "/api/v1/library/flows", title: "Capital Flows", description: "Public transfers between labelled entities.", fields: [], method: "A transfer does not establish trading intent. Flow analysis requires transaction references and label provenance." },
  wallets: { endpoint: "/api/v1/library/wallet", title: "Wallet Intelligence", description: "Public address observations.", fields: [], method: "Inspect public balances and transfers with chain and block references. Address labels require independent evidence." },
  stablecoins: { endpoint: "/api/v1/library/stablecoins", title: "Stablecoins", description: "Supply and peg observations.", fields: [], method: "Separate native issuance from bridged representations to avoid double counting." },
  defi: { title: "DeFi Protocols", endpoint: chain, description: "Protocol metrics from connected sources.", fields: ["protocol", "metric", "value", "unit", "chain_id", "block_number"], method: "TVL is a provider-defined measure of assets locked in a protocol. Values can change with prices and coverage." },
  dex: { endpoint: "/api/v1/library/dex", title: "DEX Liquidity", description: "Pool liquidity and trading observations.", fields: [], method: "A pool observation needs chain, token pair, fee tier and block. Depth estimates depend on trade size." },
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
  const item = rows.find((row) => row.id === selected);
  return <div className="module-page">
    <div className="page-heading"><div><div className="eyebrow">RESEARCH / {spec.title.toUpperCase()}</div><h1>{spec.title}</h1><p>{spec.description}</p></div></div>
    {module === "market-regime" && <MacroRegime />}
    {result?.data_mode === "synthetic" && <div className="notice">SYNTHETIC FIXTURE · Demonstration only</div>}
    {spec.endpoint && <Panel title="Source observations" eyebrow={`${result?.source_status ?? "SOURCE STATUS"}`.toUpperCase()}>
      {error ? <EmptyState title="Source unavailable" description={error} /> : !result ? <p role="status">Loading observations…</p> : !rows.length ? <EmptyState title="No observations available" description={`Source status: ${readableName(result.source_status)}. Connect the relevant provider to populate this view.`} /> :
        <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Observation</th><th>Source</th><th>Observed</th><th>Quality</th></tr></thead><tbody>
          {rows.map((row) => <tr key={row.id}><td><button className="table-button" onClick={() => setSelected(row.id)}>{row.title}</button></td><td>{row.source_id}</td><td>{row.observed_at ?? "Unknown"}</td><td>{row.quality_status ?? "Unknown"}</td></tr>)}
        </tbody></table></div>}
      {item && <div className="trade-detail"><h3 className="subheading">{item.title}</h3><div className="gate-list">
        {[...spec.fields, "published_at", "ingested_at", "frequency"].map((field) => <div key={field}><span>{readableName(field)}</span><b>{display(item[field as keyof Observation])}</b></div>)}
      </div>{item.values && <div className="gate-list">{Object.entries(item.values).map(([key, value]) => <div key={key}><span>{readableName(key)}</span><b>{display(value)}</b></div>)}</div>}{/^https?:\/\//i.test(item.source_url) && <a className="quiet-button" href={item.source_url} target="_blank" rel="noreferrer">Open source ↗</a>}</div>}
    </Panel>}
    <Panel title="Research method" eyebrow="INTERPRETATION"><p className="detail-text">{spec.method}</p>
      {!spec.endpoint && <p className="notice">No provider for this specific view is connected.</p>}
      {module === "seasonality" && <Link href="/backtest-studio" className="quiet-button">Inspect backtest periods →</Link>}
      {(module === "opportunities" || module === "indicators") && <Link href="/decision-lab" className="quiet-button">Open Decision Lab →</Link>}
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
        {item.source_url && /^https?:\/\//i.test(item.source_url) && <a className="quiet-button" href={item.source_url} target="_blank" rel="noreferrer">Open original source ↗</a>}
      </>}
    </Panel>
    <Panel title="Exposure graph" eyebrow="TYPED RELATIONSHIPS">
      {item?.relationships?.length ? item.relationships.map((edge, index) => <div className="gate-list" key={index}><div><span>{readableName(edge.relationship_type ?? "relationship")} → {edge.target_id ?? "Unknown"}</span><b>{edge.epistemic_status ?? "Unclassified"}</b></div>
        {edge.target_id?.toUpperCase() === "TCS" && <Link href="/assets/tcs" className="quiet-button">Open TCS overview →</Link>}
      </div>) : <p className="detail-text">No source-backed relationships recorded.</p>}
      <p className="detail-text">Relationships and co-movement do not establish causation.</p>
    </Panel>
  </div>;
}
