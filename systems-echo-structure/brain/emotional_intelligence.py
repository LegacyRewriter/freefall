"""Emotional Intelligence (EI) & Adaptive Mood Matrix Engine (Text + Real Vocal Prosody Fusion)."""

from __future__ import annotations

import math
import re
from typing import Any

from .storage import LocalStorage, utc_now_iso

MOODS: tuple[str, ...] = (
    "calm",
    "focused",
    "stressed",
    "sad",
    "frustrated",
    "excited",
    "tired",
    "urgent",
)

# Bilingual + Banglish emotion cues (Bengali script, Romanized Banglish, and English)
EMOTION_LEXICON: dict[str, dict[str, tuple[str, ...]]] = {
    "stressed": {
        "bn": ("টেনশন", "চিন্তা", "দুশ্চিন্তা", "চাপ", "উদ্বেগ", "অস্থির", "দমবন্ধ", "ভয়", "ঘাবড়ে", "পেরেশান", "ঝামেলা", "মাথাব্যথা"),
        "banglish": ("tension", "tenshion", "chinta", "chap", "udbeg", "pereshan", "pereshani", "bhabna", "stress", "stressed", "anxious", "worried", "worry", "pressure", "overwhelmed"),
        "en": ("stress", "stressed", "anxious", "anxiety", "worried", "worry", "pressure", "overwhelmed", "nervous", "tense", "panic"),
    },
    "sad": {
        "bn": ("মন খারাপ", "কষ্ট", "দুঃখ", "বিষণ্ণ", "একা", "খারাপ লাগছে", "কেঁদে", "ভার মন", "হতাশ", "মন ভালো নেই", "মনে ব্যথা"),
        "banglish": ("mon kharap", "kosto", "koshto", "dukho", "bishonno", "hataash", "mon bhalo nei", "sad", "unhappy", "depressed", "down", "heartbroken", "lonely", "cry", "crying", "upset"),
        "en": ("sad", "unhappy", "depressed", "down", "heartbroken", "lonely", "crying", "cry", "upset", "miserable", "hopeless"),
    },
    "frustrated": {
        "bn": ("রাগ", "বিরক্ত", "বাজে", "বকার", "ধুর", "ঝামেলা", "সহ্য হচ্ছে না", "বিরক্তিকর", "অসহ্য", "স্লো", "হ্যাং", "কাজ করছে না"),
        "banglish": ("rag", "ragh", "birakti", "birokto", "bakwas", "bokas", "dhur", "slow", "hang", "not working", "frustrated", "frustrating", "angry", "mad", "annoyed", "irritated", "useless", "worst"),
        "en": ("angry", "mad", "furious", "frustrated", "frustrating", "annoyed", "irritated", "stupid", "broken", "slow", "hang", "not working", "hate"),
    },
    "excited": {
        "bn": ("খুশি", "দারুণ", "চমৎকার", "অসাধারণ", "মজা", "উচ্ছ্বাস", "উত্তেজিত", "চমকে", "সুন্দর", "জোসস", "অসাম", "এক্সাইটেড"),
        "banglish": ("khushi", "darun", "osadharon", "moja", "joss", "ossam", "excited", "happy", "awesome", "amazing", "great", "wonderful", "love", "fantastic", "yay", "excellent"),
        "en": ("happy", "excited", "awesome", "amazing", "great", "wonderful", "fantastic", "excellent", "love", "glad", "delighted", "thrilled", "yay", "superb"),
    },
    "tired": {
        "bn": ("ক্লান্ত", "অবসন্ন", "ঘুম", "টায়ার্ড", "শরীর খারাপ", "এনার্জি নেই", "বিশ্রাম", "ধীরে", "পারছি না"),
        "banglish": ("klanto", "klanti", "obsorno", "ghum", "thaka", "energy nei", "tired", "exhausted", "sleepy", "fatigued", "burnout", "drained", "weary"),
        "en": ("tired", "exhausted", "sleepy", "fatigued", "burnout", "drained", "weary", "worn out"),
    },
    "urgent": {
        "bn": ("জরুরি", "তাড়াতাড়ি", "দেরি", "ব্যস্ত", "এখনই", "দেরি হয়ে যাচ্ছে", "ইমিডিয়েট", "আর্জেন্ট", "ফাস্ট"),
        "banglish": ("joruri", "taratari", "deri", "byasto", "ekhoni", "urgent", "asap", "fast", "quickly", "hurry", "immediately", "emergency", "busy"),
        "en": ("urgent", "asap", "hurry", "immediately", "quick", "fast", "emergency", "deadline", "busy", "now"),
    },
    "focused": {
        "bn": ("পরিকল্পনা", "ফোকাস", "প্রজেক্ট", "কোড", "ডেভেলপ", "সেটআপ", "তৈরি", "বানাতে", "সলভ", "লক্ষ্য"),
        "banglish": ("focus", "fokas", "plan", "project", "code", "setup", "banate", "target", "goal", "build", "configure"),
        "en": ("focus", "plan", "project", "code", "build", "setup", "configure", "architecture", "implement", "task", "goal"),
    },
    "calm": {
        "bn": ("শান্ত", "ধীরে", "ঠিক আছে", "ভালো", "আরাম", "স্বাভাবিক", "ধন্যবাদ", "নিরাপদ"),
        "banglish": ("shanto", "dhire", "thik ache", "bhalo", "aram", "normal", "thanks", "thank you", "calm", "relaxed", "peace"),
        "en": ("calm", "relaxed", "peaceful", "fine", "okay", "ok", "good", "thanks", "thank you", "steady"),
    },
}

