/* Ekram_AI_Brain — Systems-Echo-Structure Local Dashboard with Emotional Intelligence Adaptive Voice */

const state = {
  activeTab: "chat",
  status: null,
  conversations: [],
  memories: [],
  tasks: [],
  agents: [],
  shield: null,
  vault: null,
  backups: [],
  auditLogs: [],
  ei: null,
  eiHistory: [],
  autoSpeak: true,
  labPreview: null,
  lastVoiceMetrics: null,
  lastReplyEi: null,
  lastVoicePlan: null,
  speakToken: 0,
  demoRunning: false,
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({ ok: false, error: "অবৈধ সার্ভার উত্তর" }));
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmtBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/* --- Adaptive Speech Synthesis Engine (Mood-Adaptive Prosody) --- */
function detectTextLang(text) {
  return /[\u0980-\u09FF]/.test(text || "") ? "bn-BD" : "en-US";
}

function speakAdaptiveText(text, voiceProfile = null, forcedLang = null) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();

  const lang = forcedLang || detectTextLang(text);
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;

  const vp = voiceProfile || { rate: 0.96, pitch: 1.0, volume: 0.92 };
  // Mood-adaptive prosody with safe natural clamps
  utterance.rate = Math.max(0.7, Math.min(1.35, Number(vp.rate || 0.96)));
  utterance.pitch = Math.max(0.75, Math.min(1.35, Number(vp.pitch || 1.0)));
  utterance.volume = Math.max(0.5, Math.min(1.0, Number(vp.volume || 0.92)));

  const voices = window.speechSynthesis.getVoices() || [];
  const targetPrefix = lang.slice(0, 2).toLowerCase();
  const preferred =
    voices.find((v) => v.lang.toLowerCase() === lang.toLowerCase()) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(targetPrefix));
  if (preferred) {
    utterance.voice = preferred;
  }
  window.speechSynthesis.speak(utterance);
}

/* Preload browser speech voices */
if ("speechSynthesis" in window) {
  window.speechSynthesis.getVoices();
}

