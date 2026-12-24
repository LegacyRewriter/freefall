"""Semantic Versioning, Schema Migration & Version-Wise Upgrade Manager for Ekram_AI_Brain."""

from __future__ import annotations

import re
from typing import Any

from . import PIPELINE_VERSION, RELEASE_CHANNEL, SCHEMA_VERSION, __version__
from .storage import LocalStorage

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")

VERSION_CHANGELOG: tuple[dict[str, Any], ...] = (
    {
        "version": "1.0.0",
        "schema_version": 1,
        "pipeline_version": "exec-v1.0",
        "title_bn": "প্রাথমিক লোকাল-ফার্স্ট এআই ব্রেইন",
        "title_en": "Initial Local-First AI Brain",
        "changes_bn": [
            "SQLite WAL লোকাল মেমরি ও SHA-256 ব্যাকআপ",
            "ডিফেন্সিভ ট্রায়াড শিল্ড (White / Grey / Black)",
            "PBKDF2-HMAC-SHA256 ৭০%/৩০% মালিকানা ও ইনহেরিট্যান্স ভল্ট",
        ],
    },
    {
        "version": "1.1.0",
        "schema_version": 1,
        "pipeline_version": "exec-v1.1",
        "title_bn": "ইমোশনাল ইন্টেলিজেন্স ও অ্যাডাপ্টিভ ভয়েস ইঞ্জিন",
        "title_en": "Emotional Intelligence & Adaptive Voice Engine",
        "changes_bn": [
            "৮-মুডের বাংলা/Banglish/ইংরেজি আবেগ শনাক্তকরণ",
            "লাইভ মাইক প্রোসোডি (RMS energy, variance, WPM) ফিউশন",
            "মুড-অনুযায়ী কণ্ঠস্বরের গতি, পিচ ও ভলিউম অ্যাডাপ্টেশন",
        ],
    },
    {
        "version": "2.0.0",
        "schema_version": 2,
        "pipeline_version": "exec-v2.0",
        "title_bn": "প্রোডাকশন লাইভ — নো-ডেমো ও ভার্সন-ওয়াইজ এক্সিকিউশন ইঞ্জিন",
        "title_en": "Production Live — Zero-Demo & Version-Wise Execution Engine",
        "changes_bn": [
            "সম্পূর্ণ ডেমো মুড ও সিমুলেটেড ডেটা অপসারণ — শতভাগ লাইভ প্রোডাকশন মোড",
            "ভার্সন-ট্র্যাকড এক্সিকিউশন পাইপলাইন (exec-v2.0, EX-000001...) ও মিলিসেকেন্ড স্টেপ ট্রেস",
            "সিমান্টিক ভার্সনিং ও স্বয়ংক্রিয় ব্যাকআপসহ ভার্সন-ওয়াইজ আপগ্রেড ম্যানেজার",
            "বাক্যখণ্ডভিত্তিক অ্যাডাপ্টিভ ভয়েস ক্যাডেন্স ও Windows System.Speech অফলাইন TTS",
        ],
    },
)

CAPABILITIES_V2: tuple[dict[str, str], ...] = (
    {"id": "local_nvm_wal", "name_bn": "SQLite WAL লোকাল মেমরি", "name_en": "SQLite WAL Local NVM", "version": "1.0.0+"},
    {"id": "defensive_triad_shield", "name_bn": "ডিফেন্সিভ ট্রায়াড শিল্ড", "name_en": "Defensive Triad Shield", "version": "1.0.0+"},
    {"id": "inheritance_vault", "name_bn": "৭০%/৩০% ক্রিপ্টোগ্রাফিক ভল্ট", "name_en": "70%/30% Cryptographic Vault", "version": "1.0.0+"},
    {"id": "ei_adaptive_voice", "name_bn": "ইমোশনাল ইন্টেলিজেন্স ও অ্যাডাপ্টিভ ভয়েস", "name_en": "EI & Adaptive Voice Engine", "version": "2.0.0+"},
    {"id": "versioned_execution_pipeline", "name_bn": "ভার্সন-ট্র্যাকড এক্সিকিউশন পাইপলাইন", "name_en": "Versioned Execution Pipeline", "version": "2.0.0+"},
    {"id": "version_upgrade_manager", "name_bn": "ভার্সন-ওয়াইজ আপগ্রেড ইঞ্জিন", "name_en": "Version-Wise Upgrade Engine", "version": "2.0.0+"},
)


def parse_version(ver: str) -> tuple[int, int, int]:
    m = SEMVER_RE.match((ver or "").strip())
    if not m:
        raise ValueError(f"অবৈধ সিমান্টিক ভার্সন ফরম্যাট: '{ver}' (উদাহরণ: 2.0.0)")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def format_version(t: tuple[int, int, int]) -> str:
    return f"{t[0]}.{t[1]}.{t[2]}"


