from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_key TEXT NOT NULL UNIQUE,
    ts TEXT NOT NULL,
    source TEXT NOT NULL,
    project TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cache_write_tokens INTEGER NOT NULL DEFAULT 0,
    cache_read_tokens INTEGER NOT NULL DEFAULT 0,
    cost REAL NOT NULL DEFAULT 0,
    price_matched TEXT NOT NULL DEFAULT '',
    price_estimated INTEGER NOT NULL DEFAULT 0,
    raw TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_usage_ts ON usage_events(ts);
CREATE INDEX IF NOT EXISTS idx_usage_model ON usage_events(model);
CREATE INDEX IF NOT EXISTS idx_usage_project ON usage_events(project);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

COLUMNS = (
    "event_key", "ts", "source", "project", "model",
    "input_tokens", "output_tokens", "cache_write_tokens", "cache_read_tokens",
    "cost", "price_matched", "price_estimated", "raw",
)


class Database:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def insert(self, events: list[dict[str, Any]]) -> int:
        if not events:
            return 0
        self.initialize()
        sql = f"""
            INSERT OR IGNORE INTO usage_events ({', '.join(COLUMNS)})
            VALUES ({', '.join(':' + c for c in COLUMNS)})
        """
        payload = [{c: event.get(c, "" if c in {"price_matched", "raw"} else 0) for c in COLUMNS} for event in events]
        with self.connect() as conn:
            before = conn.total_changes
            conn.executemany(sql, payload)
            return conn.total_changes - before

    def rows(
        self,
        *,
        since: str | None = None,
        source: str | None = None,
        model: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        self.initialize()
        clauses: list[str] = []
        params: list[Any] = []
        if since:
            clauses.append("ts >= ?")
            params.append(since)
        if source:
            clauses.append("source = ?")
            params.append(source)
        if model:
            clauses.append("model = ?")
            params.append(model)
        sql = "SELECT * FROM usage_events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY ts DESC"
        if limit:
            sql += " LIMIT ?"
            params.append(limit)
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def reprice(self, pricing: dict[str, dict[str, float]]) -> int:
        """Recalculate stored costs using a new pricing table."""
        from .pricing import cost_for

        updates = []
        for row in self.rows():
            tokens = {
                "input_tokens": row["input_tokens"],
                "output_tokens": row["output_tokens"],
                "cache_write_tokens": row["cache_write_tokens"],
                "cache_read_tokens": row["cache_read_tokens"],
            }
            cost, price = cost_for(row["model"], tokens, pricing)
            updates.append((cost, price.matched, int(price.estimated), row["id"]))
        if not updates:
            return 0
        with self.connect() as conn:
            conn.executemany(
                "UPDATE usage_events SET cost=?, price_matched=?, price_estimated=? WHERE id=?",
                updates,
            )
        return len(updates)

    def sources(self) -> list[str]:
        self.initialize()
        with self.connect() as conn:
            return [r[0] for r in conn.execute("SELECT DISTINCT source FROM usage_events ORDER BY source")]

    def set_setting(self, key: str, value: str) -> None:
        self.initialize()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def get_setting(self, key: str, default: str = "") -> str:
        self.initialize()
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row[0] if row else default
