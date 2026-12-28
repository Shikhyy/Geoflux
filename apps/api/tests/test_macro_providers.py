from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest

from apps.api.geoflux_api import intelligence
from apps.api.geoflux_api import macro_providers as macro

NOW = datetime(2026, 1, 20, tzinfo=UTC)
INDICATOR = "NY.GDP.MKTP.CD"


def bank_row(year="2024", value=10, country="IND"):
    return {
        "countryiso3code": country,
        "country": {"value": "India"},
        "indicator": {"id": INDICATOR},
        "date": year,
        "value": value,
    }


def test_world_bank_annual_identity_missing_and_pagination(monkeypatch):
    monkeypatch.setattr(macro, "WORLD_BANK_INDICATORS", {INDICATOR: ("GDP", "current USD")})
    calls = []

    def load(url):
        query = parse_qs(urlparse(url).query)
        calls.append(query["page"][0])
        rows = (
            [bank_row()] if query["page"] == ["1"] else [bank_row("2023", 11), bank_row(value=None)]
        )
        return [{"pages": 2}, rows]

    items = macro.fetch_world_bank(NOW, load)
    assert calls == ["1", "2"]
    assert len(items) == 2
    assert items[0].frequency == "annual"
    assert items[0].series_id == f"WB:IND:{INDICATOR}"
    assert items[0].published_at is None
    assert macro.normalize_world_bank([{}, [bank_row(value="NaN")]], INDICATOR, NOW) == []
    assert (
        macro.normalize_world_bank(
            [{}, [{**bank_row(), "indicator": {"id": "wrong"}}]], INDICATOR, NOW
        )
        == []
    )


def cot_row(date, n, contract="088691"):
    return {
        "cftc_contract_market_code": contract,
        "contract_market_name": "Gold",
        "report_date_as_yyyy_mm_dd": date,
        "open_interest_all": "1000",
        "comm_positions_long_all": "200",
        "comm_positions_short_all": "250",
        "noncomm_positions_long_all": str(100 + n),
        "noncomm_positions_short_all": "50",
    }


def test_cot_weekly_net_percentile_and_contract_identity():
    dates = [(NOW - timedelta(weeks=i)).date().isoformat() for i in range(52)]
    rows = [cot_row(date, 52 - i) for i, date in enumerate(dates)]
    rows.append(cot_row(dates[0], 999, "000000"))
    items = macro.normalize_cot(rows, "088691", NOW)
    net = next(item for item in items if item.series_id.endswith("noncommercial_net"))
    assert net.frequency == "weekly" and net.value == 102
    assert net.percentile_52w == 100 and net.change_from_previous == 1
    assert all(item.dimensions["contract"] == "088691" for item in items)
    missing = macro.normalize_cot(rows[1:], "088691", NOW)
    assert all(item.percentile_52w is None for item in missing)


def test_alfred_as_of_date_is_explicit_and_missing_key_fails(monkeypatch):
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    with pytest.raises(ValueError, match="FRED_API_KEY"):
        macro.fetch_fred(NOW, lambda url: {})
    monkeypatch.setenv("FRED_API_KEY", "fixture-key")
    monkeypatch.setenv("FRED_VINTAGE_DATE", "2024-01-15")
    calls = []

    def load(url):
        calls.append(parse_qs(urlparse(url).query))
        return {"observations": [{"date": "2023-12-01", "value": "4.2"}]}

    items = macro.fetch_fred(NOW, load)
    assert len(items) == len(intelligence.FRED_SERIES)
    assert all(q["realtime_start"] == q["realtime_end"] == ["2024-01-15"] for q in calls)
    assert all(item.vintage_date == "2024-01-15" for item in items)
    assert all(item.published_at is None for item in items)


def test_macro_provider_failure_is_independent_and_stale_is_labelled(monkeypatch):
    monkeypatch.setattr(macro, "_provider_cache", {})
    monkeypatch.setattr(
        macro,
        "fetch_world_bank",
        lambda now, load: macro.normalize_world_bank([{}, [bank_row()]], INDICATOR, now),
    )

    def fail(now, load):
        raise OSError("offline")

    monkeypatch.setattr(macro, "fetch_fred", fail)
    result = macro.macro_context(NOW, {"worldbank", "fred"}, lambda url: None)
    assert result["source_status"] == "partial"
    assert result["provider_status"] == {"worldbank": "available", "fred": "unavailable"}
    monkeypatch.setattr(macro, "fetch_world_bank", fail)
    result = macro.macro_context(NOW + timedelta(hours=1), {"worldbank"}, lambda url: None)
    assert result["provider_status"]["worldbank"] == "stale"
    assert result["items"][0]["quality_status"] == "stale"