/* --- Tabs --- */
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.activeTab = btn.dataset.tab;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === btn));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${state.activeTab}`));
    loadTabData(state.activeTab);
  });
});

document.getElementById("btn-refresh").addEventListener("click", () => loadAll());

/* --- Status & Emotional Intelligence Rendering --- */
async function loadStatus() {
  const res = await api("/api/status");
  state.status = res.status;
  const llm = state.status.llm;
  const dbOk = state.status.storage_health.ok;
  const ei = state.status.emotional_intelligence;

  const moodPill = document.getElementById("pill-mood");
  moodPill.textContent = `মুড: ${ei.emoji} ${ei.label_bn}`;
  moodPill.classList.add("pill-mood");

  document.getElementById("pill-llm").textContent = llm.ollama_online
    ? `LLM: Ollama (${llm.selected_model})`
    : "LLM: অফলাইন লোকাল EI ব্রেইন";
  document.getElementById("pill-db").textContent = dbOk
    ? `SQLite WAL: সুস্থ (${fmtBytes(state.status.storage_health.size_bytes)})`
    : "SQLite WAL: ত্রুটি";

  document.getElementById("system-details").innerHTML = `
    <div class="kv-row"><span>সংস্করণ</span><strong>v${esc(state.status.version)}</strong></div>
    <div class="kv-row"><span>সার্বভৌম মোড</span><strong>${esc(state.status.sovereignty_mode)}</strong></div>
    <div class="kv-row"><span>বর্তমান EI মুড</span><strong>${esc(ei.emoji)} ${esc(ei.label_bn)} (${esc(ei.primary_mood)})</strong></div>
    <div class="kv-row"><span>ডেটাবেজ ফাইল</span><strong>${esc(state.status.db_path)}</strong></div>
    <div class="kv-row"><span>ডেটাবেজ সাইজ</span><strong>${fmtBytes(state.status.storage_health.size_bytes)}</strong></div>
    <div class="kv-row"><span>Ollama স্ট্যাটাস</span><strong>${llm.ollama_online ? `সংযুক্ত (${esc(llm.available_models.join(", "))})` : "অফলাইন (ঐচ্ছিক)"}</strong></div>
  `;
}

function renderEiPanel(eiObj, delta = null, sourceLabel = null) {
  if (!eiObj) return;
  state.ei = { ...(state.ei || {}), ...eiObj };

  document.getElementById("ei-emoji").textContent = eiObj.emoji || "🌿";
  document.getElementById("ei-mood-label").textContent = eiObj.label_bn || "শান্ত ও স্থিতিশীল";
  document.getElementById("ei-mood-sub").textContent = `${eiObj.label_en || "Calm"} · সহানুভূতি: ${eiObj.empathy_level || "medium"}`;

  const valence = Number(eiObj.valence ?? 0.35);
  const arousal = Number(eiObj.arousal ?? 0.28);
  const valencePct = Math.round(((valence + 1) / 2) * 100);
  const arousalPct = Math.round(arousal * 100);

  document.getElementById("ei-valence-val").textContent = (valence >= 0 ? "+" : "") + valence.toFixed(2);
  document.getElementById("ei-valence-bar").style.width = `${Math.max(4, Math.min(100, valencePct))}%`;
  document.getElementById("ei-arousal-val").textContent = `${arousalPct}%`;
  document.getElementById("ei-arousal-bar").style.width = `${Math.max(4, Math.min(100, arousalPct))}%`;

  const vp = eiObj.voice_profile || {};
  document.getElementById("ei-vp-tone").textContent = vp.tone_bn || "শান্ত, স্বাভাবিক ও স্পষ্ট কণ্ঠস্বর";
  document.getElementById("ei-vp-params").textContent = `${Number(vp.rate || 0.96).toFixed(2)}x / ${Number(vp.pitch || 1.0).toFixed(2)} / ${Number(vp.volume || 0.92).toFixed(2)}`;
  if (sourceLabel) document.getElementById("ei-source").textContent = sourceLabel;
  if (delta !== null) document.getElementById("ei-delta").textContent = `Δ ${Number(delta).toFixed(4)}`;
  if (eiObj.recovery_hint_bn) {
    document.getElementById("ei-recovery-hint").textContent = `💡 EI পরামর্শ: ${eiObj.recovery_hint_bn}`;
  }

  const moodPill = document.getElementById("pill-mood");
  moodPill.textContent = `মুড: ${eiObj.emoji || "🌿"} ${eiObj.label_bn || ""}`;
}

async function loadEiState() {
  const res = await api("/api/ei/state");
  state.ei = res.state;
  state.eiHistory = res.history || [];
  renderEiPanel(res.state, null, "persistent-state");

  if (state.lastVoiceMetrics) {
    const vm = state.lastVoiceMetrics;
    document.getElementById("ei-mic-tel").textContent = `RMS ${vm.energy_rms} · গতি ${vm.speaking_rate_wpm} WPM`;
  }

  const histEl = document.getElementById("ei-history-mini");
  if (!state.eiHistory.length) {
    histEl.innerHTML = `<span class="muted">এখনো কোনো মুড পরিবর্তনের রেকর্ড নেই।</span>`;
  } else {
    histEl.innerHTML = state.eiHistory
      .slice(0, 6)
      .map(
        (h) => `
        <div class="hist-row">
          <span><strong>${esc(h.primary_mood)}</strong> (${esc(h.source)})</span>
          <span class="muted">V:${Number(h.valence).toFixed(2)} · Δ${Number(h.adaptation_delta).toFixed(2)}</span>
        </div>`
      )
      .join("");
  }

  renderMoodPresetButtons(res.state.available_moods || []);
  if (res.state.primary_mood) {
    await selectMoodInLab(res.state.primary_mood);
  }
}

function renderMoodPresetButtons(moods) {
  const box = document.getElementById("mood-preset-buttons");
  if (!moods.length || box.childElementCount > 0) return;
  box.innerHTML = moods
    .map(
      (m) => `
      <button type="button" class="mood-preset-btn" data-mood-preset="${esc(m.id)}">
        ${esc(m.emoji)} ${esc(m.label_bn)}
      </button>`
    )
    .join("");

  box.querySelectorAll("[data-mood-preset]").forEach((btn) => {
    btn.addEventListener("click", () => selectMoodInLab(btn.dataset.moodPreset));
  });
}

async function selectMoodInLab(moodId) {
  const res = await api("/api/ei/preview", {
    method: "POST",
    body: JSON.stringify({ mood: moodId }),
  });
  const p = res.preview;
  state.labPreview = {
    ...p,
    primary_mood: p.mood || moodId,
    confidence: 100,
    vector: { [moodId]: 0.84 },
  };
  renderLabPreview(state.labPreview);
  document.querySelectorAll("[data-mood-preset]").forEach((b) => {
    b.classList.toggle("active", b.dataset.moodPreset === moodId);
  });
}

function renderLabPreview(data) {
  if (!data) return;
  state.labPreview = data;
  document.getElementById("lab-emoji").textContent = data.emoji || "🌿";
  document.getElementById("lab-title").textContent = `${data.label_bn} (${data.label_en})`;
  const vp = data.voice_profile || {};
  document.getElementById("lab-desc").textContent = `স্পিড: ${Number(vp.rate || 0.96).toFixed(2)}x · পিচ: ${Number(vp.pitch || 1.0).toFixed(2)} · ভলিউম: ${Number(vp.volume || 0.92).toFixed(2)} · ${vp.tone_bn || ""}`;
  document.getElementById("lab-confidence").textContent = data.confidence ? `কনফিডেন্স: ${data.confidence}%` : "মুড প্রিসেট";
  document.getElementById("lab-sample-bn").textContent = data.sample_voice_bn || data.opening_bn || "";

  const vec = data.mood_vector || data.vector || {};
  const vecBox = document.getElementById("lab-vector-bars");
  const entries = Object.entries(vec);
  if (entries.length) {
    vecBox.innerHTML = entries
      .map(
        ([m, score]) => `
        <div class="vbar-item">
          <div class="vbar-top"><span>${esc(m)}</span><span>${Math.round(Number(score) * 100)}%</span></div>
          <div class="vbar-track"><div class="vbar-fill" style="width:${Math.max(4, Math.round(Number(score) * 100))}%"></div></div>
        </div>`
      )
      .join("");
  }
}

/* --- Chat & Voice --- */
async function loadChat() {
  const res = await api("/api/conversations?limit=50");
  state.conversations = res.conversations;
  const box = document.getElementById("chat-messages");
  if (!state.conversations.length) {
    box.innerHTML = `
      <div class="msg assistant">
        আসসালামু আলাইকুম! আমি <strong>Ekram_AI_Brain (Systems-Echo-Structure)</strong> — ইমোশনাল ইন্টেলিজেন্স ও অ্যাডাপ্টিভ ভয়েস মুডসহ আপনার লোকাল এআই ব্রেইন।\n\nআপনি বাংলা, Banglish বা ইংরেজিতে লিখতে পারেন অথবা <strong>🎙️ ভয়েস বলুন</strong> বাটনে চাপ দিয়ে বলতে পারেন। আপনার কথা ও কণ্ঠস্বরের ওপর ভিত্তি করে আমার কণ্ঠের গতি, পিচ ও সহানুভূতির ধরন স্বয়ংক্রিয়ভাবে বদলে যাবে!
      </div>
    `;
    return;
  }

  box.innerHTML = "";
  state.conversations.forEach((m, idx) => {
    const div = document.createElement("div");
    div.className = `msg ${m.role === "user" ? "user" : "assistant"}`;

    const body = document.createElement("div");
    body.textContent = m.content;
    div.appendChild(body);

    const meta = document.createElement("div");
    meta.className = "msg-meta";

    if (m.role === "assistant") {
      const isLatest = idx === state.conversations.length - 1;
      const eiInfo = m._ei || (isLatest ? (state.lastReplyEi || state.ei) : state.ei);
      if (eiInfo && eiInfo.primary_mood) {
        const badge = document.createElement("span");
        badge.className = "ei-badge";
        badge.textContent = `${eiInfo.emoji || "🧠"} ${eiInfo.label_bn || eiInfo.primary_mood} · সহানুভূতি: ${eiInfo.empathy_level || "medium"}`;
        meta.appendChild(badge);
      }

      const speakBtn = document.createElement("button");
      speakBtn.type = "button";
      speakBtn.className = "speak-mini-btn";
      speakBtn.textContent = "🔊 শুনুন";
      speakBtn.addEventListener("click", () => {
        const vp = (eiInfo && eiInfo.voice_profile) || (state.ei && state.ei.voice_profile) || null;
        const mLabel = eiInfo ? `${eiInfo.emoji || ""} ${eiInfo.label_bn || ""}`.trim() : "";
        if (isLatest && state.lastVoicePlan) {
          speakVoicePlan(state.lastVoicePlan, mLabel);
        } else {
          speakAdaptiveText(m.content, vp, null, mLabel);
        }
      });
      meta.appendChild(speakBtn);
    }

    const timeSpan = document.createElement("span");
    timeSpan.textContent = `${m.provider} · ${(m.created_at || "").slice(0, 19).replace("T", " ")}`;
    meta.appendChild(timeSpan);

    div.appendChild(meta);
    box.appendChild(div);
  });
  box.scrollTop = box.scrollHeight;
}

async function sendChatMessage(message, voiceMetrics = null) {
  const moodOverride = document.getElementById("mood-override-select").value;
  const res = await api("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      voice_metrics: voiceMetrics || undefined,
      mood_override: moodOverride,
    }),
  });

  if (res.emotional_intelligence) {
    state.ei = res.emotional_intelligence;
    state.lastReplyEi = res.emotional_intelligence;
    state.lastVoicePlan = res.voice_plan || null;
    renderEiPanel(res.emotional_intelligence, res.emotional_intelligence.adaptation_delta, res.emotional_intelligence.source);
    if (res.emotional_intelligence.voice_signal) {
      const vs = res.emotional_intelligence.voice_signal;
      state.lastVoiceMetrics = vs;
      document.getElementById("ei-mic-tel").textContent = `RMS ${vs.energy_rms} · গতি ${vs.speaking_rate_wpm} WPM · ${vs.dominant}`;
    }
    // Refresh history & lab
    loadEiState();
  }

  await loadChat();
  await loadStatus();

  if (state.autoSpeak && res.reply) {
    const ei = res.emotional_intelligence;
    const vp = ei ? ei.voice_profile : null;
    const mLabel = ei ? `${ei.emoji || ""} ${ei.label_bn || ""}`.trim() : "";
    if (res.voice_plan) {
      speakVoicePlan(res.voice_plan, mLabel);
    } else {
      speakAdaptiveText(res.reply, vp, null, mLabel);
    }
  }
}

document.getElementById("chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  try {
    await sendChatMessage(message, null);
  } catch (err) {
    alert(err.message);
  }
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.getElementById("chat-input").value = chip.dataset.prompt;
    document.getElementById("chat-input").focus();
  });
});

document.getElementById("btn-auto-speak").addEventListener("click", (e) => {
  state.autoSpeak = !state.autoSpeak;
  e.target.textContent = state.autoSpeak ? "🔊 ভয়েস উত্তর: চালু" : "🔇 ভয়েস উত্তর: বন্ধ";
  if (!state.autoSpeak && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
});

document.getElementById("btn-stop-voice").addEventListener("click", () => {
  state.speakToken += 1;
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  hideSpeakingUI();
});

document.getElementById("mood-override-select").addEventListener("change", async (e) => {
  const val = e.target.value;
  if (val !== "auto") {
    try {
      const res = await api("/api/ei/analyze", {
        method: "POST",
        body: JSON.stringify({ text: "", mood_override: val, persist: true }),
      });
      renderEiPanel(res.analysis, res.analysis.adaptation_delta, "manual-override");
      await loadEiState();
    } catch (err) {
      console.error(err);
    }
  }
});

document.getElementById("btn-reset-mood").addEventListener("click", async () => {
  const res = await api("/api/ei/reset", { method: "POST", body: "{}" });
  document.getElementById("mood-override-select").value = "auto";
  renderEiPanel(res.state, 0, "reset-to-calm");
  await loadStatus();
});

/* --- Real-Time Mic Vocal Prosody + Speech-to-Text Capture --- */
let activeAudio = null;

async function startProsodyCapture() {
  const metrics = {
    energySamples: [],
    startTime: performance.now(),
  };
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    return metrics;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    const ctx = new AudioCtx();
    const source = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    source.connect(analyser);
    const dataArr = new Float32Array(analyser.fftSize);

    const bar = document.getElementById("mic-energy-bar");
    const timer = setInterval(() => {
      analyser.getFloatTimeDomainData(dataArr);
      let sumSq = 0;
      for (let i = 0; i < dataArr.length; i++) sumSq += dataArr[i] * dataArr[i];
      const rms = Math.sqrt(sumSq / dataArr.length);
      metrics.energySamples.push(rms);
      const pct = Math.min(100, Math.max(4, Math.round(rms * 380)));
      bar.style.width = `${pct}%`;
    }, 90);

    activeAudio = { stream, ctx, timer };
  } catch (_err) {
    // Graceful fallback if mic stream isn't available (SpeechRecognition can still work)
  }
  return metrics;
}

function stopProsodyCapture(rawMetrics, transcript) {
  if (activeAudio) {
    clearInterval(activeAudio.timer);
    activeAudio.stream.getTracks().forEach((t) => t.stop());
    activeAudio.ctx.close().catch(() => {});
    activeAudio = null;
  }
  document.getElementById("mic-energy-bar").style.width = "4%";

  const durationSec = Math.max(0.6, (performance.now() - rawMetrics.startTime) / 1000);
  const words = (transcript || "").trim().split(/\s+/).filter(Boolean).length;
  const wpm = words > 0 ? Math.min(240, Math.max(45, (words / durationSec) * 60)) : 120;

  const samples = rawMetrics.energySamples || [];
  let energyRms = 0.14;
  let energyVariance = 0.02;
  if (samples.length > 2) {
    const avg = samples.reduce((a, b) => a + b, 0) / samples.length;
    const variance = samples.reduce((a, b) => a + (b - avg) ** 2, 0) / samples.length;
    energyRms = Math.min(1, Number((avg * 4.5).toFixed(4)));
    energyVariance = Math.min(1, Number((Math.sqrt(variance) * 4.5).toFixed(4)));
  }

  return {
    energy_rms: Number(energyRms.toFixed(4)),
    energy_variance: Number(energyVariance.toFixed(4)),
    speaking_rate_wpm: Number(wpm.toFixed(1)),
    speech_duration_sec: Number(durationSec.toFixed(2)),
    voice_source: "mic-live",
  };
}

document.getElementById("btn-mic").addEventListener("click", async () => {
  const statusBox = document.getElementById("voice-status");
  const statusText = document.getElementById("voice-status-text");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    statusText.textContent = "আপনার ব্রাউজারে Web Speech API নেই। Windows-এ Microsoft Edge বা Google Chrome ব্যবহার করুন।";
    statusBox.classList.remove("hidden");
    return;
  }

  // Stop any currently playing TTS before listening to prevent feedback loop
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();

  const rec = new SpeechRec();
  rec.lang = document.getElementById("voice-lang").value;
  rec.interimResults = false;
  rec.maxAlternatives = 1;

  statusText.textContent = "🎙️ শুনছি... বলুন (আপনার কণ্ঠস্বর ও মুড বিশ্লেষণ হচ্ছে)...";
  statusBox.classList.remove("hidden");

  const rawMetrics = await startProsodyCapture();

  rec.onresult = async (ev) => {
    const transcript = ev.results[0][0].transcript;
    const voiceMetrics = stopProsodyCapture(rawMetrics, transcript);
    document.getElementById("chat-input").value = transcript;
    statusText.textContent = `শনাক্ত হয়েছে: "${transcript}" (RMS ${voiceMetrics.energy_rms}, গতি ${voiceMetrics.speaking_rate_wpm} WPM)`;
    if (transcript.trim()) {
      try {
        await sendChatMessage(transcript.trim(), voiceMetrics);
      } catch (err) {
        alert(err.message);
      }
    }
  };
  rec.onerror = (ev) => {
    stopProsodyCapture(rawMetrics, "");
    statusText.textContent = `ভয়েস ত্রুটি: ${ev.error} (মাইক অনুমতি দিন বা নিচে লিখে পাঠান)`;
  };
  rec.onend = () => {
    if (activeAudio) stopProsodyCapture(rawMetrics, "");
    setTimeout(() => statusBox.classList.add("hidden"), 5000);
  };
  rec.start();
});

/* --- Mood Lab Handlers --- */
document.getElementById("ei-preview-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = document.getElementById("ei-preview-text").value.trim();
  if (!text) return;
  try {
    const res = await api("/api/ei/analyze", {
      method: "POST",
      body: JSON.stringify({ text, persist: false }),
    });
    renderLabPreview(res.analysis);
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("btn-test-voice-bn").addEventListener("click", () => {
  const p = state.labPreview;
  if (!p) return;
  const mLabel = `${p.emoji || ""} ${p.label_bn || ""}`.trim();
  const plan = buildLocalVoicePlan(p.sample_voice_bn || p.opening_bn, p.voice_profile, "bn-BD");
  speakVoicePlan(plan, mLabel);
});

document.getElementById("btn-test-voice-en").addEventListener("click", () => {
  const p = state.labPreview;
  if (!p) return;
  const mLabel = `${p.emoji || ""} ${p.label_en || ""}`.trim();
  const plan = buildLocalVoicePlan(p.sample_voice_en || p.opening_en, p.voice_profile, "en-US");
  speakVoicePlan(plan, mLabel);
});

document.getElementById("btn-run-demo-arc").addEventListener("click", async (e) => {
  const btn = e.target;
  if (state.demoRunning) return;
  state.demoRunning = true;
  const origText = btn.textContent;
  btn.textContent = "⏳ ৪ ধাপের মুড ডেমো চলছে...";
  try {
    document.getElementById("mood-override-select").value = "auto";
    // Reset mood to calm baseline, then execute each demo turn live so user sees & hears every transition
    await api("/api/ei/reset", { method: "POST", body: "{}" });
    const demoTurns = [
      {
        message: "আজকে খুব টেনশন লাগছে, অনেক কাজ জমে আছে!",
        voice_metrics: { energy_rms: 0.30, energy_variance: 0.09, speaking_rate_wpm: 170, speech_duration_sec: 3.1, voice_source: "demo-arc-mic" },
      },
      {
        message: "কম্পিউটারে সব কিছু স্লো হয়ে যাচ্ছে, সত্যিই বিরক্ত লাগছে!",
        voice_metrics: { energy_rms: 0.34, energy_variance: 0.08, speaking_rate_wpm: 158, speech_duration_sec: 3.4, voice_source: "demo-arc-mic" },
      },
      {
        message: "দারুণ! এখন সব ঠিক হয়ে গেছে, খুব খুশি ও এক্সাইটেড লাগছে!",
        voice_metrics: { energy_rms: 0.36, energy_variance: 0.03, speaking_rate_wpm: 160, speech_duration_sec: 3.0, voice_source: "demo-arc-mic" },
      },
      {
        message: "ধন্যবাদ, এখন অনেক শান্ত ও ভালো লাগছে।",
        voice_metrics: { energy_rms: 0.14, energy_variance: 0.02, speaking_rate_wpm: 115, speech_duration_sec: 2.6, voice_source: "demo-arc-mic" },
      },
    ];

    for (const t of demoTurns) {
      const res = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: t.message, voice_metrics: t.voice_metrics }),
      });
      state.ei = res.emotional_intelligence;
      state.lastReplyEi = res.emotional_intelligence;
      state.lastVoicePlan = res.voice_plan || null;
      renderEiPanel(res.emotional_intelligence, res.emotional_intelligence.adaptation_delta, res.emotional_intelligence.source);
      if (res.emotional_intelligence.voice_signal) {
        const vs = res.emotional_intelligence.voice_signal;
        state.lastVoiceMetrics = vs;
        document.getElementById("ei-mic-tel").textContent = `RMS ${vs.energy_rms} · গতি ${vs.speaking_rate_wpm} WPM · ${vs.dominant}`;
      }
      await loadChat();
      await loadStatus();
      await loadEiState();
      if (state.autoSpeak && res.voice_plan) {
        const mLabel = `${res.emotional_intelligence.emoji || ""} ${res.emotional_intelligence.label_bn || ""}`.trim();
        await speakVoicePlan(res.voice_plan, mLabel);
      } else {
        await new Promise((r) => setTimeout(r, 950));
      }
    }
  } catch (err) {
    alert(err.message);
  } finally {
    state.demoRunning = false;
    btn.textContent = origText;
  }
});

/* --- Memory Handlers --- */
async function loadMemories(query = "") {
  const url = query ? `/api/memories?q=${encodeURIComponent(query)}` : "/api/memories";
  const res = await api(url);
  state.memories = res.memories;
  const list = document.getElementById("memory-list");
  if (!state.memories.length) {
    list.innerHTML = `<div class="small-text muted">এখনো কোনো মেমরি সংরক্ষিত নেই। নতুন নোট যোগ করুন অথবা 'স্টার্টার নোট যোগ করুন' বাটনে চাপুন।</div>`;
    return;
  }
  list.innerHTML = state.memories
    .map(
      (m) => `
      <div class="item-card">
        <div class="item-head">
          <div class="item-title">${esc(m.title)}</div>
          <button class="btn btn-danger btn-sm" data-del-mem="${esc(m.id)}">মুছুন</button>
        </div>
        <div class="item-body">${esc(m.content)}</div>
        <div class="tag-row">
          <span class="tag">${esc(m.category)}</span>
          <span class="tag">গুরুত্ব: ${esc(m.importance)}/5</span>
          ${(m.tags || []).map((t) => `<span class="tag">#${esc(t)}</span>`).join("")}
        </div>
      </div>`
    )
    .join("");

  list.querySelectorAll("[data-del-mem]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/memories/${btn.dataset.delMem}`, { method: "DELETE" });
      await loadMemories(document.getElementById("mem-search").value.trim());
      await loadStatus();
    });
  });
}

