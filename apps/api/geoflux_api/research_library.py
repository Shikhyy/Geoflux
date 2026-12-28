"""Local, user-supplied research observations, isolated from the strategy engine."""

from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError, field_validator

LibraryKind = Literal[
    "calendar",
    "cot",
    "bonds",
    "currency",
    "bank_research",
    "chain",
    "flows",
    "wallet",
    "stablecoins",
    "dex",
    "bridges",
    "contracts",
]
ROOT = Path(__file__).resolve().parents[3]


class RecordModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CalendarValues(RecordModel):
    release_at: AwareDatetime
    country: str
    indicator: str
    unit: str
    actual: float | None = None
    consensus: float | None = None
    previous: float | None = None

    @field_validator("release_at")
    @classmethod
    def utc_release(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)


class CotValues(RecordModel):
    report_date: date
    contract: str
    category: str
    long_contracts: int = Field(ge=0)
    short_contracts: int = Field(ge=0)
    open_interest: int | None = Field(default=None, ge=0)


class BondValues(RecordModel):
    issuer: str
    maturity: date
    yield_pct: float
    currency: str
    instrument: str


class CurrencyValues(RecordModel):
    base: str
    quote: str
    rate: float = Field(gt=0)
    change_pct: float | None = None
    change_period: str | None = None


class ResearchValues(RecordModel):
    institution: str
    author: str | None = None
    summary: str
    topics: list[str] = Field(default_factory=list)


class ChainValues(RecordModel):
    chain_id: int = Field(gt=0)
    chain_name: str
    metric: str
    value: float
    unit: str
    block_number: int | None = Field(default=None, ge=0)


class FlowValues(RecordModel):
    chain_id: int = Field(gt=0)
    transaction_ref: str
    asset: str
    amount: float = Field(ge=0)
    from_label: str | None = None
    to_label: str | None = None
    label_source: str | None = None
    label_confidence: float | None = Field(default=None, ge=0, le=1)


class WalletValues(RecordModel):
    chain_id: int = Field(gt=0)
    public_address: str
    asset: str
    balance: float = Field(ge=0)
    block_number: int | None = Field(default=None, ge=0)


class StablecoinValues(RecordModel):
    asset: str
    chain_id: int | None = Field(default=None, gt=0)
    circulating_supply: float = Field(ge=0)
    supply_unit: str
    peg_usd: float | None = Field(default=None, gt=0)


class DexValues(RecordModel):
    chain_id: int = Field(gt=0)
    protocol: str
    pool: str
    liquidity_usd: float | None = Field(default=None, ge=0)
    volume_usd: float | None = Field(default=None, ge=0)
    volume_period: str | None = None


class BridgeValues(RecordModel):
    protocol: str
    source_chain_id: int = Field(gt=0)
    destination_chain_id: int = Field(gt=0)
    asset: str
    amount: float = Field(ge=0)
    state: Literal["initiated", "pending", "relayed", "finalized", "unknown"]
    transaction_ref: str | None = None


class ContractValues(RecordModel):
    chain_id: int = Field(gt=0)
    public_address: str
    name: str | None = None
    symbol: str | None = None
    decimals: int | None = Field(default=None, ge=0)


VALUE_TYPES: dict[LibraryKind, type[RecordModel]] = {
    "calendar": CalendarValues,
    "cot": CotValues,
    "bonds": BondValues,
    "currency": CurrencyValues,
    "bank_research": ResearchValues,
    "chain": ChainValues,
    "flows": FlowValues,
    "wallet": WalletValues,
    "stablecoins": StablecoinValues,
    "dex": DexValues,
    "bridges": BridgeValues,
    "contracts": ContractValues,
}


class LibraryRecord(RecordModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    observed_at: AwareDatetime
    published_at: AwareDatetime | None = None
    ingested_at: AwareDatetime
    quality_status: Literal["provisional", "stale", "synthetic"] = "provisional"
    frequency: str = Field(min_length=1)
    values: dict[str, Any]

    @field_validator("observed_at", "published_at", "ingested_at")
    @classmethod
    def utc_timestamp(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(UTC) if value is not None else None


class LibraryFile(RecordModel):
    data_mode: Literal["user_supplied", "synthetic"]
    items: list[LibraryRecord]


def get_library(kind: LibraryKind) -> dict[str, Any]:
    """Load a typed local snapshot; reject the entire file on invalid records."""
    if kind not in VALUE_TYPES:
        raise ValueError("Unknown research kind")
    now = datetime.now(UTC).isoformat()
    base: dict[str, Any] = {
        "items": [],
        "data_mode": "not_connected",
        "source_status": "not_configured",
        "as_of": now,
    }
    fixture = os.getenv("GEOFLUX_CONTEXT_FIXTURE") == "1"
    configured = os.getenv("GEOFLUX_RESEARCH_DIR")
    if fixture:
        root = ROOT / "data" / "research_fixture"
    elif configured:
        root = Path(configured)
    else:
        return base
    path = root / f"{kind}.json"
    if not path.exists():
        return {**base, "source_status": "file_unavailable"}
    try:
        snapshot = LibraryFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
        if fixture and snapshot.data_mode != "synthetic":
            raise ValueError("Fixture must be synthetic")
        items = []
        ids: set[str] = set()
        for item in snapshot.items:
            if item.id in ids:
                raise ValueError("Duplicate record ID")
            ids.add(item.id)
            values = VALUE_TYPES[kind].model_validate(item.values)
            if snapshot.data_mode == "synthetic":
                item.quality_status = "synthetic"
            elif item.quality_status == "synthetic":
                raise ValueError("Synthetic record in a user-supplied snapshot")
            payload = item.model_dump(mode="json")
            payload["values"] = values.model_dump(mode="json")
            items.append(payload)
        return {**base, "items": items, "data_mode": snapshot.data_mode, "source_status": "loaded"}
    except (OSError, ValueError, TypeError, ValidationError):
        return {**base, "source_status": "invalid_data"}
