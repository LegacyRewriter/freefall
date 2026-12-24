"""Local Autonomous Execution Agents Library (Task Planner, Prompt Architect, Memory Keeper, Auditor)."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any

from .shield_guard import DefensiveTriadShield
from .storage import LocalStorage, new_uuid, utc_now_iso


AGENT_CATALOG = [
    {
        "name": "TaskPlanner",
        "role_bn": "টাস্ক পরিকল্পনাকারী",
        "role_en": "Task Planner",
        "description_bn": "লোকাল টাস্ক তৈরি, অগ্রাধিকার নির্ধারণ এবং কাজের ধাপে ধাপে পরিকল্পনা তৈরি করে।",
        "description_en": "Creates prioritized local tasks and breaks goals into actionable steps.",
    },
    {
        "name": "PromptArchitect",
        "role_bn": "প্রম্পট ও আর্কিটেকচার অপটিমাইজার",
        "role_en": "Prompt & Workflow Optimizer",
        "description_bn": "অস্পষ্ট আইডিয়াকে বাস্তবসম্মত, নিরাপদ ও কার্যকর সিস্টেম প্রম্পট বা চেকলিস্টে রূপান্তর করে।",
        "description_en": "Converts raw ideas into clear, grounded, executable technical prompts and checklists.",
    },
    {
        "name": "MemoryKeeper",
        "role_bn": "নলেজ ও মেমরি কিপার",
        "role_en": "Knowledge & Memory Keeper",
        "description_bn": "তথ্য সংরক্ষণ, ট্যাগিং এবং লোকাল ডেটাবেজে দ্রুত খোঁজার কাজ পরিচালনা করে।",
        "description_en": "Organizes, indexes, and retrieves local notes from the persistent SQLite core.",
    },
    {
        "name": "SystemAuditor",
        "role_bn": "সিস্টেম ও সিকিউরিটি অডিটর",
        "role_en": "System & Shield Auditor",
        "description_bn": "হোয়াইট/গ্রে/ব্ল্যাক শিল্ড দিয়ে লোকাল ডেটাবেজ, মেমরি ও নিরাপত্তা অডিট রিপোর্ট তৈরি করে।",
        "description_en": "Runs White/Grey/Black Shield audits and summarizes system health and security posture.",
    },
]


class LocalAgentLibrary:
    """Real local task and specialist agent execution engine."""

    def __init__(self, storage: LocalStorage, shield: DefensiveTriadShield) -> None:
        self.storage = storage
        self.shield = shield

    def catalog(self) -> list[dict[str, Any]]:
        return AGENT_CATALOG

    def create_task(
        self,
        title: str,
        details: str = "",
        agent_name: str = "TaskPlanner",
        priority: str = "medium",
        source: str = "local_dashboard",
        repo_or_project: str = "Systems-Echo-Structure",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        title_check = self.shield.inspect_text(title, context="agent_task_title")
        if not title_check["allowed"]:
            raise ValueError(title_check["message"])

        details_check = self.shield.inspect_text(details, context="agent_task_details")
        if not details_check["allowed"]:
            raise ValueError(details_check["message"])

        task_id = new_uuid()
        now = utc_now_iso()
        clean_priority = priority if priority in ("low", "medium", "high") else "medium"
        clean_agent = agent_name if agent_name in {a["name"] for a in AGENT_CATALOG} else "TaskPlanner"

        # Auto-generate local execution plan steps
        steps = self._build_local_plan(title_check["sanitized_text"], details_check["sanitized_text"], clean_agent)
        full_payload = dict(payload or {})
        full_payload["steps"] = steps
        full_payload["executed_locally"] = True

        with self.storage.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_tasks (id, source, repo_or_project, agent_name, title, details, status, priority, payload, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    source,
                    repo_or_project,
                    clean_agent,
                    title_check["sanitized_text"][:200],
                    details_check["sanitized_text"][:2000],
                    "pending",
                    clean_priority,
                    json.dumps(full_payload, ensure_ascii=False),
                    now,
                    now,
                ),
            )

        self.storage.log_audit(
            event_type="task_created",
            table_name="agent_tasks",
            record_id=task_id,
            payload={"agent": clean_agent, "title": title_check["sanitized_text"][:120], "priority": clean_priority},
        )
        return self.get_task(task_id)  # type: ignore[return-value]

    def list_tasks(self, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 300))
        with self.storage.transaction() as conn:
            if status and status.strip() and status != "all":
                rows = conn.execute(
                    "SELECT * FROM agent_tasks WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status.strip(), limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self.storage.transaction() as conn:
            row = conn.execute("SELECT * FROM agent_tasks WHERE id = ?", (task_id,)).fetchone()
        return self._row_to_dict(row) if row else None

    def update_task_status(self, task_id: str, status: str) -> dict[str, Any] | None:
        if status not in ("pending", "in_progress", "completed", "cancelled"):
            raise ValueError("অবৈধ টাস্ক স্ট্যাটাস।")
        now = utc_now_iso()
        with self.storage.transaction() as conn:
            cur = conn.execute(
                "UPDATE agent_tasks SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, task_id),
            )
            if cur.rowcount == 0:
                return None
        self.storage.log_audit(
            event_type="task_status_updated",
            table_name="agent_tasks",
            record_id=task_id,
            payload={"status": status},
        )
        return self.get_task(task_id)

    def delete_task(self, task_id: str) -> bool:
        with self.storage.transaction() as conn:
            cur = conn.execute("DELETE FROM agent_tasks WHERE id = ?", (task_id,))
            deleted = cur.rowcount > 0
        if deleted:
            self.storage.log_audit(event_type="task_deleted", table_name="agent_tasks", record_id=task_id)
        return deleted

    def execute_agent(
        self,
        agent_name: str,
        input_text: str,
        memory_engine: Any,
        llm_router: Any,
    ) -> dict[str, Any]:
        """Run a real local specialized agent synchronously and record an audit log."""
        check = self.shield.inspect_text(input_text, context=f"agent_execute:{agent_name}")
        if not check["allowed"]:
            return {"ok": False, "agent": agent_name, "error": check["message"], "threats": check["threats"]}

        clean_input = check["sanitized_text"].strip()

        if agent_name == "TaskPlanner":
            created = self.create_task(
                title=clean_input[:120] or "নতুন লোকাল টাস্ক",
                details=clean_input,
                agent_name="TaskPlanner",
                priority="medium",
                source="agent_runner",
            )
            return {
                "ok": True,
                "agent": "TaskPlanner",
                "summary_bn": f"টাস্ক তৈরি হয়েছে: {created['title']}",
                "result": created,
            }

        if agent_name == "PromptArchitect":
            optimized = self._optimize_prompt(clean_input)
            self.storage.log_audit(
                event_type="agent_executed",
                table_name="agent_library",
                record_id="PromptArchitect",
                payload={"input_preview": clean_input[:120]},
            )
            return {"ok": True, "agent": "PromptArchitect", "result": optimized}

        if agent_name == "MemoryKeeper":
            matches = memory_engine.search_memories(clean_input, limit=8)
            self.storage.log_audit(
                event_type="agent_executed",
                table_name="memories",
                record_id="MemoryKeeper",
                payload={"query": clean_input[:120], "matches": len(matches)},
            )
            return {
                "ok": True,
                "agent": "MemoryKeeper",
                "summary_bn": f"{len(matches)} টি প্রাসঙ্গিক লোকাল মেমরি পাওয়া গেছে।",
                "result": matches,
            }

        if agent_name == "SystemAuditor":
            llm_status = llm_router.check_ollama_status()
            report = self.shield.get_summary(llm_status=llm_status)
            return {
                "ok": True,
                "agent": "SystemAuditor",
                "summary_bn": f"সিস্টেম স্বাস্থ্য স্কোর: {report['white_audit']['score']}/100 ({report['white_audit']['status']})",
                "result": report,
            }

        raise ValueError(f"অজানা এজেন্ট: {agent_name}")

    def _build_local_plan(self, title: str, details: str, agent_name: str) -> list[str]:
        combined = f"{title} {details}".lower()
        steps = ["ইনপুট যাচাই ও গ্রে-শিল্ড স্যানিটাইজেশন সম্পন্ন হয়েছে।"]
        if any(k in combined for k in ("github", "git", "রিপো", "repo")):
            steps.append("লোকাল Git স্ট্যাটাস যাচাই ও ব্রাঞ্চ/কমিট পরিকল্পনা তৈরি করুন।")
        if any(k in combined for k in ("ollama", "llm", "voice", "ভয়েস", "মডেল")):
            steps.append("লোকাল Ollama সার্ভিস ও মডেল উপলভ্যতা যাচাই করুন।")
        if any(k in combined for k in ("supabase", "database", "ডেটাবেজ", "sheet")):
            steps.append("লোকাল SQLite ব্যাকআপ নিয়ে ঐচ্ছিক সিঙ্ক কনফিগারেশন যাচাই করুন।")
        steps.append(f"{agent_name} এজেন্ট দ্বারা কাজটির লোকাল ফলাফল যাচাই ও অডিট লগে সংরক্ষণ করুন।")
        return steps

    def _optimize_prompt(self, raw_idea: str) -> dict[str, Any]:
        """Turn a raw idea into a clear, realistic, grounded engineering prompt."""
        clean = re.sub(r"\s+", " ", raw_idea).strip()
        grounded_prompt = (
            f"ভূমিকা: তুমি একজন অভিজ্ঞ সফটওয়্যার ইঞ্জিনিয়ার ও লোকাল-ফার্স্ট এআই আর্কিটেক্ট।\n"
            f"লক্ষ্য: {clean}\n"
            f"বাস্তবসম্মত সীমাবদ্ধতা:\n"
            f"১. কোনো অবাস্তব বা অসম্ভব দাবি (যেমন স্বয়ংক্রিয় হ্যাকিং, প্রম্পট দিয়ে আইনগত উত্তরাধিকার, বা ক্লাউডকে লোকাল NVM বলা) করা যাবে না।\n"
            f"২. উইন্ডোজ পিসিতে সরাসরি চালানো যায় এমন বাস্তব, ধাপে ধাপে যাচাইযোগ্য কোড ও কমান্ড দাও।\n"
            f"৩. নিরাপত্তা (সিক্রেট মাস্কিং, ইনপুট ভ্যালিডেশন, লোকাল ব্যাকআপ) বাধ্যতামূলক রাখো।"
        )
        return {
            "original_idea": clean,
            "optimized_prompt": grounded_prompt,
            "checklist": [
                "লক্ষ্য ও ইনপুট পরিষ্কারভাবে সংজ্ঞায়িত করা হয়েছে",
                "অবাস্তব/ঝুঁকিপূর্ণ দাবি বাদ দেওয়া হয়েছে",
                "উইন্ডোজ লোকাল এক্সিকিউশন ও নিরাপত্তা শর্ত যুক্ত হয়েছে",
            ],
        }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        try:
            item["payload"] = json.loads(item.get("payload") or "{}")
        except json.JSONDecodeError:
            item["payload"] = {}
        return item
