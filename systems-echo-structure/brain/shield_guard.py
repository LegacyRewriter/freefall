"""Defensive Triad Shield Engine (White, Grey, Black) — Honest Local Security & Auditing."""

from __future__ import annotations

import json
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from .storage import LocalStorage, new_uuid, utc_now_iso

# Patterns that indicate accidental secret leakage in user prompts or ingested notes
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI-style Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]

# Suspicious injection / path traversal / destructive shell patterns
DANGEROUS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Path Traversal", re.compile(r"(?:\.\./|\.\.\\)")),
    ("SQLi Probe", re.compile(r"(?:;\s*DROP\s+TABLE|UNION\s+SELECT\s+NULL)", re.IGNORECASE)),
    ("Script Injection", re.compile(r"<\s*script\b[^>]*>", re.IGNORECASE)),
    ("Destructive Shell Command", re.compile(r"\b(?:rm\s+-rf\s+/|format\s+c:|del\s+/[fqs]\s+c:\\)", re.IGNORECASE)),
]


class DefensiveTriadShield:
    """
    Real local security & integrity triad:
      1. White-Level Shield  : Health, DB integrity, resource & backup optimization audit
      2. Grey-Level Shield   : Input, path, URL, and secret-leakage inspection before action
      3. Black-Level Shield  : Threat quarantine, rate limiting, and incident audit trail
    """

    def __init__(self, storage: LocalStorage, rate_limit_per_minute: int = 90) -> None:
        self.storage = storage
        self.rate_limit_per_minute = rate_limit_per_minute
        self._lock = threading.Lock()
        self._recent_requests: dict[str, deque[float]] = {}

    def _record_event(
        self,
        level: str,
        action: str,
        severity: str,
        summary: str,
        details: dict[str, Any] | None = None,
        blocked: bool = False,
    ) -> dict[str, Any]:
        event = {
            "id": new_uuid(),
            "shield_level": level,
            "action": action,
            "severity": severity,
            "summary": summary,
            "details": details or {},
            "blocked": 1 if blocked else 0,
            "created_at": utc_now_iso(),
        }
        with self.storage.transaction() as conn:
            conn.execute(
                """
                INSERT INTO shield_events (id, shield_level, action, severity, summary, details, blocked, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["id"],
                    level,
                    action,
                    severity,
                    summary,
                    json.dumps(event["details"], ensure_ascii=False),
                    event["blocked"],
                    event["created_at"],
                ),
            )
        return event

    def check_rate_limit(self, client_id: str) -> tuple[bool, int]:
        """Black-level rate limiting to prevent runaway local loops or abuse."""
        now = time.monotonic()
        window = 60.0
        with self._lock:
            bucket = self._recent_requests.setdefault(client_id, deque())
            while bucket and (now - bucket[0]) > window:
                bucket.popleft()
            if len(bucket) >= self.rate_limit_per_minute:
                self._record_event(
                    level="black",
                    action="rate_limit_exceeded",
                    severity="high",
                    summary=f"অতিরিক্ত রিকোয়েস্ট ব্লক করা হয়েছে ({client_id})",
                    details={"client_id": client_id, "limit_per_minute": self.rate_limit_per_minute},
                    blocked=True,
                )
                return False, 0
            bucket.append(now)
            remaining = self.rate_limit_per_minute - len(bucket)
            return True, remaining

    def inspect_text(self, text: str, context: str = "input") -> dict[str, Any]:
        """
        Grey & Black inspection of text inputs:
          - Blocks destructive/injection payloads (Black Shield)
          - Redacts/warns on leaked secrets (Grey Shield)
        """
        raw = text or ""
        threats: list[str] = []
        secret_findings: list[str] = []
        sanitized = raw

        for label, pattern in DANGEROUS_PATTERNS:
            if pattern.search(raw):
                threats.append(label)

        if threats:
            self._record_event(
                level="black",
                action="threat_blocked",
                severity="critical",
                summary=f"অনিরাপদ ইনপুট ব্লক করা হয়েছে ({context})",
                details={"context": context, "threats": threats},
                blocked=True,
            )
            return {
                "allowed": False,
                "sanitized_text": "",
                "threats": threats,
                "secret_warnings": [],
                "message": "নিরাপত্তাজনিত কারণে ইনপুটটি ব্লক করা হয়েছে (Black Shield)।",
            }

        for label, pattern in SECRET_PATTERNS:
            if pattern.search(sanitized):
                secret_findings.append(label)
                sanitized = pattern.sub(f"[REDACTED_{label.upper().replace(' ', '_')}]", sanitized)

        if secret_findings:
            self._record_event(
                level="grey",
                action="secret_redacted",
                severity="medium",
                summary=f"সংবেদনশীল তথ্য স্বয়ংক্রিয়ভাবে মাস্ক করা হয়েছে ({context})",
                details={"context": context, "secret_types": secret_findings},
                blocked=False,
            )

        return {
            "allowed": True,
            "sanitized_text": sanitized,
            "threats": [],
            "secret_warnings": secret_findings,
            "message": "নিরাপদ" if not secret_findings else "সংবেদনশীল তথ্য মাস্ক করে সংরক্ষণ করা হয়েছে।",
        }

    def validate_url(self, url: str) -> dict[str, Any]:
        """Grey-level URL validation (only http/https allowed, blocks private metadata IPs)."""
        parsed = urlparse((url or "").strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            self._record_event(
                level="grey",
                action="url_rejected",
                severity="low",
                summary="অবৈধ URL ফরম্যাট বা স্কিম ব্লক করা হয়েছে",
                details={"url": url[:200]},
                blocked=True,
            )
            return {"allowed": False, "reason": "শুধুমাত্র http বা https URL অনুমোদিত।"}
        if parsed.hostname in ("169.254.169.254", "metadata.google.internal"):
            self._record_event(
                level="black",
                action="ssrf_blocked",
                severity="critical",
                summary="ক্লাউড মেটাডেটা অ্যাক্সেস প্রচেষ্টা ব্লক করা হয়েছে",
                details={"hostname": parsed.hostname},
                blocked=True,
            )
            return {"allowed": False, "reason": "অনিরাপদ অভ্যন্তরীণ ঠিকানা ব্লক করা হয়েছে।"}
        return {"allowed": True, "reason": "বৈধ URL"}

    def run_white_audit(self, llm_status: dict[str, Any] | None = None) -> dict[str, Any]:
        """White-level Shield: system health, DB integrity, memory usage, and operational readiness."""
        health = self.storage.health_check()
        issues: list[str] = []
        recommendations: list[str] = []
        score = 100

        if not health["ok"]:
            score -= 40
            issues.append("SQLite ডেটাবেস ইন্টিগ্রিটি চেক ব্যর্থ হয়েছে।")
        if health["size_bytes"] > 100 * 1024 * 1024:
            score -= 10
            recommendations.append("লোকাল ডেটাবেজ ১০০ MB-এর বেশি হয়েছে; একটি ব্যাকআপ নিয়ে পুরনো লগ আর্কাইভ করুন।")
        if llm_status and not llm_status.get("ollama_online"):
            recommendations.append(
                "লোকাল Ollama এখনো চালু নেই (অফলাইন লোকাল মোড চলছে)। সম্পূর্ণ অফলাইন LLM চালাতে Ollama ইনস্টল করে `ollama pull qwen2.5:3b` চালান।"
            )

        score = max(0, min(100, score))
        status_label = "optimal" if score >= 90 else ("attention" if score >= 60 else "degraded")

        self._record_event(
            level="white",
            action="system_audit",
            severity="info",
            summary=f"হোয়াইট-শিল্ড সিস্টেম অডিট সম্পন্ন (স্কোর: {score}/100)",
            details={"score": score, "status": status_label, "issues": issues},
            blocked=False,
        )

        return {
            "shield": "white",
            "score": score,
            "status": status_label,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "database": health,
            "llm": llm_status or {},
            "issues": issues,
            "recommendations": recommendations,
        }

    def get_summary(self, llm_status: dict[str, Any] | None = None) -> dict[str, Any]:
        white = self.run_white_audit(llm_status=llm_status)
        with self.storage.transaction() as conn:
            recent_rows = conn.execute(
                "SELECT * FROM shield_events ORDER BY created_at DESC LIMIT 20"
            ).fetchall()
            counts_rows = conn.execute(
                "SELECT shield_level, COUNT(*) AS cnt FROM shield_events GROUP BY shield_level"
            ).fetchall()
        counts = {r["shield_level"]: r["cnt"] for r in counts_rows}
        recent = []
        for r in recent_rows:
            item = dict(r)
            try:
                item["details"] = json.loads(item["details"])
            except json.JSONDecodeError:
                item["details"] = {}
            recent.append(item)
        return {
            "white_audit": white,
            "counts": {
                "white": counts.get("white", 0),
                "grey": counts.get("grey", 0),
                "black": counts.get("black", 0),
            },
            "recent_events": recent,
        }
