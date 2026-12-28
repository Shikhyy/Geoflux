from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from geoflux_engine.data import load_market_data, validate_dataset
from geoflux_research.registry import RunRegistry
from geoflux_research.service import (
    DEFAULT_COSTS,
    DEFAULT_REGISTRY,
    diagnostic_runs,
    execute_run,
    json_value,
)
from pydantic import BaseModel, ConfigDict, Field

from .analytics import tcs_analytics
from .blockscout import lookup_address
from .defi_snapshots import PRODUCTS, get_snapshot
from .intelligence import ContextKind, get_context
from .macro_views import labor_inflation_regime
from .quant_lab import (
    covariance_and_frontier,
    market_making_quote_sim,
    monte_carlo_bootstrap,
    spread_pairs_monitor,
    walk_forward_pre_holdout,
)
from .research_library import LibraryKind, get_library


class RunRequest(BaseModel):
    split: Literal["development", "validation", "full"] = "development"


class DiagnosticRequest(BaseModel):
    split: Literal["development", "validation"] = "validation"


class RunSummary(BaseModel):
    run_id: str
    created_at_utc: str
    split: str
    data_mode: str
    start_date: str
    end_date: str
    total_return_pct: float


class DecisionReceipt(BaseModel):
    model_config = ConfigDict(extra="allow")
    date: str
    action: Literal["BUY", "SELL", "STAY OUT"]
    reason: str
    score: float | None = None
    factors: dict[str, float | None] = Field(default_factory=dict)
    gates: dict[str, bool] = Field(default_factory=dict)


class RunReport(RunSummary):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    strategy_name: str
    strategy_version: str
    symbol: str
    exchange: str
    initial_capital: float
    final_equity: float
    metrics: dict[str, Any]
    trades: list[dict[str, Any]]
    equity_curve: list[dict[str, Any]]
    decisions: list[DecisionReceipt]
    costs_summary: dict[str, float]
    execution_events: list[dict[str, Any]]
    warnings: list[str]
    manifest: dict[str, Any]


class Asset(BaseModel):
    id: str
    title: str
    type: str
    exchange: str


ASSETS = [
    Asset(id="TCS", title="Tata Consultancy Services", type="cash_equity", exchange="NSE"),
    Asset(id="NIFTY50TRI", title="NIFTY 50 Total Returns Index", type="index", exchange="NSE"),
    Asset(id="INDIAVIX", title="India VIX", type="volatility_index", exchange="NSE"),
]


