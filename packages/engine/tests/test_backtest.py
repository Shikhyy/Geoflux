from __future__ import annotations

import geoflux_engine.backtest as backtest_module
import pandas as pd
from geoflux_engine.backtest import run_backtest


def _fake_factor_frame(data: pd.DataFrame, _config: dict) -> pd.DataFrame:
    frame = data.copy().reset_index(drop=True)
    score_values = [1.0, 1.0, 0.0, 0.0, 0.0, 0.0]
    frame["structural_trend"] = [0.8, 0.8, 0.5, 0.4, 0.3, 0.2][: len(frame)]
    frame["short_term_momentum"] = 0.8
    frame["relative_strength"] = 0.8
    frame["india_vix_regime"] = 0.8
    frame["gap_weighted_close_pressure"] = 0.8
    frame["score"] = score_values[: len(frame)]
    frame["vix_percentile"] = 50.0
    frame["atr20"] = 1.0
    frame["median_volume20"] = 100_000.0
    return frame


def _bars(gap_on_day_three: bool = False) -> pd.DataFrame:
    dates = pd.bdate_range("2024-01-02", periods=6)
    opens = [100, 100, 101, 102, 102, 102]
    if gap_on_day_three:
        opens[2] = 97
    closes = [100, 101, 101, 102, 102, 102]
    lows = [99, 99, 99, 101, 101, 101]
    if gap_on_day_three:
        lows[2] = 96
    return pd.DataFrame(
        {
            "date": dates,
            "open": opens,
            "high": [101, 102, 102, 103, 103, 103],
            "low": lows,
            "close": closes,
            "volume": [100_000] * 6,
            "tri_close": [100, 101, 102, 103, 104, 105],
            "india_vix_close": [15] * 6,
            "cash_per_adjusted_share": [0.0] * 6,
        }
    )


