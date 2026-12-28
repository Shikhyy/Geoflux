"""Download raw TCS EOD data for local candidate research only.

This is not an official NSE import or a grant of rights to publish the data.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

ENDPOINT = "https://api.tejhq.dev/v1/ohlcv/nse/TCS"
ISIN = "INE467B01029"
FIELDS = ("TIMESTAMP", "SYMBOL", "SERIES", "ISIN", "OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY")


def month_windows(start: date, end: date) -> Iterator[tuple[date, date]]:
    if start > end:
        raise ValueError("End date precedes start date")
    cursor = start
    while cursor <= end:
        last = date(cursor.year, cursor.month, calendar.monthrange(cursor.year, cursor.month)[1])
        yield cursor, min(last, end)
        if last >= end:
            break
        cursor = date.fromordinal(last.toordinal() + 1)


def normalize(payload: Any, start: date, end: date) -> list[dict[str, Any]]:
    """Accept the documented data envelope or a list. Reject ambiguous rows."""
    rows = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise ValueError("Expected a data array in the TejHQ response")
    normalized = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected an OHLCV object")
        if (row.get("symbol"), row.get("series"), row.get("isin")) != ("TCS", "EQ", ISIN):
            raise ValueError("Missing or unexpected TCS EQ identity")
        try:
            day = date.fromisoformat(str(row["date"]))
            values = [float(row[key]) for key in ("open", "high", "low", "close", "volume")]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Malformed date or OHLCV values") from exc
        if not start <= day <= end or day.isoformat() in seen:
            raise ValueError("Duplicate or out-of-window session")
        op, high, low, close, volume = values
        if (
            not all(math.isfinite(v) for v in values)
            or min(op, high, low, close) <= 0
            or low > min(op, close)
            or high < max(op, close)
            or low > high
            or volume < 0
            or not volume.is_integer()
        ):
            raise ValueError("Invalid OHLCV values")
        seen.add(day.isoformat())
        normalized.append(
            dict(
                zip(
                    FIELDS,
                    (day.isoformat(), "TCS", "EQ", ISIN, op, high, low, close, int(volume)),
                    strict=True,
                )
            )
        )
    return normalized


def fetch(url: str, attempts: int = 4) -> bytes:
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return bytes(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise
            retry = exc.headers.get("Retry-After", "")
            delay = int(retry) if retry.isdigit() else 2**attempt
            if delay > 60:
                raise RuntimeError("Provider requests a longer wait; retry later") from exc
            time.sleep(delay)
        except urllib.error.URLError:
            if attempt == attempts - 1:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("No request attempts made")


def download(start: date, end: date, output: Path) -> None:
    windows = list(month_windows(start, end))
    if len(windows) > 450:
        raise ValueError("Split the range to stay below the published daily request allowance")
    output.mkdir(parents=True, exist_ok=False)
    raw_dir = output / "raw"
    raw_dir.mkdir()
    inventory: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    manifest_path = output / "candidate_manifest.json"
    manifest: dict[str, Any] = {
        "status": "incomplete",
        "data_status": "candidate_external_research",
        "source": "TejHQ raw NSE EOD",
        "source_url": ENDPOINT,
        "terms_url": "https://tejhq.dev/data-terms",
        "series": "TCS_NSE_EQ",
        "isin": ISIN,
        "price_basis": "raw",
        "official_authorized": False,
        "redistribution_authorized": False,
        "requested_start": start.isoformat(),
        "requested_end": end.isoformat(),
        "responses": inventory,
    }
    try:
        for index, (first, last) in enumerate(windows):
            if index:
                time.sleep(2.1)
            query = urllib.parse.urlencode({"from": first.isoformat(), "to": last.isoformat()})
            url = f"{ENDPOINT}?{query}"
            body = fetch(url)
            path = raw_dir / f"TCS_{first:%Y-%m}.json"
            path.write_bytes(body)
            inventory.append(
                {
                    "file": str(path.relative_to(output)),
                    "source_url": url,
                    "retrieved_at_utc": datetime.now(UTC).isoformat(),
                    "sha256": hashlib.sha256(body).hexdigest(),
                }
            )
            rows.extend(normalize(json.loads(body), first, last))
        if not rows:
            raise ValueError("No sessions returned")
        rows.sort(key=lambda row: row["TIMESTAMP"])
        target = output / "TCS_TejHQ_CANDIDATE.csv"
        with target.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        manifest.update(
            status="downloaded_unverified",
            rows=len(rows),
            normalized_file=target.name,
            normalized_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        )
    finally:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-date", default="2020-07-01")
    parser.add_argument("--to-date", required=True, help="Latest completed session, YYYY-MM-DD")
    parser.add_argument("--out", type=Path, required=True, help="New private local directory")
    parser.add_argument(
        "--personal-research",
        action="store_true",
        help="Confirm intended use is permitted personal research",
    )
    args = parser.parse_args()
    if not args.personal_research:
        parser.error("Review provider and exchange terms, then confirm --personal-research")
    download(date.fromisoformat(args.from_date), date.fromisoformat(args.to_date), args.out)
    print(f"Candidate saved to {args.out}; independent evidence is still required.")


if __name__ == "__main__":
    main()
