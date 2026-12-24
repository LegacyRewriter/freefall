/* Ekram_AI_Brain — Systems-Echo-Structure Local Dashboard (Relative URLs Only) */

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

/* --- Tabs --- */
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.activeTab = btn.dataset.tab;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === btn));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${state.activeTab}`));
    loadTabData(state.activeTab);
  });
});

document.getElementById("btn-refresh").addEventListener("click", () => {
  loadAll();
});

/* --- Data Loading --- */
async function loadStatus() {
  const res = await api("/api/status");
  state.status = res.status;
  const llm = state.status.llm;
  const dbOk = state.status.storage_health.ok;

  document.getElementById("pill-llm").textContent = llm.ollama_online
    ? `LLM: Ollama (${llm.selected_model})`
    : "LLM: অফলাইন লোকাল ব্রেইন";
  document.getElementById("pill-db").textContent = dbOk
    ? `SQLite WAL: সুস্থ (${fmtBytes(state.status.storage_health.size_bytes)})`
    : "SQLite WAL: ত্রুটি";

  document.getElementById("runtime-summary").innerHTML = `
    <div class="kv-row"><span>প্ল্যাটফর্ম</span><strong>${esc(state.status.platform)}</strong></div>
    <div class="kv-row"><span>পাইথন</span><strong>${esc(state.status.python_version)}</strong></div>
    <div class="kv-row"><span>সক্রিয় মোড</span><strong>${esc(llm.active_mode)}</strong></div>
    <div class="kv-row"><span>লোকাল ডেটা পাথ</span><strong>${esc(state.status.data_dir)}</strong></div>
    <div class="kv-row"><span>সংরক্ষিত মেমরি</span><strong>${state.status.storage_health.counts.memories} টি</strong></div>
    <div class="kv-row"><span>এজেন্ট টাস্ক</span><strong>${state.status.storage_health.counts.agent_tasks} টি</strong></div>
    <div class="kv-row"><span>শেষ ব্যাকআপ</span><strong>${esc(state.status.last_backup_at || "এখনো নেওয়া হয়নি")}</strong></div>
  `;

  document.getElementById("system-details").innerHTML = `
    <div class="kv-row"><span>সংস্করণ</span><strong>v${esc(state.status.version)}</strong></div>
    <div class="kv-row"><span>সার্বভৌম মোড</span><strong>${esc(state.status.sovereignty_mode)}</strong></div>
    <div class="kv-row"><span>ডেটাবেজ ফাইল</span><strong>${esc(state.status.db_path)}</strong></div>
    <div class="kv-row"><span>ডেটাবেজ সাইজ</span><strong>${fmtBytes(state.status.storage_health.size_bytes)}</strong></div>
    <div class="kv-row"><span>Ollama স্ট্যাটাস</span><strong>${llm.ollama_online ? `সংযুক্ত (${esc(llm.available_models.join(", "))})` : "অফলাইন (ঐচ্ছিক)"}</strong></div>
  `;
}

async function loadChat() {
  const res = await api("/api/conversations?limit=50");
  state.conversations = res.conversations;
  const box = document.getElementById("chat-messages");
  if (!state.conversations.length) {
    box.innerHTML = `
      <div class="msg assistant">
        আসসালামু আলাইকুম! আমি <strong>Ekram_AI_Brain (Systems-Echo-Structure)</strong>। আপনার লোকাল পিসির জন্য তৈরি এই লোকাল-ফার্স্ট ব্রেইনে স্বাগতম। আপনি বাংলায় বা ইংরেজিতে প্রশ্ন করতে পারেন, নোট মনে রাখতে বলতে পারেন, অথবা মাইক বাটনে চাপ দিয়ে ভয়েস কমান্ড দিতে পারেন!
      </div>
    `;
    return;
  }
  box.innerHTML = state.conversations
    .map(
      (m) => `
      <div class="msg ${m.role === "user" ? "user" : "assistant"}">
        <div>${esc(m.content)}</div>
        <div class="msg-meta">${esc(m.provider)} · ${esc(m.model)} · ${esc((m.created_at || "").slice(0, 19).replace("T", " "))}</div>
      </div>`
    )
    .join("");
  box.scrollTop = box.scrollHeight;
}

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

async function loadSystemAndAudit() {
  const [bRes, aRes] = await Promise.all([api("/api/backups"), api("/api/audit")]);
  state.backups = bRes.backups;
  state.auditLogs = aRes.logs;

  const bList = document.getElementById("backup-list");
  bList.innerHTML = state.backups.length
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

  const aList = document.getElementById("audit-list");
  aList.innerHTML = state.auditLogs.length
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
    if (tab === "chat") await loadChat();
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
    await Promise.all([loadChat(), loadShield()]);
    await loadTabData(state.activeTab);
  } catch (err) {
    document.getElementById("pill-llm").textContent = `ত্রুটি: ${err.message}`;
  }
}

/* --- Chat + Voice Handlers --- */
document.getElementById("chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  try {
    await api("/api/chat", { method: "POST", body: JSON.stringify({ message }) });
    await loadChat();
    await loadStatus();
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

/* Web Speech API Voice Input (built into Microsoft Edge & Chrome on Windows) */
document.getElementById("btn-mic").addEventListener("click", () => {
  const statusEl = document.getElementById("voice-status");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    statusEl.textContent = "আপনার ব্রাউজারে Web Speech API সাপোর্ট নেই। Windows-এ Microsoft Edge বা Google Chrome ব্যবহার করুন।";
    statusEl.classList.remove("hidden");
    return;
  }
  const rec = new SpeechRec();
  rec.lang = document.getElementById("voice-lang").value;
  rec.interimResults = false;
  rec.maxAlternatives = 1;

  statusEl.textContent = "🎙️ শুনছি... এখন বলুন...";
  statusEl.classList.remove("hidden");

  rec.onresult = (ev) => {
    const transcript = ev.results[0][0].transcript;
    const input = document.getElementById("chat-input");
    input.value = transcript;
    statusEl.textContent = `শনাক্ত হয়েছে: "${transcript}"`;
  };
  rec.onerror = (ev) => {
    statusEl.textContent = `ভয়েস ত্রুটি: ${ev.error} (মাইক অনুমতি দিন বা টাইপ করে পাঠান)`;
  };
  rec.onend = () => {
    setTimeout(() => statusEl.classList.add("hidden"), 4000);
  };
  rec.start();
});

/* --- Memory Handlers --- */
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

document.getElementById("mem-search").addEventListener("input", (e) => {
  loadMemories(e.target.value.trim());
});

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
document.getElementById("vault-init-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const heirsRaw = document.getElementById("vault-heirs").value.split("\n").map((l) => l.trim()).filter(Boolean);
  const heirs = heirsRaw.map((line) => {
    const parts = line.split(",").map((p) => p.trim());
    return {
      label: parts[0] || "",
      relation: parts[1] || "Son / Lineage",
      generation: Number(parts[2] || 1),
    };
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
      msg += `<br><strong>অপারেশনাল টোকেন (শুধু একবার দেখানো হচ্ছে, নিরাপদে রাখুন):</strong> <code>${esc(res.vault.generated_commercial_token_once)}</code>`;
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

/* Initial boot */
loadAll();
