"""Optional Explicit Opt-In Supabase Sync Connector (matches existing 5-table schema)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .config import BrainConfig
from .memory_engine import MemoryEngine
from .storage import LocalStorage


class OptionalSupabaseSync:
    """
    Zero-Trust optional cloud sync adapter.
    STRICTLY OFF by default: no data ever leaves the local machine unless the user
    explicitly configures SUPABASE_URL and SUPABASE_KEY and triggers sync.
    """

    def __init__(self, config: BrainConfig, storage: LocalStorage, memory: MemoryEngine) -> None:
        self.config = config
        self.storage = storage
        self.memory = memory

    def is_configured(self) -> bool:
        return bool(self.config.supabase_url and self.config.supabase_key)

    def status(self) -> dict[str, Any]:
        return {
            "enabled": self.is_configured(),
            "supabase_url": self.config.supabase_url or "",
            "mode": "explicit-opt-in",
            "tables": ["bot_memories", "agent_tasks", "audit_logs", "newsroom_vectors", "zero_trace_tokens"],
            "message_bn": (
                "Supabase সিঙ্ক কনফিগার করা আছে (শুধু আপনি চাপলেই ডেটা সিঙ্ক হবে)।"
                if self.is_configured()
                else "ক্লাউড সিঙ্ক বন্ধ আছে — আপনার সমস্ত ডেটা ১০০% লোকাল পিসিতেই সুরক্ষিত আছে।"
            ),
        }

    def _rest_request(self, method: str, table: str, params: dict[str, str] | None = None, body: Any = None) -> tuple[int, Any]:
        url = f"{self.config.supabase_url}/rest/v1/{table}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {
            "apikey": self.config.supabase_key,
            "Authorization": f"Bearer {self.config.supabase_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=representation",
        }
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=12.0) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else []

    def test_connection(self) -> dict[str, Any]:
        if not self.is_configured():
            return {"ok": False, "error": "EKBRAIN_SUPABASE_URL এবং EKBRAIN_SUPABASE_KEY সেট করা হয়নি।"}
        try:
            status, rows = self._rest_request("GET", "agent_tasks", params={"select": "id", "limit": "1"})
            return {"ok": status == 200, "http_status": status, "sample_rows": len(rows)}
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return {"ok": False, "error": str(exc)}

    def push_local_snapshot(self) -> dict[str, Any]:
        """Explicitly push local memories and tasks to Supabase tables matching the user's schema."""
        if not self.is_configured():
            return {"ok": False, "error": "ক্লাউড সিঙ্ক কনফিগার করা নেই (Zero-Trust অপ্ট-ইন)।"}

        pushed_memories = 0
        pushed_tasks = 0
        errors: list[str] = []

        memories = self.memory.list_memories(limit=50)
        for m in memories:
            # bot_memories requires embedding vector in user's Supabase schema; push empty fallback note or skip if schema rejects
            try:
                payload = {
                    "id": m["id"],
                    "user_id": "local_owner",
                    "content": f"[{m['title']}] {m['content']}",
                    "category": m["category"],
                    "metadata": {"tags": m["tags"], "language": m["language"], "importance": m["importance"]},
                }
                self._rest_request("POST", "bot_memories", body=payload)
                pushed_memories += 1
            except Exception as exc:
                errors.append(f"bot_memories: {exc}")
                break

        with self.storage.transaction() as conn:
            task_rows = [dict(r) for r in conn.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT 50").fetchall()]

        for t in task_rows:
            try:
                payload = {
                    "id": t["id"],
                    "source": t["source"],
                    "repo_or_project": t["repo_or_project"],
                    "title": t["title"],
                    "status": t["status"],
                    "payload": json.loads(t["payload"] or "{}"),
                }
                self._rest_request("POST", "agent_tasks", body=payload)
                pushed_tasks += 1
            except Exception as exc:
                errors.append(f"agent_tasks: {exc}")
                break

        self.storage.log_audit(
            event_type="supabase_sync_attempt",
            table_name="cloud_sync",
            payload={"pushed_memories": pushed_memories, "pushed_tasks": pushed_tasks, "errors": errors},
        )
        return {
            "ok": len(errors) == 0,
            "pushed_memories": pushed_memories,
            "pushed_tasks": pushed_tasks,
            "errors": errors,
        }