INTENSIFIERS: tuple[str, ...] = (
    "খুব", "অনেক", "ভীষণ", "একদম", "খুবই", "একান্ত",
    "khub", "onek", "bhishon", "ekdom", "very", "extremely", "really", "so", "too", "super",
)

CRISIS_PATTERNS: tuple[str, ...] = (
    "আত্মহত্যা", "নিজের ক্ষতি", "বাঁচতে চাই না",
    "suicide", "kill myself", "end my life", "self harm", "self-harm",
)

RECOVERY_HINTS_BN: dict[str, str] = {
    "calm": "আপনি স্থিতিশীল ও স্বাচ্ছন্দ্যে আছেন — এই ভারসাম্য ধরে রাখুন।",
    "focused": "কাজের প্রতি মনোযোগ দারুণ — ২৫ মিনিট পর পর ছোট বিরতি নিন।",
    "stressed": "চাপ কমাতে ৪ সেকেন্ড শ্বাস নিন, ৪ সেকেন্ড ধরুন, ৪ সেকেন্ডে ছাড়ুন। আমি ধীরে কথা বলছি।",
    "sad": "নিজের মনকে সময় দিন। এক কাপ পানি বা প্রিয় কোনো মানুষের সাথে কথা মন হালকা করতে পারে।",
    "frustrated": "একটু বিরতি নিন — আসুন সবচেয়ে বড় একটি সমস্যা আগে সমাধান করি।",
    "excited": "দারুণ উদ্যম! এই ইতিবাচক শক্তিকে সুন্দর পরিকল্পনায় কাজে লাগান।",
    "tired": "শরীর ও মনকে বিশ্রাম দিন — আজ জরুরি কাজগুলোই শুধু হালকাভাবে সেরে রাখুন।",
    "urgent": "জরুরি মোড সক্রিয় — একবারে একটি নির্দিষ্ট কাজ শেষ করুন।",
}

RECOVERY_HINTS_EN: dict[str, str] = {
    "calm": "You are calm and balanced — a great state for steady progress.",
    "focused": "Strong focus active — remember to take a short break every 25 minutes.",
    "stressed": "Try a 4-4-4 deep breath. I'm keeping my voice slow and reassuring.",
    "sad": "Be gentle with yourself right now. Small comforts and talking to someone you trust can help.",
    "frustrated": "Let's pause briefly and tackle just one clean fix at a time.",
    "excited": "Great positive energy! Let's channel this excitement into something concrete.",
    "tired": "Please rest and recharge. Let's keep only what's essential right now.",
    "urgent": "Urgent mode active — focusing on the single highest-impact action first.",
}

DEMO_ARC_TURNS: tuple[dict[str, Any], ...] = (
    {
        "label_bn": "১. চাপযুক্ত মুড (Stressed + দ্রুত কণ্ঠস্বর)",
        "message": "আজকে খুব টেনশন লাগছে, অনেক কাজ জমে আছে!",
        "voice_metrics": {"energy_rms": 0.30, "energy_variance": 0.09, "speaking_rate_wpm": 170, "speech_duration_sec": 3.1, "voice_source": "demo-arc-mic"},
    },
    {
        "label_bn": "২. বিরক্ত মুড (Frustrated + অস্থির কণ্ঠস্বর)",
        "message": "কম্পিউটারে সব কিছু স্লো হয়ে যাচ্ছে, সত্যিই বিরক্ত লাগছে!",
        "voice_metrics": {"energy_rms": 0.34, "energy_variance": 0.08, "speaking_rate_wpm": 158, "speech_duration_sec": 3.4, "voice_source": "demo-arc-mic"},
    },
    {
        "label_bn": "৩. উচ্্বসিত মুড (Excited + প্রাণবন্ত কণ্ঠস্বর)",
        "message": "দারুণ! এখন সব ঠিক হয়ে গেছে, খুব খুশি ও এক্সাইটেড লাগছে!",
        "voice_metrics": {"energy_rms": 0.36, "energy_variance": 0.03, "speaking_rate_wpm": 160, "speech_duration_sec": 3.0, "voice_source": "demo-arc-mic"},
    },
    {
        "label_bn": "৪. শান্ত ও স্থিতিশীল মুড (Calm Recovery)",
        "message": "ধন্যবাদ, এখন অনেক শান্ত ও ভালো লাগছে।",
        "voice_metrics": {"energy_rms": 0.14, "energy_variance": 0.02, "speaking_rate_wpm": 115, "speech_duration_sec": 2.6, "voice_source": "demo-arc-mic"},
    },
)

