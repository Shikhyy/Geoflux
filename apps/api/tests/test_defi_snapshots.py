from __future__ import annotations

import hashlib
import json
from pathlib import Path

from apps.api.geoflux_api import defi_snapshots as defi


def test_normalize_stablecoin_keeps_peg_units_and_chain_contract_identity():
    rows = defi.normalize(
        "stablecoins",
        {
            "peggedAssets": [
                {
                    "id": 1,
                    "name": "Example USD",
                    "symbol": "USDx",
                    "pegType": "peggedUSD",
                    "circulating": {"peggedUSD": 125.5},
                    "price": 0.99,
                    "chain": "Ethereum",
                    "address": "0xabc",
                }
            ]
        },
    )
    assert rows[0]["values"] == {
        "asset_id": "1",
        "symbol": "USDx",
        "peg_type": "peggedUSD",
        "circulating_peg_units": 125.5,
        "price_usd": 0.99,
        "chain": "Ethereum",
        "address": "0xabc",
    }


def test_normalize_rejects_bad_shape_and_nonfinite_values():
    try:
        defi.normalize("protocols", {"protocols": "unexpected"})
    except ValueError as exc:
        assert "shape" in str(exc)
    else:
        raise AssertionError("Unexpected response shape should fail")
    rows = defi.normalize("protocols", [{"id": 1, "name": "A", "tvl": "NaN"}])
    assert rows[0]["values"]["tvl_usd"] is None


def test_snapshot_persists_raw_hash_and_returns_cached_data(tmp_path: Path, monkeypatch):
    raw = json.dumps([{"id": 1, "name": "Sample", "tvl": 23}]).encode()
    monkeypatch.setenv("GEOFLUX_CONTEXT_PROVIDERS", "defillama")
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.setattr(defi, "_fetch", lambda product: raw)
    db = tmp_path / "context.sqlite"
    first = defi.get_snapshot("protocols", db)
    second = defi.get_snapshot("protocols", db)
    assert first["source_status"] == "available"
    assert second["source_status"] == "cached"
    assert second["items"][0]["values"]["tvl_usd"] == 23
    assert second["raw_hash"] == hashlib.sha256(raw).hexdigest()
    raw_file = tmp_path / "raw/defillama" / f"{second['raw_hash']}.json"
    assert raw_file.read_bytes() == raw


def test_failure_returns_explicit_stale_cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("GEOFLUX_CONTEXT_PROVIDERS", "defillama")
    monkeypatch.delenv("GEOFLUX_CONTEXT_FIXTURE", raising=False)
    monkeypatch.setattr(defi, "_fetch", lambda product: b'[{"id":"1","name":"A","tvl":4}]')
    db = tmp_path / "context.sqlite"
    first = defi.get_snapshot("protocols", db)
    assert first["source_status"] == "available"
    with defi._LOCK, defi.closing(defi._connect(db)) as conn, conn:
        conn.execute(
            "UPDATE snapshots SET retrieved_at=? WHERE product='protocols'",
            ("2000-01-01T00:00:00+00:00",),
        )
    monkeypatch.setattr(defi, "_fetch", lambda product: (_ for _ in ()).throw(OSError()))
    stale = defi.get_snapshot("protocols", db)
    assert stale["source_status"] == "stale"
    assert stale["items"][0]["quality_status"] == "stale"
