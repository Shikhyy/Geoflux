from __future__ import annotations

import pytest
from geoflux_engine.costs import apply_slippage, calculate_trade_cost


def test_buy_and_sell_costs_apply_expected_components(cost_rates):
    buy = calculate_trade_cost(100_000, "buy", cost_rates)
    sell = calculate_trade_cost(100_000, "sell", cost_rates)
    assert buy.stamp_duty > 0
    assert buy.dp_charge == 0
    assert sell.dp_charge == cost_rates["dp_charge_per_sell_order_inr"]
    assert buy.total > 0
    assert sell.total > 0


def test_slippage_is_adverse_on_each_side(cost_rates):
    assert apply_slippage(100.0, "buy", cost_rates) > 100.0
    assert apply_slippage(100.0, "sell", cost_rates) < 100.0


def test_invalid_side_rejected(cost_rates):
    with pytest.raises(ValueError):
        calculate_trade_cost(100.0, "short", cost_rates)


def test_effective_schedule_selects_session_rate(cost_rates):
    from geoflux_engine.costs import load_cost_schedule, rates_on_date

    schedule = load_cost_schedule(
        {
            "schedule": [
                {
                    "effective_from": "2020-01-01",
                    "source": "test",
                    "retrieved_at_utc": "2020-01-01T00:00:00Z",
                    "rates": cost_rates,
                },
                {
                    "effective_from": "2022-01-01",
                    "source": "test",
                    "retrieved_at_utc": "2022-01-01T00:00:00Z",
                    "rates": {**cost_rates, "slippage_bps_per_side": 20},
                },
            ]
        }
    )
    assert rates_on_date("2021-12-31", cost_rates, schedule)["slippage_bps_per_side"] == 5
    assert rates_on_date("2022-01-01", cost_rates, schedule)["slippage_bps_per_side"] == 20
    with pytest.raises(ValueError, match="No cost schedule"):
        rates_on_date("2019-12-31", cost_rates, schedule)


def test_nonfinite_cost_rejected(cost_rates):
    from geoflux_engine.costs import load_cost_config

    with pytest.raises(ValueError, match="finite"):
        load_cost_config({**cost_rates, "gst_rate": float("nan")})


def test_ipft_and_fixed_dp_are_reconciled(cost_rates):
    rates = {**cost_rates, "ipft_rate": 0.000001, "dp_charge_per_sell_order_inr": 15.34}
    small = calculate_trade_cost(1000, "sell", rates)
    large = calculate_trade_cost(10000, "sell", rates)
    assert small.dp_charge == large.dp_charge == 15.34
    assert small.ipft == pytest.approx(0.001)
    assert small.total == pytest.approx(sum(v for k, v in small.to_dict().items() if k != "total"))


def test_reference_coverage_is_bounded():
    from pathlib import Path

    import yaml
    from geoflux_engine.costs import require_reference_coverage

    config = yaml.safe_load(Path("config/costs_reference_2020.yaml").read_text())
    require_reference_coverage(config, "2020-07-01", "2026-12-28")
    with pytest.raises(ValueError, match="No cost schedule"):
        require_reference_coverage(config, "2020-06-30", "2025-01-01")
    with pytest.raises(ValueError, match="does not cover"):
        require_reference_coverage(config, "2025-01-01", "2026-12-29")


def test_adjusted_share_basis_blocks_later_split(tmp_path):
    from geoflux_research.service import require_executable_share_basis

    (tmp_path / "prices.csv").write_text("date\n2020-01-01\n2021-01-01\n2022-01-01\n")
    (tmp_path / "corporate_actions.csv").write_text(
        "ex_date,action_type,ratio,source_ref\n2022-01-01,bonus,2,synthetic\n"
    )
    with pytest.raises(ValueError, match="tradable shares"):
        require_executable_share_basis(tmp_path, "2021-01-01", None, 1)
    require_executable_share_basis(tmp_path, "2022-01-01", None, 1)
