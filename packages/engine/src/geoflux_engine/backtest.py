from __future__ import annotations

from typing import Any

import pandas as pd

from .benchmarks import benchmark_comparison
from .costs import apply_slippage, calculate_trade_cost, rates_on_date
from .factors import FACTOR_COLUMNS, calculate_factors
from .metrics import calculate_metrics
from .models import BacktestResult, Trade
from .strategy import evaluate_decision

COST_FIELDS = [
    "brokerage",
    "stt",
    "exchange_transaction",
    "ipft",
    "stamp_duty",
    "sebi_fee",
    "gst",
    "dp_charge",
    "total",
]


def _planned_loss(quantity: int, entry: float, stop: float, rates: dict[str, float]) -> float:
    if quantity <= 0:
        return 0.0
    buy = apply_slippage(entry, "buy", rates)
    sell = apply_slippage(stop, "sell", rates)
    return (
        max(buy - sell, 0.0) * quantity
        + calculate_trade_cost(buy * quantity, "buy", rates).total
        + calculate_trade_cost(sell * quantity, "sell", rates).total
    )


def _make_cost_totals() -> dict[str, float]:
    return {field: 0.0 for field in COST_FIELDS}


def _add_costs(target: dict[str, float], breakdown: dict[str, float]) -> None:
    for field in COST_FIELDS:
        target[field] += float(breakdown.get(field, 0.0))


