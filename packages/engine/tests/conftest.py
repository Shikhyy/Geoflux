from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from geoflux_engine.data import load_market_data

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def demo_data() -> pd.DataFrame:
    data, _ = load_market_data(ROOT / "data" / "demo")
    return data


@pytest.fixture
def strategy_config() -> dict:
    return {
        "strategy": {
            "name": "Test",
            "version": "test",
            "symbol": "TCS",
            "exchange": "NSE",
            "initial_capital_inr": 1_000_000,
        },
        "factors": {
            "weights": {
                "structural_trend": 0.2,
                "short_term_momentum": 0.2,
                "relative_strength": 0.2,
                "india_vix_regime": 0.2,
                "gap_weighted_close_pressure": 0.2,
            },
            "structural_trend": {
                "ema_fast": 3,
                "ema_slow": 5,
                "ema_ratio_scale": 0.05,
                "price_extension_scale": 0.08,
            },
            "short_term_momentum": {
                "lookback": 2,
                "volatility_lookback": 3,
                "volatility_multiple": 2.0,
            },
            "relative_strength": {
                "lookback": 3,
                "volatility_floor": 0.10,
                "volatility_multiple": 2.0,
            },
            "india_vix_regime": {
                "percentile_lookback": 5,
                "neutral_percentile": 70,
                "scale": 30,
                "entry_block_percentile": 90,
            },
            "gap_weighted_close_pressure": {
                "atr_lookback": 3,
                "volume_lookback": 3,
                "volume_multiple": 2.0,
            },
        },
        "decisions": {
            "buy_score_min": 0.3,
            "sell_score_max": 0.0,
            "structural_trend_buy_min": 0.0,
            "structural_trend_exit_below": -0.2,
        },
        "risk": {
            "monthly_net_profit_target": 0.01,
            "planned_risk_per_trade": 0.005,
            "max_portfolio_drawdown": 0.08,
            "max_gross_exposure": 1.0,
            "max_volume_participation": 0.01,
            "atr_stop_multiple": 2.0,
            "max_vix_percentile_for_entry": 90,
            "max_concurrent_positions": 1,
            "cash_only": True,
        },
        "backtest": {"minimum_daily_sessions": 5, "annualization_sessions": 252},
    }


@pytest.fixture
def cost_rates() -> dict:
    return {
        "brokerage_rate": 0.0,
        "stt_buy_rate": 0.001,
        "stt_sell_rate": 0.001,
        "exchange_transaction_rate": 0.0000307,
        "stamp_duty_buy_rate": 0.00015,
        "sebi_turnover_rate": 0.000001,
        "gst_rate": 0.18,
        "dp_charge_per_sell_order_inr": 0.0,
        "slippage_bps_per_side": 5.0,
    }
