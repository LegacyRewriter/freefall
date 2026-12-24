"""Comprehensive unit & REST API integration tests for Ekram_AI_Brain (Systems-Echo-Structure)."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from brain.config import BrainConfig
from brain.server import BrainApplication, create_server


class BrainCoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        cfg = BrainConfig(
            host="127.0.0.1",
            port=0,
            data_dir=Path(self.tmp.name),
            ollama_url="http://127.0.0.1:1",  # unreachable -> deterministic offline mode
            enable_ollama_auto=True,
        )
        cfg.ensure_dirs()
        self.config = cfg
        self.app = BrainApplication(cfg)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_storage_health_and_wal(self) -> None:
        health = self.app.storage.health_check()
        self.assertTrue(health["ok"])
        self.assertEqual(health["integrity"], "ok")
        self.assertEqual(health["journal_mode"], "wal")

    def test_memory_bengali_and_english_crud_search_and_backup(self) -> None:
        self.app.memory.add_memory(
            title="উইন্ডোজ লোকাল এআই ব্রেইন",
            content="Ollama এবং SQLite ব্যবহার করে সম্পূর্ণ অফলাইনে চালানো যাবে।",
            category="architecture",
            tags=["windows", "ollama", "local"],
            language="bn",
            importance=5,
        )
        self.app.memory.add_memory(
            title="English Backup Plan",
            content="Export SHA-256 verified snapshots daily.",
            category="ops",
            tags=["backup", "sha256"],
            language="en",
            importance=4,
        )

        bn_hits = self.app.memory.search_memories("উইন্ডোজ Ollama")
        self.assertEqual(len(bn_hits), 1)
        self.assertIn("উইন্ডোজ", bn_hits[0]["title"])

        en_hits = self.app.memory.search_memories("SHA-256 backup")
        self.assertEqual(len(en_hits), 1)

        backup = self.app.memory.create_backup()
        self.assertTrue(Path(backup["path"]).exists())
        self.assertEqual(len(backup["sha256"]), 64)

        # Delete first memory and restore from backup
        mem_id = bn_hits[0]["id"]
        self.assertTrue(self.app.memory.delete_memory(mem_id))
        self.assertEqual(len(self.app.memory.search_memories("উইন্ডোজ")), 0)

        restored = self.app.memory.restore_backup_file(Path(backup["path"]))
        self.assertTrue(restored["ok"])
        self.assertEqual(len(self.app.memory.search_memories("উইন্ডোজ")), 1)

    def test_offline_llm_chat_and_inline_remember(self) -> None:
        res = self.app.llm.generate_reply("সিস্টেমের অবস্থা বলো")
        self.assertEqual(res["provider"], "offline-local-brain")
        self.assertIn("Ekram_AI_Brain", res["reply"])

        rem = self.app.llm.generate_reply("মনে রাখো: আমার লক্ষ্য উইন্ডোজে লোকাল ব্রেইন চালু করা")
        self.assertIn("সংরক্ষণ", rem["reply"])
        found = self.app.memory.search_memories("উইন্ডোজে লোকাল ব্রেইন")
        self.assertGreaterEqual(len(found), 1)

    def test_defensive_triad_shield(self) -> None:
        # Grey shield redacts leaked GitHub token
        res_secret = self.app.shield.inspect_text("আমার টোকেন ghp_1234567890abcdefghij1234567890abcd")
        self.assertTrue(res_secret["allowed"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", res_secret["sanitized_text"])
        self.assertTrue(len(res_secret["secret_warnings"]) >= 1)

        # Black shield blocks path traversal & destructive commands
        res_threat = self.app.shield.inspect_text("delete ../../etc/passwd and <script>alert(1)</script>")
        self.assertFalse(res_threat["allowed"])
        self.assertTrue(len(res_threat["threats"]) >= 1)

        # URL validation blocks metadata IP and non-http schemes
        self.assertFalse(self.app.shield.validate_url("file:///C:/Windows/System32")["allowed"])
        self.assertFalse(self.app.shield.validate_url("http://169.254.169.254/latest/meta-data")["allowed"])
        self.assertTrue(self.app.shield.validate_url("https://github.com/LegacyRewriter/Systems-Echo-Structure")["allowed"])

        summary = self.app.shield.get_summary(llm_status=self.app.llm.check_ollama_status())
        self.assertEqual(summary["white_audit"]["shield"], "white")
        self.assertGreaterEqual(summary["counts"]["grey"], 1)
        self.assertGreaterEqual(summary["counts"]["black"], 1)

    def test_agents_and_tasks(self) -> None:
        task = self.app.agents.create_task("উইন্ডোজ ব্যাকআপ শিডিউল সেটআপ", details="প্রতিদিন একটি ব্যাকআপ", priority="high")
        self.assertEqual(task["status"], "pending")
        self.assertEqual(task["priority"], "high")

        updated = self.app.agents.update_task_status(task["id"], "completed")
        self.assertEqual(updated["status"], "completed")

        opt = self.app.agents.execute_agent("PromptArchitect", "উইন্ডোজে ভয়েস কমান্ড বানাতে চাই", self.app.memory, self.app.llm)
        self.assertTrue(opt["ok"])
        self.assertIn("বাস্তবসম্মত সীমাবদ্ধতা", opt["result"]["optimized_prompt"])

    def test_ownership_inheritance_vault_crypto(self) -> None:
        # Commercial share above 30% is strictly clamped to 30
        status = self.app.vault.initialize_vault(
            owner_label="Md Ekramul Islam Khan",
            passphrase="SuperStrongPass2026",
            commercial_share_percent=95,
            heirs=[{"label": "Son", "relation": "Son", "generation": 1}],
        )
        self.assertTrue(status["initialized"])
        self.assertEqual(status["sovereign_share_percent"], 70)
        self.assertEqual(status["commercial_share_percent"], 30)
        token = status.get("generated_commercial_token_once", "")
        self.assertTrue(token.startswith("ekb_op_"))
        self.assertTrue(self.app.vault.verify_commercial_token(token))
        self.assertFalse(self.app.vault.verify_commercial_token("ekb_op_wrong"))

        verified = self.app.vault.verify_owner_passphrase("SuperStrongPass2026")
        self.assertTrue(verified["verified"])

        with self.assertRaises(ValueError):
            self.app.vault.verify_owner_passphrase("WrongPassphrase")

        revoked = self.app.vault.revoke_commercial_token()
        self.assertFalse(revoked["commercial_active"])
        self.assertFalse(self.app.vault.verify_commercial_token(token))

    def test_emotional_intelligence_text_and_voice_prosody_adaptation(self) -> None:
        # Starts in calm baseline
        st0 = self.app.ei.get_state()
        self.assertEqual(st0["primary_mood"], "calm")
        self.assertIn("available_moods", st0)
        self.assertEqual(len(st0["available_moods"]), 8)

        # Stressed Bengali text + high-variance/fast mic prosody fuses into stressed mood & soothing voice
        res_stressed = self.app.ei.evaluate(
            text="আজকে খুব টেনশন ও চাপ লাগছে, খুব দুশ্চিন্তা হচ্ছে!",
            voice_metrics={
                "energy_rms": 0.31,
                "energy_variance": 0.09,
                "speaking_rate_wpm": 172,
                "speech_duration_sec": 3.4,
                "voice_source": "mic-live",
            },
            persist=True,
        )
        self.assertEqual(res_stressed["source"], "text+voice-prosody")
        self.assertEqual(res_stressed["primary_mood"], "stressed")
        self.assertEqual(res_stressed["empathy_level"], "high")
        self.assertLess(res_stressed["voice_profile"]["rate"], 0.95)
        self.assertTrue(res_stressed["mood_changed"])
        self.assertGreater(res_stressed["adaptation_delta"], 0.1)

        # Excited Banglish text + bright energetic mic prosody shifts mood and raises pitch/rate
        res_excited = self.app.ei.evaluate(
            text="darun! khub khushi ar onek excited lagche awesome!",
            voice_metrics={
                "energy_rms": 0.35,
                "energy_variance": 0.03,
                "speaking_rate_wpm": 165,
                "speech_duration_sec": 2.8,
            },
            persist=True,
        )
        self.assertEqual(res_excited["primary_mood"], "excited")
        self.assertGreater(res_excited["valence"], 0.4)
        self.assertGreater(res_excited["voice_profile"]["pitch"], 1.05)

        # Preview mood without mutating stored state
        before_preview = self.app.ei.get_state()["primary_mood"]
        prev = self.app.ei.preview_mood("sad")
        self.assertEqual(prev["mood"], "sad")
        self.assertLess(prev["voice_profile"]["rate"], 0.90)
        self.assertEqual(self.app.ei.get_state()["primary_mood"], before_preview)

        # LLM reply adapts empathetically & stores mood history
        chat_res = self.app.llm.generate_reply("আমার মনটা আজ খুব খারাপ লাগছে একা লাগছে")
        self.assertEqual(chat_res["provider"], "offline-local-brain")
        self.assertEqual(chat_res["emotional_intelligence"]["primary_mood"], "sad")
        self.assertIn("ভার", chat_res["reply"])
        self.assertGreaterEqual(len(self.app.ei.get_history(limit=10)), 3)

        # Crisis guardrail activates with care support notice
        crisis = self.app.ei.evaluate("আমি আর বাঁচতে চাই না আত্মহত্যা", persist=False)
        self.assertTrue(crisis["crisis_detected"])
        self.assertIn("Kaan Pete Roi", crisis["crisis_notice_en"])

        # Voice plan builds mood-paced chunks with inter-phrase pauses
        plan = self.app.ei.build_voice_plan(
            "চিন্তা করবেন না। আমি আপনার পাশে আছি।",
            mood_id="stressed",
            voice_profile=res_stressed["voice_profile"],
        )
        self.assertEqual(plan["lang"], "bn-BD")
        self.assertEqual(plan["chunk_count"], 2)
        self.assertGreaterEqual(plan["inter_phrase_pause_ms"], 250)
        self.assertIn("recovery_hint_bn", st0)

        # Manual override & reset
        ov = self.app.ei.evaluate("ঠিক আছে", mood_override="urgent", persist=True)
        self.assertEqual(ov["source"], "manual-override")
        self.assertEqual(ov["primary_mood"], "urgent")
        reset_st = self.app.ei.reset_mood()
        self.assertEqual(reset_st["primary_mood"], "calm")

    def test_http_rest_api_and_static_dashboard(self) -> None:
        server = create_server(self.app, host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        try:
            # Static dashboard + assets load cleanly
            with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                html = resp.read().decode("utf-8")
                self.assertIn("Ekram_AI_Brain", html)
                self.assertIn("অ্যাডাপ্টিভ ভয়েস মুড ল্যাব", html)

            with urllib.request.urlopen(f"{base}/app.js", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                js = resp.read().decode("utf-8")
                self.assertIn("speakAdaptiveText", js)

            # HEAD requests succeed on static & status endpoints
            with urllib.request.urlopen(urllib.request.Request(f"{base}/", method="HEAD"), timeout=5) as resp:
                self.assertEqual(resp.status, 200)
            with urllib.request.urlopen(urllib.request.Request(f"{base}/app.js", method="HEAD"), timeout=5) as resp:
                self.assertEqual(resp.status, 200)

            # Status endpoint includes Emotional Intelligence summary
            with urllib.request.urlopen(f"{base}/api/status", timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["status"]["name"], "Ekram_AI_Brain — Systems-Echo-Structure")
                self.assertIn("emotional_intelligence", data["status"])
                self.assertEqual(data["status"]["emotional_intelligence"]["primary_mood"], "calm")

            # EI state & analyze & preview & reset endpoints
            with urllib.request.urlopen(f"{base}/api/ei/state", timeout=5) as resp:
                ei_st = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ei_st["ok"])
                self.assertEqual(len(ei_st["state"]["available_moods"]), 8)

            req_an = urllib.request.Request(
                f"{base}/api/ei/analyze",
                data=json.dumps({
                    "text": "onek klanto lagche ghum pacche na",
                    "persist": False,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_an, timeout=5) as resp:
                an = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(an["ok"])
                self.assertEqual(an["analysis"]["primary_mood"], "tired")

            req_pv = urllib.request.Request(
                f"{base}/api/ei/preview",
                data=json.dumps({"mood": "excited"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_pv, timeout=5) as resp:
                pv = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(pv["ok"])
                self.assertEqual(pv["preview"]["mood"], "excited")

            # Chat POST with live vocal prosody metrics
            req = urllib.request.Request(
                f"{base}/api/chat",
                data=json.dumps({
                    "message": "আমার খুব টেনশন হচ্ছে আজকে",
                    "voice_metrics": {
                        "energy_rms": 0.29,
                        "energy_variance": 0.08,
                        "speaking_rate_wpm": 168,
                        "speech_duration_sec": 2.9,
                    },
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertIn("emotional_intelligence", data)
                self.assertEqual(data["emotional_intelligence"]["primary_mood"], "stressed")
                self.assertEqual(data["emotional_intelligence"]["source"], "text+voice-prosody")

            req_rst = urllib.request.Request(
                f"{base}/api/ei/reset",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_rst, timeout=5) as resp:
                rst = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(rst["ok"])
                self.assertEqual(rst["state"]["primary_mood"], "calm")

            # Auto-demo arc endpoint runs all 4 emotional turns & confirms recovery to calm
            req_arc = urllib.request.Request(
                f"{base}/api/ei/demo-arc",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_arc, timeout=5) as resp:
                arc = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(arc["ok"])
                self.assertEqual(len(arc["turns"]), 4)
                moods_seq = [t["emotional_intelligence"]["primary_mood"] for t in arc["turns"]]
                self.assertEqual(moods_seq, ["stressed", "frustrated", "excited", "calm"])
                self.assertEqual(arc["final_state"]["primary_mood"], "calm")
                self.assertIn("voice_plan", arc["turns"][0])
                self.assertGreaterEqual(arc["turns"][0]["voice_plan"]["chunk_count"], 1)

            # Voice speak endpoint generates adaptive voice plan & OS TTS dry-run
            req_sp = urllib.request.Request(
                f"{base}/api/voice/speak",
                data=json.dumps({"text": "দারুণ! খুব ভালো লাগছে!", "mood_override": "excited"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_sp, timeout=5) as resp:
                sp = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(sp["ok"])
                self.assertEqual(sp["voice_plan"]["mood"], "excited")
                self.assertGreater(sp["voice_plan"]["voice_profile"]["rate"], 1.05)

            # Security header present
            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
