from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class RegistryConflict(ValueError):
    """The requested holdout has already been consumed or registered differently."""


class RunRegistry:
    """Local durable run records and a one-use holdout register."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS holdouts (
                    dataset_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                    registered_at TEXT NOT NULL, consumed_at TEXT
                );
            """)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def register(self, dataset_id: str, fingerprint: str) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT fingerprint, consumed_at FROM holdouts WHERE dataset_id = ?", (dataset_id,)
            ).fetchone()
            if row:
                if row[1] or row[0] != fingerprint:
                    raise RegistryConflict(
                        "Holdout already consumed or registered with a different fingerprint"
                    )
                return
            connection.execute(
                "INSERT INTO holdouts VALUES (?, ?, ?, NULL)", (dataset_id, fingerprint, utc_now())
            )

    def consume(self, dataset_id: str, fingerprint: str) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT fingerprint, consumed_at FROM holdouts WHERE dataset_id = ?", (dataset_id,)
            ).fetchone()
            if not row or row[0] != fingerprint or row[1]:
                raise RegistryConflict(
                    "Holdout must be preregistered with this fingerprint and remain unused"
                )
            connection.execute(
                "UPDATE holdouts SET consumed_at = ? WHERE dataset_id = ?", (utc_now(), dataset_id)
            )

    def save(self, run_id: str, created_at: str, payload: dict[str, Any]) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO runs VALUES (?, ?, ?)",
                (run_id, created_at, json.dumps(payload, allow_nan=False)),
            )

    def get(self, run_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT payload FROM runs WHERE id = ?", (run_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def history(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT payload FROM runs ORDER BY created_at DESC"
            ).fetchall()
        keys = (
            "run_id",
            "created_at_utc",
            "split",
            "data_mode",
            "start_date",
            "end_date",
            "total_return_pct",
        )
        return [
            {key: payload.get(key) for key in keys}
            for (raw,) in rows
            for payload in [json.loads(raw)]
        ]
