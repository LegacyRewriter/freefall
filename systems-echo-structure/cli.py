#!/usr/bin/env python3
"""Ekram_AI_Brain — Systems-Echo-Structure Windows & Cross-Platform CLI."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser

from brain import __version__
from brain.config import BrainConfig
from brain.emotional_intelligence import DEMO_ARC_TURNS
from brain.server import BrainApplication, run_server
from brain.voice_tts import speak_offline_mood


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ekbrain",
        description="Ekram_AI_Brain — Systems-Echo-Structure (Local-First AI Brain CLI)",
    )
    parser.add_argument("--data-dir", help="Override local persistent data directory")
    sub = parser.add_subparsers(dest="command", required=True)

    p_serve = sub.add_parser("serve", help="Start local web dashboard & REST API server")
    p_serve.add_argument("--host", default=None, help="Bind host (default 127.0.0.1)")
    p_serve.add_argument("--port", type=int, default=None, help="Bind port (default 8787)")
    p_serve.add_argument("--open-browser", action="store_true", help="Open dashboard in default browser")

    sub.add_parser("status", help="Show local brain health, DB stats, and Ollama status")

    p_rem = sub.add_parser("remember", help="Save a new memory locally")
    p_rem.add_argument("text", help="Memory content")
    p_rem.add_argument("--title", default="", help="Optional title")
    p_rem.add_argument("--category", default="general", help="Category name")
    p_rem.add_argument("--tags", default="", help="Comma-separated tags")

    p_search = sub.add_parser("search", help="Search local memories (Bengali & English)")
    p_search.add_argument("query", help="Search query")

    p_chat = sub.add_parser("chat", help="Send a query to your local-first AI brain")
    p_chat.add_argument("message", help="Question or command")
    p_chat.add_argument("--speak", action="store_true", help="Speak reply aloud using OS offline TTS adapted to detected mood")

    p_task = sub.add_parser("task", help="Create or list local agent tasks")
    p_task.add_argument("title", nargs="?", default="", help="Task title (omit to list tasks)")
    p_task.add_argument("--details", default="", help="Task details")
    p_task.add_argument("--priority", default="medium", choices=["low", "medium", "high"])

    sub.add_parser("audit", help="Run White/Grey/Black Defensive Triad Shield audit")
    sub.add_parser("backup", help="Create a SHA-256 verified local backup")

    p_mood = sub.add_parser("mood", help="Show or test Emotional Intelligence adaptive mood")
    p_mood.add_argument("text", nargs="?", default="", help="Optional text to analyze mood from")
    p_mood.add_argument("--set", dest="mood_set", default="", help="Override mood (calm/stressed/sad/excited/tired/focused/urgent/frustrated)")
    p_mood.add_argument("--reset", action="store_true", help="Reset adaptive mood baseline to calm")

    p_speak = sub.add_parser("speak", help="Speak text aloud in a mood-adaptive offline voice")
    p_speak.add_argument("text", help="Text to speak")
    p_speak.add_argument("--mood", default="", help="Optional mood override (calm/stressed/sad/excited/tired/focused/urgent/frustrated)")

    p_demo = sub.add_parser("demo", help="Run a full 4-stage Emotional Intelligence adaptive mood conversation demo")
    p_demo.add_argument("--json", action="store_true", help="Output structured JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = BrainConfig.from_env()
    if args.data_dir:
        from pathlib import Path

        config.data_dir = Path(args.data_dir).expanduser().resolve()
    config.ensure_dirs()
    app = BrainApplication(config)

    if args.command == "serve":
        if args.host:
            config.host = args.host
        if args.port:
            config.port = args.port
        if args.open_browser:
            webbrowser.open(f"http://{config.host}:{config.port}")
        run_server(config)
        return 0

    if args.command == "status":
        print(json.dumps(app.full_status(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "remember":
        title = args.title.strip() or (args.text.strip()[:60] + ("..." if len(args.text.strip()) > 60 else ""))
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        item = app.memory.add_memory(title=title, content=args.text, category=args.category, tags=tags)
        print(json.dumps({"ok": True, "memory": item}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "search":
        items = app.memory.search_memories(args.query)
        print(json.dumps({"ok": True, "count": len(items), "results": items}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "chat":
        res = app.llm.generate_reply(args.message)
        print(res["reply"])
        ei = res["emotional_intelligence"]
        vp = ei["voice_profile"]
        print(
            f"\n[Mood: {ei['emoji']} {ei['label_bn']} ({ei['primary_mood']}) | "
            f"Voice: rate={vp['rate']}x pitch={vp['pitch']} vol={vp['volume']} | Provider: {res['provider']}]"
        )
        if args.speak:
            sp = speak_offline_mood(res["reply"], ei["primary_mood"], vp, res.get("voice_plan"))
            print(f"[TTS: {sp.get('engine')} | spoken={sp.get('spoken')}]")
        return 0

    if args.command == "task":
        if args.title.strip():
            t = app.agents.create_task(title=args.title, details=args.details, priority=args.priority)
            print(json.dumps({"ok": True, "task": t}, ensure_ascii=False, indent=2))
        else:
            tasks = app.agents.list_tasks()
            print(json.dumps({"ok": True, "tasks": tasks}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "audit":
        llm_status = app.llm.check_ollama_status()
        print(json.dumps(app.shield.get_summary(llm_status=llm_status), ensure_ascii=False, indent=2))
        return 0

    if args.command == "backup":
        print(json.dumps({"ok": True, "backup": app.memory.create_backup()}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "mood":
        if args.reset:
            print(json.dumps({"ok": True, "state": app.ei.reset_mood()}, ensure_ascii=False, indent=2))
            return 0
        if args.text.strip() or args.mood_set.strip():
            res = app.ei.evaluate(
                args.text,
                mood_override=args.mood_set.strip() or None,
                persist=bool(args.text.strip() or args.mood_set.strip()),
            )
            print(json.dumps({"ok": True, "analysis": res}, ensure_ascii=False, indent=2))
            return 0
        print(json.dumps({"ok": True, "state": app.ei.get_state(), "history": app.ei.get_history(limit=10)}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "speak":
        if args.mood.strip():
            prev = app.ei.preview_mood(args.mood.strip().lower())
            mood_id = prev["mood"]
            vp = prev["voice_profile"]
        else:
            ei_st = app.ei.evaluate(args.text, persist=True)
            mood_id = ei_st["primary_mood"]
            vp = ei_st["voice_profile"]
        plan = app.ei.build_voice_plan(args.text, mood_id=mood_id, voice_profile=vp)
        res = speak_offline_mood(args.text, mood_id=mood_id, voice_profile=vp, voice_plan=plan)
        print(json.dumps({"ok": True, "tts": res, "voice_plan": plan}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "demo":
        app.ei.reset_mood()
        turns_out = []
        for item in DEMO_ARC_TURNS:
            r = app.llm.generate_reply(item["message"], voice_metrics=item["voice_metrics"])
            ei = r["emotional_intelligence"]
            turns_out.append(
                {
                    "stage": item["label_bn"],
                    "user": item["message"],
                    "mood": ei["primary_mood"],
                    "label_bn": ei["label_bn"],
                    "emoji": ei["emoji"],
                    "valence": ei["valence"],
                    "arousal": ei["arousal"],
                    "voice_profile": ei["voice_profile"],
                    "recovery_hint_bn": ei["recovery_hint_bn"],
                    "reply": r["reply"],
                }
            )
        if args.json:
            print(json.dumps({"ok": True, "turns": turns_out, "final_state": app.ei.get_state()}, ensure_ascii=False, indent=2))
        else:
            print("=== Ekram_AI_Brain — Emotional Intelligence Adaptive Voice Demo ===\n")
            for idx, t in enumerate(turns_out, 1):
                vp = t["voice_profile"]
                print(f"[{idx}] {t['stage']}")
                print(f"  ইনপুট: {t['user']}")
                print(f"  শনাক্ত মুড: {t['emoji']} {t['label_bn']} ({t['mood']}) | Valence={t['valence']:+.2f}, Arousal={t['arousal']:.2f}")
                print(f"  অ্যাডাপ্টিভ ভয়েস: rate={vp['rate']}x, pitch={vp['pitch']}, volume={vp['volume']} ({vp['tone_bn']})")
                print(f"  এআই উত্তর: {t['reply'].replace(chr(10), ' ')}")
                print(f"  EI পরামর্শ: {t['recovery_hint_bn']}\n")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
