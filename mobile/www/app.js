const VERSION = "1.0.2";

const SPECIALISTS = [
  { id: "default", name: "Kpedenu AI (All-in-One)", role: "Warm, practical AI partner covering planning, coding, research, writing, and business tasks." },
  { id: "team-lead", name: "Team Lead (Coordinator)", role: "Break complex goals into ordered checklists, assign specialists, and synthesize executive-ready deliverables." },
  { id: "sourcing-expert", name: "Product Sourcing Expert", role: "B2B sourcing & supplier vetting: MOQs, certifications, OEM options, landed-cost math, and RFQ drafts." },
  { id: "ecommerce-expert", name: "E-Commerce Expert", role: "Marketplace & e-commerce growth: product viability, listing optimization, review mining, and unit margins." },
  { id: "shopify-dropshipper", name: "Shopify & Store Builder", role: "Storefront builder: niche validation, product pages, upsell bundles, policies, and launch checklists." },
  { id: "deal-negotiator", name: "Deal Negotiation Expert", role: "B2B negotiation: BATNA, 3-round counteroffer ladders, Incoterms (EXW/FOB/CIF/DDP), and payment-term safeguards." },
  { id: "product-manager", name: "Product Manager", role: "PRDs, user stories with acceptance criteria, RICE/MoSCoW prioritization, roadmaps, and KPIs." },
  { id: "financial-expert", name: "Financial Expert", role: "Unit economics, break-even models, cash-flow projections, Base/Upside/Downside scenarios, and risk notes." },
  { id: "code-reviewer", name: "Code & Document Reviewer", role: "Read-only QA reviewer: severity-ranked bugs, security risks, edge cases, and concrete fixes." },
  { id: "seo-geo-specialist", name: "SEO & GEO Specialist", role: "Traditional SEO plus Generative Engine Optimization (GEO), keyword clustering, and JSON-LD schema." },
  { id: "hr-operations", name: "HR & Operations Assistant", role: "Job descriptions, interview scorecards, onboarding checklists, SOPs, and logistics workflows." },
  { id: "data-analyst", name: "Data Analyst", role: "Data cleaning, accurate statistics, KPI breakdowns, trend detection, and executive summaries." },
  { id: "music-producer", name: "Music Producer (DAW)", role: "Music arrangement, Reggae/Highlife/Worship/Afrobeat grooves, MIDI structure, mixing, and mastering." },
  { id: "research-analyst", name: "Deep Research Analyst", role: "Fact-checked research briefs, competitor comparisons, and clearly labeled assumptions." },
  { id: "planner", name: "Master Planner", role: "Strategic roadmaps, milestones, risk matrices, and practical daily schedules." },
  { id: "business-planner", name: "Business Planner", role: "Business plans, 3-tier offers, pricing, launch checklists, and 30/60/90-day execution plans." },
  { id: "content-planner", name: "Content & Campaign Planner", role: "Multi-week YouTube, TikTok, and Reels publishing calendars and batching schedules." },
  { id: "software-engineer", name: "Full-Stack Software Engineer", role: "Production Python, TypeScript, Electron, Android/web coding, debugging, and automated tests." },
  { id: "recommendation-advisor", name: "Recommendation Advisor", role: "Objectively compares options and gives one decisive #1 recommendation with clear reasoning." },
  { id: "security-expert", name: "Cybersecurity Expert", role: "Defensive threat modeling, secret-leak checks, hardening, and safe architecture reviews." },
  { id: "social-media-marketer", name: "Social Media Marketer", role: "Organic growth hooks, short-form scripts, SEO titles, thumbnails, and audience funnels." },
  { id: "contact-researcher", name: "Client & Customer Contact Finder", role: "Ethical public-directory lead research guidelines without ever fabricating contact numbers." },
  { id: "client-finder", name: "Client Finder & Sales Prospector", role: "ICP research, offer positioning, cold outreach frameworks, and qualification questions." },
  { id: "video-editor", name: "Video Editor & Producer", role: "Broadcast pacing, zero-cutoff scripting, ffmpeg editing workflows, and audio mastering." },
  { id: "brand-designer", name: "Brand & Visual Designer", role: "Thumbnails, posters, brand kits, UI layout direction, and visual hierarchies." },
  { id: "video-learner", name: "YouTube & Video Learner", role: "Structured learning notes, action checklists, and implementation plans from video transcripts." },
  { id: "legal-counsel", name: "Legal Team — Contracts & Advisor", role: "Flags risky NDA/contract clauses and drafts baseline templates for qualified attorney review." },
  { id: "compliance-officer", name: "Legal Team — Compliance & IP", role: "Privacy/data checklists, open-source license review, and copyright/attribution guidance." },
];

