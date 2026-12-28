from __future__ import annotations

import numpy as np
from geoflux_engine.factors import FACTOR_COLUMNS, calculate_factors


def test_factor_values_are_bounded(demo_data, strategy_config):
    factors = calculate_factors(demo_data, strategy_config)
    for name in FACTOR_COLUMNS:
        valid = factors[name].dropna()
        assert ((valid >= -1.0) & (valid <= 1.0)).all()


def test_future_rows_do_not_change_past_factor_values(demo_data, strategy_config):
    full = calculate_factors(demo_data, strategy_config)
    cut = len(demo_data) - 10
    shortened = calculate_factors(demo_data.iloc[:cut].copy(), strategy_config)
    compare_cols = FACTOR_COLUMNS + ["score"]
    for column in compare_cols:
        a = full.loc[: cut - 1, column].to_numpy(dtype=float)
        b = shortened[column].to_numpy(dtype=float)
        np.testing.assert_allclose(a, b, equal_nan=True, rtol=1e-10, atol=1e-10)


def test_weights_must_sum_to_one(demo_data, strategy_config):
    strategy_config["factors"]["weights"]["structural_trend"] = 0.1
    try:
        calculate_factors(demo_data, strategy_config)
    except ValueError as exc:
        assert "sum to 1.0" in str(exc)
    else:
        raise AssertionError("Expected invalid factor weights to raise")


def test_flat_prices_and_zero_range_are_defined(demo_data, strategy_config):
    data = demo_data.copy()
    data[["open", "high", "low", "close"]] = 100.0
    factors = calculate_factors(data, strategy_config)
    assert factors.iloc[-1]["short_term_momentum"] == 0
    assert factors.iloc[-1]["gap_weighted_close_pressure"] == 0
    assert factors.iloc[-1]["factors_valid"]