# Rich bilingual mood metadata + SpeechSynthesis prosody adaptation profiles
MOOD_PROFILES: dict[str, dict[str, Any]] = {
    "calm": {
        "label_bn": "শান্ত ও স্থিতিশীল",
        "label_en": "Calm & Balanced",
        "emoji": "🌿",
        "valence": 0.35,
        "arousal": 0.28,
        "empathy_level": "medium",
        "voice_profile": {
            "rate": 0.96,
            "pitch": 1.0,
            "volume": 0.92,
            "tone_bn": "শান্ত, স্বাভাবিক ও স্পষ্ট কণ্ঠস্বর",
            "tone_en": "Calm, clear, and balanced voice",
            "pause_style": "balanced",
        },
        "opening_bn": "আপনি শান্ত ও স্থিতিশীল আছেন—আমি স্বাভাবিকভাবে আপনাকে সাহায্য করছি।",
        "opening_en": "You sound calm and steady — I'm right here to help smoothly.",
        "sample_voice_bn": "আসসালামু আলাইকুম। আমি আপনার লোকাল এআই ব্রেইন। আপনার মুড এখন শান্ত ও স্থিতিশীল, তাই আমি স্বাভাবিক ও স্পষ্ট কণ্ঠে কথা বলছি।",
        "sample_voice_en": "Hello. I am your local AI brain. Your mood is calm and balanced, so I am speaking in a steady, clear tone.",
        "ollama_style_directive": "The user is calm and balanced. Reply in a clear, warm, concise, and helpful tone.",
    },
    "focused": {
        "label_bn": "মনোযোগী ও কর্মমুখর",
        "label_en": "Focused & Goal-Oriented",
        "emoji": "🎯",
        "valence": 0.25,
        "arousal": 0.52,
        "empathy_level": "low",
        "voice_profile": {
            "rate": 1.04,
            "pitch": 0.98,
            "volume": 0.94,
            "tone_bn": "সংক্ষিপ্ত, গোছানো ও আত্মবিশ্বাসী কণ্ঠস্বর",
            "tone_en": "Crisp, concise, and confident voice",
            "pause_style": "crisp",
        },
        "opening_bn": "আপনার মনোযোগ কাজের দিকে আছে—আমি সংক্ষিপ্ত ও কার্যকরভাবে সাহায্য করছি।",
        "opening_en": "You're in focused work mode — keeping things concise and actionable.",
        "sample_voice_bn": "আপনি এখন মনোযোগী ও কাজের মুডে আছেন। আমি সংক্ষিপ্ত, গোছানো এবং আত্মবিশ্বাসী কণ্ঠে আপনাকে সাহায্য করছি।",
        "sample_voice_en": "You are in a focused work mood. I am speaking in a crisp, concise, and confident tone.",
        "ollama_style_directive": "The user is focused and task-oriented. Be concise, structured, practical, and avoid unnecessary fluff.",
    },
    "stressed": {
        "label_bn": "চাপযুক্ত ও উদ্বিগ্ন",
        "label_en": "Stressed & Overwhelmed",
        "emoji": "🫂",
        "valence": -0.55,
        "arousal": 0.72,
        "empathy_level": "high",
        "voice_profile": {
            "rate": 0.86,
            "pitch": 0.94,
            "volume": 0.86,
            "tone_bn": "ধীর, নরম ও আশ্বস্তকারী কণ্ঠস্বর",
            "tone_en": "Gentle, slower, and reassuring voice",
            "pause_style": "soothing",
        },
        "opening_bn": "আপনাকে একটু চাপযুক্ত বা উদ্বিগ্ন মনে হচ্ছে। চিন্তা করবেন না, আমি আছি—আসুন ধীরে ধীরে গুছিয়ে এগোই।",
        "opening_en": "You sound stressed or under pressure. Take a breath — I'm here, and we can take this step by step.",
        "sample_voice_bn": "বুঝতে পারছি, আপনি এখন একটু চাপ বা টেনশনে আছেন। কোনো চিন্তা করবেন না। আমি ধীর, শান্ত এবং আশ্বস্তকারী কণ্ঠে আপনার পাশে আছি।",
        "sample_voice_en": "I can sense you are feeling stressed right now. Don't worry at all. I am speaking slowly, gently, and reassuringly to support you.",
        "ollama_style_directive": "The user sounds stressed or overwhelmed. Acknowledge their feeling with genuine calm empathy, speak gently and reassuringly, and break solutions into small manageable steps.",
    },
    "sad": {
        "label_bn": "মন খারাপ / ভারাক্রান্ত",
        "label_en": "Low & Sad",
        "emoji": "💙",
        "valence": -0.75,
        "arousal": 0.25,
        "empathy_level": "high",
        "voice_profile": {
            "rate": 0.82,
            "pitch": 0.91,
            "volume": 0.82,
            "tone_bn": "কোমল, উষ্ণ ও সহানুভূতিশীল কণ্ঠস্বর",
            "tone_en": "Soft, warm, and compassionate voice",
            "pause_style": "gentle",
        },
        "opening_bn": "আপনার মন একটু ভার বা খারাপ মনে হচ্ছে। আপনার কষ্ট আমি বুঝতে পারছি—আমি মনোযোগ দিয়ে শুনছি এবং পাশে আছি।",
        "opening_en": "It sounds like you're feeling low right now. I'm truly listening, and I'm here with you.",
        "sample_voice_bn": "আপনার মন একটু ভার মনে হচ্ছে। আমি আপনার কথা মনোযোগ দিয়ে শুনছি। আমার কণ্ঠস্বর এখন কোমল, উষ্ণ এবং সহানুভূতিশীল।",
        "sample_voice_en": "You seem to be feeling a bit sad right now. I am listening carefully. My voice is soft, warm, and compassionate for you.",
        "ollama_style_directive": "The user sounds sad or low. Respond with sincere warmth, compassion, gentle validation, and zero judgment.",
    },
    "frustrated": {
        "label_bn": "বিরক্ত / হতাশ",
        "label_en": "Frustrated & Annoyed",
        "emoji": "🕊️",
        "valence": -0.7,
        "arousal": 0.78,
        "empathy_level": "high",
        "voice_profile": {
            "rate": 0.88,
            "pitch": 0.93,
            "volume": 0.88,
            "tone_bn": "শান্ত, সংযত ও সমাধানমুখর কণ্ঠস্বর",
            "tone_en": "Composed, calm, and solution-focused voice",
            "pause_style": "soothing",
        },
        "opening_bn": "বুঝতে পারছি বিষয়টি নিয়ে আপনি বিরক্ত আছেন। আসুন শান্তভাবে দেখি সমস্যাটি কোথায় এবং দ্রুত সমাধান করি।",
        "opening_en": "I hear your frustration. Let's calmly pinpoint what's going wrong and fix it cleanly right now.",
        "sample_voice_bn": "বুঝতে পারছি আপনি বিরক্ত আছেন। রাগ করবেন না, আমি শান্ত ও সংযত কণ্ঠে সরাসরি সমাধানের দিকে এগোচ্ছি।",
        "sample_voice_en": "I understand you feel frustrated. I am keeping my voice calm and composed so we can solve the issue cleanly.",
        "ollama_style_directive": "The user is frustrated. Stay composed, validate the annoyance briefly without defensiveness, and jump straight to clear, practical fixes.",
    },
    "excited": {
        "label_bn": "উচ্ছ্বসিত ও আনন্দিত",
        "label_en": "Excited & Joyful",
        "emoji": "✨",
        "valence": 0.85,
        "arousal": 0.82,
        "empathy_level": "medium",
        "voice_profile": {
            "rate": 1.1,
            "pitch": 1.12,
            "volume": 0.98,
            "tone_bn": "প্রাণবন্ত, উৎসাহী ও উষ্ণ কণ্ঠস্বর",
            "tone_en": "Bright, upbeat, and enthusiastic voice",
            "pause_style": "crisp",
        },
        "opening_bn": "দারুণ! আপনার উচ্ছ্বাস দেখে সত্যিই খুব ভালো লাগছে! চলুন দুর্দান্তভাবে এগোই।",
        "opening_en": "Awesome! Love the positive energy — let's keep this great momentum going!",
        "sample_voice_bn": "দারুণ! আপনি এখন খুব খুশি ও উৎসাহিত। তাই আমি প্রাণবন্ত, উজ্জ্বল এবং উৎসাহী কণ্ঠে আপনার সাথে কথা বলছি!",
        "sample_voice_en": "Wonderful! You sound excited and happy, so my voice adapts to be bright, upbeat, and energetic with you!",
        "ollama_style_directive": "The user is excited and happy. Match their positive energy warmly and encouragingly while staying helpful and clear.",
    },
    "tired": {
        "label_bn": "ক্লান্ত ও অবসন্ন",
        "label_en": "Tired & Low Energy",
        "emoji": "🌙",
        "valence": -0.3,
        "arousal": 0.18,
        "empathy_level": "high",
        "voice_profile": {
            "rate": 0.84,
            "pitch": 0.95,
            "volume": 0.8,
            "tone_bn": "মৃদু, ধীর ও আরামদায়ক কণ্ঠস্বর",
            "tone_en": "Soft, gentle, and restful voice",
            "pause_style": "gentle",
        },
        "opening_bn": "আপনাকে একটু ক্লান্ত মনে হচ্ছে। নিজের যত্ন নেবেন—আমি ধীরে ও সহজভাবে আপনার কাজটা করে দিচ্ছি।",
        "opening_en": "You sound a bit tired. Please take it easy — I'll keep things gentle, simple, and easy for you.",
        "sample_voice_bn": "আপনি একটু ক্লান্ত আজ। একটু বিশ্রাম নিন। আমি মৃদু, ধীর এবং আরামদায়ক কণ্ঠে সংক্ষেপে আপনাকে সাহায্য করছি।",
        "sample_voice_en": "You sound tired right now. Please take care of yourself. I am speaking softly, gently, and calmly.",
        "ollama_style_directive": "The user sounds tired. Be extra gentle, concise, low-effort to read, and supportive.",
    },
    "urgent": {
        "label_bn": "জরুরি ও ব্যস্ত",
        "label_en": "Urgent & Fast-Paced",
        "emoji": "⚡",
        "valence": -0.05,
        "arousal": 0.9,
        "empathy_level": "low",
        "voice_profile": {
            "rate": 1.16,
            "pitch": 1.02,
            "volume": 0.98,
            "tone_bn": "দ্রুত, স্পষ্ট ও সরাসরি অ্যাকশন-ভিত্তিক কণ্ঠস্বর",
            "tone_en": "Fast, crisp, and action-first voice",
            "pause_style": "crisp",
        },
        "opening_bn": "বুঝেছি, বিষয়টি জরুরি। সরাসরি প্রয়োজনীয় তথ্য ও পদক্ষেপ নিচে দিলাম:",
        "opening_en": "Got it — treating this as urgent. Here is the direct, fast action right away:",
        "sample_voice_bn": "বুঝেছি আপনি ব্যস্ত এবং কাজটি জরুরি। আমি এখন দ্রুত, স্পষ্ট এবং সরাসরি পদক্ষেপভিত্তিক কণ্ঠে কথা বলছি।",
        "sample_voice_en": "Understood, this is urgent. My voice adapts to be brisk, clear, and straight to the point.",
        "ollama_style_directive": "The user is in a hurry or urgent situation. Lead immediately with the exact actionable answer or command, keeping explanations minimal.",
    },
}


