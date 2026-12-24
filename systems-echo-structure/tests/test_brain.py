"""Comprehensive unit & REST API integration tests for Ekram_AI_Brain v2.0.0 (Production Live)."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from brain.config import BrainConfig
from brain.server import BrainApplication, create_server
from brain.version_manager import bump_version, compare_versions, parse_version


class BrainCoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        cfg = BrainConfig(
            host="127.0.0.1",
            port=0,
            data_dir=Path(self.tmp.name),
            ollama_url="http://127.0.0.1:1",
            enable_ollama_auto=True,
        )
        cfg.ensure_dirs()
        self.config = cfg
        self.app = BrainApplication(cfg)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_storage_health_and_production_v2_baseline(self) -> None:
        health = self.app.storage.health_check()
        self.assertTrue(health["ok"])
        self.assertEqual(health["integrity"], "ok")
        self.assertEqual(health["journal_mode"], "wal")
        self.assertIn("execution_logs", health["counts"])
        self.assertIn("version_upgrades", health["counts"])

        status = self.app.full_status()
        self.assertEqual(status["version"], "2.0.0")
        self.assertEqual(status["pipeline_version"], "exec-v2.0")
        self.assertEqual(status["schema_version"], 2)
        self.assertFalse(status["demo_mode"])
        self.assertEqual(status["release_channel"], "production-live")

    def test_semantic_versioning_and_version_wise_upgrade(self) -> None:
        self.assertEqual(parse_version("2.0.0"), (2, 0, 0))
        self.assertLess(compare_versions("1.0.0", "2.0.0"), 0)
        self.assertEqual(bump_version("2.0.0", "patch"), "2.0.1")
        self.assertEqual(bump_version("2.0.0", "minor"), "2.1.0")
        self.assertEqual(bump_version("2.0.0", "major"), "3.0.0")

        # Initial startup logged clean v1.0.0 -> v2.0.0 production upgrade
        v0 = self.app.versions.get_version_info()
        self.assertEqual(v0["current_version"], "2.0.0")
        self.assertFalse(v0["demo_mode"])
        self.assertGreaterEqual(len(v0["upgrade_history"]), 1)

        # Execute real version-wise upgrade 2.0.0 -> 2.1.0 with pre-upgrade SHA-256 backup
        res = self.app.versions.execute_upgrade(
            bump="minor",
            summary_bn="নতুন প্রসেস মডিউল যুক্ত",
            create_backup=True,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["from_version"], "2.0.0")
        self.assertEqual(res["to_version"], "2.1.0")
        self.assertEqual(res["pipeline_version"], "exec-v2.1")
        self.assertTrue(res["backup_file"].startswith("ekbrain_backup_"))
        self.assertEqual(len(res["backup_sha256"]), 64)
        self.assertEqual(self.app.versions.current_version(), "2.1.0")

        # Downgrade or same version must be strictly rejected
        with self.assertRaises(ValueError):
            self.app.versions.execute_upgrade(target_version="2.0.0")
        with self.assertRaises(ValueError):
            self.app.versions.execute_upgrade(target_version="1.5.0")

    def test_versioned_execution_pipeline_and_ei_adaptive_voice(self) -> None:
        # Real stressed text + live mic prosody executes through VersionedExecutionPipeline
        res = self.app.llm.generate_reply(
            "আজকে খুব টেনশন লাগছে, অনেক চাপ আছে!",
            voice_metrics={
                "energy_rms": 0.30,
                "energy_variance": 0.09,
                "speaking_rate_wpm": 170,
                "speech_duration_sec": 3.0,
                "voice_source": "mic-live",
            },
        )
        self.assertEqual(res["provider"], "offline-local-brain")
        self.assertEqual(res["engine_version"], "2.0.0")
        self.assertEqual(res["execution"]["id"], "EX-000001")
        self.assertEqual(res["execution"]["pipeline_version"], "exec-v2.0")
        self.assertEqual(res["execution"]["status"], "completed")
        self.assertGreaterEqual(len(res["execution"]["step_trace"]), 5)
        self.assertEqual(res["emotional_intelligence"]["primary_mood"], "stressed")
        self.assertEqual(res["emotional_intelligence"]["source"], "text+voice-prosody")
        self.assertEqual(res["voice_plan"]["lang"], "bn-BD")
        self.assertGreaterEqual(res["voice_plan"]["chunk_count"], 2)

        # Second execution increments EX sequence cleanly
        res2 = self.app.llm.generate_reply("সিস্টেমের বর্তমান ভার্সন ও এক্সিকিউশন অবস্থা বলো")
        self.assertEqual(res2["execution"]["id"], "EX-000002")
        self.assertIn("v2.0.0", res2["reply"])

        stats = self.app.pipeline.get_stats()
        self.assertEqual(stats["total_executions"], 2)
        self.assertIn("2.0.0", stats["by_version"])

        # Crisis care guardrail still works locally
        crisis = self.app.ei.evaluate("আমি আর বাঁচতে চাই না আত্মহত্যা", persist=False)
        self.assertTrue(crisis["crisis_detected"])
        self.assertIn("Kaan Pete Roi", crisis["crisis_notice_en"])

    def test_memory_backup_shield_and_vault(self) -> None:
        self.app.memory.add_memory(
            title="প্রোডাকশন লোকাল ব্রেইন",
            content="ডেমো ছাড়া লাইভ মোডে ভার্সন-ওয়াইজ চলে।",
            category="ops",
            tags=["production", "v2"],
            language="bn",
            importance=5,
        )
        hits = self.app.memory.search_memories("ভার্সন-ওয়াইজ")
        self.assertEqual(len(hits), 1)
        backup = self.app.memory.create_backup()
        self.assertEqual(len(backup["sha256"]), 64)
        restored = self.app.memory.restore_backup_file(Path(backup["path"]))
        self.assertTrue(restored["ok"])

        # Shield secret redaction & threat blocking
        res_s = self.app.shield.inspect_text("token ghp_1234567890abcdefghij1234567890abcd")
        self.assertTrue(res_s["allowed"])
        self.assertIn("[REDACTED_GITHUB_TOKEN]", res_s["sanitized_text"])
        res_t = self.app.shield.inspect_text("delete ../../etc/passwd <script>x</script>")
        self.assertFalse(res_t["allowed"])

        # Vault 70/30 clamp & token verify
        v = self.app.vault.initialize_vault("Owner Name", "StrongPass2026!", commercial_share_percent=90)
        self.assertEqual(v["sovereign_share_percent"], 70)
        self.assertEqual(v["commercial_share_percent"], 30)
        tok = v["generated_commercial_token_once"]
        self.assertTrue(self.app.vault.verify_commercial_token(tok))

    def test_http_rest_api_production_and_no_demo_routes(self) -> None:
        server = create_server(self.app, host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        try:
            # Static assets + HEAD
            with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                html = resp.read().decode("utf-8")
                self.assertIn("v2.0.0", html)
                self.assertNotIn("অটো মুড ও ভয়েস ডেমো চালান", html)

            with urllib.request.urlopen(urllib.request.Request(f"{base}/", method="HEAD"), timeout=5) as resp:
                self.assertEqual(resp.status, 200)

            # Removed demo routes MUST return 404 (no demo mode!)
            for gone_path, method in (("/api/ei/demo-arc", "POST"), ("/api/memories/seed", "POST")):
                req_gone = urllib.request.Request(
                    f"{base}{gone_path}",
                    data=b"{}" if method == "POST" else None,
                    headers={"Content-Type": "application/json"},
                    method=method,
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_gone, timeout=5)
                self.assertEqual(ctx.exception.code, 404)

            # Version & Execution endpoints
            with urllib.request.urlopen(f"{base}/api/system/versions", timeout=5) as resp:
                vd = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(vd["ok"])
                self.assertEqual(vd["version_info"]["current_version"], "2.0.0")
                self.assertFalse(vd["version_info"]["demo_mode"])

            # Real live chat execution -> returns EX-000001
            req_chat = urllib.request.Request(
                f"{base}/api/chat",
                data=json.dumps({"message": "আমার মুড ও ভার্সন জানাও"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_chat, timeout=5) as resp:
                cd = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(cd["ok"])
                self.assertEqual(cd["execution"]["id"], "EX-000001")
                self.assertEqual(cd["engine_version"], "2.0.0")

            # Real version-wise upgrade via HTTP API
            req_up = urllib.request.Request(
                f"{base}/api/system/upgrade",
                data=json.dumps({"bump": "patch", "summary_bn": "লাইভ প্যাচ আপগ্রেড"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_up, timeout=5) as resp:
                ud = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ud["ok"])
                self.assertEqual(ud["to_version"], "2.0.1")

            with urllib.request.urlopen(f"{base}/api/executions?limit=10", timeout=5) as resp:
                ed = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ed["ok"])
                self.assertGreaterEqual(len(ed["executions"]), 2)

            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
