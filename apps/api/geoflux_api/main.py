from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from geoflux_engine.data import validate_dataset

from .research_routes import create_research_router

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = Path(os.getenv("GEOFLUX_DATA_DIR", ROOT / "data" / "inbox" / "tcs_nse"))
CONFIG_PATH = Path(os.getenv("GEOFLUX_CONFIG", ROOT / "config" / "strategy.yaml"))
REPORT_PATH = ROOT / "reports" / "latest" / "report.json"

app = FastAPI(
    title="GEOFLUX API",
    version="0.1.0",
    description="Read-only API for GEOFLUX Decision Lab and market-intelligence terminal.",
)

allowed_origins = os.getenv("GEOFLUX_CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "geoflux-api",
        "version": "0.1.0",
        "mode": "read_only_simulation",
    }


@app.get("/api/v1/strategy")
def strategy() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise HTTPException(status_code=503, detail="Strategy configuration is unavailable")
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    return {
        "strategy": config.get("strategy", {}),
        "factors": config.get("factors", {}),
        "decisions": config.get("decisions", {}),
        "risk": config.get("risk", {}),
        "competition_scope": "Dumroo Problem 1 — five-factor TCS/NSE daily cash-equity simulation",
    }


@app.get("/api/v1/data/status")
def data_status() -> dict[str, Any]:
    if not DATA_DIR.exists():
        return {
            "available": False,
            "data_mode": "not_connected",
            "path_configured": True,
            "instrument_coverage": {
                "tcs": {"rows": 0, "first": None, "last": None},
                "nifty_50_tri_rows": 0,
                "india_vix_rows": 0,
                "session_calendar_rows": 0,
            },
            "source_reliability_status": "unverified",
            "rights_status": "unknown",
            "competition_submission_permitted": False,
            "corporate_action_reconciliation_status": "unavailable",
            "session_calendar_status": "unavailable",
            "cost_evidence_status": "not_attached",
            "holdout_registration_status": "not_checked",
            "dataset_fingerprint": None,
            "source_retrieved_at_utc": None,
            "message": (
                "No data folder is configured. Add authorized source files "
                "using docs/DATA_CONTRACTS.md."
            ),
        }
    report = validate_dataset(DATA_DIR)
    payload = report.to_dict()
    payload["available"] = report.ok
    payload["ready_for_ps"] = report.ready_for_ps
    payload["data_dir_name"] = DATA_DIR.name
    payload["message"] = (
        "Synthetic fixture only"
        if report.data_mode == "synthetic"
        else "Unofficial research data (Yahoo Finance)"
        if report.data_mode == "research"
        else (
            "Data validated and PS-ready"
            if report.ready_for_ps
            else ("Data valid but not yet PS-ready" if report.ok else "Data validation failed")
        )
    )
    return payload


app.include_router(create_research_router(DATA_DIR, CONFIG_PATH))
