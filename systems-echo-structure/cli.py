#!/usr/bin/env python3
"""Ekram_AI_Brain — Systems-Echo-Structure Windows & Cross-Platform CLI."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser

from brain import __version__
from brain.config import BrainConfig
from brain.server import BrainApplication, run_server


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
        print(f"\n[Provider: {res['provider']} | Model: {res['model']}]")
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

    return 1


if __name__ == "__main__":
    sys.exit(main())
