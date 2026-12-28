"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { CandlestickSeries, HistogramSeries, LineSeries, LineStyle, createChart, type IChartApi, type IPriceLine, type ISeriesApi, type Time } from "lightweight-charts";
import { apiRequest, formatNumber } from "@/lib/api";
import { atr, ema, macd, rsi, sma, type Point } from "@/lib/chart-indicators";
import type { MarketBar } from "@/lib/market-chart";
import { DepthView } from "@/components/depth-view";
import { fibonacciLevels } from "@/lib/chart-drawings";

const studies = [
  ["sma20", "SMA 20", "#e0ad64"], ["sma50", "SMA 50", "#d18e62"],
  ["ema20", "EMA 20", "#71b9be"], ["ema50", "EMA 50", "#a598d2"],
  ["volume", "Volume", "#82ad8f"], ["rsi", "RSI 14", "#a598d2"],
  ["macd", "MACD 12/26/9", "#71b9be"], ["atr", "ATR 20", "#d6a66d"],
] as const;
type Study = typeof studies[number][0];
type Enabled = Record<Study, boolean>;
type DrawingTool = "level" | "trend" | "fib";
type ChartPoint = { time: string; price: number };
type Annotation = { kind: "level"; price: number } | { kind: "trend" | "fib"; start: ChartPoint; end: ChartPoint };
const initialStudies: Enabled = { sma20: true, sma50: false, ema20: false, ema50: false, volume: true, rsi: false, macd: false, atr: false };
const time = (bar: MarketBar) => bar.date.slice(0, 10) as Time;

