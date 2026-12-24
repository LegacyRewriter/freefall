"""Comprehensive unit & REST API integration tests for Ekram_AI_Brain (Systems-Echo-Structure)."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from brain.agents import LocalAgentLibrary
from brain.config import BrainConfig
from brain.inheritance import OwnershipInheritanceVault
from brain.llm_router import LocalLLMRouter
from brain.memory_engine import MemoryEngine
from brain.server import BrainApplication, create_server
from brain.shield_guard import DefensiveTriadShield
from brain.storage import LocalStorage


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

    def test_http_rest_api_and_static_dashboard(self) -> None:
        server = create_server(self.app, host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        try:
            # Static dashboard loads cleanly
            with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                html = resp.read().decode("utf-8")
                self.assertIn("Ekram_AI_Brain", html)

            # Status endpoint
            with urllib.request.urlopen(f"{base}/api/status", timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["status"]["name"], "Ekram_AI_Brain — Systems-Echo-Structure")

            # Chat POST
            req = urllib.request.Request(
                f"{base}/api/chat",
                data=json.dumps({"message": "সিস্টেমের অবস্থা বলো"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertIn("Ekram_AI_Brain", data["reply"])

            # Security header present
            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
