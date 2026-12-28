"""Public, read-only prediction-market discovery and order-book summaries."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode


def number(value: Any) -> float | None:
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def market_pages(fetch: Callable[[str], Any], pages: int = 2) -> list[dict[str, Any]]:
    """Read a bounded number of Gamma keyset pages, stopping on repeated cursors."""
    rows: list[dict[str, Any]] = []
    cursor: str | None = None
    seen_cursors: set[str] = set()
    seen_ids: set[str] = set()
    for _ in range(max(1, min(pages, 5))):
        params = {"closed": "false", "limit": "20"}
        if cursor:
            params["after_cursor"] = cursor
        payload = fetch("https://gamma-api.polymarket.com/markets/keyset?" + urlencode(params))
        if not isinstance(payload, dict) or not isinstance(payload.get("markets"), list):
            raise ValueError("Unexpected Gamma market page")
        for row in payload["markets"]:
            if not isinstance(row, dict) or not row.get("id"):
                continue
            key = str(row["id"])
            if key not in seen_ids:
                rows.append(row)
                seen_ids.add(key)
        next_cursor = payload.get("next_cursor")
        if not isinstance(next_cursor, str) or not next_cursor or next_cursor in seen_cursors:
            break
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    return rows


def book_summary(payload: Any, token_id: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Unexpected order book response")
    asset = payload.get("asset_id")
    if asset is not None and str(asset) != token_id:
        raise ValueError("Order book token mismatch")

    def levels(name: str) -> list[tuple[float, float]]:
        entries = payload.get(name)
        if not isinstance(entries, list):
            return []
        result = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            price, size = number(entry.get("price")), number(entry.get("size"))
            if price is not None and size is not None and 0 <= price <= 1 and size > 0:
                result.append((price, size))
        return result

    bids, asks = levels("bids"), levels("asks")
    bid = max(bids, default=None, key=lambda level: level[0])
    ask = min(asks, default=None, key=lambda level: level[0])
    return {
        "token_id": token_id,
        "best_bid": bid[0] if bid else None,
        "bid_size": bid[1] if bid else None,
        "best_ask": ask[0] if ask else None,
        "ask_size": ask[1] if ask else None,
        "spread": ask[0] - bid[0] if bid and ask and ask[0] >= bid[0] else None,
        "provider_timestamp": payload.get("timestamp"),
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