def _empty_vector() -> dict[str, float]:
    return {m: (0.30 if m == "calm" else 0.10) for m in MOODS}


def _normalize_vector(vec: dict[str, float]) -> dict[str, float]:
    clamped = {m: max(0.01, float(vec.get(m, 0.01))) for m in MOODS}
    total = sum(clamped.values()) or 1.0
    return {m: round(v / total, 4) for m, v in clamped.items()}


def _tokenize_unicode(text: str) -> list[str]:
    return [t.lower() for t in re.findall(r"[\w\u0980-\u09FF]+", text or "", flags=re.UNICODE)]


def _detect_crisis(text: str) -> bool:
    low = (text or "").lower()
    return any(pat in low for pat in CRISIS_PATTERNS)


def detect_text_emotion(text: str) -> dict[str, Any]:
    """Score Bengali, Banglish, and English text into an 8-mood emotion signal."""
    raw = (text or "").strip()
    low = raw.lower()
    tokens = _tokenize_unicode(raw)
    token_set = set(tokens)

    # Detect intensity boosters & punctuation cues
    intensifier_hits = sum(1 for w in INTENSIFIERS if w in token_set or w in low)
    excl_count = low.count("!")
    quest_count = low.count("?")
    intensity_boost = 1.0 + min(0.6, intensifier_hits * 0.25 + excl_count * 0.15)

    scores = {m: 0.15 for m in MOODS}

    for mood, lang_dict in EMOTION_LEXICON.items():
        hits = 0.0
        for phrases in lang_dict.values():
            for phrase in phrases:
                if " " in phrase:
                    if phrase in low:
                        hits += 1.8
                else:
                    if phrase in token_set:
                        hits += 1.3
        if hits > 0:
            scores[mood] += hits * intensity_boost

    if quest_count >= 3:
        scores["stressed"] += 0.9
        scores["frustrated"] += 0.6
    if excl_count >= 2:
        scores["excited"] += 0.8
        scores["urgent"] += 0.5

    # Normalize text scores to probability distribution
    total = sum(scores.values()) or 1.0
    probs = {m: round(v / total, 4) for m, v in scores.items()}
    dominant = max(probs, key=lambda k: probs[k])
    lexical_signal = sum(max(0.0, scores[m] - 0.15) for m in MOODS)
    has_explicit_emotion = lexical_signal >= 0.6 and not (dominant == "calm" and lexical_signal < 1.2)
    confidence = min(98.0, round(40.0 + probs[dominant] * 95.0 + min(28.0, lexical_signal * 7.5), 1))

    return {
        "scores": probs,
        "dominant": dominant,
        "confidence": confidence,
        "intensity_boost": round(intensity_boost, 2),
        "lexical_signal": round(lexical_signal, 3),
        "has_explicit_emotion": has_explicit_emotion,
        "crisis_detected": _detect_crisis(raw),
    }