export function ChartStudio() {
  const [data, setData] = useState<{ items: MarketBar[]; data_mode: string; source?: string } | null>(null);
  const [error, setError] = useState("");
  const [enabled, setEnabled] = useState<Enabled>(initialStudies);
  const [view, setView] = useState<"candles" | "line">("candles");
  const [range, setRange] = useState(120);
  const [drawing, setDrawing] = useState<DrawingTool | null>(null);
  const [awaitingEnd, setAwaitingEnd] = useState(false);
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [levelPrice, setLevelPrice] = useState("");
  const [hover, setHover] = useState<number | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const mainSeries = useRef<ISeriesApi<"Candlestick"> | ISeriesApi<"Line"> | null>(null);
  const priceLines = useRef<IPriceLine[]>([]);
  const drawingRef = useRef<DrawingTool | null>(null);
  const startPoint = useRef<ChartPoint | null>(null);
  const trendSeries = useRef<ISeriesApi<"Line">[]>([]);
  const bars = useMemo(() => data?.items ?? [], [data]);
  const indicators = useMemo(() => {
    const close = bars.map(bar => bar.close);
    return { sma20: sma(close, 20), sma50: sma(close, 50), ema20: ema(close, 20), ema50: ema(close, 50),
      rsi: rsi(close), macd: macd(close), atr: atr(bars) };
  }, [bars]);
  useEffect(() => {
    let active = true;
    apiRequest<NonNullable<typeof data>>("/api/v1/market/tcs?limit=1000")
      .then(result => { if (active) setData(result); }).catch((err: Error) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  useEffect(() => { drawingRef.current = drawing; }, [drawing]);
  function selectTool(tool: DrawingTool) {
    startPoint.current = null; setAwaitingEnd(false);
    const next = drawing === tool ? null : tool;
    drawingRef.current = next; setDrawing(next);
  }
  useEffect(() => {
    if (!container.current || !bars.length) return;
    const instance = createChart(container.current, {
      autoSize: true,
      layout: { background: { color: "#15181a" }, textColor: "#aab1b0", attributionLogo: true },
      grid: { vertLines: { color: "#24292b" }, horzLines: { color: "#282d30" } },
      rightPriceScale: { borderColor: "#343a3c" },
      timeScale: { borderColor: "#343a3c", timeVisible: false },
      crosshair: { vertLine: { color: "#79817f", labelBackgroundColor: "#41484a" }, horzLine: { color: "#79817f", labelBackgroundColor: "#41484a" } },
    });
    chart.current = instance;
    const series = view === "candles"
      ? instance.addSeries(CandlestickSeries, { upColor: "#45b998", downColor: "#db736e", borderVisible: false, wickUpColor: "#45b998", wickDownColor: "#db736e" })
      : instance.addSeries(LineSeries, { color: "#d9ad6d", lineWidth: 2 });
    mainSeries.current = series;
    if (view === "candles") (series as ISeriesApi<"Candlestick">).setData(bars.map(bar => ({ time: time(bar), open: bar.open, high: bar.high, low: bar.low, close: bar.close })));
    else (series as ISeriesApi<"Line">).setData(bars.map(bar => ({ time: time(bar), value: bar.close })));
    function addLine(values: Point[], color: string, pane = 0) {
      const line = instance.addSeries(LineSeries, { color, lineWidth: 2, priceLineVisible: false, lastValueVisible: false }, pane);
      line.setData(values.flatMap((value, index) => value === null ? [] : [{ time: time(bars[index]), value }]));
    }
    for (const [key, , color] of studies.slice(0, 4)) {
      if (enabled[key]) addLine(indicators[key as "sma20" | "sma50" | "ema20" | "ema50"], color);
    }
    let pane = 1;
    if (enabled.volume) {
      const volume = instance.addSeries(HistogramSeries, { priceFormat: { type: "volume" }, priceLineVisible: false, lastValueVisible: false }, pane++);
      volume.setData(bars.map(bar => ({ time: time(bar), value: bar.volume, color: bar.close >= bar.open ? "#34846e" : "#a65351" })));
    }
    if (enabled.rsi) {
      addLine(indicators.rsi, "#a598d2", pane++);
    }
    if (enabled.macd) {
      const histogram = instance.addSeries(HistogramSeries, { priceLineVisible: false, lastValueVisible: false }, pane);
      histogram.setData(indicators.macd.histogram.flatMap((value, index) => value === null ? [] : [{ time: time(bars[index]), value, color: value >= 0 ? "#34846e" : "#a65351" }]));
      addLine(indicators.macd.line, "#71b9be", pane);
      addLine(indicators.macd.signal, "#d9ad6d", pane++);
    }
    if (enabled.atr) addLine(indicators.atr, "#d6a66d", pane++);
    instance.panes().forEach((item, index) => item.setStretchFactor(index === 0 ? 4 : 1));
    instance.subscribeCrosshairMove(param => {
      if (typeof param.time !== "string") { setHover(null); return; }
      const index = bars.findIndex(bar => bar.date.slice(0,10) === param.time);
      setHover(index >= 0 ? index : null);
    });
    instance.subscribeClick(param => {
      const tool = drawingRef.current;
      if (!tool || !param.point || (param.paneIndex !== undefined && param.paneIndex !== 0)) return;
      const price = series.coordinateToPrice(param.point.y);
      if (price !== null && Number.isFinite(price)) {
        if (tool === "level") setAnnotations(previous => [...previous, { kind: "level", price }]);
        else {
          if (typeof param.time !== "string") return;
          const point = { time: param.time, price };
          if (!startPoint.current) { startPoint.current = point; setAwaitingEnd(true); return; }
          if (tool === "trend" && startPoint.current.time === point.time) return;
          const start = startPoint.current;
          setAnnotations(previous => [...previous, { kind: tool, start, end: point }]);
        }
        startPoint.current = null; setAwaitingEnd(false); setDrawing(null); drawingRef.current = null;
      }
    });
    return () => { instance.remove(); chart.current = null; mainSeries.current = null; priceLines.current = []; trendSeries.current = []; };
  }, [bars, enabled, indicators, view]);
  useEffect(() => {
    const series = mainSeries.current;
    const instance = chart.current;
    if (!series || !instance) return;
    priceLines.current.forEach(line => series.removePriceLine(line));
    const levels = annotations.flatMap(item => item.kind === "level" ? [item.price] : item.kind === "fib" ? fibonacciLevels(item.start.price, item.end.price) : []);
    priceLines.current = levels.map(price => series.createPriceLine({ price, color: "#d9ad6d", lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: "Level" }));
    trendSeries.current.forEach(line => instance.removeSeries(line));
    trendSeries.current = annotations.flatMap(item => {
      if (item.kind !== "trend") return [];
      const points = [item.start, item.end].sort((a, b) => a.time.localeCompare(b.time));
      const line = instance.addSeries(LineSeries, { color: "#d9ad6d", lineWidth: 2, priceLineVisible: false, lastValueVisible: false });
      line.setData(points.map(point => ({ time: point.time as Time, value: point.price })));
      return [line];
    });
  }, [annotations, bars, enabled, view]);
  useEffect(() => {
    if (!chart.current || !bars.length) return;
    if (range === 0) chart.current.timeScale().fitContent();
    else chart.current.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars.length - range), to: bars.length + 3 });
  }, [range, bars, enabled, view]);
  const index = hover ?? bars.length - 1;
  const selected = bars[index], latest = bars.at(-1), previous = bars.at(-2);
  const change = latest && previous && previous.close !== 0 ? (latest.close / previous.close - 1) * 100 : null;
  const snapshot: Record<Study, Point> = {
    sma20: indicators.sma20[index] ?? null, sma50: indicators.sma50[index] ?? null,
    ema20: indicators.ema20[index] ?? null, ema50: indicators.ema50[index] ?? null,
    volume: selected?.volume ?? null, rsi: indicators.rsi[index] ?? null,
    macd: indicators.macd.line[index] ?? null, atr: indicators.atr[index] ?? null,
  };
  return <div className="chart-studio">
    <div className="chart-instrument"><div><span className="terminal-overline">NSE / CASH EQUITY</span><h1>TCS <small>Tata Consultancy Services</small></h1></div>
      <strong>{latest ? `₹${formatNumber(latest.close)}` : "—"}</strong>
      <span className={change !== null && change < 0 ? "negative" : "positive"}>{change === null ? "—" : `${change >= 0 ? "+" : ""}${formatNumber(change)}%`}</span>
      <span className="chart-source">{data?.data_mode === "synthetic" ? "SYNTHETIC FIXTURE" : data?.data_mode?.toUpperCase() ?? "SOURCE STATUS"} · {latest?.date.slice(0,10) ?? "NO SESSION"}</span>
    </div>
    <div className="chart-studio-grid">
      <section className="chart-main">
        <div className="chart-toolbar">
          <span className="chart-interval">1D</span>
          <label>Style <select value={view} onChange={event => setView(event.target.value as typeof view)}><option value="candles">Candles</option><option value="line">Line</option></select></label>
          {([['level', 'Horizontal level'], ['trend', 'Trend line'], ['fib', 'Fibonacci']] as const).map(([tool, label]) => <button key={tool} aria-pressed={drawing === tool} onClick={() => selectTool(tool)} disabled={!bars.length}>{label}</button>)}
          <button onClick={() => setAnnotations(old => old.slice(0, -1))} disabled={!annotations.length}>Undo</button>
          <button onClick={() => setAnnotations([])} disabled={!annotations.length}>Clear</button>
        </div>
        <div className="chart-legend"><span>{selected?.date.slice(0,10) ?? "NO SESSION"}</span>
          {selected && [["O", selected.open], ["H", selected.high], ["L", selected.low], ["C", selected.close], ["V", selected.volume]].map(([label, value]) => <span key={label}>{label} <b>{formatNumber(Number(value), label === "V" ? 0 : 2)}</b></span>)}
        </div>
        {drawing && <div className="chart-draw-hint" role="status">{drawing === "level" ? "Click the price chart to place a level." : awaitingEnd ? "Click the second point." : "Click the first point on the price chart."}</div>}
        <div className="chart-canvas" ref={container} aria-label="Interactive daily TCS price chart" />
        {!bars.length && <div className="chart-no-data">{error ? `Source unavailable: ${error}` : data ? "No validated daily observations available." : "Loading daily observations…"}</div>}
        <div className="chart-bottom"><span>Range</span>{[60, 120, 252, 504, 0].map(n => <button key={n} aria-pressed={range === n} onClick={() => setRange(n)}>{n ? `${n}D` : "All"}</button>)}
          <button onClick={() => { setRange(0); chart.current?.timeScale().fitContent(); }}>Fit</button>
          <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charting by TradingView</a>
        </div>
      </section>
      <aside className="chart-side">
        <section><h2>Indicators</h2><p>Display studies on the daily series.</p>
          {studies.map(([key, label, color]) => <label className="study-toggle" key={key}><input type="checkbox" checked={enabled[key]} onChange={event => setEnabled(old => ({ ...old, [key]: event.target.checked }))}/>
            <i style={{ background: color }}/><span>{label}</span><b>{formatNumber(snapshot[key], key === "volume" ? 0 : 2)}</b></label>)}
        </section>
        <section><h2>Session details</h2><div className="chart-facts">
          {[["Open", selected?.open], ["High", selected?.high], ["Low", selected?.low], ["Close", selected?.close], ["Volume", selected?.volume]].map(([label, value]) => <div key={label}><span>{label}</span><b>{formatNumber(value as number | undefined, label === "Volume" ? 0 : 2)}</b></div>)}
        </div>{bars.length > 0 && <label className="session-picker">Inspect session <input type="range" min="0" max={bars.length - 1} value={Math.max(0, index)} onChange={event => setHover(Number(event.target.value))}/><span>{selected?.date.slice(0,10)}</span></label>}</section>
        <section><h2>Price levels</h2><form className="level-form" onSubmit={event => {
          event.preventDefault(); const value = Number(levelPrice);
          if (levelPrice.trim() && Number.isFinite(value) && value > 0) { setAnnotations(old => [...old, { kind: "level", price: value }]); setLevelPrice(""); }
        }}><label>Price (INR)<input type="number" min="0.01" step="0.01" value={levelPrice} onChange={event => setLevelPrice(event.target.value)} required/></label><button type="submit">Add</button></form>
          {annotations.map((item, i) => <div className="chart-facts" key={i}><div><span>{item.kind} {i+1}</span><b>{item.kind === "level" ? formatNumber(item.price) : `${formatNumber(item.start.price)} → ${formatNumber(item.end.price)}`}</b></div></div>)}
        </section>
        <section><h2>Research</h2><p>Chart studies are for inspection and do not change the frozen strategy score.</p><Link href="/decision-lab">Open Decision Lab →</Link></section>
      </aside>
    </div>
    <DepthView />
    <p className="chart-disclaimer">Daily cash-equity observations only · Studies require warm-up history · Source: {data?.data_mode === "synthetic" ? "Synthetic fixture" : data?.source ?? "Unavailable"}</p>
  </div>;
}
