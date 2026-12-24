"""Local-First Memory Engine: persistent SQLite knowledge, Bengali+English search, and verified backups."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import BrainConfig
from .storage import LocalStorage, new_uuid, utc_now_iso


def _tokenize(text: str) -> list[str]:
    """Unicode-aware tokenizer supporting Bengali (বাংলা) and English alphanumeric words."""
    return [tok.lower() for tok in re.findall(r"[\w\u0980-\u09FF]+", text or "", flags=re.UNICODE) if len(tok) >= 2]


class MemoryEngine:
    """Persistent local knowledge & memory manager with SHA-256 verified backups."""

    def __init__(self, storage: LocalStorage, config: BrainConfig) -> None:
        self.storage = storage
        self.config = config

    def add_memory(
        self,
        title: str,
        content: str,
        category: str = "general",
        tags: list[str] | None = None,
        language: str = "bn",
        importance: int = 3,
        actor: str = "local_owner",
    ) -> dict[str, Any]:
        mem_id = new_uuid()
        now = utc_now_iso()
        clean_tags = [t.strip() for t in (tags or []) if t and t.strip()]
        importance = max(1, min(5, int(importance)))

        with self.storage.transaction() as conn:
            conn.execute(
                """
                INSERT INTO memories (id, category, title, content, tags, language, importance, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mem_id,
                    (category or "general").strip().lower()[:60],
                    title.strip()[:200],
                    content.strip(),
                    json.dumps(clean_tags, ensure_ascii=False),
                    (language or "bn").strip()[:10],
                    importance,
                    now,
                    now,
                ),
            )
        self.storage.log_audit(
            event_type="memory_created",
            table_name="memories",
            record_id=mem_id,
            actor_id=actor,
            payload={"title": title.strip()[:120], "category": category},
        )
        return {
            "id": mem_id,
            "category": (category or "general").strip().lower()[:60],
            "title": title.strip()[:200],
            "content": content.strip(),
            "tags": clean_tags,
            "language": (language or "bn").strip()[:10],
            "importance": importance,
            "created_at": now,
            "updated_at": now,
        }

    def list_memories(self, category: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 500))
        with self.storage.transaction() as conn:
            if category and category.strip():
                rows = conn.execute(
                    "SELECT * FROM memories WHERE category = ? ORDER BY importance DESC, created_at DESC LIMIT ?",
                    (category.strip().lower(), limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM memories ORDER BY importance DESC, created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def delete_memory(self, mem_id: str, actor: str = "local_owner") -> bool:
        with self.storage.transaction() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (mem_id,))
            deleted = cur.rowcount > 0
        if deleted:
            self.storage.log_audit(
                event_type="memory_deleted",
                table_name="memories",
                record_id=mem_id,
                actor_id=actor,
            )
        return deleted

    def search_memories(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        tokens = _tokenize(query)
        if not tokens:
            return self.list_memories(limit=limit)

        all_items = self.list_memories(limit=500)
        scored: list[tuple[float, dict[str, Any]]] = []
        q_lower = (query or "").strip().lower()

        for item in all_items:
            haystack = f"{item['title']} {item['content']} {item['category']} {' '.join(item['tags'])}".lower()
            score = 0.0
            if q_lower and q_lower in haystack:
                score += 5.0
            title_lower = item["title"].lower()
            for tok in tokens:
                if tok in title_lower:
                    score += 3.0
                elif tok in haystack:
                    score += 1.5
            if score > 0:
                score += item["importance"] * 0.25
                copy_item = dict(item)
                copy_item["relevance_score"] = round(score, 2)
                scored.append((score, copy_item))

        scored.sort(key=lambda pair: (pair[0], pair[1]["created_at"]), reverse=True)
        return [item for _, item in scored[: max(1, min(limit, 50))]]

    def create_backup(self) -> dict[str, Any]:
        """Create a full JSON + SQLite snapshot with SHA-256 integrity hash in local backups folder."""
        self.config.ensure_dirs()
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")
        backup_file = self.config.backup_dir / f"ekbrain_backup_{ts}.json"

        with self.storage.transaction() as conn:
            payload = {
                "version": "1.0.0",
                "exported_at": utc_now_iso(),
                "memories": [self._row_to_dict(r) for r in conn.execute("SELECT * FROM memories").fetchall()],
                "agent_tasks": [
                    dict(r, payload=json.loads(r["payload"] or "{}"))
                    for r in conn.execute("SELECT * FROM agent_tasks").fetchall()
                ],
                "audit_logs": [
                    dict(r, payload=json.loads(r["payload"] or "{}"))
                    for r in conn.execute("SELECT * FROM audit_logs").fetchall()
                ],
                "shield_events": [
                    dict(r, details=json.loads(r["details"] or "{}"))
                    for r in conn.execute("SELECT * FROM shield_events").fetchall()
                ],
            }

        serialized = json.dumps(payload, ensure_ascii=False, indent=2)
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        envelope = {"sha256": digest, "data": payload}
        backup_file.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")

        self.storage.set_setting("last_backup_at", payload["exported_at"])
        self.storage.log_audit(
            event_type="backup_created",
            table_name="system",
            record_id=backup_file.name,
            payload={"sha256": digest, "file": str(backup_file)},
        )
        return {
            "filename": backup_file.name,
            "path": str(backup_file),
            "sha256": digest,
            "size_bytes": backup_file.stat().st_size,
            "exported_at": payload["exported_at"],
            "counts": {
                "memories": len(payload["memories"]),
                "agent_tasks": len(payload["agent_tasks"]),
                "audit_logs": len(payload["audit_logs"]),
            },
        }

    def list_backups(self) -> list[dict[str, Any]]:
        self.config.ensure_dirs()
        files = sorted(self.config.backup_dir.glob("ekbrain_backup_*.json"), reverse=True)
        out = []
        for f in files[:20]:
            stat = f.stat()
            out.append(
                {
                    "filename": f.name,
                    "size_bytes": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    ),
                }
            )
        return out

    def restore_backup_file(self, backup_path: Path, actor: str = "local_owner") -> dict[str, Any]:
        raw = Path(backup_path).read_text(encoding="utf-8")
        envelope = json.loads(raw)
        data = envelope["data"]
        expected_sha = envelope.get("sha256", "")
        actual_sha = hashlib.sha256(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).hexdigest()
        if expected_sha and actual_sha != expected_sha:
            raise ValueError("ব্যাকআপ ফাইলের SHA-256 চেকসাম মেলেনি — রিস্টোর বাতিল করা হয়েছে।")

        restored_memories = 0
        restored_tasks = 0
        with self.storage.transaction() as conn:
            for m in data.get("memories", []):
                conn.execute(
                    """
                    INSERT OR REPLACE INTO memories (id, category, title, content, tags, language, importance, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        m["id"],
                        m.get("category", "general"),
                        m["title"],
                        m["content"],
                        json.dumps(m.get("tags", []), ensure_ascii=False)
                        if isinstance(m.get("tags"), list)
                        else str(m.get("tags", "[]")),
                        m.get("language", "bn"),
                        int(m.get("importance", 3)),
                        m.get("created_at", utc_now_iso()),
                        m.get("updated_at", utc_now_iso()),
                    ),
                )
                restored_memories += 1
            for t in data.get("agent_tasks", []):
                conn.execute(
                    """
                    INSERT OR REPLACE INTO agent_tasks (id, source, repo_or_project, agent_name, title, details, status, priority, payload, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        t["id"],
                        t.get("source", "restore"),
                        t.get("repo_or_project", "Systems-Echo-Structure"),
                        t.get("agent_name", "TaskPlanner"),
                        t["title"],
                        t.get("details", ""),
                        t.get("status", "pending"),
                        t.get("priority", "medium"),
                        json.dumps(t.get("payload", {}), ensure_ascii=False)
                        if isinstance(t.get("payload"), dict)
                        else str(t.get("payload", "{}")),
                        t.get("created_at", utc_now_iso()),
                        t.get("updated_at", utc_now_iso()),
                    ),
                )
                restored_tasks += 1

        self.storage.log_audit(
            event_type="backup_restored",
            table_name="system",
            record_id=str(backup_path),
            actor_id=actor,
            payload={"restored_memories": restored_memories, "restored_tasks": restored_tasks},
        )
        return {"ok": True, "restored_memories": restored_memories, "restored_tasks": restored_tasks}

    def seed_starter_memories(self) -> int:
        """Populate initial starter architectural notes if memory store is currently empty."""
        existing = self.list_memories(limit=1)
        if existing:
            return 0
        starters = [
            (
                "Systems-Echo-Structure লোকাল-ফার্স্ট লক্ষ্য",
                "এই সিস্টেমটি উইন্ডোজ পিসিতে সম্পূর্ণ লোকাল ডেটাবেজ (SQLite WAL) ও লোকাল Ollama LLM ব্যবহার করে চলে। মূল ডেটা ব্যবহারকারীর নিজের কম্পিউটারেই সংরক্ষিত থাকে এবং ক্লাউড সিঙ্ক সম্পূর্ণ ঐচ্ছিক।",
                "architecture",
                ["ekram-ai-brain", "local-first", "windows"],
                "bn",
                5,
            ),
            (
                "Defensive Triad (White / Grey / Black Shield)",
                "হোয়াইট-শিল্ড সিস্টেমের স্বাস্থ্য ও ডেটাবেজ ইন্টিগ্রিটি অডিট করে, গ্রে-শিল্ড ইনপুট ও সিক্রেট লিক যাচাই করে, এবং ব্ল্যাক-শিল্ড ক্ষতিকর ইনপুট ও অতিরিক্ত রিকোয়েস্ট ব্লক করে।",
                "security",
                ["shield", "security", "zero-trust"],
                "bn",
                5,
            ),
            (
                "৭০%/৩০% মালিকানা ও ইনহেরিট্যান্স ভল্ট",
                "সফটওয়্যার স্তরে ৭০% সার্বভৌম কোর কী-শার্ড PBKDF2-HMAC-SHA256 দিয়ে সুরক্ষিত থাকে এবং সর্বোচ্চ ৩০% অপারেশনাল টোকোন কোটা নিয়ন্ত্রণ করা হয়; আইনগত উত্তরাধিকারের জন্য উইল/ট্রাস্টের পাশাপাশি ব্যবহৃত হয়।",
                "governance",
                ["vault", "inheritance", "ownership"],
                "bn",
                4,
            ),
        ]
        for title, content, cat, tags, lang, imp in starters:
            self.add_memory(title=title, content=content, category=cat, tags=tags, language=lang, importance=imp, actor="system_seed")
        return len(starters)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        try:
            item["tags"] = json.loads(item.get("tags") or "[]")
        except json.JSONDecodeError:
            item["tags"] = []
        return item