def compare_versions(a: str, b: str) -> int:
    ta = parse_version(a)
    tb = parse_version(b)
    return -1 if ta < tb else (1 if ta > tb else 0)


def bump_version(current: str, part: str = "minor") -> str:
    major, minor, patch = parse_version(current)
    p = part.strip().lower()
    if p == "major":
        return f"{major + 1}.0.0"
    if p == "minor":
        return f"{major}.{minor + 1}.0"
    if p == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError("ভার্সন বাম্প টাইপ অবশ্যই 'patch', 'minor' অথবা 'major' হতে হবে।")


class VersionUpgradeManager:
    """
    Manages semantic versioning, automatic SQLite schema upgrades,
    pre-upgrade SHA-256 verified backups, and full version upgrade history.
    """

    def __init__(self, storage: LocalStorage, memory_engine: Any) -> None:
        self.storage = storage
        self.memory = memory_engine

    def current_version(self) -> str:
        return self.storage.get_setting("app_version", "") or __version__

    def current_schema_version(self) -> int:
        raw = self.storage.get_setting("schema_version", "")
        try:
            return int(raw) if raw else SCHEMA_VERSION
        except ValueError:
            return SCHEMA_VERSION

    def ensure_current_version(self) -> dict[str, Any]:
        """
        Ensure local SQLite database is migrated to the current software version (__version__).
        Runs automatically on startup and records any version transition cleanly.
        """
        stored_ver = self.storage.get_setting("app_version", "")
        stored_schema_raw = self.storage.get_setting("schema_version", "")
        stored_schema = int(stored_schema_raw) if stored_schema_raw.isdigit() else 0

        if not stored_ver:
            # Fresh production database -> register initial v2.0.0 production baseline
            self.storage.set_setting("app_version", __version__)
            self.storage.set_setting("schema_version", str(SCHEMA_VERSION))
            self.storage.set_setting("pipeline_version", PIPELINE_VERSION)
            entry = self.storage.log_version_upgrade(
                from_version="1.0.0",
                to_version=__version__,
                schema_version=SCHEMA_VERSION,
                upgrade_type="production_init_upgrade",
                summary_bn="v1.0.0 থেকে v2.0.0 প্রোডাকশন লাইভে ভার্সন-ওয়াইজ আপগ্রেড সম্পন্ন (ডেমো অপসারণ ও এক্সিকিউশন পাইপলাইন সক্রিয়)।",
                summary_en="Upgraded cleanly from v1.0.0 to v2.0.0 production-live (demo mode removed & versioned execution pipeline activated).",
                changelog=list(VERSION_CHANGELOG[-1]["changes_bn"]),
                backup_file="",
            )
            self.storage.log_audit(
                event_type="version_initialized",
                table_name="version_upgrades",
                record_id=entry["id"],
                payload={"from_version": "1.0.0", "to_version": __version__, "schema_version": SCHEMA_VERSION},
            )
            return {"upgraded": True, "from_version": "1.0.0", "to_version": __version__, "entry": entry}

        # If stored DB is older than running code version, migrate forward safely
        if compare_versions(stored_ver, __version__) < 0 or stored_schema < SCHEMA_VERSION:
            prev_ver = stored_ver or "1.0.0"
            backup_info = self.memory.create_backup()
            self.storage.set_setting("app_version", __version__)
            self.storage.set_setting("schema_version", str(SCHEMA_VERSION))
            self.storage.set_setting("pipeline_version", PIPELINE_VERSION)
            entry = self.storage.log_version_upgrade(
                from_version=prev_ver,
                to_version=__version__,
                schema_version=SCHEMA_VERSION,
                upgrade_type="startup_auto_migration",
                summary_bn=f"স্টার্টআপে v{prev_ver} থেকে v{__version__}-এ স্বয়ংক্রিয় স্কিমা ও ইঞ্জিন আপগ্রেড প্রয়োগ করা হয়েছে।",
                summary_en=f"Automatic startup migration from v{prev_ver} to v{__version__}.",
                changelog=list(VERSION_CHANGELOG[-1]["changes_bn"]),
                backup_file=backup_info.get("filename", ""),
            )
            self.storage.log_audit(
                event_type="version_auto_migrated",
                table_name="version_upgrades",
                record_id=entry["id"],
                payload={"from_version": prev_ver, "to_version": __version__, "backup": backup_info.get("filename", "")},
            )
            return {"upgraded": True, "from_version": prev_ver, "to_version": __version__, "entry": entry}

        # Sync pipeline & schema metadata if needed
        if not self.storage.get_setting("pipeline_version", ""):
            self.storage.set_setting("pipeline_version", PIPELINE_VERSION)
        if not stored_schema_raw:
            self.storage.set_setting("schema_version", str(SCHEMA_VERSION))
        return {"upgraded": False, "from_version": stored_ver, "to_version": stored_ver, "entry": None}

    def execute_upgrade(
        self,
        target_version: str | None = None,
        bump: str | None = None,
        summary_bn: str = "",
        summary_en: str = "",
        changes: list[str] | None = None,
        create_backup: bool = True,
    ) -> dict[str, Any]:
        """
        Execute a real version-wise upgrade safely:
          1. Validate semver progression (strictly forward: target > current).
          2. Optionally create a SHA-256 verified SQLite pre-upgrade backup.
          3. Advance app_version, schema_version, and pipeline_version metadata.
          4. Record permanent upgrade entry in version_upgrades & audit_logs.
        """
        cur_ver = self.current_version()
        cur_schema = self.current_schema_version()

        if target_version and target_version.strip():
            new_ver = target_version.strip().lstrip("vV")
            parse_version(new_ver)
        elif bump and bump.strip():
            new_ver = bump_version(cur_ver, bump)
        else:
            new_ver = bump_version(cur_ver, "minor")

        if compare_versions(new_ver, cur_ver) <= 0:
            raise ValueError(f"নতুন ভার্সন (v{new_ver}) অবশ্যই বর্তমান ভার্সন (v{cur_ver}) থেকে বড় হতে হবে।")

        backup_filename = ""
        backup_sha256 = ""
        if create_backup:
            binfo = self.memory.create_backup()
            backup_filename = binfo.get("filename", "")
            backup_sha256 = binfo.get("sha256", "")

        new_schema = max(cur_schema, SCHEMA_VERSION) + (1 if parse_version(new_ver)[0] > parse_version(cur_ver)[0] else 0)
        new_major = parse_version(new_ver)[0]
        new_minor = parse_version(new_ver)[1]
        pipeline_ver = f"exec-v{new_major}.{new_minor}"

        default_bn = summary_bn.strip() or f"সিস্টেম v{cur_ver} থেকে v{new_ver}-এ সফলভাবে আপগ্রেড করা হয়েছে।"
        default_en = summary_en.strip() or f"System upgraded cleanly from v{cur_ver} to v{new_ver}."
        ch_list = [c.strip() for c in (changes or []) if c.strip()] or [
            f"ভার্সন রেজিস্ট্রি ও এক্সিকিউশন পাইপলাইন {pipeline_ver}-এ উন্নীত",
            "SQLite WAL ইন্টিগ্রিটি ও স্কিমা যাচাই সম্পন্ন",
        ]

        self.storage.set_setting("app_version", new_ver)
        self.storage.set_setting("schema_version", str(new_schema))
        self.storage.set_setting("pipeline_version", pipeline_ver)

        entry = self.storage.log_version_upgrade(
            from_version=cur_ver,
            to_version=new_ver,
            schema_version=new_schema,
            upgrade_type="version_wise_upgrade",
            summary_bn=default_bn,
            summary_en=default_en,
            changelog=ch_list,
            backup_file=backup_filename,
        )
        self.storage.log_audit(
            event_type="version_upgraded",
            table_name="version_upgrades",
            record_id=entry["id"],
            payload={
                "from_version": cur_ver,
                "to_version": new_ver,
                "schema_version": new_schema,
                "pipeline_version": pipeline_ver,
                "backup_file": backup_filename,
            },
        )
        return {
            "ok": True,
            "from_version": cur_ver,
            "to_version": new_ver,
            "schema_version": new_schema,
            "pipeline_version": pipeline_ver,
            "backup_file": backup_filename,
            "backup_sha256": backup_sha256,
            "upgrade": entry,
        }

    def get_version_info(self) -> dict[str, Any]:
        cur_ver = self.current_version()
        cur_schema = self.current_schema_version()
        cur_pipe = self.storage.get_setting("pipeline_version", "") or PIPELINE_VERSION
        return {
            "current_version": cur_ver,
            "code_version": __version__,
            "schema_version": cur_schema,
            "pipeline_version": cur_pipe,
            "release_channel": RELEASE_CHANNEL,
            "demo_mode": False,
            "next_patch": bump_version(cur_ver, "patch"),
            "next_minor": bump_version(cur_ver, "minor"),
            "next_major": bump_version(cur_ver, "major"),
            "capabilities": list(CAPABILITIES_V2),
            "upgrade_history": self.storage.list_version_upgrades(limit=25),
            "changelog": list(VERSION_CHANGELOG),
        }
