import test from "node:test";
import assert from "node:assert/strict";
import { selectLatestMacroCountryValues } from "../lib/macro-map.ts";
import { eventLocationState } from "../lib/event-clusters.ts";

test("macro map selects the latest finite World Bank value per country and indicator", () => {
  const values = selectLatestMacroCountryValues([
    { source_id: "worldbank", series_id: "WB:IND:NY.GDP.MKTP.KD.ZG", value: 6.1, unit: "percent", period_label: "2022", dimensions: { country: "IND", indicator: "NY.GDP.MKTP.KD.ZG" } },
    { source_id: "worldbank", series_id: "WB:IND:NY.GDP.MKTP.KD.ZG", value: 7.2, unit: "percent", period_label: "2023", dimensions: { country: "IND", indicator: "NY.GDP.MKTP.KD.ZG" } },
    { source_id: "worldbank", series_id: "WB:USA:NY.GDP.MKTP.KD.ZG", value: -1, unit: "percent", period_label: "2023", dimensions: { country: "USA", indicator: "NY.GDP.MKTP.KD.ZG" } },
    { source_id: "worldbank", series_id: "WB:CHN:FP.CPI.TOTL.ZG", value: 0.2, unit: "percent", period_label: "2023", dimensions: { country: "CHN", indicator: "FP.CPI.TOTL.ZG" } },
    { source_id: "fred", series_id: "UNRATE", value: 4.1, unit: "percent", period_label: "2023", dimensions: { country: "USA", indicator: "NY.GDP.MKTP.KD.ZG" } },
  ], "NY.GDP.MKTP.KD.ZG");
  assert.deepEqual(values.map(({ country, period, value }) => [country, period, value]), [
    ["IND", "2023", 7.2], ["USA", "2023", -1],
  ]);
});

test("event map distinguishes missing provider data from articles without geocoded locations", () => {
  assert.equal(eventLocationState("not_connected", 0, 0), "provider_not_connected");
  assert.equal(eventLocationState("provider", 3, 0), "articles_without_locations");
  assert.equal(eventLocationState("provider", 3, 2), "locations_available");
});