def test_close_signal_executes_next_session_open(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    result = run_backtest(_bars(), strategy_config, cost_rates, data_mode="historical")
    assert result.trades
    trade = result.trades[0]
    assert trade.entry_signal_date == "2024-01-02"
    assert trade.entry_date == "2024-01-03"
    entry_receipt = result.decisions[0]
    assert entry_receipt["signal_date"] == "2024-01-02"
    assert entry_receipt["execution_eligible_date"] == "2024-01-03"
    assert entry_receipt["execution_status"] == "NEXT_SESSION_OPEN"
    assert set(entry_receipt["factors"]) == {
        "structural_trend",
        "short_term_momentum",
        "relative_strength",
        "india_vix_regime",
        "gap_weighted_close_pressure",
    }
    assert len(entry_receipt["weights"]) == 5
    assert entry_receipt["score"] == 1.0
    assert entry_receipt["action"] == "BUY"
    assert entry_receipt["reason"] == "ALL_ENTRY_GATES_PASSED"
    assert trade.exit_signal_date == "2024-01-04"
    assert trade.exit_date == "2024-01-05"
    assert trade.exit_reason == "COMPOSITE_SCORE_EXIT"


def test_final_signal_receipt_has_no_nonexistent_eligible_session(
    monkeypatch, strategy_config, cost_rates
):
    def final_buy(data, config):
        frame = _fake_factor_frame(data, config)
        frame["score"] = 0.0
        frame.loc[frame.index[-1], "score"] = 1.0
        frame["structural_trend"] = 0.8
        return frame

    monkeypatch.setattr(backtest_module, "calculate_factors", final_buy)
    result = run_backtest(_bars(), strategy_config, cost_rates, data_mode="synthetic")
    final_receipt = result.decisions[-1]
    assert final_receipt["signal_date"] == "2024-01-09"
    assert final_receipt["action"] == "BUY"
    assert final_receipt["execution_eligible_date"] is None
    assert final_receipt["execution_status"] == "NO_NEXT_SESSION_IN_EVALUATION"


def test_stop_gap_fills_at_open_not_stop(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    result = run_backtest(
        _bars(gap_on_day_three=True), strategy_config, cost_rates, data_mode="historical"
    )
    assert result.trades
    trade = result.trades[0]
    assert trade.exit_reason == "PROTECTIVE_STOP_GAP"
    assert trade.exit_price < 97.0


def test_synthetic_mode_is_propagated(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    result = run_backtest(_bars(), strategy_config, cost_rates, data_mode="synthetic")
    assert result.data_mode == "synthetic"
    assert any("SYNTHETIC DATA" in warning for warning in result.warnings)


def test_research_mode_labels_yahoo_price_index_without_claiming_tri(
    monkeypatch, strategy_config, cost_rates
):
    strategy_config["backtest"]["warmup_sessions"] = 0
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    result = run_backtest(_bars(), strategy_config, cost_rates, data_mode="research")
    benchmarks = result.metrics["benchmarks"]
    assert result.data_mode == "research"
    assert "nifty_50_price_index_return_pct" in benchmarks
    assert "nifty_50_tri_return_pct" not in benchmarks
    assert "not total return" in benchmarks["nifty_50_price_index_basis"]


def test_opening_stop_gap_precedes_pending_signal_exit(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    data = _bars().copy()
    # Signal BUY on first close, SELL on the third close, then the following session
    # opens through the protective stop. The protective-stop reason must win.
    data.loc[2, "open"] = 97.0
    data.loc[2, "low"] = 96.0
    result = run_backtest(data, strategy_config, cost_rates, data_mode="historical")
    assert result.trades
    assert result.trades[0].exit_reason == "PROTECTIVE_STOP_GAP"


def test_dividend_accrues_only_to_existing_position(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    data = _bars().copy()
    data.loc[2, "cash_per_adjusted_share"] = 2.0
    data.attrs["dividends_available"] = True
    result = run_backtest(data, strategy_config, cost_rates, data_mode="historical")
    assert result.trades
    assert result.trades[0].dividends_received_inr > 0


def test_evaluation_slice_minimum_is_enforced(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    strategy_config["backtest"]["minimum_daily_sessions"] = 5
    try:
        run_backtest(_bars(), strategy_config, cost_rates, eval_start="2024-01-04")
    except ValueError as exc:
        assert "Evaluation split has only" in str(exc)
    else:
        raise AssertionError("Expected short evaluation split to be rejected")


def test_cash_and_fees_reconcile_after_closed_trade(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _fake_factor_frame)
    result = run_backtest(_bars(), strategy_config, cost_rates, data_mode="synthetic")
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert abs(result.final_equity - result.initial_capital - trade.net_pnl) < 1e-6
    assert (
        abs(result.costs_summary["total"] - trade.entry_costs["total"] - trade.exit_costs["total"])
        < 1e-6
    )
    assert all(row["cash"] >= 0 for row in result.equity_curve)
    assert result.metrics["slippage_inr"] > 0
    assert any(e["type"] == "LONG_TO_FLAT" for e in result.execution_events)


def test_ablation_removes_trend_gate(monkeypatch, strategy_config, cost_rates):
    from geoflux_engine.factors import FACTOR_COLUMNS

    def factors(data, config):
        frame = _fake_factor_frame(data, config)
        frame["structural_trend"] = -0.8
        return frame

    monkeypatch.setattr(backtest_module, "calculate_factors", factors)
    result = run_backtest(_bars(), strategy_config, cost_rates, active_factors=FACTOR_COLUMNS[1:])
    assert result.decisions[0]["action"] == "BUY"
    assert result.decisions[0]["weights"]["structural_trend"] == 0


def _always_buy_factors(data, config):
    frame = _fake_factor_frame(data, config)
    frame["score"] = 0.8
    frame["structural_trend"] = 0.8
    return frame


def test_monthly_target_locks_entries_without_forcing_exit(
    monkeypatch, strategy_config, cost_rates
):
    monkeypatch.setattr(backtest_module, "calculate_factors", _always_buy_factors)
    strategy_config["risk"]["planned_risk_per_trade"] = 0.5
    strategy_config["risk"]["max_volume_participation"] = 1.0
    bars = _bars()
    bars.loc[1:, ["open", "high", "low", "close"]] = [100, 112, 99, 110]
    result = run_backtest(bars, strategy_config, cost_rates, data_mode="synthetic")
    assert result.equity_curve[1]["monthly_target_lockout"]
    assert result.equity_curve[1]["in_position"]
    assert result.equity_curve[2]["in_position"]
    assert result.metrics["months_target_achieved"] == 1
    assert not result.trades


def test_drawdown_halts_and_liquidates_next_open(monkeypatch, strategy_config, cost_rates):
    def wide_stop(data, config):
        frame = _always_buy_factors(data, config)
        frame["atr20"] = 20.0
        return frame

    monkeypatch.setattr(backtest_module, "calculate_factors", wide_stop)
    strategy_config["risk"]["planned_risk_per_trade"] = 0.5
    strategy_config["risk"]["max_volume_participation"] = 1.0
    bars = _bars()
    bars.loc[1, ["open", "high", "low", "close"]] = [100, 101, 89, 90]
    bars.loc[2:, ["open", "high", "low", "close"]] = [85, 86, 84, 85]
    result = run_backtest(bars, strategy_config, cost_rates, data_mode="synthetic")
    assert result.trades[0].exit_reason == "PORTFOLIO_DRAWDOWN_CIRCUIT_BREAKER"
    assert result.trades[0].exit_date == "2024-01-04"
    assert all(row["risk_halted"] for row in result.equity_curve[1:])
    assert result.metrics["risk_halt_occurred"]
    assert all(not row["in_position"] for row in result.equity_curve[2:])


def test_next_open_gap_cancels_entry_without_resize(monkeypatch, strategy_config, cost_rates):
    monkeypatch.setattr(backtest_module, "calculate_factors", _always_buy_factors)
    bars = _bars()
    bars.loc[1, ["open", "high", "low", "close"]] = [110, 111, 109, 110]
    result = run_backtest(bars, strategy_config, cost_rates, data_mode="synthetic")
    assert any(
        d.get("reason") == "ENTRY_CANCELLED_GAP_RISK_EXCEEDS_BUDGET"
        for d in result.execution_events
    )
    assert not result.equity_curve[1]["in_position"]


def test_historical_split_uses_prior_warmup_without_requiring_two_years_per_slice(
    monkeypatch, strategy_config, cost_rates
):
    import pytest

    monkeypatch.setattr(backtest_module, "calculate_factors", _always_buy_factors)
    strategy_config["backtest"].update(minimum_daily_sessions=3, warmup_sessions=2)
    result = run_backtest(
        _bars(), strategy_config, cost_rates, data_mode="historical", eval_start="2024-01-08"
    )
    assert len(result.equity_curve) == 2
    with pytest.raises(ValueError, match="warm-up"):
        run_backtest(
            _bars(), strategy_config, cost_rates, data_mode="historical", eval_start="2024-01-03"
        )
