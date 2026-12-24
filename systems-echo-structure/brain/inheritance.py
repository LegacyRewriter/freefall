"""Real Local Cryptographic Ownership & Inheritance Vault (70% Sovereign / 30% Operational Cap)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from pathlib import Path
from typing import Any

from .config import BrainConfig
from .storage import LocalStorage, utc_now_iso

PBKDF2_ITERATIONS = 200_000


def _derive_keys(passphrase: str, salt: bytes) -> tuple[bytes, bytes]:
    """Derive separate encryption stream key and HMAC authentication key using PBKDF2-HMAC-SHA256."""
    master = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=64)
    return master[:32], master[32:]


def _keystream_xor(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    """Stdlib-only authenticated stream cipher (HMAC-SHA256 CTR keystream)."""
    out = bytearray(len(data))
    block_idx = 0
    offset = 0
    while offset < len(data):
        block = hmac.new(enc_key, nonce + block_idx.to_bytes(4, "big"), hashlib.sha256).digest()
        chunk = data[offset : offset + len(block)]
        for i, b in enumerate(chunk):
            out[offset + i] = b ^ block[i]
        offset += len(chunk)
        block_idx += 1
    return bytes(out)


def _seal(plaintext: str, passphrase: str) -> dict[str, str]:
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(passphrase, salt)
    cipher = _keystream_xor(plaintext.encode("utf-8"), enc_key, nonce)
    tag = hmac.new(mac_key, salt + nonce + cipher, hashlib.sha256).digest()
    return {
        "kdf": f"PBKDF2-HMAC-SHA256({PBKDF2_ITERATIONS})",
        "salt": base64.b64encode(salt).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(cipher).decode("ascii"),
        "hmac_sha256": base64.b64encode(tag).decode("ascii"),
    }


def _unseal(sealed: dict[str, str], passphrase: str) -> str:
    salt = base64.b64decode(sealed["salt"])
    nonce = base64.b64decode(sealed["nonce"])
    cipher = base64.b64decode(sealed["ciphertext"])
    expected_tag = base64.b64decode(sealed["hmac_sha256"])
    enc_key, mac_key = _derive_keys(passphrase, salt)
    actual_tag = hmac.new(mac_key, salt + nonce + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(actual_tag, expected_tag):
        raise ValueError("পাসফ্রেজ ভুল অথবা ভল্ট ডেটা পরিবর্তন করা হয়েছে।")
    plain = _keystream_xor(cipher, enc_key, nonce)
    return plain.decode("utf-8")


class OwnershipInheritanceVault:
    """
    Replaces non-existent '70%/30% prompt law' with real local cryptography:
      - 70% Sovereign Core Master Key Shard (PBKDF2 + authenticated encryption)
      - Up to 30% Operational / Commercial Local API Token (revocable, capped at 30%)
      - Lineage Inheritance Manifest (up to 4 generations verifiable metadata, clearly marked as
        technical vault complementing—never replacing—legal will/trust documents)
    """

    def __init__(self, config: BrainConfig, storage: LocalStorage) -> None:
        self.config = config
        self.storage = storage

    def _read_vault(self) -> dict[str, Any] | None:
        path: Path = self.config.vault_path
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_vault(self, data: dict[str, Any]) -> None:
        self.config.ensure_dirs()
        self.config.vault_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def status(self) -> dict[str, Any]:
        vault = self._read_vault()
        if not vault:
            return {
                "initialized": False,
                "sovereign_share_percent": 70,
                "max_commercial_share_percent": 30,
                "commercial_active": False,
                "heirs": [],
                "note_bn": "ভল্ট এখনো তৈরি হয়নি। আপনার মালিকানা কী ও উত্তরাধিকার ম্যানিফেস্ট তৈরি করতে নিচের ফর্ম পূরণ করুন।",
                "legal_disclaimer_bn": "এই ভল্টটি কারিগরি কী-সংরক্ষণের জন্য; আইনগত উত্তরাধিকার নিশ্চিত করতে পৃথক উইল বা ট্রাস্ট দলিল প্রয়োজন।",
            }
        return {
            "initialized": True,
            "owner_label": vault["owner_label"],
            "created_at": vault["created_at"],
            "sovereign_share_percent": 70,
            "commercial_share_percent": vault.get("commercial_share_percent", 0),
            "max_commercial_share_percent": 30,
            "commercial_active": bool(vault.get("commercial_token_hash")),
            "commercial_token_hint": vault.get("commercial_token_hint", ""),
            "lineage_max_generation": 4,
            "heirs": vault.get("heirs", []),
            "manifest_sha256": vault["manifest_sha256"],
            "legal_disclaimer_bn": "এই ভল্টটি কারিগরি কী-সংরক্ষণের জন্য; আইনগত উত্তরাধিকার নিশ্চিত করতে পৃথক উইল বা ট্রাস্ট দলিল প্রয়োজন।",
        }

    def initialize_vault(
        self,
        owner_label: str,
        passphrase: str,
        commercial_share_percent: int = 0,
        heirs: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if not owner_label.strip():
            raise ValueError("মালিকের নাম বা পরিচয় দিন।")
        if len(passphrase) < 8:
            raise ValueError("পাসফ্রেজ কমপক্ষে ৮ অক্ষরের হতে হবে।")

        try:
            comm_pct = int(commercial_share_percent)
        except (TypeError, ValueError):
            comm_pct = 0
        comm_pct = max(0, min(30, comm_pct))  # Strict 30% ceiling

        clean_heirs: list[dict[str, Any]] = []
        for idx, h in enumerate(heirs or [], start=1):
            gen = max(1, min(4, int(h.get("generation", 1))))
            name = str(h.get("label", "")).strip()[:120]
            relation = str(h.get("relation", "Son / Lineage")).strip()[:60]
            if name:
                clean_heirs.append({"order": idx, "generation": gen, "label": name, "relation": relation})

        sovereign_master_secret = secrets.token_urlsafe(32)
        sealed_core = _seal(sovereign_master_secret, passphrase)

        comm_token_plain = ""
        comm_token_hash = ""
        comm_token_hint = ""
        if comm_pct > 0:
            comm_token_plain = "ekb_op_" + secrets.token_urlsafe(24)
            comm_token_hash = hashlib.sha256(comm_token_plain.encode("utf-8")).hexdigest()
            comm_token_hint = f"{comm_token_plain[:12]}...{comm_token_plain[-4:]}"

        now = utc_now_iso()
        manifest_body = {
            "owner_label": owner_label.strip()[:120],
            "sovereign_share_percent": 70,
            "commercial_share_percent": comm_pct,
            "lineage_max_generation": 4,
            "heirs": clean_heirs,
            "created_at": now,
        }
        manifest_sha = hashlib.sha256(
            json.dumps(manifest_body, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()

        vault_data = {
            **manifest_body,
            "sealed_core_shard": sealed_core,
            "commercial_token_hash": comm_token_hash,
            "commercial_token_hint": comm_token_hint,
            "manifest_sha256": manifest_sha,
        }
        self._write_vault(vault_data)
        self.storage.log_audit(
            event_type="vault_initialized",
            table_name="inheritance_vault",
            record_id=manifest_sha[:16],
            payload={"owner": owner_label.strip(), "commercial_share_percent": comm_pct, "heirs_count": len(clean_heirs)},
        )
        res = self.status()
        if comm_token_plain:
            res["generated_commercial_token_once"] = comm_token_plain
        return res

    def verify_owner_passphrase(self, passphrase: str) -> dict[str, Any]:
        vault = self._read_vault()
        if not vault:
            raise ValueError("ভল্ট এখনো তৈরি করা হয়নি।")
        secret = _unseal(vault["sealed_core_shard"], passphrase)
        proof = hashlib.sha256(secret.encode("utf-8")).hexdigest()[:16]
        self.storage.log_audit(
            event_type="vault_verified",
            table_name="inheritance_vault",
            record_id=proof,
            payload={"verified": True},
        )
        return {
            "verified": True,
            "owner_label": vault["owner_label"],
            "core_fingerprint": proof,
            "manifest_sha256": vault["manifest_sha256"],
        }

    def revoke_commercial_token(self) -> dict[str, Any]:
        vault = self._read_vault()
        if not vault:
            raise ValueError("ভল্ট এখনো তৈরি করা হয়নি।")
        vault["commercial_token_hash"] = ""
        vault["commercial_token_hint"] = ""
        vault["commercial_share_percent"] = 0
        self._write_vault(vault)
        self.storage.log_audit(
            event_type="commercial_token_revoked",
            table_name="inheritance_vault",
            payload={"revoked": True},
        )
        return self.status()

    def verify_commercial_token(self, token: str) -> bool:
        vault = self._read_vault()
        if not vault or not vault.get("commercial_token_hash"):
            return False
        candidate = hashlib.sha256((token or "").strip().encode("utf-8")).hexdigest()
        return hmac.compare_digest(candidate, vault["commercial_token_hash"])
