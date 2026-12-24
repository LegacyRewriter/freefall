"""Local SQLite WAL persistent storage core (Zero-Dependency NVM Persistence)."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_uuid() -> str:
    return str(uuid.uuid4())


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL DEFAULT 'general',
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '[]',
    language TEXT NOT NULL DEFAULT 'bn',
    importance INTEGER NOT NULL DEFAULT 3,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category);
CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at DESC);

CREATE TABLE IF NOT EXISTS agent_tasks (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL DEFAULT 'local_dashboard',
    repo_or_project TEXT DEFAULT 'Systems-Echo-Structure',
    agent_name TEXT NOT NULL DEFAULT 'TaskPlanner',
    title TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    priority TEXT NOT NULL DEFAULT 'medium',
    payload TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON agent_tasks(status);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'local-offline',
    model TEXT NOT NULL DEFAULT 'local-rule-v1',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_conversations_created ON conversations(created_at DESC);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    table_name TEXT NOT NULL,
    record_id TEXT,
    actor_id TEXT NOT NULL DEFAULT 'local_owner',
    payload TEXT NOT NULL DEFAULT '{}',
    ip_address TEXT DEFAULT '127.0.0.1',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);

CREATE TABLE IF NOT EXISTS shield_events (
    id TEXT PRIMARY KEY,
    shield_level TEXT NOT NULL,
    action TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'info',
    summary TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    blocked INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_shield_created ON shield_events(created_at DESC);

CREATE TABLE IF NOT EXISTS mood_history (
    id TEXT PRIMARY KEY,
    primary_mood TEXT NOT NULL,
    valence REAL NOT NULL,
    arousal REAL NOT NULL,
    empathy_level TEXT NOT NULL,
    source TEXT NOT NULL,
    text_mood TEXT,
    voice_mood TEXT,
    energy_rms REAL,
    speaking_rate_wpm REAL,
    adaptation_delta REAL NOT NULL DEFAULT 0.0,
    input_preview TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_mood_created ON mood_history(created_at DESC);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class LocalStorage:
    """Thread-safe SQLite WAL database representing the persistent local memory core."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self._connect()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def health_check(self) -> dict[str, Any]:
        with self.transaction() as conn:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            counts = {}
            for table in ("memories", "agent_tasks", "conversations", "audit_logs", "shield_events", "mood_history"):
                counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        size_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
        return {
            "ok": integrity == "ok",
            "integrity": integrity,
            "journal_mode": journal_mode,
            "db_path": str(self.db_path),
            "size_bytes": size_bytes,
            "counts": counts,
        }

    def log_audit(
        self,
        event_type: str,
        table_name: str,
        record_id: str | None = None,
        actor_id: str = "local_owner",
        payload: dict[str, Any] | None = None,
        ip_address: str = "127.0.0.1",
    ) -> str:
        log_id = new_uuid()
        now = utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (log_id, event_type, table_name, record_id, actor_id, payload, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log_id,
                    event_type,
                    table_name,
                    record_id,
                    actor_id,
                    json.dumps(payload or {}, ensure_ascii=False),
                    ip_address,
                    now,
                ),
            )
        return log_id

    def list_audit_logs(self, limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 500))
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            try:
                item["payload"] = json.loads(item["payload"])
            except json.JSONDecodeError:
                item["payload"] = {}
            result.append(item)
        return result

    def get_setting(self, key: str, default: str = "") -> str:
        with self.transaction() as conn:
            row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        now = utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, now),
            )

    # --- Conversations ---
    def add_conversation(self, role: str, content: str, provider: str, model: str) -> dict[str, Any]:
        cid = new_uuid()
        now = utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, role, content, provider, model, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cid, role, content, provider, model, now),
            )
        return {
            "id": cid,
            "role": role,
            "content": content,
            "provider": provider,
            "model": model,
            "created_at": now,
        }

    def list_conversations(self, limit: int = 40) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 200))
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM conversations ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    # --- Emotional Intelligence Mood History ---
    def log_mood_event(
        self,
        primary_mood: str,
        valence: float,
        arousal: float,
        empathy_level: str,
        source: str,
        text_mood: str | None = None,
        voice_mood: str | None = None,
        energy_rms: float | None = None,
        speaking_rate_wpm: float | None = None,
        adaptation_delta: float = 0.0,
        input_preview: str = "",
    ) -> dict[str, Any]:
        mid = new_uuid()
        now = utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO mood_history (
                    id, primary_mood, valence, arousal, empathy_level, source,
                    text_mood, voice_mood, energy_rms, speaking_rate_wpm,
                    adaptation_delta, input_preview, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    primary_mood,
                    float(valence),
                    float(arousal),
                    empathy_level,
                    source,
                    text_mood,
                    voice_mood,
                    energy_rms,
                    speaking_rate_wpm,
                    float(adaptation_delta),
                    input_preview[:120],
                    now,
                ),
            )
        return {
            "id": mid,
            "primary_mood": primary_mood,
            "valence": float(valence),
            "arousal": float(arousal),
            "empathy_level": empathy_level,
            "source": source,
            "adaptation_delta": float(adaptation_delta),
            "created_at": now,
        }

    def list_mood_history(self, limit: int = 25) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 200))
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM mood_history ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
