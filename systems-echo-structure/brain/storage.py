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

CREATE TABLE IF NOT EXISTS execution_logs (
    id TEXT PRIMARY KEY,
    exec_seq INTEGER NOT NULL,
    engine_version TEXT NOT NULL,
    pipeline_version TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 2,
    process_type TEXT NOT NULL,
    input_summary TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'completed',
    duration_ms REAL NOT NULL DEFAULT 0.0,
    step_trace TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_exec_created ON execution_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_exec_version ON execution_logs(engine_version);

CREATE TABLE IF NOT EXISTS version_upgrades (
    id TEXT PRIMARY KEY,
    from_version TEXT NOT NULL,
    to_version TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 2,
    upgrade_type TEXT NOT NULL DEFAULT 'runtime_upgrade',
    summary_bn TEXT NOT NULL DEFAULT '',
    summary_en TEXT NOT NULL DEFAULT '',
    changelog TEXT NOT NULL DEFAULT '[]',
    backup_file TEXT NOT NULL DEFAULT '',
    applied_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_upgrades_applied ON version_upgrades(applied_at DESC);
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
            for table in (
                "memories",
                "agent_tasks",
                "conversations",
                "audit_logs",
                "shield_events",
                "mood_history",
                "execution_logs",
                "version_upgrades",
            ):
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

    # --- Versioned Execution Logs ---
    def log_execution(
        self,
        engine_version: str,
        pipeline_version: str,
        schema_version: int,
        process_type: str,
        input_summary: str,
        status: str,
        duration_ms: float,
        step_trace: list[dict[str, Any]],
    ) -> dict[str, Any]:
        uid = new_uuid()
        now = utc_now_iso()
        with self.transaction() as conn:
            row_seq = conn.execute("SELECT COALESCE(MAX(exec_seq), 0) + 1 FROM execution_logs").fetchone()
            seq = int(row_seq[0]) if row_seq else 1
            exec_code = f"EX-{seq:06d}"
            conn.execute(
                """
                INSERT INTO execution_logs (
                    id, exec_seq, engine_version, pipeline_version, schema_version,
                    process_type, input_summary, status, duration_ms, step_trace, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exec_code,
                    seq,
                    engine_version,
                    pipeline_version,
                    int(schema_version),
                    process_type,
                    input_summary[:160],
                    status,
                    round(float(duration_ms), 3),
                    json.dumps(step_trace, ensure_ascii=False),
                    now,
                ),
            )
        return {
            "id": exec_code,
            "exec_seq": seq,
            "engine_version": engine_version,
            "pipeline_version": pipeline_version,
            "schema_version": int(schema_version),
            "process_type": process_type,
            "input_summary": input_summary[:160],
            "status": status,
            "duration_ms": round(float(duration_ms), 3),
            "step_trace": step_trace,
            "created_at": now,
        }

    def list_executions(self, limit: int = 30) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 200))
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM execution_logs ORDER BY exec_seq DESC LIMIT ?",
                (limit,),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            try:
                item["step_trace"] = json.loads(item["step_trace"])
            except json.JSONDecodeError:
                item["step_trace"] = []
            out.append(item)
        return out

    def execution_stats(self) -> dict[str, Any]:
        with self.transaction() as conn:
            total = conn.execute("SELECT COUNT(*) FROM execution_logs").fetchone()[0]
            avg_ms = conn.execute("SELECT COALESCE(AVG(duration_ms), 0.0) FROM execution_logs").fetchone()[0]
            max_ms = conn.execute("SELECT COALESCE(MAX(duration_ms), 0.0) FROM execution_logs").fetchone()[0]
            by_ver_rows = conn.execute(
                "SELECT engine_version, COUNT(*) as cnt FROM execution_logs GROUP BY engine_version ORDER BY cnt DESC"
            ).fetchall()
            by_type_rows = conn.execute(
                "SELECT process_type, COUNT(*) as cnt FROM execution_logs GROUP BY process_type ORDER BY cnt DESC"
            ).fetchall()
        return {
            "total_executions": int(total),
            "avg_duration_ms": round(float(avg_ms), 2),
            "max_duration_ms": round(float(max_ms), 2),
            "by_version": {r["engine_version"]: int(r["cnt"]) for r in by_ver_rows},
            "by_process_type": {r["process_type"]: int(r["cnt"]) for r in by_type_rows},
        }

    # --- Version Upgrades Ledger ---
    def log_version_upgrade(
        self,
        from_version: str,
        to_version: str,
        schema_version: int,
        upgrade_type: str,
        summary_bn: str,
        summary_en: str,
        changelog: list[str] | None = None,
        backup_file: str = "",
    ) -> dict[str, Any]:
        uid = new_uuid()
        now = utc_now_iso()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO version_upgrades (
                    id, from_version, to_version, schema_version, upgrade_type,
                    summary_bn, summary_en, changelog, backup_file, applied_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    from_version,
                    to_version,
                    int(schema_version),
                    upgrade_type,
                    summary_bn,
                    summary_en,
                    json.dumps(changelog or [], ensure_ascii=False),
                    backup_file,
                    now,
                ),
            )
        return {
            "id": uid,
            "from_version": from_version,
            "to_version": to_version,
            "schema_version": int(schema_version),
            "upgrade_type": upgrade_type,
            "summary_bn": summary_bn,
            "summary_en": summary_en,
            "changelog": changelog or [],
            "backup_file": backup_file,
            "applied_at": now,
        }

    def list_version_upgrades(self, limit: int = 30) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 100))
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM version_upgrades ORDER BY applied_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            try:
                item["changelog"] = json.loads(item["changelog"])
            except json.JSONDecodeError:
                item["changelog"] = []
            out.append(item)
        return out