def create_research_router(
    data_dir: Path,
    config_path: Path,
    costs_path: Path = DEFAULT_COSTS,
    registry_path: Path = DEFAULT_REGISTRY,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1")

    def registry() -> RunRegistry:
        return RunRegistry(registry_path)

    def get_run(run_id: str) -> dict[str, Any]:
        payload = registry().get(run_id)
        if payload is None:
            raise HTTPException(404, detail={"code": "RUN_NOT_FOUND", "message": "Run not found"})
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1" and payload.get("data_mode") == "historical":
            manifest = payload.get("manifest", {})
            if not (
                manifest.get("competition_submission_permitted") is True
                and manifest.get("rights_status") in {"official_authorized", "licensed_private"}
            ):
                raise HTTPException(
                    403,
                    detail={
                        "code": "DATA_RIGHTS_BLOCKED",
                        "message": "Historical results are not cleared for public serving",
                    },
                )
        return payload

    def run_simulation(split: str) -> dict[str, Any]:
        if not data_dir.is_dir():
            raise HTTPException(
                503, detail={"code": "DATA_UNAVAILABLE", "message": "Configure a data folder first"}
            )
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            validation = validate_dataset(data_dir)
            if validation.data_mode == "historical" and not validation.ready_for_ps:
                raise HTTPException(
                    403,
                    detail={
                        "code": "DATA_RIGHTS_BLOCKED",
                        "message": "Historical runs are not cleared for public serving",
                    },
                )
        try:
            return execute_run(data_dir, split, config_path, costs_path, registry_path)
        except (ValueError, OSError) as exc:
            raise HTTPException(422, detail={"code": "RUN_REJECTED", "message": str(exc)}) from exc

    def contextual(kind: ContextKind) -> dict[str, Any]:
        context = get_context(kind)
        if os.getenv("GEOFLUX_PUBLIC_SERVING") != "1" or context.get("data_mode") == "synthetic":
            return context
        if kind == "macro":
            allowed = [
                item for item in context["items"] if item.get("source_id") in {"worldbank", "cftc"}
            ]
            if allowed:
                return {**context, "items": allowed, "source_status": "partial_public_sources"}
        return {
            **context,
            "items": [],
            "data_mode": "blocked_by_rights",
            "source_status": "blocked_by_rights",
            "message": f"Public display rights for {kind} sources have not been reviewed.",
        }

    @router.get("/backtests", response_model=dict[str, list[RunSummary]])
    def history() -> dict[str, Any]:
        rows = registry().history()
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            for row in rows:
                get_run(row["run_id"])
        return {"items": rows}

    @router.post("/backtests", response_model=RunReport)
    def start_run(request: RunRequest) -> dict[str, Any]:
        return run_simulation(request.split)

    @router.get("/backtests/latest", response_model=RunReport)
    def latest() -> dict[str, Any]:
        rows = registry().history()
        if not rows:
            raise HTTPException(404, detail={"code": "NO_RUNS", "message": "No saved runs"})
        return get_run(rows[0]["run_id"])

    @router.get("/backtests/{run_id}", response_model=RunReport)
    def report(run_id: str) -> dict[str, Any]:
        return get_run(run_id)

    @router.get("/backtests/{run_id}/metrics")
    def metrics(run_id: str) -> dict[str, Any]:
        run = get_run(run_id)
        return {"run_id": run_id, "data_mode": run["data_mode"], "metrics": run["metrics"]}

    @router.get("/backtests/{run_id}/trades")
    def trades(
        run_id: str, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=500)
    ) -> dict[str, Any]:
        run = get_run(run_id)
        rows = run["trades"]
        return {
            "run_id": run_id,
            "data_mode": run["data_mode"],
            "total": len(rows),
            "items": rows[offset : offset + limit],
        }

    @router.get("/backtests/{run_id}/risk-events")
    def risk_events(run_id: str) -> dict[str, Any]:
        run = get_run(run_id)
        return {
            "run_id": run_id,
            "data_mode": run["data_mode"],
            "items": run.get("execution_events", []),
        }

    @router.get("/decision/latest")
    def decision_latest() -> dict[str, Any]:
        rows = registry().history()
        # A recently saved development run can end before an existing validation
        # run. Prefer the latest evaluated session and keep holdout out of browsing.
        rows = sorted(
            (row for row in rows if row.get("split") != "holdout"),
            key=lambda row: row.get("end_date") or "",
            reverse=True,
        )
        run = next(
            (
                payload
                for row in rows
                if (payload := get_run(row["run_id"]))["manifest"].get("run_kind") == "base"
                and payload.get("decisions")
            ),
            None,
        )
        if run is None:
            return {"available": False, "reason": "NO_SAVED_RUN", "data_mode": "not_connected"}
        decisions = run.get("decisions", [])
        return {
            "available": bool(decisions),
            "data_mode": run["data_mode"],
            "run_id": run["run_id"],
            "split": run["split"],
            "decision": decisions[-1] if decisions else None,
            "reason": None if decisions else "NO_DECISIONS",
        }

    def diagnostics(kind: str, request: DiagnosticRequest) -> dict[str, Any]:
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            raise HTTPException(
                403,
                detail={
                    "code": "DATA_RIGHTS_BLOCKED",
                    "message": "Public diagnostics are disabled until data rights are cleared",
                },
            )
        if not data_dir.is_dir():
            raise HTTPException(
                503, detail={"code": "DATA_UNAVAILABLE", "message": "Configure a data folder first"}
            )
        try:
            rows = diagnostic_runs(
                data_dir, request.split, kind, config_path, costs_path, registry_path
            )
        except (ValueError, OSError) as exc:
            raise HTTPException(422, detail={"code": "RUN_REJECTED", "message": str(exc)}) from exc
        return {"kind": kind, "split": request.split, "items": rows}

    @router.post("/diagnostics/ablation")
    def ablation(request: DiagnosticRequest) -> dict[str, Any]:
        return diagnostics("ablation", request)

    @router.post("/diagnostics/slippage")
    def slippage(request: DiagnosticRequest) -> dict[str, Any]:
        return diagnostics("slippage", request)

    @router.get("/market/tcs")
    def market_data(limit: int = Query(100, ge=1, le=1000)) -> dict[str, Any]:
        if not data_dir.is_dir():
            return {"items": [], "data_mode": "not_connected"}
        validation = validate_dataset(data_dir)
        if not validation.ok:
            return {
                "items": [],
                "data_mode": "unavailable",
                "issues": validation.to_dict()["issues"],
            }
        data, manifest = load_market_data(data_dir)
        if (
            os.getenv("GEOFLUX_PUBLIC_SERVING") == "1"
            and manifest.get("data_mode") == "historical"
            and not (
                manifest.get("competition_submission_permitted") is True
                and manifest.get("rights_status") in {"official_authorized", "licensed_private"}
            )
        ):
            raise HTTPException(
                403,
                detail={
                    "code": "DATA_RIGHTS_BLOCKED",
                    "message": "Historical observations are not cleared for public serving",
                },
            )
        # Historical holdout observations are deliberately excluded from browsing.
        if manifest.get("data_mode") != "synthetic":
            data = data[data["date"] < "2024-01-01"]
        return {
            "items": json_value(data.tail(limit).to_dict("records")),
            "data_mode": manifest.get("data_mode", "unverified"),
            "source": manifest.get("provider"),
        }

    @router.get("/analytics/tcs")
    def analytics() -> dict[str, Any]:
        if not data_dir.is_dir():
            return {
                "data_mode": "not_connected",
                "as_of": None,
                "source": None,
                "indicators": [],
                "correlations": [],
                "seasonality": [],
            }
        validation = validate_dataset(data_dir)
        if not validation.ok:
            return {
                "data_mode": "unavailable",
                "as_of": None,
                "source": None,
                "indicators": [],
                "correlations": [],
                "seasonality": [],
            }
        data, manifest = load_market_data(data_dir)
        if (
            os.getenv("GEOFLUX_PUBLIC_SERVING") == "1"
            and manifest.get("data_mode") == "historical"
            and not (
                manifest.get("competition_submission_permitted") is True
                and manifest.get("rights_status") in {"official_authorized", "licensed_private"}
            )
        ):
            raise HTTPException(
                403,
                detail={
                    "code": "DATA_RIGHTS_BLOCKED",
                    "message": "Historical analytics are not cleared for public serving",
                },
            )
        if manifest.get("data_mode") != "synthetic":
            data = data[data["date"] < "2024-01-01"]
        return tcs_analytics(data, str(manifest.get("data_mode")), str(manifest.get("provider")))

    @router.get("/assets")
    def assets(q: str = "") -> dict[str, Any]:
        query = q.casefold().strip()
        return {
            "items": [
                a.model_dump()
                for a in ASSETS
                if query in f"{a.id} {a.title} {a.exchange}".casefold()
            ],
            "data_mode": "reference",
            "source_status": "instrument_registry",
        }

    @router.get("/assets/{asset_id}")
    def asset_detail(asset_id: str) -> dict[str, Any]:
        for asset in ASSETS:
            if asset.id.casefold() == asset_id.casefold():
                return {"item": asset.model_dump(), "data_mode": "reference"}
        raise HTTPException(404, detail={"code": "ASSET_NOT_FOUND", "message": "Unknown asset"})

    @router.get("/events")
    def events() -> dict[str, Any]:
        return contextual("events")

    @router.get("/events/{event_id}")
    def event_detail(event_id: str) -> dict[str, Any]:
        context = contextual("events")
        for item in context["items"]:
            if item["id"] == event_id:
                return {"item": item, "data_mode": context["data_mode"]}
        raise HTTPException(404, detail={"code": "EVENT_NOT_FOUND", "message": "Event unavailable"})

    @router.get("/events/{event_id}/graph")
    def event_graph(event_id: str) -> dict[str, Any]:
        detail = event_detail(event_id)
        return {
            "event_id": event_id,
            "edges": detail["item"].get("relationships", []),
            "data_mode": detail["data_mode"],
            "interpretation": "Relationships do not establish causation.",
        }

    @router.get("/macro")
    def macro() -> dict[str, Any]:
        return contextual("macro")

    @router.get("/macro/regime")
    def macro_regime() -> dict[str, Any]:
        return labor_inflation_regime(contextual("macro"))

    @router.get("/library/{kind}")
    def library(kind: LibraryKind) -> dict[str, Any]:
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            return {
                "items": [],
                "data_mode": "blocked_by_rights",
                "source_status": "blocked_by_rights",
                "message": (
                    "User-supplied research rights have not been reviewed for public serving."
                ),
            }
        return get_library(kind)

    @router.get("/onchain")
    def onchain() -> dict[str, Any]:
        return contextual("onchain")

    @router.get("/onchain/{chain}/{address}")
    def onchain_address(chain: str, address: str) -> dict[str, Any]:
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            raise HTTPException(
                403,
                detail={
                    "code": "DATA_RIGHTS_BLOCKED",
                    "message": "Blockscout public display terms require review",
                },
            )
        try:
            return lookup_address(chain, address)
        except ValueError as exc:
            raise HTTPException(
                422, detail={"code": "ADDRESS_LOOKUP_REJECTED", "message": str(exc)}
            ) from exc
        except OSError as exc:
            raise HTTPException(
                503,
                detail={
                    "code": "BLOCKSCOUT_UNAVAILABLE",
                    "message": "Configured explorer did not return a usable response",
                },
            ) from exc

    @router.get("/defi/{product}")
    def defi_product(product: str) -> dict[str, Any]:
        if product not in PRODUCTS:
            raise HTTPException(404, detail="Unknown DeFi product")
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            return {
                "items": [],
                "data_mode": "blocked_by_rights",
                "source_status": "blocked_by_rights",
                "provider": "defillama",
                "rights_status": "provider_terms_review",
                "message": "Review provider terms before serving this snapshot publicly.",
            }
        return get_snapshot(product)

    @router.get("/prediction-markets")
    def prediction_markets() -> dict[str, Any]:
        return contextual("prediction_markets")

    @router.get("/sources")
    def sources() -> dict[str, Any]:
        kinds: tuple[ContextKind, ...] = ("events", "macro", "onchain", "prediction_markets")
        # Provider calls can each take several seconds. Inspect them concurrently.
        with ThreadPoolExecutor(max_workers=len(kinds)) as executor:
            contexts = list(executor.map(get_context, kinds))
        items = [
            {
                "kind": kind,
                "source_status": context["source_status"],
                "data_mode": context["data_mode"],
                "as_of": context["as_of"],
                "provider_status": context.get("provider_status", {}),
                "rights_status": {
                    "events": "publisher_terms_review",
                    "macro": "mixed_provider_terms",
                    "onchain": "provider_terms_review",
                    "prediction_markets": "terms_and_jurisdiction_review",
                }[kind],
            }
            for kind, context in zip(kinds, contexts, strict=True)
        ]
        if os.getenv("GEOFLUX_PUBLIC_SERVING") == "1":
            items.extend(
                {
                    "kind": f"defillama_{product}",
                    "source_status": "blocked_by_rights",
                    "data_mode": "blocked_by_rights",
                    "as_of": None,
                    "rights_status": "provider_terms_review",
                }
                for product in PRODUCTS
            )
        else:
            with ThreadPoolExecutor(max_workers=len(PRODUCTS)) as executor:
                snapshots = list(executor.map(get_snapshot, PRODUCTS))
            items.extend(
                {
                    "kind": f"defillama_{product}",
                    "source_status": snapshot["source_status"],
                    "data_mode": snapshot["data_mode"],
                    "as_of": snapshot.get("retrieved_at"),
                    "rights_status": snapshot.get("rights_status"),
                    "error": snapshot.get("error"),
                }
                for product, snapshot in zip(PRODUCTS, snapshots, strict=True)
            )
        return {"items": items}

    @router.get("/quant-lab/monte-carlo/{run_id}")
    def quant_monte_carlo(
        run_id: str,
        iterations: int = Query(500, ge=100, le=2000),
    ) -> dict[str, Any]:
        run = get_run(run_id)
        return {
            "run_id": run_id,
            "data_mode": run["data_mode"],
            **monte_carlo_bootstrap(
                run.get("trades", []),
                float(run.get("initial_capital", 1_000_000.0)),
                iterations=iterations,
            ),
        }

    @router.get("/quant-lab/overview")
    def quant_lab_overview(
        gamma: float = Query(0.1, gt=0.0, le=2.0),
        max_inventory: int = Query(5, ge=1, le=50),
    ) -> dict[str, Any]:
        if not data_dir.is_dir():
            return {"available": False, "data_mode": "not_connected"}
        validation = validate_dataset(data_dir)
        if not validation.ok:
            return {"available": False, "data_mode": "unavailable"}
        data, manifest = load_market_data(data_dir)
        data_mode = str(manifest.get("data_mode", "unverified"))
        if (
            os.getenv("GEOFLUX_PUBLIC_SERVING") == "1"
            and data_mode == "historical"
            and not (
                manifest.get("competition_submission_permitted") is True
                and manifest.get("rights_status") in {"official_authorized", "licensed_private"}
            )
        ):
            raise HTTPException(
                403,
                detail={
                    "code": "DATA_RIGHTS_BLOCKED",
                    "message": "Historical quant research is not cleared for public serving",
                },
            )
        if data_mode != "synthetic":
            data = data[data["date"] < "2024-01-01"]
        return {
            "available": True,
            "data_mode": data_mode,
            "source": manifest.get("provider"),
            "competition_core_isolated": True,
            "covariance_frontier": covariance_and_frontier(data),
            "spread_monitor": spread_pairs_monitor(data),
            "walk_forward": walk_forward_pre_holdout(data, config_path, costs_path, data_mode),
            "market_making": market_making_quote_sim(
                data, gamma=gamma, max_inventory=max_inventory
            ),
        }

    return router
