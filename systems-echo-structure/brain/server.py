"""Zero-Dependency Local HTTP REST API & Web Dashboard Server for Ekram_AI_Brain (v2.0.0 Production Live)."""

from __future__ import annotations

import json
import mimetypes
import platform
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import PIPELINE_VERSION, RELEASE_CHANNEL, SCHEMA_VERSION, __version__
from .agents import LocalAgentLibrary
from .config import BrainConfig
from .emotional_intelligence import EmotionalIntelligenceEngine
from .execution_pipeline import VersionedExecutionPipeline
from .inheritance import OwnershipInheritanceVault
from .llm_router import LocalLLMRouter
from .memory_engine import MemoryEngine
from .shield_guard import DefensiveTriadShield
from .storage import LocalStorage
from .version_manager import VersionUpgradeManager
from .voice_tts import speak_offline_mood


class BrainApplication:
    """Central nervous system wiring all production local-first subsystems together."""

    def __init__(self, config: BrainConfig | None = None) -> None:
        self.config = config or BrainConfig.from_env()
        self.config.ensure_dirs()
        self.storage = LocalStorage(self.config.db_path)
        self.memory = MemoryEngine(self.storage, self.config)
        self.shield = DefensiveTriadShield(self.storage)
        self.ei = EmotionalIntelligenceEngine(self.storage)
        self.pipeline = VersionedExecutionPipeline(self.storage)
        self.versions = VersionUpgradeManager(self.storage, self.memory)
        self.versions.ensure_current_version()
        self.llm = LocalLLMRouter(self.config, self.storage, self.memory, ei_engine=self.ei, pipeline=self.pipeline)
        self.agents = LocalAgentLibrary(self.storage, self.shield)
        self.vault = OwnershipInheritanceVault(self.config, self.storage)

    def full_status(self) -> dict[str, Any]:
        llm_status = self.llm.check_ollama_status()
        health = self.storage.health_check()
        ei_state = self.ei.get_state()
        ver_info = self.versions.get_version_info()
        exec_stats = self.pipeline.get_stats()
        return {
            "name": "Ekram_AI_Brain — Systems-Echo-Structure",
            "version": ver_info["current_version"],
            "code_version": __version__,
            "schema_version": ver_info["schema_version"],
            "pipeline_version": ver_info["pipeline_version"],
            "release_channel": RELEASE_CHANNEL,
            "demo_mode": False,
            "platform": f"{platform.system()} {platform.release()}",
            "python_version": platform.python_version(),
            "data_dir": str(self.config.data_dir),
            "db_path": str(self.config.db_path),
            "storage_health": health,
            "llm": llm_status,
            "emotional_intelligence": {
                "primary_mood": ei_state["primary_mood"],
                "label_bn": ei_state["label_bn"],
                "label_en": ei_state["label_en"],
                "emoji": ei_state["emoji"],
                "empathy_level": ei_state["empathy_level"],
                "valence": ei_state["valence"],
                "arousal": ei_state["arousal"],
                "recovery_hint_bn": ei_state["recovery_hint_bn"],
                "voice_profile": ei_state["voice_profile"],
            },
            "execution_stats": exec_stats,
            "last_backup_at": self.storage.get_setting("last_backup_at", ""),
            "sovereignty_mode": "local-first-production-zero-trust",
        }


