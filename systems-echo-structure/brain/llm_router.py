"""Local-First LLM Router: Versioned Execution Pipeline + Ollama + Offline EI Adaptive Brain."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import BrainConfig
from .emotional_intelligence import EmotionalIntelligenceEngine
from .execution_pipeline import VersionedExecutionPipeline
from .memory_engine import MemoryEngine
from .storage import LocalStorage


def _contains_bengali(text: str) -> bool:
    return bool(re.search(r"[ঀ-৿]", text or ""))


class LocalLLMRouter:
    """
    Executes every user turn through the Versioned Execution Pipeline (exec-v2.0):
      1. Real Emotional Intelligence evaluation (text + live mic prosody fusion).
      2. Local SQLite WAL memory search.
      3. Local Ollama LLM (with mood adaptation) or Offline Local EI Brain.
      4. Mood-adaptive chunked voice prosody plan.
      5. Versioned execution ledger commit (EX-000001...).
    """

    def __init__(
        self,
        config: BrainConfig,
        storage: LocalStorage,
        memory: MemoryEngine,
        ei_engine: EmotionalIntelligenceEngine | None = None,
        pipeline: VersionedExecutionPipeline | None = None,
    ) -> None:
        self.config = config
        self.storage = storage
        self.memory = memory
        self.ei = ei_engine or EmotionalIntelligenceEngine(storage)
        self.pipeline = pipeline or VersionedExecutionPipeline(storage)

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

    def _call_ollama(
        self,
        prompt: str,
        context_memories: list[dict[str, Any]],
        model: str,
        ei_state: dict[str, Any],
    ) -> str | None:
        mem_block = "\n".join(
            f"- [{m['category']}] {m['title']}: {m['content']}" for m in context_memories[:6]
        )
        mood_directive = ei_state.get("ollama_style_directive", "")
        system_prompt = (
            "You are Ekram_AI_Brain, a local-first production AI assistant running locally on the user's computer. "
            "Be concise, practical, honest, and reply in the same language as the user (Bengali, Banglish, or English). "
            "Never claim to perform impossible actions outside the local machine.\n"
            f"Emotional Intelligence Adaptation: {mood_directive}\n"
            + (f"Relevant local memories:\n{mem_block}" if mem_block else "")
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": 0.45},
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

    def _offline_local_response(
        self,
        prompt: str,
        matched_memories: list[dict[str, Any]],
        ei_state: dict[str, Any],
    ) -> str:
        """Deterministic, mood-adaptive offline local brain response (100% offline production)."""
        is_bn = _contains_bengali(prompt) or bool(
            re.search(
                r"\b(tension|chinta|mon kharap|kosto|khushi|klanto|joruri|shanto|bhalo|darun|version|upgrade)\b",
                prompt.lower(),
            )
        )
        low = prompt.strip().lower()
        health = self.storage.health_check()
        engine_ver = self.storage.get_setting("app_version", "") or "2.0.0"
        pipe_ver = self.storage.get_setting("pipeline_version", "") or "exec-v2.0"
        schema_ver = self.storage.get_setting("schema_version", "2")
        mood = ei_state["primary_mood"]

        # Ethical crisis care response first
        if ei_state.get("crisis_detected"):
            return ei_state["crisis_notice_bn"] if is_bn else ei_state["crisis_notice_en"]

        opening = ei_state["opening_bn"] if is_bn else ei_state["opening_en"]
        should_prepend_opening = (
            mood in ("stressed", "sad", "frustrated", "excited", "tired", "urgent")
            and not re.match(r"^(?:মনে\s*রাখো|remember)\b", prompt.strip(), re.IGNORECASE)
        )
        prefix = f"{opening}\n\n" if should_prepend_opening else ""

        # Direct version / upgrade / execution status question
        if any(
            k in low
            for k in ("ভার্সন", "version", "আপগ্রেড", "upgrade", "এক্সিকিউশন", "execution")
        ) and len(low) < 100:
            est = self.pipeline.get_stats()
            upgrades = self.storage.list_version_upgrades(limit=5)
            if is_bn:
                return (
                    f"{prefix}সিস্টেমের লাইভ ভার্সন ও এক্সিকিউশন প্রসেস তথ্য:\n\n"
                    f"- **বর্তমান ইঞ্জিন ভার্সন:** `v{engine_ver}` (প্রোডাকশন লাইভ — ডেমো মোড বন্ধ)\n"
                    f"- **এক্সিকিউশন পাইপলাইন:** `{pipe_ver}` (SQLite স্কিমা `v{schema_ver}`)\n"
                    f"- **মোট এক্সিকিউশন সম্পন্ন:** `{est['total_executions']}` বার (গড় সময়: `{est['avg_duration_ms']} ms`)\n"
                    f"- **মোট ভার্সন আপগ্রেড রেকর্ড:** `{len(upgrades)}` টি\n\n"
                    f"আপনি **৬. ভার্সন, এক্সিকিউশন ও সিস্টেম** ট্যাব থেকে সম্পূর্ণ এক্সিকিউশন লেজার দেখতে এবং স্বয়ংক্রিয় SHA-256 ব্যাকআপসহ পরবর্তী ভার্সন-ওয়াইজ আপগ্রেড চালাতে পারবেন।"
                )
            return (
                f"{prefix}Here is your live **Version & Execution Engine** status:\n\n"
                f"- **Active Engine Version:** `v{engine_ver}` (Production Live — Zero-Demo Mode)\n"
                f"- **Execution Pipeline:** `{pipe_ver}` (SQLite Schema `v{schema_ver}`)\n"
                f"- **Total Executions:** `{est['total_executions']}` (Average latency: `{est['avg_duration_ms']} ms`)\n"
                f"- **Recorded Version Upgrades:** `{len(upgrades)}`\n\n"
                f"Open **Tab 6 (Version, Execution & System)** to inspect the execution ledger or trigger a clean version-wise upgrade."
            )

        # Direct mood / emotional intelligence question
        if any(
            k in low
            for k in ("আমার মুড", "কেমন মুড", "emotional", "ইমোশন", "mood", "মুড", "আমি কেমন", "আমার কণ্ঠ", "voice mood")
        ) and len(low) < 95:
            vp = ei_state["voice_profile"]
            if is_bn:
                return (
                    f"{prefix}আমার **Emotional Intelligence Adaptive Mood** ইঞ্জিনে এখন আপনার লাইভ অবস্থা:\n\n"
                    f"- **ধরা পড়া মুড:** {ei_state['emoji']} {ei_state['label_bn']} (`{mood}`)\n"
                    f"- **বিশ্লেষণ উৎস:** `{ei_state['source']}` (কনফিডেন্স: {ei_state['confidence']}%)\n"
                    f"- **সহানুভূতির মাত্রা (Empathy):** `{ei_state['empathy_level']}`\n"
                    f"- **মুড পরিবর্তন (Δmood):** `{ei_state['adaptation_delta']}` ({ei_state['trend_bn']})\n"
                    f"- **অ্যাডাপ্টিভ ভয়েস প্রোসোডি:** গতি `{vp['rate']}x`, পিচ `{vp['pitch']}`, ভলিউম `{vp['volume']}` — {vp['tone_bn']}\n"
                    f"- **লাইভ ভার্সন:** `v{engine_ver}` (`{pipe_ver}`)"
                )
            return (
                f"{prefix}Here is your live **Emotional Intelligence Adaptive Mood** state:\n\n"
                f"- **Detected Mood:** {ei_state['emoji']} {ei_state['label_en']} (`{mood}`)\n"
                f"- **Signal Source:** `{ei_state['source']}` (Confidence: {ei_state['confidence']}%)\n"
                f"- **Empathy Level:** `{ei_state['empathy_level']}`\n"
                f"- **Adaptation Shift (Δmood):** `{ei_state['adaptation_delta']}`\n"
                f"- **Adaptive Voice Prosody:** rate `{vp['rate']}x`, pitch `{vp['pitch']}`, volume `{vp['volume']}` — {vp['tone_en']}\n"
                f"- **Active Engine:** `v{engine_ver}` (`{pipe_ver}`)"
            )

        # Status / greeting intent
        if any(k in low for k in ("status", "অবস্থা", "স্ট্যাটাস", "health", "হেলথ", "কেমন আছো", "hello", "হ্যালো", "সালাম", "আসসালামু")):
            if is_bn:
                return (
                    f"{prefix}আসসালামু আলাইকুম! আমি **Ekram_AI_Brain (Systems-Echo-Structure v{engine_ver})** — আপনার লাইভ লোকাল-ফার্স্ট এআই ব্রেইন।\n\n"
                    f"- **বর্তমান মুড:** {ei_state['emoji']} {ei_state['label_bn']} (কণ্ঠ: {ei_state['voice_profile']['tone_bn']})\n"
                    f"- **এক্সিকিউশন পাইপলাইন:** `{pipe_ver}` | **ডেটাবেজ:** {'সুস্থ (SQLite WAL)' if health['ok'] else 'ত্রুটি'}\n"
                    f"- **সংরক্ষিত মেমোরি:** {health['counts']['memories']} টি | **সম্পন্ন এক্সিকিউশন:** {health['counts']['execution_logs']} টি\n\n"
                    f"বলুন বা লিখুন—আপনার প্রতিটি কমান্ড ও কণ্ঠস্বর ভার্সন-ট্র্যাকড পাইপলাইনে সরাসরি প্রসেস হবে।"
                )
            return (
                f"{prefix}Hello! I am **Ekram_AI_Brain (Systems-Echo-Structure v{engine_ver})** — your production local-first AI brain.\n\n"
                f"- **Current Mood:** {ei_state['emoji']} {ei_state['label_en']} ({ei_state['voice_profile']['tone_en']})\n"
                f"- **Execution Pipeline:** `{pipe_ver}` | **Local SQLite DB:** {'Healthy' if health['ok'] else 'Issue'}\n"
                f"- **Memories:** {health['counts']['memories']} | **Executions Logged:** {health['counts']['execution_logs']}"
            )

        # Explicit remember shortcut inside chat
        remember_match = re.match(
            r"^(?:মনে\s*রাখো|মনে\s*রাখ|remember(?:\s+this)?)\s*[:\-]?\s*(.+)$",
            prompt.strip(),
            re.IGNORECASE | re.DOTALL,
        )
        if remember_match:
            note_text = remember_match.group(1).strip()
            title = note_text[:60] + ("..." if len(note_text) > 60 else "")
            self.memory.add_memory(title=title, content=note_text, category="chat-note", language="bn" if is_bn else "en")
            if is_bn:
                return f"{prefix}ঠিক আছে, আমি আপনার লোকাল SQLite WAL ডেটাবেজে স্থায়ীভাবে সংরক্ষণ করে রাখলাম:\n\n> {note_text}"
            return f"{prefix}Saved permanently to your local SQLite WAL memory:\n\n> {note_text}"

        # Empathetic pure emotion acknowledgement FIRST when user expresses real emotion
        explicit_emo = bool((ei_state.get("text_signal") or {}).get("has_explicit_emotion"))
        asks_memory = any(k in low for k in ("মেমরি", "নোট", "খুঁজ", "মনে আছে", "memory", "note", "search", "recall"))
        word_count = len(low.split())
        if explicit_emo and not asks_memory and word_count <= 18:
            if mood == "calm" and any(k in low for k in ("ধন্যবাদ", "থ্যাংক", "thanks", "thank")):
                if is_bn:
                    return "আপনাকে স্বাগতম! আপনার মন এখন শান্ত ও স্থিতিশীল জেনে ভালো লাগছে। বলুন, এখন কী করতে চান?"
                return "You're very welcome! Glad you're feeling calm and balanced — what would you like to work on next?"
            if is_bn:
                if mood == "frustrated" and any(k in low for k in ("কম্পিউটার", "স্লো", "হ্যাং", "slow", "computer")):
                    return (
                        f"{opening}\n\n"
                        "কম্পিউটার স্লো হলে ব্যাকগ্রাউন্ড প্রসেস ও লোকাল স্টোরেজ চেক করলেই দ্রুত গতি ফিরে আসে। "
                        "আপনি চাইলে **ডিফেন্সিভ ট্রায়াড শিল্ড** থেকে **White Shield অডিট** চালাতে পারেন, "
                        "অথবা বলুন কোন অ্যাপে সমস্যা হচ্ছে—আমি ধাপে ধাপে সমাধান দিচ্ছি।"
                    )
                extra = {
                    "stressed": "বলুন কোন বিষয়টি নিয়ে চাপ বা চিন্তা হচ্ছে—আমি ছোট ছোট ধাপে সাজিয়ে দিচ্ছি।",
                    "sad": "মন খারাপ থাকলে সব একসাথে সামলানোর দরকার নেই। চাইলে আপনার কথা আমাকে বলতে পারেন।",
                    "frustrated": "আসুন একটু শান্ত হয়ে ঠিক কোন জায়গায় সমস্যা হচ্ছে সেটি ধরে ধরে সমাধান করি।",
                    "excited": "চলুন এই ইতিবাচক এনার্জিকে কাজে লাগাই! বলুন এখন কী তৈরি করতে চান।",
                    "tired": "ক্লান্ত শরীরে অতিরিক্ত চাপ নেবেন না। আমি হালকাভাবে আপনার প্রয়োজনীয় কাজটি গুছিয়ে দিচ্ছি।",
                    "calm": "ভালো লাগছে আপনি শান্ত ও স্থিতিশীল আছেন। বলুন কী নিয়ে কাজ করতে চান।",
                }.get(mood, "আমি আপনার পাশে আছি।")
                return f"{opening}\n\n{extra}"
            extra_en = {
                "stressed": "Tell me what's on your mind, and we can tackle it one clear step at a time.",
                "sad": "You don't have to carry everything at once. I'm here to listen and help calmly.",
                "frustrated": "Let's calmly pinpoint the root cause and fix it step by step.",
                "excited": "Let's turn that great energy into real progress — what would you like to do next?",
                "tired": "Let's keep things light and simple so you can rest.",
                "calm": "Glad you're steady — what would you like to work on next?",
            }.get(mood, "I'm right here with you.")
            return f"{opening}\n\n{extra_en}"

        # Search / summarize from local memories
        if matched_memories:
            lines = [
                f"{idx}. **{m['title']}** (`{m['category']}`)\n   {m['content']}"
                for idx, m in enumerate(matched_memories[:4], start=1)
            ]
            body = "\n\n".join(lines)
            if is_bn:
                return f"{prefix}আপনার লোকাল মেমরি কোর থেকে প্রাসঙ্গিক তথ্য পাওয়া গেছে:\n\n{body}"
            return f"{prefix}Found relevant information in your local memory core:\n\n{body}"

        if is_bn:
            return (
                f"{prefix}আমি আপনার লোকাল মেমরিতে এই বিষয়ে কোনো সংরক্ষিত নোট পাইনি।\n\n"
                f"বর্তমানে আমি **লাইভ অফলাইন EI ব্রেইন (`v{engine_ver}` / `{pipe_ver}`)** মোডে সক্রিয় আছি। আপনি সরাসরি লিখতে বা মাইকে বলতে পারেন—যেমন: `মনে রাখো: ...`, `আমার মুড জানো`, অথবা `সিস্টেমের ভার্সন বলো`।"
            )
        return (
            f"{prefix}I did not find a direct match in your local memory store yet.\n\n"
            f"Running in **Live Production EI Mode (`v{engine_ver}` / `{pipe_ver}`)**. "
            f"Try saving a note (`remember: ...`), checking your mood, or asking for version & execution status."
        )

    def generate_reply(
        self,
        prompt: str,
        preferred_model: str | None = None,
        voice_metrics: dict[str, Any] | None = None,
        mood_override: str | None = None,
    ) -> dict[str, Any]:
        """Execute a full real production turn via the Versioned Execution Pipeline."""
        q = (prompt or "").strip()
        status = self.check_ollama_status()
        engine_ver = self.storage.get_setting("app_version", "") or "2.0.0"

        holder: dict[str, Any] = {}

        def _step_ei() -> dict[str, Any]:
            ei_st = self.ei.evaluate(q, voice_metrics=voice_metrics, mood_override=mood_override, persist=True)
            holder["ei"] = ei_st
            return ei_st

        def _step_memory() -> dict[str, Any]:
            matches = self.memory.search_memories(q, limit=5)
            holder["matches"] = matches
            return {"matches": len(matches)}

        def _step_llm() -> dict[str, Any]:
            ei_st = holder["ei"]
            matches = holder["matches"]
            provider = "offline-local-brain"
            model_used = "local-ei-exec-v2"
            reply: str | None = None
            if not ei_st.get("crisis_detected") and status["ollama_online"] and status["available_models"]:
                model_to_use = (
                    preferred_model
                    if preferred_model in status["available_models"]
                    else status["selected_model"]
                )
                reply = self._call_ollama(q, matches, model_to_use, ei_st)
                if reply:
                    provider = "ollama-local-ei"
                    model_used = model_to_use
            if not reply:
                reply = self._offline_local_response(q, matches, ei_st)
            holder["reply"] = reply
            holder["provider"] = provider
            holder["model_used"] = model_used
            return {"provider": provider, "model": model_used}

        def _step_voice_plan() -> dict[str, Any]:
            ei_st = holder["ei"]
            vp = self.ei.build_voice_plan(
                holder["reply"],
                mood_id=ei_st["primary_mood"],
                voice_profile=ei_st.get("voice_profile"),
            )
            holder["voice_plan"] = vp
            return vp

        def _step_persist() -> dict[str, Any]:
            ei_st = holder["ei"]
            self.storage.add_conversation("user", q, provider="user", model=f"mood:{ei_st['primary_mood']}")
            msg = self.storage.add_conversation(
                "assistant", holder["reply"], provider=holder["provider"], model=holder["model_used"]
            )
            holder["assistant_msg"] = msg
            return {"ok": True, "status": "persisted"}

        _, exec_receipt = self.pipeline.execute_traced(
            process_type="chat_ei_voice",
            input_summary=q,
            steps=[
                ("ei_emotion_eval", _step_ei),
                ("memory_lookup", _step_memory),
                ("llm_inference", _step_llm),
                ("voice_cadence_plan", _step_voice_plan),
                ("sqlite_wal_persist", _step_persist),
            ],
        )

        return {
            "reply": holder["reply"],
            "provider": holder["provider"],
            "model": holder["model_used"],
            "engine_version": engine_ver,
            "emotional_intelligence": holder["ei"],
            "voice_plan": holder["voice_plan"],
            "execution": exec_receipt,
            "matched_memories": [
                {"id": m["id"], "title": m["title"], "score": m.get("relevance_score", 0)}
                for m in holder["matches"]
            ],
            "message": holder["assistant_msg"],
            "ollama_status": status,
        }