document.getElementById("memory-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const tags = document.getElementById("mem-tags").value.split(",").map((x) => x.trim()).filter(Boolean);
  try {
    await api("/api/memories", {
      method: "POST",
      body: JSON.stringify({
        title: document.getElementById("mem-title").value,
        content: document.getElementById("mem-content").value,
        category: document.getElementById("mem-category").value,
        importance: Number(document.getElementById("mem-importance").value || 3),
        tags,
      }),
    });
    document.getElementById("mem-title").value = "";
    document.getElementById("mem-content").value = "";
    document.getElementById("mem-tags").value = "";
    await loadMemories();
    await loadStatus();
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("mem-search").addEventListener("input", (e) => loadMemories(e.target.value.trim()));

document.getElementById("btn-seed-mem").addEventListener("click", async () => {
  const res = await api("/api/memories/seed", { method: "POST", body: "{}" });
  await loadMemories();
  await loadStatus();
  if (res.added === 0) alert("মেমরিতে ইতিমধ্যেই ডেটা আছে।");
});

document.getElementById("btn-backup-now").addEventListener("click", async () => {
  const res = await api("/api/backups/create", { method: "POST", body: "{}" });
  const box = document.getElementById("backup-result");
  box.innerHTML = `✅ ব্যাকআপ তৈরি হয়েছে: <strong>${esc(res.backup.filename)}</strong> (${fmtBytes(res.backup.size_bytes)})<br>SHA-256: <code>${esc(res.backup.sha256)}</code>`;
  box.classList.remove("hidden");
  await loadStatus();
});

/* --- Agent & Task Handlers --- */
async function loadAgentsAndTasks() {
  const [agRes, tRes] = await Promise.all([api("/api/agents"), api("/api/tasks")]);
  state.agents = agRes.agents;
  state.tasks = tRes.tasks;

  document.getElementById("agent-catalog").innerHTML = state.agents
    .map(
      (a) => `
      <div class="agent-pill">
        <strong>${esc(a.role_bn)} (${esc(a.name)})</strong>
        <div class="small-text muted">${esc(a.description_bn)}</div>
      </div>`
    )
    .join("");

  const list = document.getElementById("task-list");
  if (!state.tasks.length) {
    list.innerHTML = `<div class="small-text muted">কোনো টাস্ক নেই। উপরে একটি নতুন টাস্ক যোগ করুন বা TaskPlanner এজেন্ট চালান।</div>`;
    return;
  }

  list.innerHTML = state.tasks
    .map(
      (t) => `
      <div class="item-card">
        <div class="item-head">
          <div>
            <div class="item-title">${esc(t.title)}</div>
            <div class="small-text muted">এজেন্ট: ${esc(t.agent_name)} · অগ্রাধিকার: ${esc(t.priority)}</div>
          </div>
          <span class="status-badge status-${esc(t.status)}">${esc(t.status)}</span>
        </div>
        ${(t.payload && t.payload.steps) ? `<div class="item-body small-text">• ${t.payload.steps.map(esc).join("<br>• ")}</div>` : ""}
        <div class="btn-row">
          <button class="btn btn-secondary btn-sm" data-task-status="${esc(t.id)}" data-next="in_progress">চলমান</button>
          <button class="btn btn-accent btn-sm" data-task-status="${esc(t.id)}" data-next="completed">সম্পন্ন</button>
          <button class="btn btn-danger btn-sm" data-del-task="${esc(t.id)}">মুছুন</button>
        </div>
      </div>`
    )
    .join("");

  list.querySelectorAll("[data-task-status]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/tasks/${btn.dataset.taskStatus}`, {
        method: "PATCH",
        body: JSON.stringify({ status: btn.dataset.next }),
      });
      await loadAgentsAndTasks();
      await loadStatus();
    });
  });

  list.querySelectorAll("[data-del-task]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/tasks/${btn.dataset.delTask}`, { method: "DELETE" });
      await loadAgentsAndTasks();
      await loadStatus();
    });
  });
}

