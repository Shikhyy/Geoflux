from apps.api.geoflux_api.macro_views import labor_inflation_regime


def test_regime_requires_aligned_months():
    context = {"items": [], "data_mode": "synthetic", "source_status": "fixture", "as_of": "test"}
    assert not labor_inflation_regime(context)["available"]


def test_regime_uses_declared_monthly_inputs():
    # Synthetic monthly observations for calculation verification only.
    rows = []
    for month in range(1, 8):
        for series, value in (
            ("UNRATE", 4 + month * 0.1),
            ("CPIAUCSL", 100 + month * month * 0.1),
        ):
            rows.append(
                {
                    "id": f"{series}-{month}",
                    "series_id": series,
                    "value": value,
                    "observed_at": f"2025-{month:02d}-01T00:00:00Z",
                    "source_id": "synthetic",
                }
            )
    context = {"items": rows, "data_mode": "synthetic", "source_status": "fixture", "as_of": "test"}
    result = labor_inflation_regime(context)
    assert result["available"]
    assert result["labor_direction"] == "easing"
    assert result["inflation_direction"] == "accelerating"
    assert len(result["inputs"]) == 14
    context["items"] = rows[2:]
    assert not labor_inflation_regime(context)["available"]
