import pandas as pd
from geoflux_engine.factors import FACTOR_COLUMNS
from geoflux_engine.strategy import evaluate_decision


def test_decision_boundaries_and_missing_data(strategy_config):
    row = pd.Series({**dict.fromkeys(FACTOR_COLUMNS, 0.4), "score": 0.4, "vix_percentile": 89.9})
    assert evaluate_decision(row, False, False, False, strategy_config).action == "BUY"
    row["vix_percentile"] = 90
    assert evaluate_decision(row, False, False, False, strategy_config).action == "STAY OUT"
    row["score"] = 0
    assert evaluate_decision(row, True, False, False, strategy_config).action == "SELL"
    row["score"] = 0.4
    row["structural_trend"] = -0.20
    assert evaluate_decision(row, True, False, False, strategy_config).action == "STAY OUT"
    row["structural_trend"] = -0.201
    assert evaluate_decision(row, True, False, False, strategy_config).action == "SELL"
    row["relative_strength"] = float("nan")
    assert evaluate_decision(row, False, False, False, strategy_config).reason == "DATA_UNAVAILABLE"


def test_v11_buy_score_threshold_is_exactly_point_three(strategy_config):
    row = pd.Series(
        {
            **dict.fromkeys(FACTOR_COLUMNS, 0.3),
            "score": 0.30,
            "vix_percentile": 50.0,
        }
    )
    assert evaluate_decision(row, False, False, False, strategy_config).action == "BUY"
    row["score"] = 0.299999
    assert evaluate_decision(row, False, False, False, strategy_config).action == "STAY OUT"
