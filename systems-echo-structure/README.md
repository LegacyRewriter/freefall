# Systems-Echo-Structure — Ekram_AI_Brain v2.0.0 (Production Live Edition)

এটি **Ekram_AI_Brain**-এর বাস্তব, কার্যকর, ডেমো-মুক্ত এবং ভার্সন-ওয়াইজ আপগ্রেডযোগ্য **Local-First Production AI Brain** — বিশেষভাবে **Windows 10/11** পিসিতে সম্পূর্ণ অফলাইনে ও লাইভ মোডে চালানোর উপযোগী করে তৈরি।

---

## বাস্তব স্থাপত্য ও মডিউলসমূহ (v2.0.0 Production Architecture)

| মডিউল | বাস্তব বাস্তবায়ন (What Actually Works) |
|---|---|
| **Production Live Mode (`v2.0.0`)** | কোনো ডেমো মুড বা সিমুলেটেড ডেটা নেই — প্রতিটি রিকোয়েস্ট বাস্তব লোকাল ইঞ্জিনে প্রসেস হয়। |
| **Versioned Execution Pipeline (`exec-v2.0`)** | প্রতিটি চ্যাট, ভয়েস, এজেন্ট ও সিস্টেম প্রসেস `EX-000001` ক্রমিকে ভার্সন, মিলিসেকেন্ড স্টেপ ট্রেস ও SQLite WAL লেজারে সংরক্ষিত হয় (`brain/execution_pipeline.py`)। |
| **Version-Wise Upgrade Manager** | সিমান্টিক ভার্সনিং (`v2.0.0 → v2.1.0 → v3.0.0`), স্টার্টআপ অটো-মাইগ্রেশন এবং প্রতিটি আপগ্রেডের আগে **স্বয়ংক্রিয় SHA-256 প্রি-আপগ্রেড ব্যাকআপ** ও স্থায়ী আপগ্রেড লেজার (`brain/version_manager.py`)। |
| **Emotional Intelligence & Adaptive Voice** | ৮-মুডের বাংলা/Banglish/ইংরেজি আবেগ বিশ্লেষণ + **লাইভ Web Audio API মাইক প্রোসোডি** (RMS energy, variance, WPM) + বাক্যখণ্ডভিত্তিক **অ্যাডাপ্টিভ ভয়েস ক্যাডেন্স** (`rate`/`pitch`/`volume`/pause) + Windows অফলাইন `System.Speech` TTS (`brain/voice_tts.py`)। |
| **Local NVM Core (SQLite WAL)** | `%LOCALAPPDATA%\EkramAIBrain\brain_nvm.db` (Windows) বা লোকাল `data/brain_nvm.db` — মেমরি, টাস্ক, কথোপকথন, মুড ইতিহাস, এক্সিকিউশন লগ ও আপগ্রেড হিস্ট্রি সংরক্ষণ। |
| **Local LLM + Offline Fallback** | লোকাল **Ollama** (`http://127.0.0.1:11434`) অটো-ডিটেক্ট + মুড-অ্যাডাপ্টিভ সিস্টেম প্রম্পট, এবং Ollama ছাড়াও শক্তিশালী **Offline Local EI Brain**। |
| **Execution Agents & Triad Shield** | `TaskPlanner`, `PromptArchitect`, `MemoryKeeper`, `SystemAuditor` এজেন্ট এবং **White / Grey / Black Defensive Triad Shield**। |
| **70% / 30% Ownership & Inheritance Vault** | `PBKDF2-HMAC-SHA256` (২০০,০০০ ইটারেশন) ক্রিপ্টোগ্রাফিক ভল্ট — ৭০% সার্বভৌম কোর কী-শার্ড ও সর্বোচ্চ ৩০% অপারেশনাল টোকেন নিয়ন্ত্রণ। |

---

## Quick Start on Windows 10/11

```powershell
# ১. সরাসরি চালু করতে run_windows.bat এ ডাবল-ক্লিক করুন অথবা PowerShell-এ:
.\run_windows.bat
```

ব্রাউজারে `http://127.0.0.1:8787` ওপেন হবে। কোনো `pip install` প্রয়োজন নেই (Python 3.11+ স্ট্যান্ডার্ড লাইব্রেরি)।

---

## Version-Wise Execution & Upgrade CLI Commands

```powershell
python cli.py serve --open-browser     # লাইভ ড্যাশবোর্ড চালু
python cli.py status                    # বর্তমান ভার্সন, মুড, DB ও এক্সিকিউশন স্ট্যাটাস
python cli.py version                   # সিমান্টিক ভার্সন, পাইপলাইন, স্কিমা ও আপগ্রেড লেজার
python cli.py upgrade --bump minor      # SHA-256 ব্যাকআপসহ ভার্সন-ওয়াইজ আপগ্রেড (যেমন v2.0.0 -> v2.1.0)
python cli.py upgrade --to 3.0.0 --note "মেজর আপগ্রেড"
python cli.py executions                # সাম্প্রতিক EX-000001... এক্সিকিউশন ও স্টেপ টাইমিং
python cli.py chat "সিস্টেমের ভার্সন বলো" --speak
python cli.py mood "আজকে অনেক কাজ, একটু চাপ লাগছে"
```

---

## Security & Honesty Notes

- **Local-First Default:** Windows-এ `127.0.0.1:8787`-এ বাইন্ড হয় (`EKBRAIN_HOST=0.0.0.0` দিলে লাইভ প্রিভিউতে `0.0.0.0`-তে চলে)।
- **License:** MIT — দেখুন [LICENSE](LICENSE) ও সম্পূর্ণ বাংলা গাইড [README.bn.md](README.bn.md)।
