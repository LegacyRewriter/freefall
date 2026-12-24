"""Configuration and local Non-Volatile persistent data directory management."""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path


def detect_default_data_dir() -> Path:
    """Choose a persistent local data directory suitable for Windows, macOS, Linux, or sandbox."""
    explicit = os.environ.get("EKBRAIN_DATA_DIR", "").strip()
    if explicit:
        return Path(explicit).expanduser().resolve()

    system = platform.system().lower()
    if system == "windows":
        local_appdata = os.environ.get("LOCALAPPDATA", "").strip()
        if local_appdata:
            return (Path(local_appdata) / "EkramAIBrain").resolve()
        return (Path.home() / "AppData" / "Local" / "EkramAIBrain").resolve()

    # In Linux/macOS sandbox or portable checkout, default to ./data inside project root
    project_root = Path(__file__).resolve().parent.parent
    return (project_root / "data").resolve()


@dataclass
class BrainConfig:
    host: str = "127.0.0.1"
    port: int = 8787
    data_dir: Path = None  # type: ignore[assignment]
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    llm_timeout_seconds: float = 30.0
    enable_ollama_auto: bool = True
    # Optional cloud sync (STRICTLY OFF by default — Zero-Trust Local-First)
    supabase_url: str = ""
    supabase_key: str = ""

    @classmethod
    def from_env(cls) -> "BrainConfig":
        data_dir = detect_default_data_dir()
        host = os.environ.get("EKBRAIN_HOST", "127.0.0.1").strip() or "127.0.0.1"
        try:
            port = int(os.environ.get("EKBRAIN_PORT", os.environ.get("PORT", "8787")))
        except ValueError:
            port = 8787

        try:
            timeout = float(os.environ.get("EKBRAIN_LLM_TIMEOUT", "30"))
        except ValueError:
            timeout = 30.0

        enable_ollama = os.environ.get("EKBRAIN_ENABLE_OLLAMA", "1").strip().lower() not in (
            "0",
            "false",
            "no",
        )

        return cls(
            host=host,
            port=port,
            data_dir=data_dir,
            ollama_url=os.environ.get("EKBRAIN_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/"),
            ollama_model=os.environ.get("EKBRAIN_OLLAMA_MODEL", "qwen2.5:3b").strip() or "qwen2.5:3b",
            llm_timeout_seconds=timeout,
            enable_ollama_auto=enable_ollama,
            supabase_url=os.environ.get("EKBRAIN_SUPABASE_URL", "").strip().rstrip("/"),
            supabase_key=os.environ.get("EKBRAIN_SUPABASE_KEY", "").strip(),
        )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "brain_nvm.db"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def vault_path(self) -> Path:
        return self.data_dir / "inheritance_vault.json"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