def detect_voice_emotion(voice_metrics: dict[str, Any] | None) -> dict[str, Any] | None:
    """
    Fuse real local microphone prosody features (captured via Web Audio API AnalyserNode)
    into an emotional signal:
      - energy_rms (0.0..1.0): loud/activated vs soft/low energy
      - energy_variance (0.0..1.0): tremor / instability under stress
      - speaking_rate_wpm: fast (>155 WPM -> urgent/excited), slow (<95 WPM -> tired/sad/calm)
    """
    if not voice_metrics or not isinstance(voice_metrics, dict):
        return None

    energy_rms = float(voice_metrics.get("energy_rms", 0.0) or 0.0)
    energy_var = float(voice_metrics.get("energy_variance", 0.0) or 0.0)
    speaking_rate = float(voice_metrics.get("speaking_rate_wpm", 0.0) or 0.0)
    duration_sec = float(voice_metrics.get("speech_duration_sec", 0.0) or 0.0)

    if energy_rms <= 0 and speaking_rate <= 0:
        return None

    scores = {m: 0.25 for m in MOODS}

    # Energy level analysis
    if energy_rms >= 0.28:
        if speaking_rate >= 172:
            scores["urgent"] += 1.5
            scores["excited"] += 1.1
        elif speaking_rate >= 150:
            if energy_var < 0.05:
                scores["excited"] += 1.8
                scores["urgent"] += 0.7
            else:
                scores["urgent"] += 1.4
                scores["stressed"] += 1.0
                scores["excited"] += 0.6
        else:
            scores["excited"] += 1.4
            scores["frustrated"] += 0.8
            scores["stressed"] += 0.7
    elif energy_rms <= 0.08 and energy_rms > 0:
        if speaking_rate and speaking_rate < 105:
            scores["tired"] += 1.4
            scores["sad"] += 1.0
        else:
            scores["calm"] += 1.3
            scores["tired"] += 0.6
    else:
        scores["calm"] += 0.8
        scores["focused"] += 0.7

    # Speaking pace analysis
    if speaking_rate >= 165:
        scores["urgent"] += 1.4
        scores["stressed"] += 0.9
        scores["excited"] += 0.8
    elif 0 < speaking_rate <= 92:
        scores["tired"] += 1.1
        scores["sad"] += 0.8
        scores["calm"] += 0.6
    elif 100 <= speaking_rate <= 150:
        scores["focused"] += 1.1
        scores["calm"] += 0.7

    # Vocal variance / tremor indicator
    if energy_var >= 0.06:
        scores["stressed"] += 1.3
        scores["frustrated"] += 0.7

    total = sum(scores.values()) or 1.0
    probs = {m: round(v / total, 4) for m, v in scores.items()}
    dominant = max(probs, key=lambda k: probs[k])

    return {
        "scores": probs,
        "dominant": dominant,
        "energy_rms": round(energy_rms, 4),
        "energy_variance": round(energy_var, 4),
        "speaking_rate_wpm": round(speaking_rate, 1),
        "speech_duration_sec": round(duration_sec, 2),
        "voice_source": str(voice_metrics.get("voice_source", "mic-live")),
    }


