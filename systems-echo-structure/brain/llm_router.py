"""Local-First LLM Router: Ollama (offline local LLM) + Zero-Internet Local Knowledge Engine."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import BrainConfig
from .memory_engine import MemoryEngine
from .storage import LocalStorage


def _contains_bengali(text: str) -> bool:
    return bool(re.search(r"[\u0980-\u09FF]", text or ""))


class LocalLLMRouter:
    """
    Routes queries strictly local-first:
      1. If local Ollama is running on http://127.0.0.1:11434 -> uses local offline LLM.
      2. Otherwise -> built-in Offline Local Brain Engine (searches local SQLite memories,
         summarizes tasks/system health, handles commands in বাংলা & English with ZERO internet).
    """

    def __init__(self, config: BrainConfig, storage: LocalStorage, memory: MemoryEngine) -> None:
        self.config = config
        self.storage = storage
        self.memory = memory

    def check_ollama_status(self) -> dict[str, Any]:
        if not self.config.enable_ollama_auto:
            return {
                "ollama_online": False,
                "url": self.config.ollama_url,
                "selected_model": self.config.ollama_model,
                "available_models": [],
                "active_mode": "offline-local-brain",
            }
        try:
            req = urllib.request.Request(f"{self.config.ollama_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=1.8) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                    chosen = self.config.ollama_model
                    if models and chosen not in models:
                        chosen = models[0]
                    return {
                        "ollama_online": True,
                        "url": self.config.ollama_url,
                        "selected_model": chosen,
                        "available_models": models,
                        "active_mode": "ollama-local-llm" if models else "offline-local-brain",
                    }
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            pass
        return {
            "ollama_online": False,
            "url": self.config.ollama_url,
            "selected_model": self.config.ollama_model,
            "available_models": [],
            "active_mode": "offline-local-brain",
        }

    def _call_ollama(self, prompt: str, context_memories: list[dict[str, Any]], model: str) -> str | None:
        mem_block = "\n".join(
            f"- [{m['category']}] {m['title']}: {m['content']}" for m in context_memories[:6]
        )
        system_prompt = (
            "You are Ekram_AI_Brain, a helpful local-first personal AI assistant running locally on the user's computer. "
            "Be concise, practical, honest, and reply in the same language as the user (Bengali or English). "
            "Never claim to perform impossible actions outside the local machine.\n"
            + (f"Relevant local memories:\n{mem_block}" if mem_block else "")
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": 0.4},
        }
        try:
            req = urllib.request.Request(
                f"{self.config.ollama_url}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.config.llm_timeout_seconds) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    msg = data.get("message", {}).get("content", "").strip()
                    if msg:
                        return msg
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            return None
        return None

    def _offline_local_response(self, prompt: str, matched_memories: list[dict[str, Any]]) -> str:
        """Deterministic, genuinely useful offline local brain response (works 100% offline)."""
        is_bn = _contains_bengali(prompt)
        low = prompt.strip().lower()
        health = self.storage.health_check()
        open_tasks = self.storage.list_tasks(status="pending", limit=10) if hasattr(self.storage, "list_tasks") else []

        # Status / health intent
        if any(k in low for k in ("status", "অবস্থা", "স্ট্যাটাস", "health", "হেলথ", "কেমন আছো", "hello", "হ্যালো", "সালাম", "আসসালামু")):
            if is_bn:
                return (
                    f"আসসালামু আলাইকুম! আমি **Ekram_AI_Brain (Systems-Echo-Structure)** — আপনার লোকাল-ফার্স্ট এআই ব্রেইন।\n\n"
                    f"- **মোড:** অফলাইন লোকাল ব্রেইন (ইন্টারনেট ছাড়াই সচল)\n"
                    f"- **লোকাল ডেটাবেজ:** {'সুস্থ ও সুরক্ষিত' if health['ok'] else 'ত্রুটি আছে'} (SQLite WAL)\n"
                    f"- **সংরক্ষিত মেমোরি:** {health['counts']['memories']} টি\n"
                    f"- **মোট টাস্ক:** {health['counts']['agent_tasks']} টি | **অডিট লগ:** {health['counts']['audit_logs']} টি\n\n"
                    f"আপনি আমাকে বলতে পারেন: `মনে রাখো: <তথ্য>`, `খুঁজে দেখো: <বিষয়>`, অথবা উপরের মেনু থেকে টাস্ক, ভয়েস ইনপুট, শিল্ড অডিট ও ইনহেরিট্যান্স ভল্ট ব্যবহার করতে পারেন। "
                    f"সম্পূর্ণ অফলাইন লোকাল LLM (Qwen/Llama) চ্যাট চালাতে আপনার উইন্ডোজ পিসিতে **Ollama** চালু করুন।"
                )
            return (
                f"Hello! I am **Ekram_AI_Brain (Systems-Echo-Structure)** — your local-first AI brain.\n\n"
                f"- **Mode:** Offline Local Brain (100% local, zero cloud dependency)\n"
                f"- **Database:** {'Healthy' if health['ok'] else 'Issue detected'} (SQLite WAL)\n"
                f"- **Stored Memories:** {health['counts']['memories']} | **Tasks:** {health['counts']['agent_tasks']} | **Audit Logs:** {health['counts']['audit_logs']}\n\n"
                f"Try asking about your stored notes, type `remember: <note>`, or install & start **Ollama** on your PC (`ollama pull qwen2.5:3b`) to unlock full local offline LLM reasoning."
            )

        # Explicit remember shortcut inside chat
        remember_match = re.match(r"^(?:মনে\s*রাখো|মনে\s*রাখ|remember(?:\s+this)?)\s*[:\-]?\s*(.+)$", prompt.strip(), re.IGNORECASE | re.DOTALL)
        if remember_match:
            note_text = remember_match.group(1).strip()
            title = note_text[:60] + ("..." if len(note_text) > 60 else "")
            self.memory.add_memory(title=title, content=note_text, category="chat-note", language="bn" if is_bn else "en")
            if is_bn:
                return f"ঠিক আছে, আমি আপনার লোকাল ডেটাবেজে স্থায়ীভাবে সংরক্ষণ করে রাখলাম:\n\n> {note_text}"
            return f"Saved permanently to your local SQLite memory:\n\n> {note_text}"

        # Search / summarize from local memories
        if matched_memories:
            lines = [
                f"{idx}. **{m['title']}** (`{m['category']}`)\n   {m['content']}"
                for idx, m in enumerate(matched_memories[:4], start=1)
            ]
            body = "\n\n".join(lines)
            if is_bn:
                return f"আপনার লোকাল মেমরি কোর থেকে প্রাসঙ্গিক তথ্য পাওয়া গেছে:\n\n{body}"
            return f"Found relevant information in your local memory core:\n\n{body}"

        if is_bn:
            return (
                "আমি আপনার লোকাল মেমরিতে এই বিষয়ে সরাসরি কোনো নোট খুঁজে পাইনি।\n\n"
                "বর্তমানে আমি **অফলাইন লোকাল নলেজ ইঞ্জিন** মোডে চলছি (কোনো ক্লাউড API ছাড়া)। আপনি চাইলে:\n"
                "১. `মনে রাখো: ...` লিখে নতুন তথ্য যোগ করতে পারেন,\n"
                "২. উপরে **মেমরি** বা **এজেন্ট টাস্ক** ট্যাব থেকে কাজ পরিচালনা করতে পারেন,\n"
                "৩. অথবা আপনার উইন্ডোজ পিসিতে **Ollama** চালু করলে আমি সরাসরি অফলাইনে পূর্ণাঙ্গ লোকাল LLM দিয়ে বিস্তারিত উত্তর দিতে পারব।"
            )
        return (
            "I did not find a direct match in your local memory database yet.\n\n"
            "I am currently running in **Offline Local Brain Mode** (zero cloud calls). You can:\n"
            "1. Add knowledge with `remember: <your note>`,\n"
            "2. Use the **Memory** or **Agents** tabs to manage local notes and tasks, or\n"
            "3. Start **Ollama** locally on Windows (`ollama pull qwen2.5:3b`) for full offline local LLM answers."
        )

    def generate_reply(self, prompt: str, preferred_model: str | None = None) -> dict[str, Any]:
        """Generate a local-first answer and log conversation locally."""
        q = (prompt or "").strip()
        matches = self.memory.search_memories(q, limit=5)
        status = self.check_ollama_status()

        provider = "offline-local-brain"
        model_used = "local-knowledge-engine-v1"
        reply: str | None = None

        if status["ollama_online"] and status["available_models"]:
            model_to_use = (
                preferred_model
                if preferred_model in status["available_models"]
                else status["selected_model"]
            )
            reply = self._call_ollama(q, matches, model_to_use)
            if reply:
                provider = "ollama-local"
                model_used = model_to_use

        if not reply:
            reply = self._offline_local_response(q, matches)
            provider = "offline-local-brain"
            model_used = "local-knowledge-engine-v1"

        self.storage.add_conversation("user", q, provider="user", model="human")
        assistant_msg = self.storage.add_conversation("assistant", reply, provider=provider, model=model_used)

        return {
            "reply": reply,
            "provider": provider,
            "model": model_used,
            "matched_memories": [{"id": m["id"], "title": m["title"], "score": m.get("relevance_score", 0)} for m in matches],
            "message": assistant_msg,
            "ollama_status": status,
        }
