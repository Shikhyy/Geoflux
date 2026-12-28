"""Bounded, revision-preserving contextual DeFi snapshots. Never used by the strategy."""

from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import threading
import time
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
QUERY = "?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true"
PRODUCTS = {
    "chains": "https://api.llama.fi/v2/chains",
    "protocols": "https://api.llama.fi/protocols",
    "stablecoins": "https://stablecoins.llama.fi/stablecoins?includePrices=true",
    "dex": "https://api.llama.fi/overview/dexs" + QUERY,
    "fees": "https://api.llama.fi/overview/fees" + QUERY,
}
PRO_PATHS = {
    "chains": "/api/v2/chains",
    "protocols": "/api/protocols",
    "stablecoins": "/stablecoins/stablecoins?includePrices=true",
    "dex": "/api/overview/dexs" + QUERY,
    "fees": "/api/overview/fees" + QUERY,
}
TTL = timedelta(minutes=15)
FAILURE_COOLDOWN = timedelta(seconds=60)
_LOCK = threading.Lock()


def _number(value: Any) -> float | None:
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def normalize(product: str, payload: Any, source_url: str | None = None) -> list[dict[str, Any]]:
    """Return bounded records, retaining provider identities and distinct units."""
    if product in {"chains", "protocols"}:
        rows = payload
    elif product == "stablecoins":
        rows = payload.get("peggedAssets") if isinstance(payload, dict) else None
    else:
        rows = payload.get("protocols") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise ValueError("Unexpected provider response shape")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("name")
        identity = (
            (row.get("chainId") or name)
            if product == "chains"
            else (row.get("id") or row.get("slug"))
        )
        if not isinstance(name, str) or not identity:
            continue
        key = str(identity)
        if key in seen:
            continue
        seen.add(key)
        if product == "chains":
            values = {"chain": name, "tvl_usd": _number(row.get("tvl"))}
        elif product == "protocols":
            values = {
                "protocol_id": key,
                "category": row.get("category"),
                "tvl_usd": _number(row.get("tvl")),
                "chains": row.get("chains"),
                "change_1d_pct": _number_signed(row.get("change_1d")),
            }
        elif product == "stablecoins":
            peg = row.get("pegType")
            circulating = row.get("circulating")
            supply = (
                circulating.get(peg)
                if isinstance(circulating, dict) and isinstance(peg, str)
                else None
            )
            values = {
                "asset_id": key,
                "symbol": row.get("symbol"),
                "peg_type": peg,
                "circulating_peg_units": _number(supply),
                "price_usd": _number(row.get("price")),
                "chain": row.get("chain"),
                "address": row.get("address"),
            }
        else:
            values = {
                "protocol_id": key,
                "volume_24h_usd" if product == "dex" else "fees_24h_usd": _number(
                    row.get("total24h")
                ),
                "volume_7d_usd" if product == "dex" else "fees_7d_usd": _number(row.get("total7d")),
                "chains": row.get("chains"),
            }
        result.append(
            {
                "id": f"defillama-{product}-{key}",
                "title": name,
                "source_id": "defillama",
                "source_url": source_url or PRODUCTS[product],
                "observed_at": None,
                "frequency": "provider snapshot",
                "quality_status": "provisional",
                "values": values,
            }
        )
        if len(result) >= 200:
            break
    return result


