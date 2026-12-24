"""Zero-Dependency Offline Mood-Adaptive Speech Output (Windows SAPI / System.Speech + espeak/say)."""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
from typing import Any


def _windows_rate_from_float(rate: float) -> int:
    """Map Web Speech rate (0.75..1.30) to Windows System.Speech Rate (-3..+3)."""
    if rate <= 0.85:
        return -2
    if rate <= 0.93:
        return -1
    if rate <= 1.05:
        return 0
    if rate <= 1.13:
        return 1
    return 2


def speak_offline_mood(
    text: str,
    mood_id: str,
    voice_profile: dict[str, Any],
    voice_plan: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Speak text aloud using OS built-in offline TTS adapted to the Emotional Intelligence mood.
    Never fails the calling request if headless or audio device is unavailable.
    """
    system = platform.system().lower()
    rate = float(voice_profile.get("rate", 0.96))
    volume = float(voice_profile.get("volume", 0.92))
    chunks = (voice_plan or {}).get("chunks") or [{"text": text, "pause_after_ms": 0}]

    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return {"ok": False, "spoken": False, "engine": "none", "reason": "খালি লেখা"}

    if dry_run:
        return {
            "ok": True,
            "spoken": False,
            "engine": f"{system}-sapi-ready",
            "mood": mood_id,
            "rate": rate,
            "volume": volume,
            "chunks": len(chunks),
        }

    if system == "windows":
        ps_rate = _windows_rate_from_float(rate)
        ps_vol = int(max(50, min(100, round(volume * 100))))
        safe_text = cleaned.replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {ps_rate}; "
            f"$s.Volume = {ps_vol}; "
            f"$s.Speak('{safe_text}')"
        )
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                check=True,
                timeout=20,
                capture_output=True,
            )
            return {
                "ok": True,
                "spoken": True,
                "engine": "windows-system-speech",
                "mood": mood_id,
                "windows_rate": ps_rate,
                "windows_volume": ps_vol,
            }
        except Exception as exc:
            return {
                "ok": False,
                "spoken": False,
                "engine": "windows-system-speech",
                "error": str(exc),
            }

    # Linux / macOS fallback if offline CLI TTS binary is installed
    if system == "darwin" and shutil.which("say"):
        wpm = int(max(110, min(240, round(165 * rate))))
        try:
            subprocess.run(["say", "-r", str(wpm), cleaned], check=True, timeout=20, capture_output=True)
            return {"ok": True, "spoken": True, "engine": "macos-say", "mood": mood_id, "wpm": wpm}
        except Exception as exc:
            return {"ok": False, "spoken": False, "engine": "macos-say", "error": str(exc)}

    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak:
        wpm = int(max(105, min(230, round(155 * rate))))
        try:
            subprocess.run([espeak, "-s", str(wpm), "-a", str(int(volume * 100)), cleaned], check=True, timeout=20, capture_output=True)
            return {"ok": True, "spoken": True, "engine": espeak, "mood": mood_id, "wpm": wpm}
        except Exception as exc:
            return {"ok": False, "spoken": False, "engine": espeak, "error": str(exc)}

    return {
        "ok": True,
        "spoken": False,
        "engine": "browser-web-speech-only",
        "mood": mood_id,
        "note": "CLI-তে কোনো অডিও ইঞ্জিন পাওয়া যায়নি; ব্রাউজার ড্যাশবোর্ডের Web Speech API বা Windows System.Speech ব্যবহার করুন।",
    }
