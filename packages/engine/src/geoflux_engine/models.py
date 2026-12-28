from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any


@dataclass(slots=True)
class ValidationIssue:
    code: str
    message: str
    row_count: int = 0
    dates: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ValidationReport:
    data_mode: str
    rows: int
    coverage_start: str | None
    coverage_end: str | None
    valid_sessions: int
    minimum_sessions_required: int = 504
    issues: list[ValidationIssue] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    warmup_sessions_required: int = 252
    rights_status: str | None = None
    competition_submission_permitted: bool = False
    instrument_coverage: dict[str, Any] = field(default_factory=dict)
    source_reliability_status: str = "unverified"
    corporate_action_reconciliation_status: str = "unverified"
    session_calendar_status: str = "not_checked"
    cost_evidence_status: str = "not_attached"
    holdout_registration_status: str = "not_checked_by_dataset_validator"
    dataset_fingerprint: str | None = None
    source_retrieved_at_utc: str | None = None

    @property
    def ok(self) -> bool:
        return not self.issues

    @property
    def ready_for_ps(self) -> bool:
        return (
            self.ok
            and self.data_mode == "historical"
            and self.valid_sessions
            >= self.minimum_sessions_required + self.warmup_sessions_required
            and self.rights_status in {"official_authorized", "licensed_private"}
            and self.competition_submission_permitted
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["ok"] = self.ok
        payload["ready_for_ps"] = self.ready_for_ps
        return payload


@dataclass(slots=True)
class CostBreakdown:
    brokerage: float = 0.0
    stt: float = 0.0
    exchange_transaction: float = 0.0
    stamp_duty: float = 0.0
    sebi_fee: float = 0.0
    gst: float = 0.0
    dp_charge: float = 0.0
    total: float = 0.0
    ipft: float = 0.0

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(slots=True)
class Trade:
    trade_id: int
    entry_signal_date: str
    entry_date: str
    entry_price: float
    quantity: int
    stop_price: float
    exit_signal_date: str | None
    exit_date: str
    exit_price: float
    exit_reason: str
    entry_costs: dict[str, float]
    exit_costs: dict[str, float]
    gross_pnl: float
    dividends_received_inr: float
    net_pnl: float
    return_pct_on_entry_notional: float
    planned_risk_inr: float
    realized_loss_over_planned_risk: bool
    entry_equity_inr: float = 0.0


@dataclass(slots=True)
class BacktestResult:
    strategy_name: str
    strategy_version: str
    symbol: str
    exchange: str
    data_mode: str
    start_date: str
    end_date: str
    initial_capital: float
    final_equity: float
    total_return_pct: float
    metrics: dict[str, Any]
    trades: list[Trade]
    equity_curve: list[dict[str, Any]]
    decisions: list[dict[str, Any]]
    costs_summary: dict[str, float]
    warnings: list[str] = field(default_factory=list)
    execution_events: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy_name": self.strategy_name,
            "strategy_version": self.strategy_version,
            "symbol": self.symbol,
            "exchange": self.exchange,
            "data_mode": self.data_mode,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "initial_capital": self.initial_capital,
            "final_equity": self.final_equity,
            "total_return_pct": self.total_return_pct,
            "metrics": self.metrics,
            "trades": [asdict(trade) for trade in self.trades],
            "equity_curve": self.equity_curve,
            "decisions": self.decisions,
            "costs_summary": self.costs_summary,
            "warnings": self.warnings,
            "execution_events": self.execution_events,
        }


def iso_date(value: Any) -> str:
    if hasattr(value, "date"):
        value = value.date()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)
