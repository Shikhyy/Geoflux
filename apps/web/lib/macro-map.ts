export type MacroObservation = {
  source_id?: string;
  series_id?: string;
  title?: string;
  value?: number;
  unit?: string;
  observed_at?: string | null;
  period_label?: string;
  dimensions?: Record<string, string>;
};

export type MacroCountryValue = {
  country: string;
  period: string;
  value: number;
  unit: string;
  title: string;
  observedAt: string | null;
};

export const macroIndicators = [
  { id: "NY.GDP.MKTP.KD.ZG", label: "GDP growth", unit: "percent" },
  { id: "FP.CPI.TOTL.ZG", label: "Inflation", unit: "percent" },
  { id: "SL.UEM.TOTL.ZS", label: "Unemployment", unit: "percent" },
] as const;

export const countryIso3ByNumericId: Record<string, string> = {
  "156": "CHN",
  "356": "IND",
  "826": "GBR",
  "840": "USA",
};

export const countryNames: Record<string, string> = {
  CHN: "China",
  GBR: "United Kingdom",
  IND: "India",
  USA: "United States",
};

export function selectLatestMacroCountryValues(
  items: MacroObservation[],
  indicator: string,
): MacroCountryValue[] {
  const latest = new Map<string, MacroCountryValue>();
  for (const item of items) {
    const country = item.dimensions?.country;
    const period = item.period_label;
    if (
      item.source_id !== "worldbank"
      || item.dimensions?.indicator !== indicator
      || !country
      || !period
      || typeof item.value !== "number"
      || !Number.isFinite(item.value)
    ) continue;
    const previous = latest.get(country);
    if (previous && previous.period >= period) continue;
    latest.set(country, {
      country,
      period,
      value: item.value,
      unit: item.unit ?? "",
      title: item.title ?? countryNames[country] ?? country,
      observedAt: item.observed_at ?? null,
    });
  }
  return [...latest.values()].sort((a, b) => a.country.localeCompare(b.country));
}
