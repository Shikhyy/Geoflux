"""Read-only, on-demand address observations for Ethereum and Base."""

from __future__ import annotations

import json
import os
import re
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.request import Request, urlopen

CHAINS = {
    "ethereum": (1, "https://eth.blockscout.com/api/v2"),
    "base": (8453, "https://base.blockscout.com/api/v2"),
}
ADDRESS = re.compile(r"^0x[0-9a-fA-F]{40}$")


def _json(url: str) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "GEOFLUX-local-research/1.0"}
    key = os.getenv("BLOCKSCOUT_API_KEY")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    with urlopen(Request(url, headers=headers), timeout=8) as response:
        return json.load(response)


def _amount(raw: Any, decimals: Any) -> str | None:
    if not isinstance(raw, str) or not raw.isdigit():
        return None
    try:
        places = int(decimals)
    except (TypeError, ValueError):
        return None
    if places < 0 or places > 255:
        return None
    try:
        return format(Decimal(raw) / (Decimal(10) ** places), "f")
    except (InvalidOperation, OverflowError):
        return None


def lookup_address(chain: str, address: str) -> dict[str, Any]:
    if chain not in CHAINS:
        raise ValueError("Supported chains are ethereum and base")
    if not ADDRESS.fullmatch(address):
        raise ValueError("Address must be a 20-byte hexadecimal EVM address")
    chain_id, base = CHAINS[chain]
    if os.getenv("BLOCKSCOUT_API_KEY"):
        base = f"https://api.blockscout.com/{chain_id}/api/v2"
    record = _json(f"{base}/addresses/{address}")
    if not isinstance(record, dict):
        raise ValueError("Unexpected Blockscout address response")
    balance = _amount(record.get("coin_balance"), 18)
    token_path = "token-balances" if os.getenv("BLOCKSCOUT_API_KEY") else "tokens"
    tokens = _json(f"{base}/addresses/{address}/{token_path}")
    if not isinstance(tokens, list):
        raise ValueError("Unexpected Blockscout token balance response")
    items = []
    for item in tokens[:100]:
        if not isinstance(item, dict):
            continue
        token = item.get("token")
        if not isinstance(token, dict):
            continue
        items.append(
            {
                "contract_address": token.get("address_hash"),
                "name": token.get("name"),
                "symbol": token.get("symbol"),
                "decimals": token.get("decimals"),
                "raw_balance": item.get("value"),
                "normalized_balance": _amount(item.get("value"), token.get("decimals")),
                "source": "blockscout",
                "chain_id": chain_id,
            }
        )
    raw_transfers = _json(f"{base}/addresses/{address}/token-transfers?type=ERC-20&limit=50")
    transfer_rows = (
        raw_transfers.get("items", []) if isinstance(raw_transfers, dict) else raw_transfers
    )
    transfers = []
    if isinstance(transfer_rows, list):
        for transfer in transfer_rows[:50]:
            if not isinstance(transfer, dict):
                continue
            token = transfer.get("token")
            if not isinstance(token, dict):
                token = {}
            block = transfer.get("block_number")
            transfers.append(
                {
                    "transaction_hash": transfer.get("tx_hash"),
                    "block_number": block if isinstance(block, int) else None,
                    "timestamp": transfer.get("timestamp"),
                    "from_address": (transfer.get("from") or {}).get("hash")
                    if isinstance(transfer.get("from"), dict)
                    else None,
                    "to_address": (transfer.get("to") or {}).get("hash")
                    if isinstance(transfer.get("to"), dict)
                    else None,
                    "contract_address": token.get("address_hash"),
                    "symbol": token.get("symbol"),
                    "raw_quantity": transfer.get("total"),
                    "decimals": token.get("decimals"),
                    "quantity": _amount(transfer.get("total"), token.get("decimals")),
                    "chain_id": chain_id,
                    "finality": "indexed_confirmation_status_unavailable",
                }
            )
    return {
        "chain": chain,
        "chain_id": chain_id,
        "address": address,
        "native_balance_wei": record.get("coin_balance"),
        "native_balance": balance,
        "native_symbol": record.get("coin_symbol"),
        "tokens": items,
        "transfers": transfers,
        "source": base,
        "quality_status": "provisional",
        "data_mode": "snapshot",
        "retrieved_at": datetime.now(UTC).isoformat(),
        "identity_label": None,
    }
