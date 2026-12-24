# Systems-Echo-Structure — Ekram_AI_Brain (Local-First Edition)

এটি **Ekram_AI_Brain**-এর বাস্তব, কার্যকর এবং লোকাল-ফার্স্ট (Local-First) ওপেন-সোর্স বাস্তবায়ন — বিশেষভাবে **Windows 10/11** পিসিতে ইন্টারনেট ছাড়াও চালানোর উপযোগী করে তৈরি।

This repository implements a **real, working, zero-dependency Local-First AI Brain** inspired by the `Ekram_AI_Brain` and `Systems-Echo-Structure` architecture — engineered honestly with real software components instead of non-executable prompt fantasies.

---

## বাস্তব স্থাপত্য ও মডিউলসমূহ (Real Architecture)

| ধারণা | বাস্তব সফটওয়্যার বাস্তবায়ন (What Actually Works) |
|---|---|
| **Local NVM Core** | Persistent **SQLite WAL** database stored locally in `%LOCALAPPDATA%\EkramAIBrain\brain_nvm.db` (on Windows) with **SHA-256 verified backups**. |
| **Zero-Dependency Local LLM** | Auto-detects local **Ollama** (`http://127.0.0.1:11434`) for 100% offline local inference (`qwen2.5:3b`, `llama3.2:3b`, etc.) + built-in **Offline Local Knowledge Engine** so it works immediately with zero internet. |
| **Emotional Intelligence & Adaptive Voice Mood** | Persistent **8-mood EI engine** (`calm`, `focused`, `stressed`, `sad`, `frustrated`, `excited`, `tired`, `urgent`) fusing Bengali/Banglish/English sentiment cues + **real-time Web Audio API mic prosody** (RMS energy, vocal variance, speaking pace) + **mood-adaptive TTS prosody** (`rate`, `pitch`, `volume`, tone) & interactive **Adaptive Voice Mood Lab** (with Ollama mood-style injection & local compassionate crisis guardrail). |
| **Voice Command Interface** | Built-in **Web Speech API** voice dictation & **mood-adaptive spoken responses** in Microsoft Edge / Chrome on Windows (supports **বাংলা `bn-BD`** and **English `en-US`**). |
| **Execution Agents Library** | Real local Python agents: `TaskPlanner`, `PromptArchitect`, `MemoryKeeper`, `SystemAuditor` with SQLite task board & full audit trail. |
| **Defensive Triad Shield** | Real security triad: **White Shield** (DB integrity & health audit), **Grey Shield** (input/URL inspection & secret redaction), **Black Shield** (threat blocking & rate limiting). |
| **70% / 30% Ownership & Inheritance Vault** | Real **PBKDF2-HMAC-SHA256** (200,000 iterations) authenticated cryptographic vault sealing a **70% Sovereign Core key shard**, a code-capped **≤30% revocable Operational Token**, and a verifiable **4-generation Lineage Manifest** (complementary to legal wills/trusts). |
| **Optional Zero-Trust Cloud Sync** | Strictly **OFF by default**. Explicit opt-in connector matching the 5-table Supabase schema (`agent_tasks`, `audit_logs`, `bot_memories`, `newsroom_vectors`, `zero_trace_tokens`). |

---

## Quick Start on Windows 10/11 (দ্রুত চালু করার নিয়ম)

### 1. Requirements
- **Python 3.11+** (Standard Library only — **no `pip install` needed**)
- Optional (recommended for full offline local LLM): **Ollama for Windows** (`https://ollama.com`)

### 2. Setup & Run (এক ক্লিকে চালু করুন)

Open PowerShell inside this folder:

```powershell
# ১. সেটআপ ও হেলথ-চেক (ঐচ্ছিক ডেস্কটপ শর্টকাটসহ)
powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1

# ২. অথবা সরাসরি চালু করতে run_windows.bat এ ডাবল-ক্লিক করুন
.\run_windows.bat
```

আপনার ব্রাউজারে `http://127.0.0.1:8787` ওপেন হবে। সব ডেটা আপনার পিসির ভেতরেই লোকালভাবে সংরক্ষিত থাকবে।

### 3. Enable 100% Offline Local LLM (ঐচ্ছিক — সম্পূর্ণ অফলাইন এআই মডেল)

PowerShell-এ চালান:

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b
```

মডেল ডাউনলোড হয়ে গেলে ড্যাশবোর্ড নিজে থেকেই Ollama শনাক্ত করে সম্পূর্ণ অফলাইনে বাংলা ও ইংরেজি উত্তর দেবে।

---

## CLI Commands (টার্মিনাল থেকে ব্যবহার)

```powershell
python cli.py status
python cli.py chat "আজকে খুব টেনশন লাগছে" --speak
python cli.py demo
python cli.py speak "আসসালামু আলাইকুম" --mood calm
python cli.py mood "onek klanto lagche"
python cli.py mood --set calm
python cli.py remember "আমার লোকাল এআই ব্রেইন উইন্ডোজে সেটআপ করা হয়েছে" --category goals --tags "ai,windows"
python cli.py search "উইন্ডোজ"
python cli.py task "লোকাল ব্যাকআপ পরীক্ষা করুন" --priority high
python cli.py audit
python cli.py backup
```

---

## Sync Cleanly to GitHub (`LegacyRewriter/Systems-Echo-Structure`)

To publish this clean codebase to your existing GitHub repository (and automatically fix the old `Readme.md` filename casing so GitHub renders `README.md` properly):

```powershell
powershell -ExecutionPolicy Bypass -File .\sync_to_github_echo.ps1
```

---

## Security & Honesty Notes

- **Local-First Default:** Server binds to `127.0.0.1:8787` on Windows (`0.0.0.0` only when explicitly configured via `EKBRAIN_HOST=0.0.0.0`).
- **No Fake Claims:** This software does not claim autonomous social-media scraping, zero-trace hacking, or legal inheritance enforcement without proper legal documents.
- **License:** MIT — see [LICENSE](LICENSE).
- **সম্পূর্ণ বাংলা গাইড:** দেখুন [README.bn.md](README.bn.md)।