document.getElementById("task-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api("/api/tasks", {
      method: "POST",
      body: JSON.stringify({
        title: document.getElementById("task-title").value,
        priority: document.getElementById("task-priority").value,
      }),
    });
    document.getElementById("task-title").value = "";
    await loadAgentsAndTasks();
    await loadStatus();
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("agent-run-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = document.getElementById("agent-output");
  try {
    const res = await api("/api/agents/execute", {
      method: "POST",
      body: JSON.stringify({
        agent_name: document.getElementById("agent-select").value,
        input_text: document.getElementById("agent-input").value,
      }),
    });
    out.textContent = JSON.stringify(res, null, 2);
    out.classList.remove("hidden");
    await loadAgentsAndTasks();
    await loadStatus();
  } catch (err) {
    out.textContent = `ত্রুটি: ${err.message}`;
    out.classList.remove("hidden");
  }
});

/* --- Shield Handlers --- */
async function loadShield() {
  const res = await api("/api/shield");
  state.shield = res.shield;
  document.getElementById("pill-shield").textContent = `White Shield: ${state.shield.white_audit.score}/100`;
  document.getElementById("white-score").textContent = `${state.shield.white_audit.score}/100`;
  document.getElementById("grey-count").textContent = String(state.shield.counts.grey);
  document.getElementById("black-count").textContent = String(state.shield.counts.black);

  const evBox = document.getElementById("shield-events");
  if (!state.shield.recent_events.length) {
    evBox.innerHTML = `<div class="small-text muted">এখনো কোনো ইভেন্ট নেই।</div>`;
    return;
  }
  evBox.innerHTML = state.shield.recent_events
    .map(
      (ev) => `
      <div class="item-card">
        <div class="item-head">
          <strong>[${esc(ev.shield_level.toUpperCase())}] ${esc(ev.action)}</strong>
          <span class="small-text muted">${esc((ev.created_at || "").slice(0, 19).replace("T", " "))}</span>
        </div>
        <div class="item-body small-text">${esc(ev.summary)}</div>
      </div>`
    )
    .join("");
}

