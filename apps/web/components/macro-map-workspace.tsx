"use client";

import { useEffect, useMemo, useState } from "react";
import world from "world-atlas/countries-110m.json";
import { feature } from "topojson-client";
import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";
import { apiRequest, formatNumber } from "@/lib/api";
import {
  countryIso3ByNumericId,
  countryNames,
  macroIndicators,
  selectLatestMacroCountryValues,
  type MacroObservation,
} from "@/lib/macro-map";
import { EmptyState, Panel } from "@/components/panel";

type MacroResponse = {
  items: MacroObservation[];
  data_mode: string;
  source_status: string;
  as_of: string;
  provider_status?: Record<string, string>;
  message?: string;
};

type CountryShape = { id: string; name: string; path: string };
const WIDTH = 960;
const HEIGHT = 480;

function project(longitude: number, latitude: number): [number, number] {
  return [((longitude + 180) / 360) * WIDTH, ((90 - latitude) / 180) * HEIGHT];
}

function ringPath(ring: number[][]): string {
  const points = ring.filter((point) => point.length >= 2 && point.every(Number.isFinite));
  if (points.length < 4) return "";
  const segments: string[] = [];
  let open = false;
  let previousLongitude: number | null = null;
  for (const [longitude, latitude] of points) {
    const [x, y] = project(longitude, latitude);
    if (!open || (previousLongitude !== null && Math.abs(longitude - previousLongitude) > 180)) {
      segments.push(`M${x.toFixed(1)},${y.toFixed(1)}`);
      open = true;
    } else {
      segments.push(`L${x.toFixed(1)},${y.toFixed(1)}`);
    }
    previousLongitude = longitude;
  }
  segments.push("Z");
  return segments.join("");
}

function geometryPath(geometry: Polygon | MultiPolygon | null): string {
  if (!geometry) return "";
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  return polygons.flatMap((polygon) => polygon.map((ring) => ringPath(ring as number[][]))).join("");
}

function countryShapes(): CountryShape[] {
  const topology = world as unknown as Parameters<typeof feature>[0] & {
    objects: { countries: Parameters<typeof feature>[1] };
  };
  const countries = feature(topology as never, topology.objects.countries as never) as unknown as FeatureCollection<Polygon | MultiPolygon>;
  return countries.features.flatMap((country) => {
    if (country.id === undefined || !country.geometry) return [];
    const id = String(country.id);
    return [{
      id,
      name: countryNames[countryIso3ByNumericId[id]] ?? "Country",
      path: geometryPath(country.geometry),
    }];
  });
}

function fillFor(value: number | undefined, min: number, max: number): string {
  if (value === undefined) return "#24292b";
  const ratio = max === min ? 0.5 : Math.max(0, Math.min(1, (value - min) / (max - min)));
  const red = Math.round(33 + ratio * 30);
  const green = Math.round(78 + ratio * 90);
  const blue = Math.round(92 + ratio * 90);
  return `rgb(${red} ${green} ${blue})`;
}

