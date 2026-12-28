"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, SlidersHorizontal } from "lucide-react";
import { DockPanel } from "@/components/dock-panel";
import { defaultLayout, movePanel, parseDockLayout, type DockLayout, type PanelId } from "@/lib/dock-layout";
import { apiRequest, factorLabels, formatNumber, type LatestDecision, type DataStatus, type Strategy } from "@/lib/api";
import { chartGeometry, type MarketBar } from "@/lib/market-chart";
import type { EventItem } from "@/components/world-workspace";

type MarketResponse = { items: MarketBar[]; data_mode: string; source?: string };

export default function DashboardPage() {
  const [market, setMarket] = useState<MarketResponse | null>(null);
  const [decision, setDecision] = useState<LatestDecision | null>(null);
  const [status, setStatus] = useState<DataStatus | null>(null);
  const [strategy, setStrategy] = useState<Strategy | null>(null);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [range, setRange] = useState(60);
  const [cursor, setCursor] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);
  const [layout, setLayout] = useState<DockLayout>(defaultLayout);
  const [editing, setEditing] = useState(false);
  const [focused, setFocused] = useState<PanelId | null>(null);
  useEffect(() => {
    Promise.resolve().then(() => {
      try { setLayout(parseDockLayout(JSON.parse(localStorage.getItem("geoflux-dock-layout") ?? "null"))); } catch { /* Use the default layout. */ }
    });
  }, []);
  function updateLayout(next: DockLayout) {
    setLayout(next);
    localStorage.setItem("geoflux-dock-layout", JSON.stringify(next));
  }
  function move(from: PanelId, to: PanelId) {
    updateLayout({ ...layout, order: movePanel(layout.order, from, to) });
  }
  function panelProps(id: PanelId) {
    return { id, order: layout.order, editing, focused: focused === id, onFocus: () => setFocused(focused === id ? null : id), onMove: move };
  }
  useEffect(() => {
    let active = true;
    apiRequest<MarketResponse>("/api/v1/market/tcs?limit=120").then(v => { if (active) setMarket(v); }).catch(() => { if (active) setFailed(true); });
    apiRequest<LatestDecision>("/api/v1/decision/latest").then(v => { if (active) setDecision(v); }).catch(() => {});
    apiRequest<DataStatus>("/api/v1/data/status").then(v => { if (active) setStatus(v); }).catch(() => {});
    apiRequest<Strategy>("/api/v1/strategy").then(v => { if (active) setStrategy(v); }).catch(() => {});
    apiRequest<{ items: EventItem[] }>("/api/v1/events").then(v => { if (active) setEvents(v.items); }).catch(() => {});
    return () => { active = false; };
  }, []);
  const bars = useMemo(() => (market?.items ?? []).slice(-range), [market, range]);
  const geometry = useMemo(() => chartGeometry(bars), [bars]);
  const maxVolume = Math.max(...bars.map(bar => bar.volume), 1);
  const last = bars.at(-1);
  const inspected = bars[Math.min(cursor ?? bars.length - 1, bars.length - 1)];
  const previous = bars.at(-2);
  const change = last && previous ? last.close - previous.close : null;
  const receipt = decision?.decision;
  const mode = market?.data_mode ?? (failed ? "unavailable" : "loading");
  return <div className="terminal-dashboard">
    <div className="terminal-title"><div><div className="terminal-overline">WORKSPACE / MARKET MONITOR</div><h1>Market monitor</h1></div><div className="monitor-tools"><span className="terminal-badge"><i className="status-dot status-warn" />{mode.replaceAll("_", " ").toUpperCase()}</span>
      <button className="layout-toggle" aria-pressed={editing} onClick={() => { setEditing(!editing); setFocused(null); }}><SlidersHorizontal size={14}/> Layout</button></div></div>
    {editing && <div className="layout-tools"><span>Drag panel grips to reorder. Adjust the column split.</span>
      <label>Left column <input type="range" min="40" max="75" value={layout.split} onChange={event => updateLayout({ ...layout, split: Number(event.target.value) })}/><b>{layout.split}%</b></label>
      <button onClick={() => updateLayout({ ...defaultLayout, order: [...defaultLayout.order] })}>Reset layout</button></div>}
    <div className="monitor-grid" data-focused={focused ?? undefined} style={{ "--dock-split": `${layout.split}%` } as React.CSSProperties}>
      {editing && !focused && <div className="dock-splitter" role="slider" tabIndex={0} aria-label="Column split" aria-valuemin={40} aria-valuemax={75} aria-valuenow={layout.split}
        onPointerDown={event => event.currentTarget.setPointerCapture(event.pointerId)}
        onPointerMove={event => {
          if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
          const rect = event.currentTarget.parentElement?.getBoundingClientRect();
          if (rect) updateLayout({ ...layout, split: Math.min(75, Math.max(40, Math.round((event.clientX - rect.left) / rect.width * 100))) });
        }}
        onKeyDown={event => {
          if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
            event.preventDefault(); updateLayout({ ...layout, split: Math.min(75, Math.max(40, layout.split + (event.key === "ArrowRight" ? 1 : -1))) });
          }
        }} /> }
      <DockPanel {...panelProps("price")}>
        <div className="terminal-panel-head"><div><span className="terminal-overline">NSE · CASH EQUITY</span><h2>TCS <small>Tata Consultancy Services</small></h2></div><Link href="/chart-studio" className="panel-link" aria-label="Open Chart Studio"><ArrowUpRight size={17}/></Link></div>
        <div className="price-summary"><strong>{last ? `₹${formatNumber(last.close)}` : "—"}</strong><span className={change !== null && change < 0 ? "negative" : "positive"}>{change === null ? "No prior close" : `${change >= 0 ? "+" : ""}${formatNumber(change)} vs prior close`}</span><div className="range-picker" aria-label="Chart range">{[20, 60, 120].map(n => <button key={n} aria-pressed={range === n} onClick={() => setRange(n)}>{n}D</button>)}</div></div>
        {geometry ? <div className="price-chart" tabIndex={0} role="group" aria-label="TCS daily chart. Use left and right arrows to inspect sessions."
          onKeyDown={event => {
            if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
              event.preventDefault(); setCursor(i => Math.max(0, Math.min(bars.length - 1, (i ?? bars.length - 1) + (event.key === "ArrowLeft" ? -1 : 1))));
            }
          }} onBlur={() => setCursor(null)}>
          <div className="chart-readout"><span>{inspected?.date.slice(0,10)}</span>{inspected && ([["O", inspected.open], ["H", inspected.high], ["L", inspected.low], ["C", inspected.close], ["V", inspected.volume]] as const).map(([label, value]) => <span key={label}>{label} <b>{formatNumber(value, label === "V" ? 0 : 2)}</b></span>)}</div>
          <div className="chart-plot"><svg viewBox="0 0 760 220" preserveAspectRatio="none" aria-hidden="true"
            onPointerMove={event => {
              const rect = event.currentTarget.getBoundingClientRect();
              setCursor(Math.max(0, Math.min(bars.length - 1, Math.floor((event.clientX - rect.left) / rect.width * bars.length))));
            }} onPointerLeave={() => setCursor(null)}>
            {[0, 1, 2, 3, 4].map(i => <line key={i} x1="0" x2="760" y1={i * 43} y2={i * 43} stroke="#303638" strokeWidth="1" vectorEffect="non-scaling-stroke"/>)}
            {bars.map((bar, i) => {
              const step = 760 / bars.length;
              const x = step * (i + .5);
              const y = (value: number) => 172 - (value - geometry.low) / (geometry.high - geometry.low) * 172;
              const color = bar.close >= bar.open ? "#82ad8f" : "#c87970";
              const volumeHeight = 32 * bar.volume / maxVolume;
              return <g key={bar.date} stroke={color} fill={color}>
                <line x1={x} x2={x} y1={y(bar.high)} y2={y(bar.low)} strokeWidth="1" vectorEffect="non-scaling-stroke" />
                <rect x={x - step * .29} y={Math.min(y(bar.open), y(bar.close))} width={step * .58} height={Math.max(1, Math.abs(y(bar.open) - y(bar.close)))} stroke="none" />
                <rect x={x - step * .29} y={216 - volumeHeight} width={step * .58} height={volumeHeight} opacity=".45" stroke="none" />
              </g>;
            })}
            {cursor !== null && cursor < bars.length && <line x1={(cursor + .5) * 760 / bars.length} x2={(cursor + .5) * 760 / bars.length} y1="0" y2="220" stroke="#c5b189" strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />}
          </svg><div className="chart-axis">{[0,1,2,3,4].map(i => <span key={i}>{formatNumber(geometry.high - (geometry.high - geometry.low) * i / 4, 0)}</span>)}</div></div>
          <div className="chart-dates"><span>{bars[0]?.date.slice(0,10)}</span><span>{bars[Math.floor(bars.length / 2)]?.date.slice(0,10)}</span><span>{last?.date.slice(0,10)}</span></div>
        </div> : <div className="chart-empty">{failed ? "API unavailable. Start the local data service." : market ? "No validated daily observations available." : "Loading daily observations…"}</div>}
        <div className="terminal-panel-foot"><span>DAILY OHLC · {mode === "synthetic" ? "SYNTHETIC FIXTURE" : market?.source ?? "SOURCE UNAVAILABLE"}</span><span>{last?.date.slice(0,10) ?? "NO SESSION"}</span></div>
      </DockPanel>
      <DockPanel {...panelProps("decision")}>
        <div className="terminal-panel-head"><div><span className="terminal-overline">STRATEGY / TCS</span><h2>Decision monitor</h2></div><Link href="/decision-lab" className="panel-link" aria-label="Open Decision Lab"><ArrowUpRight size={17}/></Link></div>
        <div className="decision-readout"><span>LATEST EVALUATED CLOSE</span><strong>{receipt?.action ?? "Unavailable"}</strong><small>{receipt ? `${receipt.date} · ${decision?.split ?? "saved run"} · Score ${formatNumber(receipt.score, 3)}` : "Validated decision required"}</small></div>
        <div className="factor-rows">{Object.entries(factorLabels).map(([key, label], i) => <div key={key}><span>{String(i+1).padStart(2,"0")}</span><label>{label}</label><b>{formatNumber(receipt?.factors[key], 3)}</b></div>)}</div>
        {strategy && <div className="risk-limits"><div className="terminal-overline">FROZEN RISK LIMITS · V{strategy.strategy.version}</div>
          {[["Planned trade risk", "planned_risk_per_trade"], ["Drawdown halt", "max_portfolio_drawdown"], ["Monthly target", "monthly_net_profit_target"]].map(([label, key]) => {
            const value = strategy.risk[key];
            return <div key={key}><span>{label}</span><b>{typeof value === "number" ? `${formatNumber(value * 100, 1)}%` : "—"}</b></div>;
          })}
        </div>}
        <div className="terminal-panel-foot"><span>20% EACH · SIMULATION</span><Link href="/decision-lab">Inspect receipt →</Link></div>
      </DockPanel>
      <DockPanel {...panelProps("observations")}>
        <div className="terminal-panel-head"><div><span className="terminal-overline">SESSION DATA</span><h2>Recent observations</h2></div><Link href="/assets/tcs" className="panel-link" aria-label="Open observations"><ArrowUpRight size={17}/></Link></div>
        <div className="table-scroll"><table className="terminal-table monitor-table"><thead><tr>{["Session","Open","High","Low","Close","Volume"].map(x => <th key={x}>{x}</th>)}</tr></thead>
          <tbody>{[...(market?.items ?? [])].reverse().slice(0, 6).map(row => <tr key={row.date}><td>{row.date.slice(0,10)}</td>{[row.open,row.high,row.low,row.close,row.volume].map((v,i) => <td key={i}>{formatNumber(v, i === 4 ? 0 : 2)}</td>)}</tr>)}</tbody>
        </table>{!market?.items.length && <p className="detail-text">No validated observations available.</p>}</div>
      </DockPanel>
      <DockPanel {...panelProps("events")}>
        <div className="terminal-panel-head"><div><span className="terminal-overline">CONTEXT / SOURCES</span><h2>Event monitor</h2></div><Link href="/events" className="panel-link" aria-label="Open event monitor"><ArrowUpRight size={17}/></Link></div>
        <div className="monitor-events">{events.length ? events.slice(0,4).map(event => <Link href={`/events/${encodeURIComponent(event.id)}`} key={event.id}><span>{event.event_type ?? "Event"}</span><strong>{event.title}</strong><small>{event.published_at ?? "Publication time unknown"}</small></Link>) : <p className="detail-text">No event observations available.</p>}</div>
      </DockPanel>
    </div>
    <div className="monitor-status"><span>DATA SOURCE <b>{status?.message ?? "Checking source status"}</b></span><Link href="/support">Source status →</Link></div>
  </div>;
}