document.getElementById("btn-run-white-audit").addEventListener("click", async () => {
  await api("/api/shield/audit", { method: "POST", body: "{}" });
  await loadShield();
});

document.getElementById("shield-test-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = document.getElementById("shield-test-output");
  const res = await api("/api/shield/inspect", {
    method: "POST",
    body: JSON.stringify({
      text: document.getElementById("shield-text").value,
      url: document.getElementById("shield-url").value,
    }),
  });
  out.textContent = JSON.stringify(res, null, 2);
  out.classList.remove("hidden");
  await loadShield();
});

/* --- Vault Handlers --- */
async function loadVault() {
  const res = await api("/api/vault");
  state.vault = res.vault;
  const v = state.vault;
  const box = document.getElementById("vault-status-box");
  if (!v.initialized) {
    box.innerHTML = `
      <div class="kv-row"><span>ভল্ট অবস্থা</span><strong>তৈরি করা হয়নি</strong></div>
      <div class="kv-row"><span>সার্বভৌম কোর</span><strong>৭০% (নির্ধারিত)</strong></div>
      <div class="kv-row"><span>সর্বোচ্চ অপারেশনাল সীমা</span><strong>৩০% (কোড-নিয়ন্ত্রিত)</strong></div>
    `;
  } else {
    box.innerHTML = `
      <div class="kv-row"><span>মালিক</span><strong>${esc(v.owner_label)}</strong></div>
      <div class="kv-row"><span>সার্বভৌম কোর শেয়ার</span><strong>${v.sovereign_share_percent}% (এনক্রিপ্টেড)</strong></div>
      <div class="kv-row"><span>অপারেশনাল কোটা</span><strong>${v.commercial_share_percent}% (${v.commercial_active ? "সক্রিয়" : "নিষ্ক্রিয়"})</strong></div>
      <div class="kv-row"><span>ম্যানিফেস্ট SHA-256</span><strong>${esc(v.manifest_sha256.slice(0, 24))}...</strong></div>
      <div class="kv-row"><span>নিবন্ধিত উত্তরাধিকারী</span><strong>${v.heirs.length} জন (সর্বোচ্চ ৪র্থ প্রজন্ম)</strong></div>
    `;
  }
}