export function MacroMapWorkspace() {
  const [response, setResponse] = useState<MacroResponse | null>(null);
  const [error, setError] = useState("");
  const [indicator, setIndicator] = useState<string>(macroIndicators[0].id);
  const [selectedCountry, setSelectedCountry] = useState("");
  useEffect(() => {
    let active = true;
    apiRequest<MacroResponse>("/api/v1/macro")
      .then((result) => { if (active) setResponse(result); })
      .catch((failure: Error) => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, []);

  const shapes = useMemo(() => countryShapes(), []);
  const values = useMemo(
    () => selectLatestMacroCountryValues(response?.items ?? [], indicator),
    [response?.items, indicator],
  );
  const byCountry = useMemo(() => new Map(values.map((item) => [item.country, item])), [values]);
  const extents = values.reduce<[number, number]>((range, item) => [
    Math.min(range[0], item.value), Math.max(range[1], item.value),
  ], [Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY]);
  const selected = values.find((item) => item.country === selectedCountry) ?? null;
  const indicatorLabel = macroIndicators.find((item) => item.id === indicator)?.label ?? indicator;
  const mapIdForIso3 = (iso3: string) => Object.keys(countryIso3ByNumericId).find((id) => countryIso3ByNumericId[id] === iso3);

  return <div className="macro-map-workspace">
    <Panel title="Country macro indicators" eyebrow="WORLD BANK · ANNUAL OBSERVATIONS">
      <div className="control-row">
        <label htmlFor="macro-indicator">Indicator</label>
        <select id="macro-indicator" value={indicator} onChange={(event) => setIndicator(event.target.value)}>
          {macroIndicators.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
        </select>
        <span className="map-source">{response?.source_status ?? (error ? "unavailable" : "loading")} · {response?.provider_status?.worldbank ?? "World Bank"}</span>
      </div>
      <div className="macro-map-frame">
        <svg className="macro-map-svg" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={`World map of latest available ${indicatorLabel} observations`}>
          <rect width={WIDTH} height={HEIGHT} fill="#151a1c" />
          <path d={`M0 ${HEIGHT / 2}H${WIDTH}M${WIDTH / 2} 0V${HEIGHT}`} stroke="#283034" strokeDasharray="3 7" fill="none" />
          {shapes.map((shape) => {
            const country = countryIso3ByNumericId[shape.id];
            const item = country ? byCountry.get(country) : undefined;
            const selectedId = selected ? mapIdForIso3(selected.country) : undefined;
            return <path
              key={shape.id}
              d={shape.path}
              fill={fillFor(item?.value, extents[0], extents[1])}
              stroke={shape.id === selectedId ? "#f2c477" : "#687275"}
              strokeWidth={shape.id === selectedId ? 1.2 : 0.45}
              fillRule="evenodd"
              tabIndex={country ? 0 : undefined}
              role={country ? "button" : undefined}
              aria-label={country ? `${countryNames[country]}, ${item ? `${formatNumber(item.value)} ${item.unit} in ${item.period}` : "no observation"}` : undefined}
              onClick={country ? () => setSelectedCountry(country) : undefined}
              onKeyDown={country ? (event) => { if (event.key === "Enter" || event.key === " ") setSelectedCountry(country); } : undefined}
            ><title>{country ? `${countryNames[country]} · ${item ? `${formatNumber(item.value)} ${item.unit} · ${item.period}` : "No available observation"}` : "Country"}</title></path>;
          })}
        </svg>
        {values.length === 0 && <div className="map-empty-overlay" role="status">
          <strong>{error ? "Macro data unavailable" : "No World Bank observations loaded"}</strong>
          <span>{error || response?.message || "Start the demo with --live-context and check World Bank provider status."}</span>
        </div>}
      </div>
      <div className="macro-map-legend"><span>Lower observed value</span><span className="macro-map-ramp" /><span>Higher observed value</span><span>{values.length} countries</span></div>
      <p className="panel-footnote">Latest annual observation per country · World Bank · retrieved {response?.as_of ?? "time unavailable"}. Color shows magnitude only, not a market forecast.</p>
    </Panel>
    <Panel title={selected ? countryNames[selected.country] : "Country observations"} eyebrow={selected?.period ?? "SELECT A COLORED COUNTRY"}>
      {values.length === 0 ? <EmptyState title="No country observations" description="Enable the World Bank provider with --live-context, or check provider status and network access." /> :
        selected ? <div className="gate-list">
          <div><span>{indicatorLabel}</span><b>{formatNumber(selected.value)} {selected.unit}</b></div>
          <div><span>Period</span><b>{selected.period}</b></div>
          <div><span>Observed</span><b>{selected.observedAt ?? "Date unavailable"}</b></div>
          <div><span>Source</span><b>World Bank</b></div>
        </div> : <div className="macro-country-list">{values.map((item) => <button key={item.country} onClick={() => setSelectedCountry(item.country)}>
          <span>{countryNames[item.country] ?? item.country} · {item.period}</span><b>{formatNumber(item.value)} {item.unit}</b>
        </button>)}</div>}
    </Panel>
  </div>;
}