def run_backtest(
    data: pd.DataFrame,
    strategy_config: dict[str, Any],
    cost_rates: dict[str, float],
    data_mode: str = "historical",
    split: str = "full",
    active_factors: list[str] | None = None,
    eval_start: str | None = None,
    eval_end: str | None = None,
    cost_schedule: list[tuple[str, dict[str, float]]] | None = None,
) -> BacktestResult:
    """Run a deterministic daily-bar, long-only, cash-equity simulation.

    The strategy uses close-time signals and next-session-open simulated execution.
    It never submits a real order.
    """
    if data.empty:
        raise ValueError("No market data supplied")
    symbol = str(strategy_config.get("strategy", {}).get("symbol", "TCS"))
    exchange = str(strategy_config.get("strategy", {}).get("exchange", "NSE"))
    if symbol != "TCS" or exchange != "NSE":
        raise ValueError("Competition core is frozen to TCS equity on NSE India")

    dividends_available = bool(data.attrs.get("dividends_available", False))
    feature_data = data
    if eval_end is not None:
        # Do not calculate features beyond the requested chronological slice.
        feature_data = data.loc[pd.to_datetime(data["date"]) <= pd.Timestamp(eval_end)].copy()
    frame = calculate_factors(feature_data, strategy_config)
    if active_factors is not None:
        unknown = set(active_factors) - set(FACTOR_COLUMNS)
        if unknown:
            raise ValueError(f"Unknown factor names for ablation: {sorted(unknown)}")
        if len(set(active_factors)) != len(active_factors) or not active_factors:
            raise ValueError("Active factors must be nonempty and unique")
        weights = {
            name: 1.0 / len(active_factors) if name in active_factors else 0.0
            for name in FACTOR_COLUMNS
        }
        frame["score"] = sum(frame[name] * weights[name] for name in active_factors)
        frame["factors_valid"] = frame[active_factors].notna().all(axis=1)
        # Explicitly keep the independent 90th-percentile VIX hard risk gate in all ablations.

    strategy_meta = strategy_config.get("strategy", {})
    risk_cfg = strategy_config.get("risk", {})
    initial_capital = float(strategy_meta.get("initial_capital_inr", 1_000_000))
    planned_risk_rate = float(risk_cfg.get("planned_risk_per_trade", 0.005))
    monthly_target = float(risk_cfg.get("monthly_net_profit_target", 0.01))
    max_drawdown = float(risk_cfg.get("max_portfolio_drawdown", 0.08))
    atr_multiple = float(risk_cfg.get("atr_stop_multiple", 2.0))
    volume_cap_rate = float(risk_cfg.get("max_volume_participation", 0.01))
    exposure_cap = float(risk_cfg.get("max_gross_exposure", 1.0))
    min_sessions = int(strategy_config.get("backtest", {}).get("minimum_daily_sessions", 504))
    if len(frame) < min_sessions:
        raise ValueError(
            f"Only {len(frame)} price rows supplied; "
            f"at least {min_sessions} daily sessions are required"
        )
    warmup = int(strategy_config.get("backtest", {}).get("warmup_sessions", 0))
    if data_mode != "synthetic" and warmup:
        if len(frame) < min_sessions + warmup:
            raise ValueError(
                f"Historical dataset requires {min_sessions} evaluated sessions plus "
                f"{warmup} warm-up sessions"
            )
        if eval_start is None:
            # Warm-up can initialize features but is never part of reported returns.
            frame = frame.iloc[warmup:].copy()
        else:
            prior = int((pd.to_datetime(frame["date"]) < pd.Timestamp(eval_start)).sum())
            if prior < warmup:
                raise ValueError(f"Only {prior} prior sessions; {warmup} warm-up sessions required")
    if eval_start is not None:
        frame = frame.loc[pd.to_datetime(frame["date"]) >= pd.Timestamp(eval_start)].copy()
    if eval_end is not None:
        frame = frame.loc[pd.to_datetime(frame["date"]) <= pd.Timestamp(eval_end)].copy()
    # Synthetic slices exercise the same pipeline even when shorter than a PS period.
    required_slice = (
        1 if (data_mode != "synthetic" and warmup) or data_mode == "synthetic" else min_sessions
    )
    if len(frame) < required_slice:
        raise ValueError(
            f"Evaluation split has only {len(frame)} sessions; "
            f"at least {required_slice} are required"
        )
    if frame.empty:
        raise ValueError("No evaluation rows remain after applying the requested date range")

    cash = initial_capital
    realized_pnl = 0.0
    position: dict[str, Any] | None = None
    pending_entry: dict[str, Any] | None = None
    pending_exit: dict[str, Any] | None = None
    risk_halted = False
    risk_halt_pending = False
    monthly_lockout = False
    current_month: str | None = None
    month_start_equity = initial_capital
    high_water_mark = initial_capital
    equity_rows: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    trades: list[Trade] = []
    cost_totals = _make_cost_totals()
    warnings: list[str] = []
    execution_events: list[dict[str, Any]] = []
    trade_number = 0

    evaluation_sessions = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d").tolist()
    for row_index, (_, row) in enumerate(frame.iterrows()):
        session = pd.Timestamp(row["date"]).normalize()
        session_str = session.date().isoformat()
        next_session_str = (
            evaluation_sessions[row_index + 1] if row_index + 1 < len(evaluation_sessions) else None
        )
        rates = rates_on_date(session_str, cost_rates, cost_schedule or [])
        month_key = session.strftime("%Y-%m")
        if current_month is None:
            current_month = month_key
        elif month_key != current_month:
            current_month = month_key
            month_start_equity = (
                equity_rows[-1]["net_liquidation_equity"] if equity_rows else initial_capital
            )
            monthly_lockout = False

        closed_today = False

        def event(kind: str, _session: str = session_str, **details: Any) -> None:
            execution_events.append({"date": _session, "type": kind, **details})

        def close_position(
            reference_price: float,
            exit_reason: str,
            exit_signal_date: str | None,
            _rates: dict[str, float] = rates,
            _session: str = session_str,
        ) -> None:
            nonlocal cash, position, closed_today, realized_pnl
            if position is None:
                return
            fill_price = apply_slippage(float(reference_price), "sell", _rates)
            quantity = int(position["quantity"])
            notional = fill_price * quantity
            exit_cost = calculate_trade_cost(notional, "sell", _rates)
            cash += notional - exit_cost.total
            _add_costs(cost_totals, exit_cost.to_dict())
            entry_notional = float(position["entry_price"]) * quantity
            gross_pnl = (fill_price - float(position["entry_price"])) * quantity
            dividends_received = float(position.get("dividends_received", 0.0))
            net_pnl = (
                gross_pnl
                + dividends_received
                - float(position["entry_costs"]["total"])
                - exit_cost.total
            )
            realized_pnl += net_pnl
            planned_risk = float(position["planned_risk_inr"])
            trade_number_local = int(position["trade_id"])
            trades.append(
                Trade(
                    trade_id=trade_number_local,
                    entry_signal_date=str(position["entry_signal_date"]),
                    entry_date=str(position["entry_date"]),
                    entry_price=float(position["entry_price"]),
                    quantity=quantity,
                    stop_price=float(position["stop_price"]),
                    exit_signal_date=exit_signal_date,
                    exit_date=_session,
                    exit_price=fill_price,
                    exit_reason=exit_reason,
                    entry_costs=dict(position["entry_costs"]),
                    exit_costs=exit_cost.to_dict(),
                    gross_pnl=gross_pnl,
                    dividends_received_inr=dividends_received,
                    net_pnl=net_pnl,
                    return_pct_on_entry_notional=(net_pnl / entry_notional * 100.0)
                    if entry_notional
                    else 0.0,
                    planned_risk_inr=planned_risk,
                    realized_loss_over_planned_risk=net_pnl < -planned_risk,
                    entry_equity_inr=float(position["entry_equity"]),
                )
            )
            event(
                "LONG_TO_FLAT",
                trade_id=trade_number_local,
                reason=exit_reason,
                reference_price=float(reference_price),
                fill_price=fill_price,
                quantity=quantity,
                costs=exit_cost.to_dict(),
                cash=cash,
            )
            position = None
            closed_today = True

        # Dividends accrue to a position held before the ex-date open; a position bought
        # at this session open does not receive the ex-date distribution.
        dividend_value = row.get("cash_per_adjusted_share", 0.0)
        dividend_per_share = 0.0 if pd.isna(dividend_value) else float(dividend_value)
        if position is not None and dividend_per_share > 0:
            dividend_cash = int(position["quantity"]) * dividend_per_share
            cash += dividend_cash
            position["dividends_received"] = (
                float(position.get("dividends_received", 0.0)) + dividend_cash
            )
            event("DIVIDEND_CASH", amount_inr=dividend_cash, cash=cash)

        # 1. An opening gap through an active protective stop has precedence over a
        # previously scheduled signal exit. Both use the open as the conservative fill.
        if position is not None and float(row["open"]) <= float(position["stop_price"]):
            close_position(float(row["open"]), "PROTECTIVE_STOP_GAP", None)
            if (
                pending_exit is not None
                and pending_exit["reason"] == "PORTFOLIO_DRAWDOWN_CIRCUIT_BREAKER"
            ):
                risk_halted = True
                risk_halt_pending = False
            pending_exit = None

        # 2. Other signal-based exits from the previous close execute at this open.
        if pending_exit is not None and position is not None:
            close_position(
                float(row["open"]), str(pending_exit["reason"]), str(pending_exit["signal_date"])
            )
            if pending_exit["reason"] == "PORTFOLIO_DRAWDOWN_CIRCUIT_BREAKER":
                risk_halted = True
                risk_halt_pending = False
            pending_exit = None

        # 3. Entry orders signalled at the previous close execute no earlier than this open.
        if (
            pending_entry is not None
            and position is None
            and not risk_halted
            and not risk_halt_pending
        ):
            order = pending_entry
            pending_entry = None
            open_price = float(row["open"])
            stop_price = float(order["stop_price"])
            if open_price <= stop_price:
                event(
                    "ENTRY_CANCELLED",
                    reason="ENTRY_CANCELLED_GAP_THROUGH_STOP",
                    related_signal_date=order["signal_date"],
                )
            else:
                fill_price = apply_slippage(open_price, "buy", rates)
                quantity = int(order["quantity"])
                notional = fill_price * quantity
                entry_cost = calculate_trade_cost(notional, "buy", rates)
                actual_risk = _planned_loss(quantity, open_price, stop_price, rates)
                cash_required = notional + entry_cost.total
                risk_budget = float(order["risk_budget"])
                if cash_required > cash + 1e-8:
                    event(
                        "ENTRY_CANCELLED",
                        reason="ENTRY_CANCELLED_INSUFFICIENT_CASH",
                        related_signal_date=order["signal_date"],
                    )
                elif notional > float(order["equity"]) * exposure_cap + 1e-8:
                    event(
                        "ENTRY_CANCELLED",
                        reason="ENTRY_CANCELLED_EXPOSURE",
                        related_signal_date=order["signal_date"],
                    )
                elif actual_risk > risk_budget + 1e-8:
                    event(
                        "ENTRY_CANCELLED",
                        reason="ENTRY_CANCELLED_GAP_RISK_EXCEEDS_BUDGET",
                        related_signal_date=order["signal_date"],
                        estimated_actual_risk_inr=actual_risk,
                        risk_budget_inr=risk_budget,
                    )
                else:
                    cash -= cash_required
                    _add_costs(cost_totals, entry_cost.to_dict())
                    trade_number += 1
                    position = {
                        "trade_id": trade_number,
                        "entry_signal_date": order["signal_date"],
                        "entry_date": session_str,
                        "entry_price": fill_price,
                        "quantity": quantity,
                        "stop_price": stop_price,
                        "entry_costs": entry_cost.to_dict(),
                        "planned_risk_inr": risk_budget,
                        "dividends_received": 0.0,
                        "entry_equity": order["equity"],
                    }
                    event(
                        "ENTRY_PENDING_TO_LONG",
                        trade_id=trade_number,
                        signal_date=order["signal_date"],
                        reference_price=open_price,
                        fill_price=fill_price,
                        quantity=quantity,
                        costs=entry_cost.to_dict(),
                        cash=cash,
                    )

        # 4. Intraday stop: after open orders, a low crossing the active stop exits at stop.
        if position is not None:
            stop = float(position["stop_price"])
            open_price = float(row["open"])
            low_price = float(row["low"])
            if open_price <= stop:
                close_position(open_price, "PROTECTIVE_STOP_GAP", None)
            elif low_price <= stop:
                close_position(stop, "PROTECTIVE_STOP_INTRADAY", None)

        # 5. Mark to market at close. Net liquidation equity reserves an estimated exit cost
        # for an open position; this estimate is not booked as an actual cash transaction.
        close_price = float(row["close"])
        market_value = float(position["quantity"]) * close_price if position is not None else 0.0
        liquidation_price = apply_slippage(close_price, "sell", rates)
        liquidation_notional = (
            float(position["quantity"]) * liquidation_price if position is not None else 0.0
        )
        estimated_liquidation_cost = (
            calculate_trade_cost(liquidation_notional, "sell", rates).total
            if position is not None
            else 0.0
        )
        estimated_liquidation_slippage = (
            market_value - liquidation_notional if position is not None else 0.0
        )
        net_liquidation_equity = (
            cash + market_value - estimated_liquidation_cost - estimated_liquidation_slippage
        )
        unrealized_pnl = 0.0
        if position is not None:
            unrealized_pnl = (
                (close_price - float(position["entry_price"])) * int(position["quantity"])
                + float(position["dividends_received"])
                - float(position["entry_costs"]["total"])
                - estimated_liquidation_cost
                - estimated_liquidation_slippage
            )
        reconciliation_difference = (
            net_liquidation_equity - initial_capital - realized_pnl - unrealized_pnl
        )
        if cash < -1e-7 or abs(reconciliation_difference) > max(1e-6, initial_capital * 1e-10):
            raise ArithmeticError("Cash or equity ledger failed reconciliation")
        high_water_mark = max(high_water_mark, net_liquidation_equity)
        drawdown = (
            (high_water_mark - net_liquidation_equity) / high_water_mark if high_water_mark else 0.0
        )
        month_return = (
            (net_liquidation_equity / month_start_equity - 1.0) if month_start_equity else 0.0
        )

        if month_return >= monthly_target:
            if not monthly_lockout:
                event("MONTHLY_TARGET_LOCKOUT", month_return_pct=month_return * 100)
            monthly_lockout = True

        equity_rows.append(
            {
                "date": session_str,
                "cash": cash,
                "market_value": market_value,
                "net_liquidation_equity": net_liquidation_equity,
                "in_position": position is not None,
                "monthly_target_lockout": monthly_lockout,
                "risk_halted": risk_halted or risk_halt_pending,
                "drawdown_pct": drawdown * 100.0,
                "month_to_date_return_pct": month_return * 100.0,
                "realized_pnl_inr": realized_pnl,
                "unrealized_net_liquidation_pnl_inr": unrealized_pnl,
                "reconciliation_difference_inr": reconciliation_difference,
            }
        )

        # 6. Portfolio-level drawdown halt is daily-close based; liquidation occurs next open.
        if not risk_halted and not risk_halt_pending and drawdown >= max_drawdown:
            event("PORTFOLIO_DRAWDOWN_HALT", drawdown_pct=drawdown * 100)
            if position is not None:
                pending_exit = {
                    "reason": "PORTFOLIO_DRAWDOWN_CIRCUIT_BREAKER",
                    "signal_date": session_str,
                }
                risk_halt_pending = True
            else:
                risk_halted = True
            equity_rows[-1]["risk_halted"] = risk_halted or risk_halt_pending

        # 7. Generate decision after close; it cannot fill until the next session.
        decision = evaluate_decision(
            row,
            position is not None,
            monthly_lockout,
            risk_halted or risk_halt_pending,
            strategy_config,
            active_factors,
        )
        decision_record = {
            "date": session_str,
            "signal_date": session_str,
            "action": decision.action,
            "reason": decision.reason,
            "score": decision.score,
            "factors": decision.factor_values,
            "gates": decision.gates,
            "weights": {
                name: (1.0 / len(active_factors) if name in active_factors else 0.0)
                for name in FACTOR_COLUMNS
            }
            if active_factors
            else dict.fromkeys(FACTOR_COLUMNS, 0.2),
            "execution_eligible_from": "next_session_open"
            if decision.action in {"BUY", "SELL"}
            else None,
            "execution_eligible_date": next_session_str
            if decision.action in {"BUY", "SELL"}
            else None,
            "execution_status": (
                "NEXT_SESSION_OPEN"
                if decision.action in {"BUY", "SELL"} and next_session_str is not None
                else "NO_NEXT_SESSION_IN_EVALUATION"
                if decision.action in {"BUY", "SELL"}
                else "NOT_APPLICABLE"
            ),
        }
        decisions.append(decision_record)

        if (
            decision.action == "SELL"
            and position is not None
            and pending_exit is None
            and not risk_halt_pending
        ):
            pending_exit = {"reason": decision.reason, "signal_date": session_str}
            event("LONG_TO_EXIT_PENDING", reason=decision.reason)
        elif decision.action == "BUY" and closed_today:
            decisions[-1]["action"] = "STAY OUT"
            decisions[-1]["reason"] = "NO_REENTRY_ON_EXIT_SESSION"
            decisions[-1]["execution_eligible_from"] = None
            decisions[-1]["execution_eligible_date"] = None
            decisions[-1]["execution_status"] = "NOT_APPLICABLE"
        elif (
            decision.action == "BUY"
            and position is None
            and pending_entry is None
            and not risk_halted
            and not risk_halt_pending
        ):
            atr = row.get("atr20")
            median_volume = row.get("median_volume20")
            if (
                pd.isna(atr)
                or float(atr) <= 0
                or pd.isna(median_volume)
                or float(median_volume) <= 0
            ):
                decisions[-1]["action"] = "STAY OUT"
                decisions[-1]["reason"] = "POSITION_SIZE_INPUT_UNAVAILABLE"
                decisions[-1]["execution_eligible_from"] = None
                decisions[-1]["execution_eligible_date"] = None
                decisions[-1]["execution_status"] = "NOT_APPLICABLE"
            else:
                stop_price = close_price - atr_multiple * float(atr)
                risk_budget = net_liquidation_equity * planned_risk_rate
                if stop_price <= 0:
                    decisions[-1]["action"] = "STAY OUT"
                    decisions[-1]["reason"] = "INVALID_STOP_PRICE"
                    decisions[-1]["execution_eligible_from"] = None
                    decisions[-1]["execution_eligible_date"] = None
                    decisions[-1]["execution_status"] = "NOT_APPLICABLE"
                    continue
                estimated_buy = apply_slippage(close_price, "buy", rates)
                exposure_quantity = int((net_liquidation_equity * exposure_cap) / estimated_buy)
                volume_quantity = int(float(median_volume) * volume_cap_rate)
                # Search integer shares with full order-level fees, including fixed DP.
                lo, hi = (
                    0,
                    max(0, min(int(cash / estimated_buy), exposure_quantity, volume_quantity)),
                )
                while lo < hi:
                    candidate = (lo + hi + 1) // 2
                    buy_cost = calculate_trade_cost(candidate * estimated_buy, "buy", rates).total
                    if (
                        _planned_loss(candidate, close_price, stop_price, rates) <= risk_budget
                        and candidate * estimated_buy + buy_cost <= cash
                    ):
                        lo = candidate
                    else:
                        hi = candidate - 1
                quantity = lo
                if quantity <= 0:
                    decisions[-1]["action"] = "STAY OUT"
                    decisions[-1]["reason"] = "NO_VALID_POSITION_SIZE"
                    decisions[-1]["execution_eligible_from"] = None
                    decisions[-1]["execution_eligible_date"] = None
                    decisions[-1]["execution_status"] = "NOT_APPLICABLE"
                else:
                    pending_entry = {
                        "signal_date": session_str,
                        "quantity": quantity,
                        "stop_price": stop_price,
                        "risk_budget": risk_budget,
                        "signal_close": close_price,
                        "equity": net_liquidation_equity,
                    }
                    event(
                        "FLAT_TO_ENTRY_PENDING",
                        quantity=quantity,
                        stop_price=stop_price,
                        risk_budget_inr=risk_budget,
                    )

    if pending_entry is not None:
        warnings.append(
            "A final-session BUY signal had no subsequent session open and was not executed."
        )
    if pending_exit is not None and position is not None:
        warnings.append(
            "A final-session exit/risk order had no subsequent session open; "
            "final equity includes the open position marked to market."
        )
    if position is not None:
        warnings.append(
            "An open position remains at the end of the requested period; "
            "final equity is net-liquidation marked, not realized cash."
        )
    if data_mode == "synthetic":
        warnings.append(
            "SYNTHETIC DATA — plumbing demonstration only. "
            "These results are not historical market performance."
        )

    equity_frame = pd.DataFrame(equity_rows)
    trade_dicts = [
        {
            "net_pnl": trade.net_pnl,
            "gross_pnl": trade.gross_pnl,
            "entry_date": trade.entry_date,
            "exit_date": trade.exit_date,
            "entry_equity_inr": trade.entry_equity_inr,
        }
        for trade in trades
    ]
    metrics = calculate_metrics(
        equity_frame,
        trade_dicts,
        initial_capital,
        int(strategy_config.get("backtest", {}).get("annualization_sessions", 252)),
    )
    if not equity_frame.empty:
        final_equity = float(equity_frame.iloc[-1]["net_liquidation_equity"])
        start_date = str(equity_frame.iloc[0]["date"])
        end_date = str(equity_frame.iloc[-1]["date"])
    else:
        final_equity = initial_capital
        start_date = end_date = ""
    total_return_pct = (final_equity / initial_capital - 1.0) * 100.0
    metrics["benchmarks"] = benchmark_comparison(
        frame,
        initial_capital,
        cost_rates,
        dividends_available,
        cost_schedule,
        benchmark_kind="nifty50_price_index" if data_mode == "research" else "nifty50_tri",
    )
    metrics["monthly_profit_target_pct"] = monthly_target * 100.0
    metrics["months_target_achieved"] = len(
        {
            event["date"][:7]
            for event in execution_events
            if event["type"] == "MONTHLY_TARGET_LOCKOUT"
        }
    )
    gross_wins = sum(max(trade.gross_pnl, 0) for trade in trades)
    gross_losses = sum(abs(min(trade.gross_pnl, 0)) for trade in trades)
    metrics["costs_to_absolute_gross_trade_pnl"] = (
        cost_totals["total"] / (gross_wins + gross_losses) if gross_wins + gross_losses else None
    )
    metrics["slippage_inr"] = sum(
        abs(float(e["fill_price"]) - float(e["reference_price"])) * int(e["quantity"])
        for e in execution_events
        if "fill_price" in e
    )
    metrics["risk_halt_occurred"] = bool(risk_halted or risk_halt_pending)
    metrics["planned_risk_per_trade_pct"] = planned_risk_rate * 100.0
    metrics["max_portfolio_drawdown_limit_pct"] = max_drawdown * 100.0
    metrics["split"] = split
    metrics["active_factors"] = active_factors or FACTOR_COLUMNS
    metrics["factor_ablation_note"] = (
        "Active factors are reweighted equally. The VIX hard entry gate remains active; "
        "the trend gate is removed when F1 is excluded."
    )

    return BacktestResult(
        strategy_name=strategy_meta.get("name", "GEOFLUX Decision Lab"),
        strategy_version=str(strategy_meta.get("version", "1.0.0")),
        symbol=symbol,
        exchange=exchange,
        data_mode=data_mode,
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital,
        final_equity=final_equity,
        total_return_pct=total_return_pct,
        metrics=metrics,
        trades=trades,
        equity_curve=equity_rows,
        decisions=decisions,
        costs_summary=cost_totals,
        warnings=warnings,
        execution_events=execution_events,
    )