def _number_signed(value: Any) -> float | None:
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _fetch(product: str) -> bytes:
    api_key = os.getenv("DEFILLAMA_API_KEY")
    url = f"https://pro-api.llama.fi{PRO_PATHS[product]}" if api_key else PRODUCTS[product]
    headers = {"User-Agent": "GEOFLUX-local-research/1.0"}
    if api_key:
        headers["x-api-key"] = api_key
    request = Request(url, headers=headers)
    for attempt in range(2):
        try:
            with urlopen(request, timeout=8) as response:
                raw = response.read(16 * 1024 * 1024 + 1)
                if not isinstance(raw, bytes):
                    raise ValueError("Provider response is not bytes")
                if len(raw) > 16 * 1024 * 1024:
                    raise ValueError("Provider response exceeds snapshot limit")
                return raw
        except HTTPError as exc:
            if exc.code not in {429, 502, 503, 504} or attempt:
                raise
        except (URLError, TimeoutError):
            if attempt:
                raise
        time.sleep(0.5)
    raise RuntimeError("Unreachable")


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots (
            product TEXT NOT NULL, content_hash TEXT NOT NULL, retrieved_at TEXT NOT NULL,
            raw_hash TEXT NOT NULL, items TEXT NOT NULL,
            PRIMARY KEY(product, content_hash)
        );
        CREATE INDEX IF NOT EXISTS snapshot_time ON snapshots(product, retrieved_at);
        CREATE TABLE IF NOT EXISTS health (
            product TEXT PRIMARY KEY, attempted_at TEXT NOT NULL, error TEXT
        );
    """)
    return conn


def _parse_time(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def get_snapshot(product: str, path: Path | None = None) -> dict[str, Any]:
    if product not in PRODUCTS:
        raise ValueError("Unknown DeFi product")
    source_url = (
        f"https://pro-api.llama.fi{PRO_PATHS[product]}"
        if os.getenv("DEFILLAMA_API_KEY")
        else PRODUCTS[product]
    )
    now = datetime.now(UTC)
    base: dict[str, Any] = {
        "items": [],
        "data_mode": "not_connected",
        "source_status": "not_configured",
        "as_of": now.isoformat(),
        "provider": "defillama",
        "source_url": source_url,
        "rights_status": "provider_terms_review",
    }
    if os.getenv("GEOFLUX_CONTEXT_FIXTURE") == "1":
        try:
            fixture = json.loads((ROOT / "data/context/defi-synthetic.json").read_text())
            items = normalize(product, fixture[product])
            for item in items:
                item.update(quality_status="synthetic", ingested_at=None)
            return {**base, "items": items, "data_mode": "synthetic", "source_status": "fixture"}
        except (OSError, ValueError, KeyError):
            return {**base, "source_status": "fixture_unavailable"}
    if "defillama" not in {
        p.strip().lower() for p in os.getenv("GEOFLUX_CONTEXT_PROVIDERS", "").split(",")
    }:
        return base
    db = path or Path(os.getenv("GEOFLUX_CONTEXT_STORE", str(ROOT / "reports/context.sqlite")))
    # Serialize refreshes so concurrent page requests share the same persisted snapshot.
    with _LOCK, closing(_connect(db)) as conn, conn:
        snapshot = conn.execute(
            "SELECT retrieved_at, raw_hash, items FROM snapshots WHERE product=? "
            "ORDER BY retrieved_at DESC LIMIT 1",
            (product,),
        ).fetchone()
        health = conn.execute(
            "SELECT attempted_at, error FROM health WHERE product=?", (product,)
        ).fetchone()
        retrieved = _parse_time(snapshot[0]) if snapshot else None
        attempted = _parse_time(health[0]) if health else None
        error = health[1] if health else None
        fresh = retrieved is not None and now - retrieved < TTL
        cooling = attempted is not None and now - attempted < FAILURE_COOLDOWN and error is not None
        status = "cached" if fresh else "stale" if snapshot else "unavailable"
        if not fresh and not cooling:
            try:
                raw = _fetch(product)
                items = normalize(product, json.loads(raw), source_url)
                if not items:
                    raise ValueError("No valid observations")
                encoded = json.dumps(items, sort_keys=True, allow_nan=False)
                content_hash = hashlib.sha256(encoded.encode()).hexdigest()
                raw_hash = hashlib.sha256(raw).hexdigest()
                raw_dir = db.parent / "raw" / "defillama"
                raw_dir.mkdir(parents=True, exist_ok=True)
                raw_path = raw_dir / f"{raw_hash}.json"
                if not raw_path.exists():
                    temporary = raw_path.with_suffix(".tmp")
                    temporary.write_bytes(raw)
                    temporary.replace(raw_path)
                # A repeated snapshot updates its retrieval time without replacing its content.
                conn.execute(
                    "INSERT INTO snapshots VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(product, content_hash) "
                    "DO UPDATE SET retrieved_at=excluded.retrieved_at, raw_hash=excluded.raw_hash",
                    (product, content_hash, now.isoformat(), raw_hash, encoded),
                )
                conn.execute(
                    "DELETE FROM snapshots WHERE product=? AND content_hash NOT IN "
                    "(SELECT content_hash FROM snapshots WHERE product=? "
                    "ORDER BY retrieved_at DESC LIMIT 100)",
                    (product, product),
                )
                snapshot = (now.isoformat(), raw_hash, encoded)
                retrieved, error, status = now, None, "available"
            except (OSError, ValueError, TypeError, OverflowError) as exc:
                error = f"Provider request or response failed ({type(exc).__name__})"
                status = "stale" if snapshot else "unavailable"
            conn.execute(
                "INSERT INTO health VALUES (?, ?, ?) ON CONFLICT(product) DO UPDATE SET "
                "attempted_at=excluded.attempted_at, error=excluded.error",
                (product, now.isoformat(), error),
            )
            attempted = now
        items = json.loads(snapshot[2]) if snapshot else []
        for item in items:
            item["ingested_at"] = retrieved.isoformat() if retrieved else None
            if status == "stale":
                item["quality_status"] = "stale"
        return {
            **base,
            "items": items,
            "data_mode": "cached"
            if status in {"cached", "stale"}
            else "provider"
            if status == "available"
            else "provider_unavailable",
            "source_status": status,
            "retrieved_at": retrieved.isoformat() if retrieved else None,
            "last_attempt_at": attempted.isoformat() if attempted else None,
            "raw_hash": snapshot[1] if snapshot else None,
            "error": error,
        }