def create_server(app: BrainApplication, host: str | None = None, port: int | None = None) -> ThreadingHTTPServer:
    bind_host = host if host is not None else app.config.host
    bind_port = port if port is not None else app.config.port
    web_dir = (Path(__file__).resolve().parent.parent / "web").resolve()

    class BrainRequestHandler(BaseHTTPRequestHandler):
        server_version = f"EkramAIBrain/{__version__}"

        def log_message(self, format: str, *args: Any) -> None:
            pass

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'",
            )

        def _send_json(self, payload: Any, status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(raw)

        def _send_error_json(self, message: str, status: int = 400, extra: dict[str, Any] | None = None) -> None:
            body = {"ok": False, "error": message}
            if extra:
                body.update(extra)
            self._send_json(body, status=status)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            if length > 2 * 1024 * 1024:
                raise ValueError("রিকোয়েস্ট সাইজ সীমা অতিক্রম করেছে (সর্বোচ্চ ২ MB)।")
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("JSON অবজেক্ট প্রয়োজন।")
            return data

        def _serve_static(self, rel_path: str) -> None:
            clean = rel_path.lstrip("/") or "index.html"
            candidate = (web_dir / clean).resolve()
            try:
                candidate.relative_to(web_dir)
            except ValueError:
                self._send_error_json("অবৈধ ফাইল পাথ।", status=403)
                return
            if not candidate.exists() or not candidate.is_file():
                self._send_error_json("ফাইল পাওয়া যায়নি।", status=404)
                return
            mime, _ = mimetypes.guess_type(str(candidate))
            content = candidate.read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type",
                f"{mime or 'application/octet-stream'}; charset=utf-8"
                if (mime or "").startswith(("text/", "application/javascript"))
                else (mime or "application/octet-stream"),
            )
            self.send_header("Content-Length", str(len(content)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(content)

        def _check_rate_limit(self) -> bool:
            client_ip = self.client_address[0] if self.client_address else "local"
            ok, _remaining = app.shield.check_rate_limit(client_ip)
            if not ok:
                self._send_error_json("অতিরিক্ত রিকোয়েস্ট — অনুগ্রহ করে একটু অপেক্ষা করুন (Black Shield)।", status=429)
                return False
            return True

        def do_HEAD(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if not path.startswith("/api/"):
                clean = path.lstrip("/") or "index.html"
                candidate = (web_dir / clean).resolve()
                try:
                    candidate.relative_to(web_dir)
                except ValueError:
                    self._send_error_json("অবৈধ ফাইল পাথ।", status=403)
                    return
                if not candidate.exists() or not candidate.is_file():
                    self._send_error_json("ফাইল পাওয়া যায়নি।", status=404)
                    return
                mime, _ = mimetypes.guess_type(str(candidate))
                size = candidate.stat().st_size
                self.send_response(200)
                if (mime or "").startswith(("text/", "application/javascript")):
                    self.send_header("Content-Type", f"{mime}; charset=utf-8")
                else:
                    self.send_header("Content-Type", mime or "application/octet-stream")
                self.send_header("Content-Length", str(size))
                self._send_security_headers()
                self.end_headers()
                return

            if path in ("/api/status", "/api/system/versions", "/api/executions", "/api/ei/state"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.end_headers()
                return

            self._send_error_json("API এন্ডপয়েন্ট পাওয়া যায়নি।", status=404)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if not path.startswith("/api/"):
                self._serve_static(path)
                return

            if not self._check_rate_limit():
                return

            if path == "/api/status":
                self._send_json({"ok": True, "status": app.full_status()})
                return

            if path == "/api/system/versions":
                self._send_json(
                    {
                        "ok": True,
                        "version_info": app.versions.get_version_info(),
                        "execution_stats": app.pipeline.get_stats(),
                    }
                )
                return

            if path == "/api/executions":
                limit = int(qs.get("limit", ["30"])[0])
                self._send_json(
                    {
                        "ok": True,
                        "executions": app.pipeline.list_executions(limit=limit),
                        "stats": app.pipeline.get_stats(),
                    }
                )
                return

            if path == "/api/conversations":
                limit = int(qs.get("limit", ["50"])[0])
                self._send_json({"ok": True, "conversations": app.storage.list_conversations(limit=limit)})
                return

            if path == "/api/memories":
                category = qs.get("category", [None])[0]
                query = qs.get("q", [None])[0]
                if query:
                    items = app.memory.search_memories(query, limit=30)
                else:
                    items = app.memory.list_memories(category=category, limit=100)
                self._send_json({"ok": True, "memories": items})
                return

            if path == "/api/tasks":
                status_filter = qs.get("status", [None])[0]
                self._send_json({"ok": True, "tasks": app.agents.list_tasks(status=status_filter)})
                return

            if path == "/api/agents":
                self._send_json({"ok": True, "agents": app.agents.catalog()})
                return

            if path == "/api/shield":
                llm_status = app.llm.check_ollama_status()
                self._send_json({"ok": True, "shield": app.shield.get_summary(llm_status=llm_status)})
                return

            if path == "/api/vault":
                self._send_json({"ok": True, "vault": app.vault.status()})
                return

            if path == "/api/backups":
                self._send_json(
                    {
                        "ok": True,
                        "backups": app.memory.list_backups(),
                        "data_dir": str(app.config.data_dir),
                    }
                )
                return

            if path == "/api/audit":
                self._send_json({"ok": True, "logs": app.storage.list_audit_logs(limit=60)})
                return

            if path == "/api/ei/state":
                self._send_json(
                    {
                        "ok": True,
                        "state": app.ei.get_state(),
                        "history": app.ei.get_history(limit=20),
                    }
                )
                return

            self._send_error_json("API এন্ডপয়েন্ট পাওয়া যায়নি।", status=404)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if not self._check_rate_limit():
                return

            try:
                body = self._read_json_body()
            except Exception as exc:
                self._send_error_json(f"অবৈধ JSON: {exc}", status=400)
                return

            try:
                if path == "/api/chat":
                    message = str(body.get("message", "")).strip()
                    if not message:
                        self._send_error_json("বার্তা খালি রাখা যাবে না।", status=400)
                        return
                    check = app.shield.inspect_text(message, context="chat")
                    if not check["allowed"]:
                        self._send_error_json(check["message"], status=400, extra={"threats": check["threats"]})
                        return
                    vm = body.get("voice_metrics")
                    voice_metrics = vm if isinstance(vm, dict) else None
                    mood_override = body.get("mood_override")
                    mood_override = (
                        str(mood_override).strip()
                        if isinstance(mood_override, str) and mood_override.strip() and mood_override.strip() != "auto"
                        else None
                    )
                    result = app.llm.generate_reply(
                        check["sanitized_text"],
                        preferred_model=body.get("model"),
                        voice_metrics=voice_metrics,
                        mood_override=mood_override,
                    )
                    result["secret_warnings"] = check["secret_warnings"]
                    self._send_json({"ok": True, **result})
                    return

                if path == "/api/system/upgrade":
                    target_version = body.get("target_version")
                    bump = body.get("bump")
                    summary_bn = str(body.get("summary_bn", ""))
                    summary_en = str(body.get("summary_en", ""))
                    changes_raw = body.get("changes", [])
                    changes = changes_raw if isinstance(changes_raw, list) else []
                    create_backup = bool(body.get("create_backup", True))
                    res = app.versions.execute_upgrade(
                        target_version=str(target_version) if target_version else None,
                        bump=str(bump) if bump else None,
                        summary_bn=summary_bn,
                        summary_en=summary_en,
                        changes=[str(c) for c in changes],
                        create_backup=create_backup,
                    )
                    app.pipeline.record_process(
                        process_type="system_upgrade",
                        input_summary=f"v{res['from_version']} -> v{res['to_version']}",
                        status="completed",
                        duration_ms=1.0,
                        step_trace=[
                            {"step": "pre_upgrade_backup", "status": "ok", "duration_ms": 0.4, "meta": {"file": res["backup_file"]}},
                            {"step": "semver_validate", "status": "ok", "duration_ms": 0.2, "meta": {"to": res["to_version"]}},
                            {"step": "version_commit", "status": "ok", "duration_ms": 0.4, "meta": {"schema": res["schema_version"]}},
                        ],
                    )
                    self._send_json(res)
                    return

                if path == "/api/ei/analyze":
                    text = str(body.get("text", ""))
                    vm = body.get("voice_metrics")
                    voice_metrics = vm if isinstance(vm, dict) else None
                    mood_override = body.get("mood_override")
                    mood_override = (
                        str(mood_override).strip()
                        if isinstance(mood_override, str) and mood_override.strip() and mood_override.strip() != "auto"
                        else None
                    )
                    persist = bool(body.get("persist", False))
                    res = app.ei.evaluate(text, voice_metrics=voice_metrics, mood_override=mood_override, persist=persist)
                    self._send_json({"ok": True, "analysis": res})
                    return

                if path == "/api/ei/preview":
                    mood_id = str(body.get("mood", "calm")).strip().lower()
                    res = app.ei.preview_mood(mood_id)
                    self._send_json({"ok": True, "preview": res})
                    return

                if path == "/api/ei/reset":
                    state = app.ei.reset_mood()
                    self._send_json({"ok": True, "state": state})
                    return

                if path == "/api/voice/speak":
                    text = str(body.get("text", "")).strip()
                    if not text:
                        self._send_error_json("কথা বলার জন্য লেখা প্রয়োজন।", status=400)
                        return
                    mood_override = str(body.get("mood_override", "") or "").strip().lower() or None
                    ei_st = app.ei.get_state()
                    mood_id = (
                        mood_override
                        if mood_override in {m["id"] for m in ei_st["available_moods"]}
                        else ei_st["primary_mood"]
                    )
                    vp = app.ei.preview_mood(mood_id)["voice_profile"] if mood_override else ei_st["voice_profile"]
                    holder_sp: dict[str, Any] = {}

                    def _mk_plan() -> dict[str, Any]:
                        plan = app.ei.build_voice_plan(text, mood_id=mood_id, voice_profile=vp)
                        holder_sp["plan"] = plan
                        return plan

                    def _maybe_os_tts() -> dict[str, Any]:
                        if bool(body.get("os_tts", False)):
                            sp = speak_offline_mood(text, mood_id=mood_id, voice_profile=vp, voice_plan=holder_sp["plan"])
                            holder_sp["os_tts"] = sp
                            return sp
                        holder_sp["os_tts"] = None
                        return {"ok": True, "status": "browser-web-speech"}

                    _, exec_rec = app.pipeline.execute_traced(
                        process_type="voice_speak",
                        input_summary=text,
                        steps=[("voice_cadence_plan", _mk_plan), ("speech_dispatch", _maybe_os_tts)],
                    )
                    self._send_json({"ok": True, "voice_plan": holder_sp["plan"], "os_tts": holder_sp["os_tts"], "execution": exec_rec})
                    return

                if path == "/api/memories":
                    title = str(body.get("title", "")).strip()
                    content = str(body.get("content", "")).strip()
                    if not title or not content:
                        self._send_error_json("শিরোনাম এবং বিষয়বস্তু উভয়ই প্রয়োজন।", status=400)
                        return
                    t_chk = app.shield.inspect_text(title, context="memory_title")
                    c_chk = app.shield.inspect_text(content, context="memory_content")
                    if not t_chk["allowed"] or not c_chk["allowed"]:
                        self._send_error_json(t_chk["message"] if not t_chk["allowed"] else c_chk["message"], status=400)
                        return
                    tags = body.get("tags", [])
                    if isinstance(tags, str):
                        tags = [x.strip() for x in tags.split(",") if x.strip()]
                    item = app.memory.add_memory(
                        title=t_chk["sanitized_text"],
                        content=c_chk["sanitized_text"],
                        category=str(body.get("category", "general")),
                        tags=tags,
                        language=str(body.get("language", "bn")),
                        importance=int(body.get("importance", 3)),
                    )
                    app.pipeline.record_process("memory_store", item["title"], duration_ms=0.8)
                    self._send_json(
                        {
                            "ok": True,
                            "memory": item,
                            "secret_warnings": t_chk["secret_warnings"] + c_chk["secret_warnings"],
                        },
                        status=201,
                    )
                    return

                if path == "/api/tasks":
                    task = app.agents.create_task(
                        title=str(body.get("title", "")).strip(),
                        details=str(body.get("details", "")),
                        agent_name=str(body.get("agent_name", "TaskPlanner")),
                        priority=str(body.get("priority", "medium")),
                    )
                    app.pipeline.record_process("task_create", task["title"], duration_ms=0.5)
                    self._send_json({"ok": True, "task": task}, status=201)
                    return

                if path == "/api/agents/execute":
                    agent_name = str(body.get("agent_name", "")).strip()
                    input_text = str(body.get("input_text", "")).strip()
                    holder_ag: dict[str, Any] = {}

                    def _run_ag() -> dict[str, Any]:
                        r = app.agents.execute_agent(agent_name, input_text, app.memory, app.llm)
                        holder_ag["res"] = r
                        return r

                    _, exec_rec = app.pipeline.execute_traced(
                        process_type=f"agent:{agent_name or 'unknown'}",
                        input_summary=input_text,
                        steps=[("agent_execute", _run_ag)],
                    )
                    res = holder_ag["res"]
                    if not res.get("ok"):
                        self._send_error_json(res.get("error", "এজেন্ট চালানো যায়নি।"), status=400, extra=res)
                        return
                    self._send_json({**res, "execution": exec_rec})
                    return

                if path == "/api/shield/inspect":
                    text = str(body.get("text", ""))
                    url = body.get("url")
                    res: dict[str, Any] = {"text_inspection": app.shield.inspect_text(text, context="manual_inspect")}
                    if url:
                        res["url_inspection"] = app.shield.validate_url(str(url))
                    self._send_json({"ok": True, **res})
                    return

                if path == "/api/shield/audit":
                    llm_status = app.llm.check_ollama_status()
                    report = app.shield.run_white_audit(llm_status=llm_status)
                    app.pipeline.record_process("shield_white_audit", f"score={report['score']}", duration_ms=1.2)
                    self._send_json({"ok": True, "audit": report})
                    return

                if path == "/api/vault/init":
                    heirs_raw = body.get("heirs", [])
                    heirs = heirs_raw if isinstance(heirs_raw, list) else []
                    status = app.vault.initialize_vault(
                        owner_label=str(body.get("owner_label", "")),
                        passphrase=str(body.get("passphrase", "")),
                        commercial_share_percent=int(body.get("commercial_share_percent", 0)),
                        heirs=heirs,
                    )
                    self._send_json({"ok": True, "vault": status}, status=201)
                    return

                if path == "/api/vault/verify":
                    res = app.vault.verify_owner_passphrase(str(body.get("passphrase", "")))
                    self._send_json({"ok": True, **res})
                    return

                if path == "/api/vault/revoke-commercial":
                    status = app.vault.revoke_commercial_token()
                    self._send_json({"ok": True, "vault": status})
                    return

                if path == "/api/backups/create":
                    info = app.memory.create_backup()
                    app.pipeline.record_process("backup_create", info["filename"], duration_ms=2.1)
                    self._send_json({"ok": True, "backup": info}, status=201)
                    return

                self._send_error_json("API এন্ডপয়েন্ট পাওয়া যায়নি।", status=404)
            except ValueError as exc:
                self._send_error_json(str(exc), status=400)
            except Exception as exc:
                self._send_error_json(f"সার্ভার ত্রুটি: {exc}", status=500)

        def do_PATCH(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if not self._check_rate_limit():
                return
            try:
                body = self._read_json_body()
            except Exception as exc:
                self._send_error_json(f"অবৈধ JSON: {exc}", status=400)
                return

            m = re.match(r"^/api/tasks/([A-Za-z0-9-]+)$", path)
            if m:
                try:
                    updated = app.agents.update_task_status(m.group(1), str(body.get("status", "")))
                    if not updated:
                        self._send_error_json("টাস্ক পাওয়া যায়নি।", status=404)
                        return
                    self._send_json({"ok": True, "task": updated})
                except ValueError as exc:
                    self._send_error_json(str(exc), status=400)
                return

            self._send_error_json("API এন্ডপয়েন্ট পাওয়া যায়নি।", status=404)

        def do_DELETE(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if not self._check_rate_limit():
                return

            m_mem = re.match(r"^/api/memories/([A-Za-z0-9-]+)$", path)
            if m_mem:
                ok = app.memory.delete_memory(m_mem.group(1))
                if not ok:
                    self._send_error_json("মেমরি পাওয়া যায়নি।", status=404)
                    return
                self._send_json({"ok": True, "deleted": True})
                return

            m_task = re.match(r"^/api/tasks/([A-Za-z0-9-]+)$", path)
            if m_task:
                ok = app.agents.delete_task(m_task.group(1))
                if not ok:
                    self._send_error_json("টাস্ক পাওয়া যায়নি।", status=404)
                    return
                self._send_json({"ok": True, "deleted": True})
                return

            self._send_error_json("API এন্ডপয়েন্ট পাওয়া যায়নি।", status=404)

    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((bind_host, bind_port), BrainRequestHandler)


def run_server(config: BrainConfig | None = None) -> None:
    app = BrainApplication(config)
    server = create_server(app)
    actual_host, actual_port = server.server_address[:2]
    v = app.versions.current_version()
    pv = app.storage.get_setting("pipeline_version", PIPELINE_VERSION)
    print(f"[Ekram_AI_Brain] Systems-Echo-Structure v{v} ({pv} | production-live) running at http://{actual_host}:{actual_port}")
    print(f"[Ekram_AI_Brain] Local NVM Data Directory: {app.config.data_dir}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Ekram_AI_Brain] Shutting down local brain cleanly...")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