document.getElementById("vault-init-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const heirsRaw = document.getElementById("vault-heirs").value.split("\n").map((l) => l.trim()).filter(Boolean);
  const heirs = heirsRaw.map((line) => {
    const parts = line.split(",").map((p) => p.trim());
    return { label: parts[0] || "", relation: parts[1] || "Son / Lineage", generation: Number(parts[2] || 1) };
  });
  const notice = document.getElementById("vault-token-notice");
  try {
    const res = await api("/api/vault/init", {
      method: "POST",
      body: JSON.stringify({
        owner_label: document.getElementById("vault-owner").value,
        passphrase: document.getElementById("vault-pass").value,
        commercial_share_percent: Number(document.getElementById("vault-comm").value || 0),
        heirs,
      }),
    });
    let msg = `✅ ভল্ট সংরক্ষিত হয়েছে! ম্যানিফেস্ট SHA-256: ${res.vault.manifest_sha256}`;
    if (res.vault.generated_commercial_token_once) {
      msg += `<br><strong>অপারেশনাল টোকেন (শুধু একবার দেখানো হচ্ছে):</strong> <code>${esc(res.vault.generated_commercial_token_once)}</code>`;
    }
    notice.innerHTML = msg;
    notice.classList.remove("hidden");
    document.getElementById("vault-pass").value = "";
    await loadVault();
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("vault-verify-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = document.getElementById("vault-verify-output");
  try {
    const res = await api("/api/vault/verify", {
      method: "POST",
      body: JSON.stringify({ passphrase: document.getElementById("vault-verify-pass").value }),
    });
    out.textContent = JSON.stringify(res, null, 2);
    out.classList.remove("hidden");
    document.getElementById("vault-verify-pass").value = "";
  } catch (err) {
    out.textContent = `যাচাই ব্যর্থ: ${err.message}`;
    out.classList.remove("hidden");
  }
});

document.getElementById("btn-revoke-comm").addEventListener("click", async () => {
  try {
    await api("/api/vault/revoke-commercial", { method: "POST", body: "{}" });
    await loadVault();
  } catch (err) {
    alert(err.message);
  }
});

/* --- System & Audit --- */
async function loadSystemAndAudit() {
  const [bRes, aRes] = await Promise.all([api("/api/backups"), api("/api/audit")]);
  state.backups = bRes.backups;
  state.auditLogs = aRes.logs;

  document.getElementById("backup-list").innerHTML = state.backups.length
    ? state.backups
        .map(
          (b) => `
        <div class="item-card">
          <div class="item-head">
            <strong>${esc(b.filename)}</strong>
            <span class="small-text muted">${fmtBytes(b.size_bytes)}</span>
          </div>
          <div class="small-text muted">${esc(b.modified_at)}</div>
        </div>`
        )
        .join("")
    : `<div class="small-text muted">এখনো কোনো ব্যাকআপ তৈরি করা হয়নি।</div>`;

  document.getElementById("audit-list").innerHTML = state.auditLogs.length
    ? state.auditLogs
        .map(
          (l) => `
        <div class="item-card">
          <div class="item-head">
            <strong>${esc(l.event_type)}</strong>
            <span class="small-text muted">${esc((l.created_at || "").slice(0, 19).replace("T", " "))}</span>
          </div>
          <div class="small-text muted">টেবিল: ${esc(l.table_name)} · রেকর্ড: ${esc(l.record_id || "-")}</div>
        </div>`
        )
        .join("")
    : `<div class="small-text muted">কোনো অডিট লগ নেই।</div>`;
}

async function loadTabData(tab) {
  try {
    if (tab === "chat") {
      await Promise.all([loadChat(), loadEiState()]);
    }
    if (tab === "memory") await loadMemories(document.getElementById("mem-search").value.trim());
    if (tab === "agents") await loadAgentsAndTasks();
    if (tab === "shield") await loadShield();
    if (tab === "vault") await loadVault();
    if (tab === "system") await loadSystemAndAudit();
  } catch (err) {
    console.error(err);
  }
}

async function loadAll() {
  try {
    await loadStatus();
    await Promise.all([loadChat(), loadEiState(), loadShield()]);
  } catch (err) {
    document.getElementById("pill-llm").textContent = `ত্রুটি: ${err.message}`;
  }
}

/* Initial boot */
loadAll();
