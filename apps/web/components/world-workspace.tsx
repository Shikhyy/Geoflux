"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { apiRequest, readableName } from "@/lib/api";
import { EmptyState, Panel } from "@/components/panel";
import { ParticleGlobe } from "@/components/particle-globe";

export type EventItem = {
  id: string;
  title: string;
  summary?: string | null;
  event_type?: string;
  occurrence_at?: string | null;
  published_at?: string | null;
  ingested_at?: string | null;
  source_url?: string | null;
  source_id?: string | null;
  quality_status?: string;
  location_type?: string;
  longitude?: number | null;
  latitude?: number | null;
  location_confidence?: number | null;
  observed_at?: string | null;
  relationships?: Array<{ target_id?: string; target_label?: string; relationship_type?: string; epistemic_status?: string; evidence_url?: string; rationale?: string }>;
  metadata?: Record<string, unknown>;
};
type EventResponse = { items: EventItem[]; data_mode: string; source_status?: string };

export function WorldWorkspace({ compact = false }: { compact?: boolean }) {
  const [items, setItems] = useState<EventItem[]>([]);
  const [mode, setMode] = useState("loading");
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [category, setCategory] = useState("all");
  const [range, setRange] = useState("all");
  const [cutoff, setCutoff] = useState<number | null>(null);
  const [location, setLocation] = useState("all");
  useEffect(() => {
    let active = true;
    apiRequest<EventResponse>("/api/v1/events").then((result) => {
      if (active) { setItems(result.items); setMode(result.data_mode); }
    }).catch((err: Error) => { if (active) { setError(err.message); setMode("unavailable"); } });
    return () => { active = false; };
  }, []);
  const categories = useMemo(() => [...new Set(items.map((item) => item.event_type).filter((value): value is string => !!value))].sort(), [items]);
  const filtered = useMemo(() => items.filter((item) => {
    if (category !== "all" && item.event_type !== category) return false;
    if (location !== "all" && item.location_type !== location) return false;
    if (cutoff !== null) {
      const published = Date.parse(item.published_at ?? "");
      if (!Number.isFinite(published) || published < cutoff) return false;
    }
    return true;
  }), [items, category, location, cutoff]);
  const selected = filtered.find((item) => item.id === selectedId);
  const dots = filtered.flatMap((item) => typeof item.longitude === "number" && typeof item.latitude === "number"
    ? [{ id: item.id, longitude: item.longitude, latitude: item.latitude }] : []);
  const visible = compact ? filtered.slice(0, 6) : filtered;
  return <>
    {mode === "synthetic" && <div className="notice">SYNTHETIC EVENT FIXTURES · Demonstration only</div>}
    <Panel title="World Pulse" eyebrow="MACRO MAP / GLOBAL EVENTS" className={compact ? "world-panel" : ""}>
      {!compact && <div className="control-row">
        <label>Category <select value={category} onChange={(event) => setCategory(event.target.value)}><option value="all">All categories</option>{categories.map((value) => <option key={value} value={value}>{readableName(value)}</option>)}</select></label>
        <label>Published <select value={range} onChange={(event) => { const value = event.target.value; setRange(value); setCutoff(value === "all" ? null : Date.now() - Number(value) * 86400000); }}><option value="all">All time</option><option value="1">Last 24h</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select></label>
        <label>Location type <select value={location} onChange={(event) => setLocation(event.target.value)}><option value="all">All locations</option><option value="event_location">Event location</option><option value="mentioned_location">Mentioned location</option><option value="source_location">Publisher location</option><option value="affected_region">Affected region</option></select></label>
      </div>}
      <div className="world-layout">
        <div className="globe-wrap"><ParticleGlobe events={dots} selectedId={selectedId} onSelect={setSelectedId} /><div className="globe-overlay-label">WORLD PULSE · GEOGRAPHIC LAND MASK</div></div>
        <div className="event-rail"><div className="rail-heading"><span>GLOBAL EVENT STREAM</span><span>{filtered.length} EVENTS</span></div>
          {mode === "loading" ? <p role="status">Loading events…</p> : !visible.length ? <EmptyState title="No events available" description={error || "Connect an authorized event source or adjust the filters."} /> :
            visible.map((item) => <button key={item.id} className={`event-row ${selectedId === item.id ? "selected" : ""}`} onClick={() => setSelectedId(item.id)}><strong>{item.title}</strong><small>{item.event_type ?? "Event"} · {item.published_at ?? "Publication time unknown"}</small></button>)}
        </div>
      </div>
      <div className="panel-footnote">GEOGRAPHY: NATURAL EARTH · SELECT A LIST ITEM TO INSPECT ITS LOCATION AND SOURCE</div>
      {compact && <Link href="/macro-map" className="quiet-button">Open World Pulse →</Link>}
    </Panel>
    {selected && <Panel title={selected.title} eyebrow="EVENT INSPECTOR">
      <p className="detail-text">{selected.summary ?? "No summary supplied."}</p>
      <div className="gate-list">{[
        ["Location type", selected.location_type], ["Location confidence", selected.location_confidence],
        ["Occurred", selected.occurrence_at], ["Published", selected.published_at], ["Ingested", selected.ingested_at],
        ["Source", selected.source_id], ["Quality", selected.quality_status],
      ].map(([label, value]) => <div key={String(label)}><span>{label}</span><b>{value ?? "Unknown"}</b></div>)}</div>
      {!!selected.relationships?.length && <div className="gate-list">{selected.relationships.map((edge, index) => <div key={index}><span>{readableName(edge.relationship_type ?? "Relationship")} → {edge.target_id ?? "Unknown"}</span><b>{edge.epistemic_status ?? "Unclassified"}</b></div>)}</div>}
      {!!selected.relationships?.length && <p className="detail-text">Exposure relationships are research context and do not establish causation.</p>}
      <Link className="quiet-button" href={`/events/${encodeURIComponent(selected.id)}`}>Open event workspace →</Link>
      {selected.source_url && /^https?:\/\//i.test(selected.source_url) && <a className="quiet-button" href={selected.source_url} target="_blank" rel="noreferrer">Open source ↗</a>}
    </Panel>}
  </>;
}
