from __future__ import annotations

import os
import sqlite3
from typing import Iterable, List, Optional, Tuple, Dict, Any

from telemetry.models import MetricSample, AlertEvent


class SqliteStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                \"\"\"
                CREATE TABLE IF NOT EXISTS samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts_utc TEXT NOT NULL,
                    host TEXT NOT NULL,
                    metric TEXT NOT NULL,
                    value REAL NOT NULL,
                    tags_json TEXT NOT NULL
                );
                \"\"\"
            )
            conn.execute(
                \"\"\"
                CREATE INDEX IF NOT EXISTS idx_samples_metric_time
                ON samples (host, metric, ts_utc);
                \"\"\"
            )
            conn.execute(
                \"\"\"
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts_utc TEXT NOT NULL,
                    host TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    metric TEXT NOT NULL,
                    op TEXT NOT NULL,
                    threshold REAL NOT NULL,
                    observed_value REAL NOT NULL,
                    severity TEXT NOT NULL,
                    state TEXT NOT NULL,
                    tags_json TEXT NOT NULL
                );
                \"\"\"
            )
            conn.execute(
                \"\"\"
                CREATE INDEX IF NOT EXISTS idx_alerts_time
                ON alerts (host, ts_utc);
                \"\"\"
            )

    def write_samples(self, samples: Iterable[MetricSample]) -> None:
        import json

        rows = [(s.ts_utc, s.host, s.metric, float(s.value), json.dumps(s.tags, separators=(',', ':'))) for s in samples]
        if not rows:
            return

        with self._connect() as conn:
            conn.executemany(
                "INSERT INTO samples (ts_utc, host, metric, value, tags_json) VALUES (?, ?, ?, ?, ?);",
                rows,
            )

    def write_alerts(self, events: Iterable[AlertEvent]) -> None:
        import json

        rows = [
            (
                e.ts_utc,
                e.host,
                e.rule_id,
                e.metric,
                e.op,
                float(e.threshold),
                float(e.observed_value),
                e.severity,
                e.state,
                json.dumps(e.tags, separators=(',', ':')),
            )
            for e in events
        ]
        if not rows:
            return

        with self._connect() as conn:
            conn.executemany(
                \"\"\"
                INSERT INTO alerts
                (ts_utc, host, rule_id, metric, op, threshold, observed_value, severity, state, tags_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                \"\"\",
                rows,
            )

    def read_latest_samples(self, host: str, limit: int = 200) -> List[Tuple[str, str, float, str]]:
        # Returns: (ts_utc, metric, value, tags_json)
        with self._connect() as conn:
            cur = conn.execute(
                \"\"\"
                SELECT ts_utc, metric, value, tags_json
                FROM samples
                WHERE host = ?
                ORDER BY ts_utc DESC
                LIMIT ?;
                \"\"\",
                (host, int(limit)),
            )
            return cur.fetchall()

    def read_samples_range(self, host: str, since_ts_utc: str) -> List[Tuple[str, str, float, str]]:
        with self._connect() as conn:
            cur = conn.execute(
                \"\"\"
                SELECT ts_utc, metric, value, tags_json
                FROM samples
                WHERE host = ? AND ts_utc >= ?
                ORDER BY ts_utc ASC;
                \"\"\",
                (host, since_ts_utc),
            )
            return cur.fetchall()

    def read_alerts_range(self, host: str, since_ts_utc: str) -> List[Tuple[str, str, str, str, float, float, str, str, str]]:
        # Returns: ts_utc, rule_id, metric, op, threshold, observed_value, severity, state, tags_json
        with self._connect() as conn:
            cur = conn.execute(
                \"\"\"
                SELECT ts_utc, rule_id, metric, op, threshold, observed_value, severity, state, tags_json
                FROM alerts
                WHERE host = ? AND ts_utc >= ?
                ORDER BY ts_utc ASC;
                \"\"\",
                (host, since_ts_utc),
            )
            return cur.fetchall()