class EmotionalIntelligenceEngine:
    """
    Persistent Recursive Emotional Intelligence & Adaptive Mood Engine.
    Evolves mood state smoothly over turns:
      State(n+1) = (1 - alpha) * State(n) + alpha * FusedSignal(text, voice_prosody)
    """

    def __init__(self, storage: LocalStorage, alpha: float = 0.48) -> None:
        self.storage = storage
        self.alpha = max(0.15, min(0.85, alpha))

    def get_state(self) -> dict[str, Any]:
        """Return current persisted Emotional Intelligence state vector & summary."""
        import json

        raw_vec = self.storage.get_setting("ei_mood_vector", "")
        if raw_vec:
            try:
                vec = _normalize_vector(json.loads(raw_vec))
            except Exception:
                vec = _normalize_vector(_empty_vector())
        else:
            vec = _normalize_vector(_empty_vector())

        primary = max(vec, key=lambda k: vec[k])
        ranked = sorted(vec.items(), key=lambda kv: kv[1], reverse=True)
        secondary = ranked[1][0] if len(ranked) > 1 and ranked[1][1] >= 0.14 else None

        profile = MOOD_PROFILES[primary]
        valence, arousal = self._compute_valence_arousal(vec)

        return {
            "primary_mood": primary,
            "secondary_mood": secondary,
            "label_bn": profile["label_bn"],
            "label_en": profile["label_en"],
            "emoji": profile["emoji"],
            "valence": valence,
            "arousal": arousal,
            "empathy_level": profile["empathy_level"],
            "mood_vector": vec,
            "voice_profile": dict(profile["voice_profile"]),
            "opening_bn": profile["opening_bn"],
            "opening_en": profile["opening_en"],
            "recovery_hint_bn": RECOVERY_HINTS_BN[primary],
            "recovery_hint_en": RECOVERY_HINTS_EN[primary],
            "sample_voice_bn": profile["sample_voice_bn"],
            "sample_voice_en": profile["sample_voice_en"],
            "available_moods": [
                {
                    "id": m,
                    "label_bn": MOOD_PROFILES[m]["label_bn"],
                    "label_en": MOOD_PROFILES[m]["label_en"],
                    "emoji": MOOD_PROFILES[m]["emoji"],
                }
                for m in MOODS
            ],
        }

    def _compute_valence_arousal(self, vec: dict[str, float]) -> tuple[float, float]:
        valence = sum(vec[m] * MOOD_PROFILES[m]["valence"] for m in MOODS)
        arousal = sum(vec[m] * MOOD_PROFILES[m]["arousal"] for m in MOODS)
        return round(max(-1.0, min(1.0, valence)), 3), round(max(0.0, min(1.0, arousal)), 3)

    def evaluate(
        self,
        text: str,
        voice_metrics: dict[str, Any] | None = None,
        mood_override: str | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        """
        Analyze user text + optional real mic vocal prosody, evolve mood state,
        and compute adaptive response tone & speech prosody profile.
        """
        import json

        prev_state = self.get_state()
        prev_vec = dict(prev_state["mood_vector"])

        text_sig = detect_text_emotion(text)
        voice_sig = detect_voice_emotion(voice_metrics)

        if mood_override and mood_override in MOOD_PROFILES:
            # Direct user override: concentrate probability on requested mood
            target_vec = {m: (0.84 if m == mood_override else 0.023) for m in MOODS}
            mode_source = "manual-override"
            confidence = 99.0
            alpha = 0.85
        else:
            # Fuse text signal + real mic vocal prosody + prior mood context
            if voice_sig:
                text_w = 0.60 if (text_sig.get("has_explicit_emotion") and max(text_sig["scores"].values()) >= 0.6) else 0.48
                voice_w = 0.90 - text_w
                fused = {
                    m: (text_w * text_sig["scores"][m]) + (voice_w * voice_sig["scores"][m]) + (0.10 * prev_vec[m])
                    for m in MOODS
                }
                mode_source = "text+voice-prosody"
                confidence = round(min(98.0, text_sig["confidence"] * 0.55 + 44.0), 1)
            else:
                fused = {
                    m: (0.82 * text_sig["scores"][m]) + (0.18 * prev_vec[m])
                    for m in MOODS
                }
                mode_source = "text-emotion"
                confidence = text_sig["confidence"]

            # Mild time-decay toward baseline calm when text is neutral (no explicit emotion cues)
            if not text_sig.get("has_explicit_emotion") and not voice_sig:
                target_vec = {m: (0.42 if m == "calm" else 0.083) for m in MOODS}
                alpha = 0.35
            else:
                target_vec = _normalize_vector(fused)
                # Responsive adaptive gain: clear emotion or genuine mood swing adapts decisively while staying smooth on weak cues
                dom_score = max(target_vec.values())
                strongest_mood = max(target_vec, key=lambda k: target_vec[k])
                polarity_flip = strongest_mood != prev_state["primary_mood"] and dom_score >= 0.45
                if polarity_flip:
                    alpha = round(min(0.92, max(0.80, self.alpha + 0.55 * dom_score)), 3)
                else:
                    alpha = round(min(0.84, self.alpha + 0.48 * max(0.0, dom_score - 0.22)), 3)

        # Recursive state evolution: State(n+1) = (1 - alpha) * State(n) + alpha * target(n)
        blended = {m: ((1.0 - alpha) * prev_vec[m]) + (alpha * target_vec[m]) for m in MOODS}
        # Mild contrast sharpening when a clear emotion dominates so prior residues don't mask a real mood swing
        if max(blended.values()) >= 0.42:
            blended = {m: max(0.005, v ** 1.28) for m, v in blended.items()}
        next_vec = _normalize_vector(blended)

        # Measure real state adaptation shift (L1 distance / 2)
        adaptation_delta = round(
            0.5 * sum(abs(next_vec[m] - prev_vec[m]) for m in MOODS),
            4,
        )
        previous_mood = prev_state["primary_mood"]
        primary = max(next_vec, key=lambda k: next_vec[k])
        ranked = sorted(next_vec.items(), key=lambda kv: kv[1], reverse=True)
        secondary = ranked[1][0] if len(ranked) > 1 and ranked[1][1] >= 0.14 else None

        valence, arousal = self._compute_valence_arousal(next_vec)
        profile = MOOD_PROFILES[primary]

        # Adaptive trend relative to previous valence/arousal
        prev_v = prev_state["valence"]
        if valence > prev_v + 0.08:
            trend = "improving"
            trend_bn = "উন্নতি হচ্ছে (আরও ইতিবাচক)"
        elif valence < prev_v - 0.12:
            trend = "needs-care"
            trend_bn = "সহানুভূতি ও যত্ন প্রয়োজন"
        elif arousal >= 0.72 and valence >= 0.2:
            trend = "energized"
            trend_bn = "উচ্চ উদ্যম ও উৎসাহ"
        else:
            trend = "steady"
            trend_bn = "স্থিতিশীল"

        # Safety & ethical care guardrail if severe crisis phrases detected
        crisis_detected = bool(text_sig.get("crisis_detected"))
        crisis_notice_bn = ""
        crisis_notice_en = ""
        if crisis_detected:
            crisis_notice_bn = (
                "আপনি একা নন, এবং আপনার কথা গুরুত্বপূর্ণ। অনুগ্রহ করে এখনই আপনার বিশ্বস্ত কোনো মানুষের সাথে কথা বলুন "
                "অথবা বাংলাদেশের কান পেতে রই (Kaan Pete Roi) হটলাইন 01779-554391 নম্বরে বিনামূল্যে কথা বলুন।"
            )
            crisis_notice_en = (
                "You are not alone and your well-being matters deeply. Please reach out to someone you trust "
                "or call Kaan Pete Roi Bangladesh (01779-554391) / your local emergency support right now."
            )

        # Adapt prosody slightly using live vocal energy if available
        vp = dict(profile["voice_profile"])
        if voice_sig:
            if voice_sig["energy_rms"] > 0.32 and vp["volume"] < 1.0:
                vp["volume"] = round(min(1.0, vp["volume"] + 0.06), 2)
            elif 0 < voice_sig["energy_rms"] < 0.07:
                vp["volume"] = round(max(0.72, vp["volume"] - 0.04), 2)
            if voice_sig["speaking_rate_wpm"] >= 165 and vp["rate"] < 1.15:
                vp["rate"] = round(min(1.18, vp["rate"] + 0.06), 2)

        if persist:
            self.storage.set_setting("ei_mood_vector", json.dumps(next_vec))
            self.storage.log_mood_event(
                primary_mood=primary,
                valence=valence,
                arousal=arousal,
                empathy_level=profile["empathy_level"],
                source=mode_source,
                text_mood=text_sig["dominant"],
                voice_mood=voice_sig["dominant"] if voice_sig else None,
                energy_rms=voice_sig["energy_rms"] if voice_sig else None,
                speaking_rate_wpm=voice_sig["speaking_rate_wpm"] if voice_sig else None,
                adaptation_delta=adaptation_delta,
                input_preview=(text or "")[:120],
            )

        return {
            "primary_mood": primary,
            "previous_mood": previous_mood,
            "mood_changed": primary != previous_mood,
            "secondary_mood": secondary,
            "label_bn": profile["label_bn"],
            "label_en": profile["label_en"],
            "emoji": profile["emoji"],
            "confidence": confidence,
            "source": mode_source,
            "valence": valence,
            "arousal": arousal,
            "empathy_level": profile["empathy_level"],
            "adaptation_delta": adaptation_delta,
            "trend": trend,
            "trend_bn": trend_bn,
            "mood_vector": next_vec,
            "voice_profile": vp,
            "opening_bn": profile["opening_bn"],
            "opening_en": profile["opening_en"],
            "recovery_hint_bn": RECOVERY_HINTS_BN[primary],
            "recovery_hint_en": RECOVERY_HINTS_EN[primary],
            "sample_voice_bn": profile["sample_voice_bn"],
            "sample_voice_en": profile["sample_voice_en"],
            "ollama_style_directive": profile["ollama_style_directive"],
            "text_signal": text_sig,
            "voice_signal": voice_sig,
            "crisis_detected": crisis_detected,
            "crisis_notice_bn": crisis_notice_bn,
            "crisis_notice_en": crisis_notice_en,
        }

    def preview_mood(self, mood_id: str) -> dict[str, Any]:
        """Return complete prosody & bilingual voice preview profile for a specific mood without mutating state."""
        if mood_id not in MOOD_PROFILES:
            raise ValueError(f"অজানা মুড: {mood_id}")
        p = MOOD_PROFILES[mood_id]
        return {
            "mood": mood_id,
            "label_bn": p["label_bn"],
            "label_en": p["label_en"],
            "emoji": p["emoji"],
            "valence": p["valence"],
            "arousal": p["arousal"],
            "empathy_level": p["empathy_level"],
            "voice_profile": dict(p["voice_profile"]),
            "opening_bn": p["opening_bn"],
            "opening_en": p["opening_en"],
            "sample_voice_bn": p["sample_voice_bn"],
            "sample_voice_en": p["sample_voice_en"],
        }

    def get_history(self, limit: int = 20) -> list[dict[str, Any]]:
        return self.storage.list_mood_history(limit=limit)

    def build_voice_plan(
        self,
        text: str,
        mood_id: str | None = None,
        voice_profile: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Convert spoken text + mood prosody into phrase-level speech chunks with
        real mood-adapted inter-phrase pauses & slight melodic pitch contour.
        """
        mood = mood_id if mood_id in MOOD_PROFILES else self.get_state()["primary_mood"]
        base_vp = dict(voice_profile or MOOD_PROFILES[mood]["voice_profile"])
        lang = "bn-BD" if re.search(r"[ঀ-৿]", text or "") else "en-US"

        # Clean markdown formatting so speech synthesis speaks naturally
        cleaned = re.sub(r"[*_`#>\[\]]+", " ", text or "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned:
            cleaned = MOOD_PROFILES[mood]["sample_voice_bn" if lang == "bn-BD" else "sample_voice_en"]

        # Split into natural clauses/sentences for adaptive cadence
        raw_parts = [p.strip() for p in re.split(r"(?<=[।!?,;:\.])\s+", cleaned) if p.strip()]
        if not raw_parts:
            raw_parts = [cleaned]

        # Mood-specific inter-phrase pause & gentle melodic contour
        pause_map = {
            "stressed": 340,
            "sad": 380,
            "tired": 360,
            "frustrated": 240,
            "calm": 190,
            "focused": 110,
            "excited": 95,
            "urgent": 45,
        }
        base_pause = pause_map.get(mood, 180)
        base_rate = float(base_vp.get("rate", 0.96))
        base_pitch = float(base_vp.get("pitch", 1.0))
        base_vol = float(base_vp.get("volume", 0.92))

        chunks: list[dict[str, Any]] = []
        total_parts = len(raw_parts)
        for idx, part in enumerate(raw_parts[:12]):
            # Gentle natural pitch contour across phrases (rises slightly on excited, settles on calm/sad)
            if mood == "excited":
                pitch_offset = 0.03 if idx % 2 == 0 else -0.02
                rate_offset = 0.02 if idx == 0 else 0.0
            elif mood in ("stressed", "sad", "tired"):
                pitch_offset = -0.015 if idx > 0 else 0.01
                rate_offset = -0.02 if idx >= 1 else 0.0
            elif mood == "urgent":
                pitch_offset = 0.01
                rate_offset = 0.03 if idx == 0 else 0.0
            else:
                pitch_offset = 0.01 if idx == 0 else -0.01
                rate_offset = 0.0

            chunks.append(
                {
                    "text": part,
                    "rate": round(max(0.72, min(1.28, base_rate + rate_offset)), 3),
                    "pitch": round(max(0.80, min(1.30, base_pitch + pitch_offset)), 3),
                    "volume": round(max(0.65, min(1.0, base_vol)), 3),
                    "pause_after_ms": 0 if idx == total_parts - 1 else base_pause,
                }
            )

        return {
            "mood": mood,
            "lang": lang,
            "voice_profile": base_vp,
            "chunk_count": len(chunks),
            "inter_phrase_pause_ms": base_pause,
            "chunks": chunks,
        }

    def reset_mood(self) -> dict[str, Any]:
        """Reset adaptive mood baseline back to balanced calm state."""
        import json

        baseline = _normalize_vector(_empty_vector())
        self.storage.set_setting("ei_mood_vector", json.dumps(baseline))
        return self.get_state()
