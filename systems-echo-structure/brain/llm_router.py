"""Local-First LLM Router: Ollama (offline local LLM) + Zero-Internet Local Knowledge Engine + EI Mood Adaptation."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import BrainConfig
from .emotional_intelligence import EmotionalIntelligenceEngine
from .memory_engine import MemoryEngine
from .storage import LocalStorage


def _contains_bengali(text: str) -> bool:
    return bool(re.search(r"[\u0980-\u09FF]", text or ""))


class LocalLLMRouter:
    """
    Routes queries strictly local-first with Emotional Intelligence Adaptive Mood:
      1. Evaluates user text + optional real mic vocal prosody via EmotionalIntelligenceEngine.
      2. If local Ollama is running -> injects empathetic mood directive into local system prompt.
      3. Otherwise -> built-in Offline Local Brain Engine adapts tone, warmth, and conciseness to mood.
    """

    def __init__(
        self,
        config: BrainConfig,
        storage: LocalStorage,
        memory: MemoryEngine,
        ei_engine: EmotionalIntelligenceEngine | None = None,
    ) -> None:
        self.config = config
        self.storage = storage
        self.memory = memory
        self.ei = ei_engine or EmotionalIntelligenceEngine(storage)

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
            "You are Ekram_AI_Brain, a helpful local-first personal AI assistant running locally on the user's computer. "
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
        """Deterministic, mood-adaptive offline local brain response (works 100% offline)."""
        is_bn = _contains_bengali(prompt) or bool(
            re.search(
                r"\b(tension|chinta|mon kharap|kosto|khushi|klanto|joruri|shanto|bhalo|darun)\b",
                prompt.lower(),
            )
        )
        low = prompt.strip().lower()
        health = self.storage.health_check()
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

        # Direct mood / emotional intelligence question
        if any(
            k in low
            for k in (
                "আমার মুড", "কেমন মুড", "emotional", "ইমোশন", "mood", "মুড",
                "আমি কেমন", "আমার কণ্ঠ", "voice mood",
            )
        ) and len(low) < 95:
            vp = ei_state["voice_profile"]
            if is_bn:
                return (
                    f"{prefix}আমার **Emotional Intelligence Adaptive Mood** ইঞ্জিনে এখন আপনার অবস্থা:\n\n"
                    f"- **ধরা পড়া মুড:** {ei_state['emoji']} {ei_state['label_bn']} (`{mood}`)\n"
                    f"- **বিশ্লেষণ উৎস:** `{ei_state['source']}` (কনফিডেন্স: {ei_state['confidence']}%)\n"
                    f"- **সহানুভূতির মাত্রা (Empathy):** `{ei_state['empathy_level']}`\n"
                    f"- **মুড পরিবর্তন (Δmood):** `{ei_state['adaptation_delta']}` ({ei_state['trend_bn']})\n"
                    f"- **অ্যাডাপ্টিভ ভয়েস প্রোসোডি:** গতি `{vp['rate']}x`, পিচ `{vp['pitch']}`, ভলিউম `{vp['volume']}` — {vp['tone_bn']}\n\n"
                    f"আপনি চাইলে ডানদিকের **ইমোশনাল ইন্টেলিজেন্স ও অ্যাডাপ্টিভ ভয়েস ল্যাব** থেকে প্রতিটি মুডের কণ্ঠস্বর সরাসরি শুনতে ও পরীক্ষা করতে পারেন।"
                )
            return (
                f"{prefix}Here is your current **Emotional Intelligence Adaptive Mood** reading:\n\n"
                f"- **Detected Mood:** {ei_state['emoji']} {ei_state['label_en']} (`{mood}`)\n"
                f"- **Signal Source:** `{ei_state['source']}` (Confidence: {ei_state['confidence']}%)\n"
                f"- **Empathy Level:** `{ei_state['empathy_level']}`\n"
                f"- **Adaptation Shift (Δmood):** `{ei_state['adaptation_delta']}`\n"
                f"- **Adaptive Voice Prosody:** rate `{vp['rate']}x`, pitch `{vp['pitch']}`, volume `{vp['volume']}` — {vp['tone_en']}\n\n"
                f"Use the **EI & Adaptive Voice Lab** panel to preview and hear each mood's spoken voice in real time."
            )

        # Status / greeting intent
        if any(k in low for k in ("status", "অবস্থা", "স্ট্যাটাস", "health", "হেলথ", "কেমন আছো", "hello", "হ্যালো", "সালাম", "আসসালামু")):
            if is_bn:
                return (
                    f"{prefix}আসসালামু আলাইকুম! আমি **Ekram_AI_Brain (Systems-Echo-Structure)** — আপনার লোকাল-ফার্স্ট এআই ব্রেইন (ইমোশনাল ইন্টেলিজেন্স অ্যাডাপ্টিভ ভয়েসসহ)।\n\n"
                    f"- **আপনার বর্তমান মুড:** {ei_state['emoji']} {ei_state['label_bn']} (অ্যাডাপ্টিভ কণ্ঠ: {ei_state['voice_profile']['tone_bn']})\n"
                    f"- **লোকাল ডেটাবেজ:** {'সুস্থ ও সুরক্ষিত' if health['ok'] else 'ত্রুটি আছে'} (SQLite WAL)\n"
                    f"- **সংরক্ষিত মেমোরি:** {health['counts']['memories']} টি | **টাস্ক:** {health['counts']['agent_tasks']} টি\n\n"
                    f"আপনি বাংলা বা ইংরেজিতে বলতে বা লিখতে পারেন—আপনার লেখা ও কণ্ঠস্বরের ওপর ভিত্তি করে আমার কণ্ঠ ও উত্তর স্বয়ংক্রিয়ভাবে মানিয়ে নেবে।"
                )
            return (
                f"{prefix}Hello! I am **Ekram_AI_Brain (Systems-Echo-Structure)** — your local-first AI brain with Emotional Intelligence Adaptive Voice.\n\n"
                f"- **Current Adapted Mood:** {ei_state['emoji']} {ei_state['label_en']} ({ei_state['voice_profile']['tone_en']})\n"
                f"- **Local SQLite DB:** {'Healthy' if health['ok'] else 'Issue detected'}\n"
                f"- **Memories:** {health['counts']['memories']} | **Tasks:** {health['counts']['agent_tasks']}\n\n"
                f"Speak or type in Bengali or English — both my replies and spoken voice automatically adapt to your mood."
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
                return f"{prefix}ঠিক আছে, আমি আপনার লোকাল ডেটাবেজে স্থায়ীভাবে সংরক্ষণ করে রাখলাম:\n\n> {note_text}"
            return f"{prefix}Saved permanently to your local SQLite memory:\n\n> {note_text}"

        # Empathetic pure emotion acknowledgement FIRST when user is expressing feelings without asking to search notes
        explicit_emo = bool((ei_state.get("text_signal") or {}).get("has_explicit_emotion"))
        asks_memory = any(k in low for k in ("মেমরি", "নোট", "খুঁজ", "মনে আছে", "memory", "note", "search", "recall"))
        word_count = len(low.split())
        if explicit_emo and not asks_memory and word_count <= 18:
            if mood == "calm" and any(k in low for k in ("ধন্যবাদ", "থ্যাংক", "thanks", "thank")):
                if is_bn:
                    return "আপনাকে স্বাগতম! আপনার মন এখন শান্ত ও স্থিতিশীল জেনে খুব ভালো লাগছে। আপনি যখনই প্রয়োজন মনে করবেন, আমি ঠিক এভাবেই পাশে আছি।"
                return "You're very welcome! I'm glad you're feeling calm and balanced now — I'm right here whenever you need me."
            if is_bn:
                if mood == "frustrated" and any(k in low for k in ("কম্পিউটার", "স্লো", "হ্যাং", "slow", "computer")):
                    return (
                        f"{opening}\n\n"
                        "কম্পিউটার স্লো হলে সাধারণত ব্যাকগ্রাউন্ড মেমরি ও স্টোরেজ চেক করলেই দ্রুত গতি ফিরে আসে। "
                        "চাইলে আমাদের **সিস্টেম ও অডিট লগ** ট্যাবে **White Shield অডিট** চালিয়ে নিন, "
                        "অথবা আমাকে বলুন কোন অ্যাপটি ধীর হচ্ছে—আমি শান্তভাবে ধাপে ধাপে সমাধান বলছি।"
                    )
                extra = {
                    "stressed": "আপনি চাইলে এখন শুধু বলুন কোন বিষয়টি নিয়ে চিন্তা হচ্ছে—আমি ছোট ছোট ধাপে সাজিয়ে দিচ্ছি, অথবা গভীর শ্বাস নিয়ে একটু বিশ্রাম নিন।",
                    "sad": "মন খারাপ থাকলে সব একসাথে সামলানোর দরকার নেই। চাইলে আপনার মনের কথা আমাকে বলতে পারেন, অথবা শান্ত কিছু শুনতে পারেন।",
                    "frustrated": "আসুন একটু শান্ত হই এবং ঠিক কোন জায়গায় সমস্যা হচ্ছে সেটি ধরে ধরে সমাধান করি। আমি প্রস্তুত আছি।",
                    "excited": "চলুন এই দারুণ এনার্জিকে কাজে লাগাই! বলুন আজ কী তৈরি করতে বা শুরু করতে চান।",
                    "tired": "ক্লান্ত শরীরে অতিরিক্ত চাপ নেবেন না। আমি আপনার হয়ে ছোটখাটো কাজ বা নোট গুছিয়ে রাখতে পারি—শুধু বলুন কী করতে হবে।",
                    "calm": "খুব ভালো লাগছে আপনি শান্ত ও স্বাচ্ছন্দ্যে আছেন। বলুন আজ কী নিয়ে কাজ করতে বা কথা বলতে চান।",
                }.get(mood, "আমি আপনার পাশে আছি।")
                return f"{opening}\n\n{extra}"
            extra_en = {
                "stressed": "Tell me what's weighing on you, and we can break it into one small step at a time.",
                "sad": "You don't have to carry everything at once. I'm here to listen or help gently.",
                "frustrated": "Let's slow down for a second and fix the root issue cleanly together.",
                "excited": "Let's channel that great energy — tell me what you'd love to build or do next!",
                "tired": "No need to overwork right now. I can handle quick notes or tasks simply while you rest.",
                "calm": "Glad you're feeling calm and balanced — what would you like to work on next?",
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
                f"{prefix}আমি আপনার লোকাল মেমরিতে এই বিষয়ে সরাসরি কোনো নোট খুঁজে পাইনি।\n\n"
                f"বর্তমানে আমি **অফলাইন লোকাল নলেজ ইঞ্জিন** ও **অ্যাডাপ্টিভ মুড ভয়েস** মোডে চলছি। আপনি চাইলে:\n"
                f"১. `মনে রাখো: ...` লিখে নতুন তথ্য যোগ করতে পারেন,\n"
                f"২. **🎙️ ভয়েস বলুন** দিয়ে কণ্ঠস্বর ও মুড পরীক্ষা করতে পারেন,\n"
                f"৩. অথবা উইন্ডোজে **Ollama** চালু করলে লোকাল LLM আপনার মুড অনুযায়ী স্বয়ংক্রিয়ভাবে উত্তর দেবে।"
            )
        return (
            f"{prefix}I did not find a direct match in your local memory database yet.\n\n"
            f"I am running in **Offline Local Brain Mode** with **Emotional Intelligence Adaptive Voice**. "
            f"Try asking about your mood (`my mood`), saving a note (`remember: ...`), or speaking via the microphone button."
        )

    def generate_reply(
        self,
        prompt: str,
        preferred_model: str | None = None,
        voice_metrics: dict[str, Any] | None = None,
        mood_override: str | None = None,
    ) -> dict[str, Any]:
        """Generate a mood-adapted local-first answer and log conversation + EI telemetry."""
        q = (prompt or "").strip()
        ei_state = self.ei.evaluate(q, voice_metrics=voice_metrics, mood_override=mood_override, persist=True)
        matches = self.memory.search_memories(q, limit=5)
        status = self.check_ollama_status()

        provider = "offline-local-brain"
        model_used = "local-ei-knowledge-v2"
        reply: str | None = None

        # Never send crisis phrases to external/unconfigured models; handle locally with compassionate care
        if not ei_state.get("crisis_detected") and status["ollama_online"] and status["available_models"]:
            model_to_use = (
                preferred_model
                if preferred_model in status["available_models"]
                else status["selected_model"]
            )
            reply = self._call_ollama(q, matches, model_to_use, ei_state)
            if reply:
                provider = "ollama-local-ei"
                model_used = model_to_use

        if not reply:
            reply = self._offline_local_response(q, matches, ei_state)
            provider = "offline-local-brain"
            model_used = "local-ei-knowledge-v2"

        self.storage.add_conversation("user", q, provider="user", model=f"mood:{ei_state['primary_mood']}")
        assistant_msg = self.storage.add_conversation("assistant", reply, provider=provider, model=model_used)
        voice_plan = self.ei.build_voice_plan(
            reply,
            mood_id=ei_state["primary_mood"],
            voice_profile=ei_state.get("voice_profile"),
        )

        return {
            "reply": reply,
            "provider": provider,
            "model": model_used,
            "emotional_intelligence": ei_state,
            "voice_plan": voice_plan,
            "matched_memories": [{"id": m["id"], "title": m["title"], "score": m.get("relevance_score", 0)} for m in matches],
            "message": assistant_msg,
            "ollama_status": status,
        }