const BUILTIN_MODELS = {
  "qwen25-0.5b": {
    id: "qwen25-0.5b",
    name: "Kpedenu Mobile (Qwen2.5-0.5B)",
    sizeLabel: "~398 MB",
    url: "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
  },
  "smollm2-360m": {
    id: "smollm2-360m",
    name: "Kpedenu Lite (SmolLM2-360M)",
    sizeLabel: "~258 MB",
    url: "https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF/resolve/main/SmolLM2-360M-Instruct-Q4_K_M.gguf",
  },
};

const DEFAULT_SETTINGS = {
  mode: "builtin",
  builtinModel: "qwen25-0.5b",
  apiBase: "https://generativelanguage.googleapis.com/v1beta/openai",
  model: "gemini-2.5-flash",
  apiKey: "",
  companionUrl: "",
  tts: false,
};

function loadSettings() {
  try {
    const raw = localStorage.getItem("kpedenu_mobile_settings") || localStorage.getItem("openskill_mobile_settings") || "{}";
    const parsed = { ...DEFAULT_SETTINGS, ...(JSON.parse(raw)) };
    // Auto-upgrade users from earlier v1.0.2 installs who had no API key saved
    if (parsed.mode === "standalone" && !String(parsed.apiKey || "").trim()) {
      parsed.mode = "builtin";
    }
    if (!BUILTIN_MODELS[parsed.builtinModel]) {
      parsed.builtinModel = DEFAULT_SETTINGS.builtinModel;
    }
    return parsed;
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

function saveSettings(s) {
  localStorage.setItem("kpedenu_mobile_settings", JSON.stringify(s));
}

function loadHistory() {
  try {
    const raw = localStorage.getItem("kpedenu_mobile_history") || localStorage.getItem("openskill_mobile_history") || "[]";
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr.slice(-40) : [];
  } catch {
    return [];
  }
}

function saveHistory(arr) {
  localStorage.setItem("kpedenu_mobile_history", JSON.stringify(arr.slice(-40)));
}

let settings = loadSettings();
let history = loadHistory();
let recognition = null;
let wllamaInstance = null;
let loadedBuiltinModelId = "";
let brainLoadPromise = null;
let isGenerating = false;

const chatEl = document.getElementById("chat");
const agentSelect = document.getElementById("agentSelect");
const modePill = document.getElementById("modePill");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("sendBtn");
const micBtn = document.getElementById("micBtn");
const draftsBtn = document.getElementById("draftsBtn");
const clearBtn = document.getElementById("clearBtn");
const settingsBtn = document.getElementById("settingsBtn");
const settingsModal = document.getElementById("settingsModal");
const closeSettingsBtn = document.getElementById("closeSettingsBtn");
const modeSelect = document.getElementById("modeSelect");
const builtinFields = document.getElementById("builtinFields");
const builtinModelSelect = document.getElementById("builtinModelSelect");
const preloadBrainBtn = document.getElementById("preloadBrainBtn");
const clearBrainCacheBtn = document.getElementById("clearBrainCacheBtn");
const brainProgressWrap = document.getElementById("brainProgressWrap");
const brainProgressLabel = document.getElementById("brainProgressLabel");
const brainProgressPct = document.getElementById("brainProgressPct");
const brainProgressFill = document.getElementById("brainProgressFill");
const standaloneFields = document.getElementById("standaloneFields");
const companionFields = document.getElementById("companionFields");
const apiBaseInput = document.getElementById("apiBaseInput");
const modelInput = document.getElementById("modelInput");
const apiKeyInput = document.getElementById("apiKeyInput");
const companionUrlInput = document.getElementById("companionUrlInput");
const ttsToggle = document.getElementById("ttsToggle");
const saveSettingsBtn = document.getElementById("saveSettingsBtn");

function populateAgents() {
  agentSelect.innerHTML = "";
  for (const ag of SPECIALISTS) {
    const opt = document.createElement("option");
    opt.value = ag.id;
    opt.textContent = ag.name;
    agentSelect.appendChild(opt);
  }
}

function addBubble(role, text, persist = false) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text;
  chatEl.appendChild(div);
  chatEl.scrollTop = chatEl.scrollHeight;
  if (persist && (role === "user" || role === "assistant")) {
    history.push({ role, content: text });
    saveHistory(history);
  }
}

function speakText(text) {
  if (!settings.tts || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(String(text || "").slice(0, 600));
    u.lang = "en-US";
    window.speechSynthesis.speak(u);
  } catch {}
}

function parseCompanion(rawUrl) {
  const parsed = new URL(rawUrl);
  const token = parsed.searchParams.get("token") || "";
  return { origin: parsed.origin, token };
}

function syncModeUI() {
  const m = modeSelect.value;
  if (builtinFields) builtinFields.classList.toggle("hidden", m !== "builtin");
  standaloneFields.classList.toggle("hidden", m !== "standalone");
  companionFields.classList.toggle("hidden", m !== "companion");
}

function refreshHeader() {
  if (settings.mode === "companion") {
    modePill.textContent = "Companion";
  } else if (settings.mode === "standalone") {
    modePill.textContent = "Cloud API";
  } else {
    modePill.textContent = loadedBuiltinModelId ? "Built-In AI ✓" : "Built-In AI";
  }
}

function setBrainProgress(visible, label = "", pct = 0) {
  if (!brainProgressWrap) return;
  brainProgressWrap.classList.toggle("hidden", !visible);
  if (brainProgressLabel && label) brainProgressLabel.textContent = label;
  const clamped = Math.max(0, Math.min(100, Math.round(pct)));
  if (brainProgressPct) brainProgressPct.textContent = `${clamped}%`;
  if (brainProgressFill) brainProgressFill.style.width = `${clamped}%`;
}

function getSelectedBuiltinModel() {
  return BUILTIN_MODELS[settings.builtinModel] || BUILTIN_MODELS["qwen25-0.5b"];
}

async function ensureBuiltinBrain() {
  const modelCfg = getSelectedBuiltinModel();
  if (wllamaInstance && wllamaInstance.isModelLoaded() && loadedBuiltinModelId === modelCfg.id) {
    return wllamaInstance;
  }
  if (brainLoadPromise) return brainLoadPromise;

  brainLoadPromise = (async () => {
    try {
      setBrainProgress(true, `Starting ${modelCfg.name}...`, 2);
      const mod = await import("./vendor/wllama/index.min.js");
      const WllamaCtor = mod.Wllama;
      const logger = mod.LoggerWithoutDebug || console;
      if (wllamaInstance) {
        try { await wllamaInstance.exit(); } catch {}
        wllamaInstance = null;
        loadedBuiltinModelId = "";
      }
      const wasmUrl = new URL("./vendor/wllama/wllama.wasm", window.location.href).href;
      const instance = new WllamaCtor(
        { default: wasmUrl },
        { allowOffline: true, suppressNativeLog: true, logger }
      );
      if (typeof instance.setCompat === "function") {
        instance.setCompat("default");
      }

      await instance.loadModelFromUrl(modelCfg.url, {
        useCache: true,
        n_ctx: 2048,
        n_batch: 128,
        n_gpu_layers: 0,
        progressCallback: ({ loaded, total }) => {
          if (total > 0) {
            const pct = (loaded / total) * 100;
            const mbDone = (loaded / (1024 * 1024)).toFixed(0);
            const mbTotal = (total / (1024 * 1024)).toFixed(0);
            setBrainProgress(
              true,
              pct >= 99
                ? `Loading ${modelCfg.name} into memory...`
                : `Downloading ${modelCfg.name} (${mbDone}/${mbTotal} MB — 1-time only)`,
              pct
            );
          }
        },
      });

      wllamaInstance = instance;
      loadedBuiltinModelId = modelCfg.id;
      refreshHeader();
      setBrainProgress(false);
      return wllamaInstance;
    } catch (err) {
      setBrainProgress(false);
      throw err;
    } finally {
      brainLoadPromise = null;
    }
  })();

  return brainLoadPromise;
}

async function callBuiltin(text, agentId, onStreamText) {
  const brain = await ensureBuiltinBrain();
  const spec = SPECIALISTS.find((a) => a.id === agentId) || SPECIALISTS[0];
  const msgs = [
    {
      role: "system",
      content: `You are Kpedenu AI — ${spec.name}. ${spec.role} Give clear, helpful, concise answers. Never invent fake phone numbers or fake statistics.`,
    },
    ...history.slice(-7),
  ];

  const stream = await brain.createChatCompletion({
    messages: msgs,
    max_tokens: 384,
    temperature: 0.5,
    top_p: 0.9,
    stream: true,
  });

  let fullText = "";
  for await (const chunk of stream) {
    const delta = chunk && chunk.choices && chunk.choices[0] && chunk.choices[0].delta && chunk.choices[0].delta.content;
    if (delta) {
      fullText += delta;
      if (typeof onStreamText === "function") onStreamText(fullText);
    }
  }
  return fullText.trim();
}

function renderInitial() {
  chatEl.innerHTML = "";
  if (history.length) {
    for (const m of history) addBubble(m.role, m.content, false);
  } else if (settings.mode === "builtin") {
    const m = getSelectedBuiltinModel();
    addBubble(
      "system",
      `Kpedenu AI v${VERSION} ready (${SPECIALISTS.length} specialists · No API Key Needed). Just type your message! First chat downloads ${m.name} (${m.sizeLabel}) once and saves it on your phone for offline use.`
    );
  } else {
    addBubble(
      "system",
      `Kpedenu AI v${VERSION} ready (${SPECIALISTS.length} specialists). Open Settings anytime to switch between Built-In On-Device AI, Cloud API, or Laptop Companion.`
    );
  }
}

async function callCompanion(text, agentId) {
  const { origin, token } = parseCompanion(settings.companionUrl);
  const res = await fetch(`${origin}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Kpedenu-Token": token },
    body: JSON.stringify({ agent_id: agentId, text }),
  });
  const data = await res.json();
  if (!data.ok) throw new Error(data.error || "Companion request failed");
  return data.reply || "";
}

async function callStandalone(text, agentId) {
  if (!settings.apiKey) {
    throw new Error("Add a free Gemini (or OpenAI-compatible) API key in Settings first, or switch to Laptop Companion mode.");
  }
  const spec = SPECIALISTS.find((a) => a.id === agentId) || SPECIALISTS[0];
  const base = (settings.apiBase || DEFAULT_SETTINGS.apiBase).replace(/\/+$/, "");
  const msgs = [
    {
      role: "system",
      content: `You are Kpedenu AI — ${spec.name}. ${spec.role} Be concise, warm, accurate, and never fabricate real contact details or statistics.`,
    },
    ...history.slice(-11),
  ];
  const res = await fetch(`${base}/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${settings.apiKey}`,
    },
    body: JSON.stringify({
      model: settings.model || DEFAULT_SETTINGS.model,
      messages: msgs,
      temperature: 0.4,
    }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error((data.error && data.error.message) || `HTTP ${res.status}`);
  return (data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content) || "";
}

async function handleSend() {
  if (isGenerating) return;
  const text = inputEl.value.trim();
  if (!text) return;
  isGenerating = true;
  sendBtn.disabled = true;
  inputEl.value = "";
  addBubble("user", text, true);
  const wait = document.createElement("div");
  wait.className = "msg system";
  wait.textContent =
    settings.mode === "builtin" && !loadedBuiltinModelId
      ? "Downloading & loading Built-In AI (one-time setup)..."
      : "Thinking...";
  chatEl.appendChild(wait);
  chatEl.scrollTop = chatEl.scrollHeight;
  let streamBubble = null;
  try {
    let reply = "";
    if (settings.mode === "companion") {
      reply = await callCompanion(text, agentSelect.value);
    } else if (settings.mode === "standalone") {
      reply = await callStandalone(text, agentSelect.value);
    } else {
      reply = await callBuiltin(text, agentSelect.value, (partial) => {
        if (!streamBubble) {
          wait.remove();
          streamBubble = document.createElement("div");
          streamBubble.className = "msg assistant";
          chatEl.appendChild(streamBubble);
        }
        streamBubble.textContent = partial;
        chatEl.scrollTop = chatEl.scrollHeight;
      });
    }
    if (!streamBubble) {
      wait.remove();
      addBubble("assistant", reply || "(no response)", true);
    } else {
      streamBubble.textContent = reply || "(no response)";
      history.push({ role: "assistant", content: reply || "(no response)" });
      saveHistory(history);
    }
    speakText(reply);
  } catch (err) {
    if (!streamBubble) wait.remove();
    const rawMsg = String((err && err.message) || err || "Unknown error");
    const friendly =
      settings.mode === "builtin" && /memory|oom|abort|wasm/i.test(rawMsg)
        ? `Built-In AI hit a phone memory limit (${rawMsg}). Open Settings and switch to "Kpedenu Lite (SmolLM2-360M)" for lower-RAM phones.`
        : `Error: ${rawMsg}`;
    addBubble("system", friendly);
  } finally {
    isGenerating = false;
    sendBtn.disabled = false;
  }
}

sendBtn.addEventListener("click", handleSend);
inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
});

draftsBtn.addEventListener("click", async () => {
  if (settings.mode === "companion" && settings.companionUrl) {
    try {
      const { origin, token } = parseCompanion(settings.companionUrl);
      const res = await fetch(`${origin}/api/meta`, { headers: { "X-Kpedenu-Token": token } });
      const data = await res.json();
      const drafts = data.drafts || [];
      if (!drafts.length) return addBubble("system", "No pending drafts on your laptop.");
      const summary = drafts.map((d) => `• [${d.channel}] ${d.subject || "Untitled"} → ${d.recipient || "N/A"}`).join("\n");
      addBubble("assistant", `Pending Laptop Drafts (${drafts.length}):\n${summary}`);
    } catch (e) {
      addBubble("system", `Could not fetch laptop drafts: ${e.message || e}`);
    }
  } else {
    addBubble("system", "Connect Laptop Companion mode in Settings to sync live Duet Drafts & Briefings.");
  }
});

clearBtn.addEventListener("click", () => {
  history = [];
  saveHistory(history);
  renderInitial();
});

settingsBtn.addEventListener("click", () => {
  modeSelect.value = settings.mode;
  if (builtinModelSelect) builtinModelSelect.value = settings.builtinModel || DEFAULT_SETTINGS.builtinModel;
  apiBaseInput.value = settings.apiBase;
  modelInput.value = settings.model;
  apiKeyInput.value = settings.apiKey;
  companionUrlInput.value = settings.companionUrl;
  ttsToggle.checked = Boolean(settings.tts);
  syncModeUI();
  settingsModal.classList.remove("hidden");
});
closeSettingsBtn.addEventListener("click", () => settingsModal.classList.add("hidden"));
modeSelect.addEventListener("change", syncModeUI);
saveSettingsBtn.addEventListener("click", async () => {
  const nextBuiltin = (builtinModelSelect && builtinModelSelect.value) || DEFAULT_SETTINGS.builtinModel;
  const changedBuiltin = nextBuiltin !== settings.builtinModel;
  settings = {
    mode: modeSelect.value,
    builtinModel: nextBuiltin,
    apiBase: apiBaseInput.value.trim() || DEFAULT_SETTINGS.apiBase,
    model: modelInput.value.trim() || DEFAULT_SETTINGS.model,
    apiKey: apiKeyInput.value.trim(),
    companionUrl: companionUrlInput.value.trim(),
    tts: ttsToggle.checked,
  };
  saveSettings(settings);
  if (changedBuiltin && wllamaInstance) {
    try { await wllamaInstance.exit(); } catch {}
    wllamaInstance = null;
    loadedBuiltinModelId = "";
  }
  refreshHeader();
  settingsModal.classList.add("hidden");
  addBubble(
    "system",
    settings.mode === "builtin"
      ? `Saved — using ${getSelectedBuiltinModel().name} (no API key needed).`
      : `Saved settings — mode: ${settings.mode}.`
  );
});

if (preloadBrainBtn) {
  preloadBrainBtn.addEventListener("click", async () => {
    settings.mode = "builtin";
    if (builtinModelSelect) settings.builtinModel = builtinModelSelect.value;
    saveSettings(settings);
    refreshHeader();
    settingsModal.classList.add("hidden");
    try {
      await ensureBuiltinBrain();
      addBubble("system", `${getSelectedBuiltinModel().name} is downloaded and ready! You can now chat completely offline.`);
    } catch (err) {
      addBubble("system", `Could not download Built-In AI: ${(err && err.message) || err}`);
    }
  });
}

if (clearBrainCacheBtn) {
  clearBrainCacheBtn.addEventListener("click", async () => {
    try {
      if (wllamaInstance) {
        await wllamaInstance.cacheManager.clear();
        await wllamaInstance.exit();
        wllamaInstance = null;
        loadedBuiltinModelId = "";
      } else {
        const mod = await import("./vendor/wllama/index.min.js");
        const tmp = new mod.Wllama(
          { default: new URL("./vendor/wllama/wllama.wasm", window.location.href).href },
          { allowOffline: true }
        );
        await tmp.cacheManager.clear();
      }
      refreshHeader();
      settingsModal.classList.add("hidden");
      addBubble("system", "Cleared cached on-device models from phone storage.");
    } catch (err) {
      addBubble("system", `Could not clear model cache: ${(err && err.message) || err}`);
    }
  });
}

micBtn.addEventListener("click", () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    addBubble("system", "Voice dictation not supported in this WebView — type or use Telegram voice notes.");
    return;
  }
  if (recognition) {
    recognition.stop();
    recognition = null;
    micBtn.textContent = "Mic";
    micBtn.classList.remove("rec");
    return;
  }
  recognition = new SR();
  recognition.lang = "en-US"; // English only
  recognition.interimResults = false;
  recognition.onresult = (e) => {
    const transcript = (e.results[0] && e.results[0][0] && e.results[0][0].transcript) || "";
    if (transcript) {
      inputEl.value = transcript;
      handleSend();
    }
  };
  recognition.onend = () => {
    recognition = null;
    micBtn.textContent = "Mic";
    micBtn.classList.remove("rec");
  };
  micBtn.textContent = "Stop";
  micBtn.classList.add("rec");
  recognition.start();
});

populateAgents();
refreshHeader();
renderInitial();

// 1-Tap Android / Mobile PWA Install Prompt
(function setupInstallPrompt() {
  const banner = document.getElementById("installBanner");
  const installBtn = document.getElementById("installAppBtn");
  const dismissBtn = document.getElementById("dismissInstallBtn");
  const hintEl = document.getElementById("installBannerHint");
  if (!banner || !installBtn) return;

  const isStandalone =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true ||
    Boolean(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
  if (isStandalone) return;

  let deferredPrompt = null;
  const dismissed = localStorage.getItem("kpedenu_install_dismissed") === "1";
  const ua = String(navigator.userAgent || "").toLowerCase();
  const isMobile = /android|iphone|ipad|ipod/i.test(ua);

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredPrompt = e;
    if (!dismissed) banner.classList.remove("hidden");
  });

  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    banner.classList.add("hidden");
    addBubble("system", "Kpedenu AI installed! You can now open it anytime from your Home Screen.");
  });

  // On mobile browsers where beforeinstallprompt doesn't fire (iOS Safari, Samsung Internet, Firefox),
  // still show the helpful 1-line install banner unless dismissed.
  if (isMobile && !dismissed) {
    setTimeout(() => {
      if (!deferredPrompt && !isStandalone) {
        if (/iphone|ipad|ipod/i.test(ua) && hintEl) {
          hintEl.textContent = "Tap Share (↑) then 'Add to Home Screen' for the full app.";
        }
        banner.classList.remove("hidden");
      }
    }, 1200);
  }

  installBtn.addEventListener("click", async () => {
    if (deferredPrompt) {
      deferredPrompt.prompt();
      try {
        const choice = await deferredPrompt.userChoice;
        if (choice && choice.outcome === "accepted") {
          banner.classList.add("hidden");
        }
      } catch {}
      deferredPrompt = null;
    } else if (/iphone|ipad|ipod/i.test(ua)) {
      addBubble("system", "To install on iPhone/iPad: tap the Safari Share button (↑), then tap 'Add to Home Screen'.");
    } else {
      addBubble("system", "To install on Android: tap Chrome's menu (⋮) in the top right, then tap 'Install app' or 'Add to Home screen'.");
    }
  });

  if (dismissBtn) {
    dismissBtn.addEventListener("click", () => {
      banner.classList.add("hidden");
      try { localStorage.setItem("kpedenu_install_dismissed", "1"); } catch {}
    });
  }
})();

// Quietly check GitHub Releases for newer Android APK updates when running inside native Capacitor APK
(function checkAndroidApkUpdate() {
  const isNative = Boolean(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
  if (!isNative) return;
  const cmpVer = (a, b) => {
    const pa = String(a || "").replace(/^v/i, "").split(".").map((n) => parseInt(n, 10) || 0);
    const pb = String(b || "").replace(/^v/i, "").split(".").map((n) => parseInt(n, 10) || 0);
    for (let i = 0; i < 3; i++) {
      if ((pa[i] || 0) !== (pb[i] || 0)) return (pa[i] || 0) > (pb[i] || 0) ? 1 : -1;
    }
    return 0;
  };
  fetch("https://api.github.com/repos/immanuelpromise18-oss/kpedenu-ai/releases/latest", {
    headers: { Accept: "application/vnd.github+json" },
  })
    .then((r) => (r.ok ? r.json() : null))
    .then((rel) => {
      if (!rel || !rel.tag_name || cmpVer(rel.tag_name, VERSION) <= 0) return;
      const apk = (rel.assets || []).find((a) => String((a && a.name) || "").toLowerCase().endsWith(".apk"));
      if (!apk || !apk.browser_download_url) return;
      const pill = document.createElement("a");
      pill.href = apk.browser_download_url;
      pill.target = "_blank";
      pill.rel = "noopener noreferrer";
      pill.textContent = `Update ${rel.tag_name} ready — tap to download APK`;
      pill.style.cssText =
        "position:fixed;bottom:76px;left:50%;transform:translateX(-50%);z-index:99;padding:8px 14px;border-radius:999px;border:1px solid rgba(245,158,11,.55);background:#0f131f;color:#fde68a;font-size:12px;font-weight:600;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.5);";
      document.body.appendChild(pill);
    })
    .catch(() => {});
})();

// Register offline-first Service Worker & non-interrupting update notification
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").catch(() => {});
  navigator.serviceWorker.getRegistration().then((reg) => {
    if (!reg) return;
    reg.addEventListener("updatefound", () => {
      const worker = reg.installing;
      if (!worker) return;
      worker.addEventListener("statechange", () => {
        if (worker.state === "installed" && navigator.serviceWorker.controller) {
          const toast = document.createElement("button");
          toast.type = "button";
          toast.className = "update-toast";
          toast.textContent = "New version ready — tap to refresh when free";
          toast.style.cssText =
            "position:fixed;bottom:76px;left:50%;transform:translateX(-50%);z-index:99;padding:8px 14px;border-radius:999px;border:1px solid rgba(99,102,241,.45);background:#0f172a;color:#e2e8f0;font-size:12px;box-shadow:0 8px 24px rgba(0,0,0,.45);cursor:pointer;";
          toast.addEventListener("click", () => window.location.reload());
          document.body.appendChild(toast);
        }
      });
    });
  }).catch(() => {});
}
