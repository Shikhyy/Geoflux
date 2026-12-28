from __future__ import annotations

from apps.api.geoflux_api import blockscout


def test_decimal_safe_amount_keeps_integer_precision():
    assert blockscout._amount("123456789012345678901", 18) == "123.456789012345678901"
    assert blockscout._amount("12", 255) is not None
    assert blockscout._amount("-1", 18) is None
    assert blockscout._amount("1", -1) is None


def test_address_lookup_separates_chain_and_raw_token_units(monkeypatch):
    urls = []

    def fake_json(url):
        urls.append(url)
        if "/tokens" in url and "token-transfers" not in url:
            return [
                {
                    "value": "1200001",
                    "token": {
                        "address_hash": "0x" + "1" * 40,
                        "name": "Example token",
                        "symbol": "EX",
                        "decimals": 6,
                    },
                }
            ]
        if "token-transfers" in url:
            return {
                "items": [
                    {
                        "tx_hash": "0xabc",
                        "block_number": 10,
                        "timestamp": "2026-01-01T00:00:00Z",
                        "from": {"hash": "0xfrom"},
                        "to": {"hash": "0xto"},
                        "token": {"address_hash": "0xtoken", "symbol": "EX", "decimals": "6"},
                        "total": "1000000",
                    }
                ]
            }
        return {"coin_balance": "2500000000000000000", "coin_symbol": "ETH"}

    monkeypatch.setattr(blockscout, "_json", fake_json)
    address = "0x" + "a" * 40
    result = blockscout.lookup_address("base", address)
    assert result["chain_id"] == 8453
    assert result["native_balance"] == "2.5"
    assert result["tokens"][0]["raw_balance"] == "1200001"
    assert result["tokens"][0]["normalized_balance"] == "1.200001"
    assert result["transfers"][0]["quantity"] == "1"
    assert result["transfers"][0]["chain_id"] == 8453
    assert all("base.blockscout.com" in url for url in urls)


def test_address_lookup_rejects_unknown_chain_and_bad_address():
    try:
        blockscout.lookup_address("arbitrum", "0x" + "0" * 40)
    except ValueError as exc:
        assert "chains" in str(exc)
    else:
        raise AssertionError("Unknown chains must be rejected")
    try:
        blockscout.lookup_address("ethereum", "not an address")
    except ValueError as exc:
        assert "20-byte" in str(exc)
    else:
        raise AssertionError("Invalid addresses must be rejected")
