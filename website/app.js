const SPECIALISTS = [
  { id: "default", name: "Kpedenu AI", category: "Leadership", role: "General offline-first AI partner with core files, memory, queue, and skill tools.", prompt: "Help me organize this project folder and pick the best specialist for our launch." },
  { id: "team-lead", name: "Team Lead (Coordinator)", category: "Leadership", role: "Decomposes complex goals into live checklists, delegates subtasks, and delivers one cohesive output.", prompt: "Break our v1.0.2 desktop and Android launch into a checklist and delegate QA reviews." },
  { id: "planner", name: "Master Planner", category: "Leadership", role: "Strategic project planner: milestones, roadmaps, risk matrices, and daily schedules.", prompt: "Create a realistic 30-day execution roadmap with weekly milestones and risks." },
  { id: "business-planner", name: "Business Planner", category: "Leadership", role: "Business plans, 3-tier offers, pricing, launch checklists, and 30/60/90-day plans.", prompt: "Design a 3-tier pricing structure for our School Management System in Ghana." },
  { id: "product-manager", name: "Product Manager", category: "Leadership", role: "PRDs, user stories, RICE/MoSCoW prioritization, roadmaps, and product KPIs.", prompt: "Prioritize QR Phone Pairing, Kpedenu-1.7B, and Custom Themes using RICE." },
  { id: "recommendation-advisor", name: "Recommendation Advisor", category: "Leadership", role: "Compares tools, architectures, and vendors objectively with one decisive #1 pick.", prompt: "Compare Qwen3-1.7B vs Qwen3-4B for our offline-first app and pick one." },

  { id: "contact-researcher", name: "Contact Finder", category: "Growth & Leads", role: "Researches verified publicly listed business contacts without ever fabricating numbers.", prompt: "Find real public contact listings for private schools in Accra without a website." },
  { id: "client-finder", name: "Client Finder & Prospector", category: "Growth & Leads", role: "ICP research, offer positioning, lead lists, and personalized outreach drafts.", prompt: "Build an ICP profile and draft 3 respectful outreach messages in Drafts Inbox." },
  { id: "social-media-marketer", name: "Social Media Marketer", category: "Growth & Leads", role: "Organic growth hooks, YouTube/TikTok/Reels scripts, SEO titles, and audience funnels.", prompt: "Write 5 scroll-stopping hooks for a 45-second demo of Kpedenu AI." },
  { id: "content-planner", name: "Content & Campaign Planner", category: "Growth & Leads", role: "Multi-week publishing calendars, batching schedules, and cross-channel campaigns.", prompt: "Build a 4-week YouTube + Shorts batching calendar for our product launch." },
  { id: "seo-geo-specialist", name: "SEO & GEO Specialist", category: "Growth & Leads", role: "Traditional SEO plus Generative Engine Optimization (GEO) for AI search visibility.", prompt: "Audit our website for Google SEO and AI search citations (GEO)." },

  { id: "software-engineer", name: "Full-Stack Software Engineer", category: "Engineering & Data", role: "Production Python, TypeScript, Electron, web/Android builds, debugging, and tests.", prompt: "Add a clean unit test suite for our offline auto-updater module." },
  { id: "code-reviewer", name: "Code & Document Reviewer", category: "Engineering & Data", role: "Read-only QA specialist: catches bugs, security gaps, edge cases, and regressions.", prompt: "Review this pull request read-only and rank any risks by severity." },
  { id: "data-analyst", name: "Data Analyst", category: "Engineering & Data", role: "Cleans CSV/Excel/JSON data, computes real statistics, and builds HTML dashboards.", prompt: "Profile sales_q4.csv, find top-performing regions, and generate an HTML dashboard." },
  { id: "research-analyst", name: "Deep Research Analyst", category: "Engineering & Data", role: "Fact-checked research briefs, competitor comparisons, and cited executive reports.", prompt: "Write an executive comparison of local-first AI agent frameworks." },

  { id: "music-producer", name: "Music Producer (DAW)", category: "Creative & Media", role: "Builds multi-track .mid arrangements (Reggae, Highlife, Worship) and drives real DAWs.", prompt: "Create a 78 BPM Roots Reggae MIDI groove and open it live in FL Studio." },
  { id: "video-editor", name: "Video Editor & Producer", category: "Creative & Media", role: "Broadcast pacing, zero-cutoff scripting, ffmpeg editing, and -14 LUFS mastering.", prompt: "Trim dead pauses and master this video voiceover to -14 LUFS." },
  { id: "brand-designer", name: "Brand & Visual Designer", category: "Creative & Media", role: "Thumbnails, posters, brand kits, UI mockups, and polished visual systems.", prompt: "Create a dark obsidian brand palette and hero layout for our AI app." },
  { id: "video-learner", name: "YouTube & Video Learner", category: "Creative & Media", role: "Turns video transcripts into structured reports, notes, and actionable checklists.", prompt: "Extract the top 10 actionable steps from this tutorial transcript." },

  { id: "sourcing-expert", name: "Product Sourcing Expert", category: "Commerce & Ops", role: "B2B sourcing & supplier vetting: MOQs, certifications, OEM options, and RFQ drafts.", prompt: "Build a 5-point vetting checklist and RFQ draft for a hardware supplier." },
  { id: "ecommerce-expert", name: "E-Commerce Expert", category: "Commerce & Ops", role: "Marketplace product validation, listing optimization, and unit margin audits.", prompt: "Audit our product page conversion levers and bundle pricing ideas." },
  { id: "shopify-dropshipper", name: "Shopify & Store Builder", category: "Commerce & Ops", role: "Niche validation, storefront structure, upsells, and launch checklists.", prompt: "Design a lean 5-section single-product Shopify homepage wireframe." },
  { id: "deal-negotiator", name: "Deal Negotiation Expert", category: "Commerce & Ops", role: "BATNA strategy, MOQ/price counteroffer ladders, and Incoterms comparisons.", prompt: "Draft a 3-round counteroffer ladder for a $18/unit MOQ 500 quote." },
  { id: "financial-expert", name: "Financial Expert", category: "Commerce & Ops", role: "Unit economics, break-even models, cash-flow forecasts, and risk scenarios.", prompt: "Calculate monthly break-even for a $30/mo SaaS with $120/mo hosting." },
  { id: "hr-operations", name: "HR & Operations Assistant", category: "Commerce & Ops", role: "Job descriptions, interview scorecards, SOPs, and onboarding checklists.", prompt: "Create a Day 1-7 onboarding checklist for a new SaaS sales rep." },

  { id: "legal-counsel", name: "Legal Team — Contracts", category: "Legal & Security", role: "Reviews contracts, NDAs, and agreements, flagging risky clauses for counsel review.", prompt: "Flag risky liability and IP clauses in this client services contract." },
  { id: "compliance-officer", name: "Legal Team — Compliance", category: "Legal & Security", role: "Audits privacy/data rules, open-source licenses (Apache-2.0), and IP attribution.", prompt: "Check Apache-2.0 redistribution requirements for bundling Qwen3-1.7B." },
  { id: "security-expert", name: "Cybersecurity Expert", category: "Legal & Security", role: "Defensive threat modeling, secret-leak checks, hardening, and safe architecture audits.", prompt: "Audit our API gateway auth headers, CORS rules, and secret masking." },
];

// Mobile navigation toggle
const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");
if (menuToggle && navLinks) {
  menuToggle.addEventListener("click", () => {
    const open = navLinks.classList.toggle("open");
    menuToggle.setAttribute("aria-expanded", String(open));
  });
  navLinks.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => navLinks.classList.remove("open"));
  });
}

// Interactive 4-tab Studio Preview
document.querySelectorAll(".studio-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    const target = tab.dataset.preview;
    document.querySelectorAll(".studio-tab").forEach((t) => {
      const active = t === tab;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".preview-pane").forEach((pane) => {
      pane.classList.toggle("active", pane.id === `pane-${target}`);
    });
  });
});

// Smart OS detection for primary CTA & download highlight
function detectOS() {
  const ua = (navigator.userAgent || "").toLowerCase();
  if (ua.includes("android")) return { key: "android", label: "Download Android .apk (Free)" };
  if (/iphone|ipad|ipod/.test(ua)) return { key: "ios", label: "Open iPhone / iPad Web App" };
  if (ua.includes("win")) return { key: "windows", label: "Download for Windows (.exe)" };
  if (ua.includes("mac")) return { key: "mac", label: "Download for macOS (.dmg)" };
  if (ua.includes("linux")) return { key: "linux", label: "Download for Linux (.AppImage)" };
  return { key: "", label: "Download v1.0.2 Free" };
}
const detected = detectOS();
const smartBtn = document.getElementById("smartDownloadBtn");
if (smartBtn) smartBtn.textContent = detected.label;
if (detected.key) {
  const cardKey = detected.key === "ios" ? "android" : detected.key;
  const card = document.querySelector(`.dl-card[data-os="${cardKey}"]`);
  if (card) card.classList.add("detected");
}

// Interactive 28 Specialists Explorer
const grid = document.getElementById("specialistsGrid");
const searchInput = document.getElementById("specialistSearch");
const promptPreviewBar = document.getElementById("promptPreviewBar");
const promptSpecName = document.getElementById("promptSpecName");
const promptSpecText = document.getElementById("promptSpecText");
const copyPromptBtn = document.getElementById("copyPromptBtn");

let activeCategory = "All";
let currentPromptText = "";

function renderSpecialists() {
  if (!grid) return;
  const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
  const filtered = SPECIALISTS.filter((s) => {
    const matchesCat = activeCategory === "All" || s.category === activeCategory;
    const matchesQuery =
      !q ||
      s.name.toLowerCase().includes(q) ||
      s.id.toLowerCase().includes(q) ||
      s.category.toLowerCase().includes(q) ||
      s.role.toLowerCase().includes(q);
    return matchesCat && matchesQuery;
  });

  grid.innerHTML = "";
  if (filtered.length === 0) {
    const empty = document.createElement("p");
    empty.style.cssText = "grid-column:1/-1;text-align:center;color:#94a3b8;padding:24px;";
    empty.textContent = "No specialists matched your search.";
    grid.appendChild(empty);
    return;
  }

  for (const spec of filtered) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "spec-card";
    card.innerHTML = `
      <span class="spec-cat">${spec.category}</span>
      <h3>${spec.name}</h3>
      <p>${spec.role}</p>
      <span class="spec-id">${spec.id}</span>
    `;
    card.addEventListener("click", () => {
      currentPromptText = spec.prompt;
      if (promptSpecName) promptSpecName.textContent = `Sample Prompt · ${spec.name} (${spec.id})`;
      if (promptSpecText) promptSpecText.textContent = spec.prompt;
      if (promptPreviewBar) promptPreviewBar.classList.remove("hidden");
    });
    grid.appendChild(card);
  }
}

document.querySelectorAll(".filter-pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    activeCategory = pill.dataset.cat || "All";
    document.querySelectorAll(".filter-pill").forEach((p) => p.classList.toggle("active", p === pill));
    if (androidInstantInstallBtn) {
  androidInstantInstallBtn.href = resolveMobilePwaHref();
}

renderSpecialists();
  });
});

if (searchInput) searchInput.addEventListener("input", renderSpecialists);

function copyText(text, btn) {
  if (!text) return;
  const flash = () => {
    if (!btn) return;
    const orig = btn.dataset.origLabel || btn.textContent;
    btn.dataset.origLabel = orig;
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = orig; }, 1400);
  };
  const fallbackCopy = () => {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0;";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      flash();
    } catch {}
    document.body.removeChild(ta);
  };
  if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
    navigator.clipboard.writeText(text).then(flash).catch(fallbackCopy);
  } else {
    fallbackCopy();
  }
}

document.querySelectorAll(".copy-btn[data-copy]").forEach((btn) => {
  btn.addEventListener("click", () => copyText(btn.dataset.copy, btn));
});
if (copyPromptBtn) {
  copyPromptBtn.addEventListener("click", () => copyText(currentPromptText, copyPromptBtn));
}

// Interactive Studio Preview: jump from mini specialist cards to full explorer
document.querySelectorAll(".mini-spec[data-spec-id]").forEach((mini) => {
  mini.addEventListener("click", () => {
    const specId = mini.dataset.specId;
    const spec = SPECIALISTS.find((s) => s.id === specId);
    if (!spec) return;
    activeCategory = "All";
    if (searchInput) searchInput.value = "";
    document.querySelectorAll(".filter-pill").forEach((p) => p.classList.toggle("active", p.dataset.cat === "All"));
    if (androidInstantInstallBtn) {
  androidInstantInstallBtn.href = resolveMobilePwaHref();
}

renderSpecialists();
    currentPromptText = spec.prompt;
    if (promptSpecName) promptSpecName.textContent = `Sample Prompt · ${spec.name} (${spec.id})`;
    if (promptSpecText) promptSpecText.textContent = spec.prompt;
    if (promptPreviewBar) promptPreviewBar.classList.remove("hidden");
    const target = document.getElementById("specialists");
    if (target) target.scrollIntoView({ behavior: "smooth" });
  });
});

// Interactive Studio Preview: Phone Remote Allow / Deny buttons
const previewAllowBtn = document.getElementById("previewAllowBtn");
const previewDenyBtn = document.getElementById("previewDenyBtn");
const phoneApprovalStatus = document.getElementById("phoneApprovalStatus");
if (previewAllowBtn && phoneApprovalStatus) {
  previewAllowBtn.addEventListener("click", () => {
    phoneApprovalStatus.textContent = "Approved — Draft #014 queued safely!";
    phoneApprovalStatus.className = "preview-feedback ok";
  });
}
if (previewDenyBtn && phoneApprovalStatus) {
  previewDenyBtn.addEventListener("click", () => {
    phoneApprovalStatus.textContent = "Denied — Draft #014 cancelled without sending.";
    phoneApprovalStatus.className = "preview-feedback warn";
  });
}

// Interactive Studio Preview: Duet Hub checklist toggle & draft click
const duetPreviewStatus = document.getElementById("duetPreviewStatus");
document.querySelectorAll(".check-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const li = btn.closest("li");
    if (!li) return;
    const nowDone = li.classList.toggle("done");
    if (nowDone) li.classList.remove("doing");
    if (duetPreviewStatus) {
      duetPreviewStatus.textContent = `${nowDone ? "Completed" : "Reopened"}: ${btn.textContent}`;
      duetPreviewStatus.className = `preview-feedback ${nowDone ? "ok" : ""}`.trim();
    }
  });
});
document.querySelectorAll(".draft-item[data-draft]").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (duetPreviewStatus) {
      duetPreviewStatus.textContent = `Opened "${btn.dataset.draft}" in Drafts Inbox — awaiting your final edit.`;
      duetPreviewStatus.className = "preview-feedback ok";
    }
  });
});

// Interactive Download Modal + Live GitHub Releases Asset Detection (prevents 404s)
const OS_GUIDES = {
  windows: {
    title: "Windows Install (x64)",
    label: "PowerShell Quick Start (Run from Source)",
    cmd: "git clone https://github.com/immanuelpromise18-oss/kpedenu-ai.git; npm --prefix kpedenu-ai/shell start",
    note: "To build a local Windows .exe installer yourself, run: npm --prefix kpedenu-ai/shell run dist",
  },
  mac: {
    title: "macOS Install (Apple Silicon & Intel)",
    label: "Terminal Quick Start (Run from Source)",
    cmd: "git clone https://github.com/immanuelpromise18-oss/kpedenu-ai.git && npm --prefix kpedenu-ai/shell start",
    note: "To build a local .dmg installer on macOS, run: npm --prefix kpedenu-ai/shell run dist",
  },
  linux: {
    title: "Linux Install (AppImage & .deb)",
    label: "Terminal Quick Start (Run from Source)",
    cmd: "git clone https://github.com/immanuelpromise18-oss/kpedenu-ai.git && npm --prefix kpedenu-ai/shell start",
    note: "Or build a local .AppImage / .deb with: npm --prefix kpedenu-ai/shell run dist",
  },
  android: {
    title: "Android App (.apk)",
    label: "For developers: build APK locally",
    cmd: "npm --prefix kpedenu-ai/mobile install && npx --prefix kpedenu-ai/mobile cap sync android",
    note: "Includes Built-In On-Device AI (Qwen2.5-0.5B / SmolLM2-360M) — just download, install the .apk, and start chatting with no API key.",
  },
  ios: {
    title: "iPhone & iPad Web App",
    label: "iPhone / iPad Safari Tip",
    cmd: "https://immanuelpromise18-oss.github.io/kpedenu-ai/app/",
    note: "Open the Web App in Safari, then tap Share (↑) → Add to Home Screen to install Kpedenu AI on your iPhone with Built-In AI (no API key required).",
  },
};

// Optional free lead-capture endpoint (Formspree, Google Sheets Apps Script, etc.)
// Set `window.KPEDENU_LEAD_ENDPOINT = "https://formspree.io/f/YOUR_FORM_ID"` before app.js,
// or paste the URL directly into the fallback string below.
const LEAD_WEBHOOK_URL = (typeof window !== "undefined" && window.KPEDENU_LEAD_ENDPOINT) || "";
const SUBSCRIBER_STORAGE_KEY = "kpedenu_subscriber_v1";
const LEADS_LOG_KEY = "kpedenu_leads_log_v1";

const downloadModal = document.getElementById("downloadModal");
const downloadModalTitle = document.getElementById("downloadModalTitle");
const downloadModalOsLabel = document.getElementById("downloadModalOsLabel");
const downloadModalCmdLabel = document.getElementById("downloadModalCmdLabel");
const downloadModalCmd = document.getElementById("downloadModalCmd");
const downloadModalNote = document.getElementById("downloadModalNote");
const downloadModalCopyBtn = document.getElementById("downloadModalCopyBtn");
const downloadModalClose = document.getElementById("downloadModalClose");
const downloadModalDoneBtn = document.getElementById("downloadModalDoneBtn");

const leadGateStep = document.getElementById("leadGateStep");
const leadForm = document.getElementById("leadForm");
const leadNameInput = document.getElementById("leadName");
const leadLocationInput = document.getElementById("leadLocation");
const leadEmailInput = document.getElementById("leadEmail");
const leadPhoneInput = document.getElementById("leadPhone");
const leadDeviceModelInput = document.getElementById("leadDeviceModel");
const leadNewsletterInput = document.getElementById("leadNewsletter");
const leadFormError = document.getElementById("leadFormError");
const leadSubmitBtn = document.getElementById("leadSubmitBtn");

const downloadUnlockedStep = document.getElementById("downloadUnlockedStep");
const leadWelcomeBanner = document.getElementById("leadWelcomeBanner");
const editLeadBtn = document.getElementById("editLeadBtn");
const directDownloadWrap = document.getElementById("directDownloadWrap");
const directDownloadLink = document.getElementById("directDownloadLink");
const openMobilePwaWrap = document.getElementById("openMobilePwaWrap");
const openMobilePwaBtn = document.getElementById("openMobilePwaBtn");
const androidEasyGuide = document.getElementById("androidEasyGuide");
const modalCmdBlock = document.getElementById("modalCmdBlock");
const androidInstantInstallBtn = document.getElementById("androidInstantInstallBtn");
const releasePendingNotice = document.getElementById("releasePendingNotice");

const liveAssetUrls = {};
let modalCmdText = "";
let activeOsKey = "linux";
let detectedDeviceCache = null;

function parseDeviceFromUA(ua) {
  const s = String(ua || "");
  if (/android/i.test(s)) {
    const m = s.match(/Android\s+([\d.]+)?;\s*([^;)]+?)\s*(?:Build\/|\))/i);
    const model = m && m[2] && !/^K$/i.test(m[2].trim()) ? m[2].trim() : "Android Device";
    const os = m && m[1] ? `Android ${m[1]}` : "Android";
    const type = /tablet|ipad/i.test(s) || !/mobile/i.test(s) ? "tablet" : "phone";
    return { device_model: model, device_os: os, device_type: type };
  }
  if (/ipad/i.test(s)) {
    const v = s.match(/OS\s+([\d_]+)/i);
    return { device_model: "iPad", device_os: v ? `iPadOS ${v[1].replace(/_/g, ".")}` : "iPadOS", device_type: "tablet" };
  }
  if (/iphone/i.test(s)) {
    const v = s.match(/iPhone OS\s+([\d_]+)/i);
    return { device_model: "iPhone", device_os: v ? `iOS ${v[1].replace(/_/g, ".")}` : "iOS", device_type: "phone" };
  }
  if (/windows/i.test(s)) {
    return { device_model: "Windows PC", device_os: "Windows", device_type: "desktop" };
  }
  if (/macintosh|mac os x/i.test(s)) {
    return { device_model: "Mac", device_os: "macOS", device_type: "desktop" };
  }
  if (/linux/i.test(s)) {
    return { device_model: "Linux PC", device_os: "Linux", device_type: "desktop" };
  }
  return { device_model: "Unknown Device", device_os: "Unknown OS", device_type: "desktop" };
}

async function detectDeviceInfo() {
  if (detectedDeviceCache) return detectedDeviceCache;
  const ua = String(navigator.userAgent || "");
  const info = parseDeviceFromUA(ua);
  try {
    if (navigator.userAgentData && typeof navigator.userAgentData.getHighEntropyValues === "function") {
      const high = await navigator.userAgentData.getHighEntropyValues(["model", "platform", "platformVersion"]);
      if (high && high.model && String(high.model).trim()) {
        info.device_model = String(high.model).trim();
      }
      if (high && high.platform) {
        const ver = high.platformVersion ? ` ${String(high.platformVersion).split(".")[0]}` : "";
        info.device_os = `${high.platform}${ver}`;
      }
    }
  } catch {}
  info.screen_resolution = typeof screen !== "undefined" ? `${screen.width}x${screen.height}` : "";
  try {
    info.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
  } catch {
    info.timezone = "";
  }
  detectedDeviceCache = info;
  return info;
}

function detectOsKey() {
  const ua = String(navigator.userAgent || "").toLowerCase();
  if (ua.includes("android")) return "android";
  if (/iphone|ipad|ipod/.test(ua)) return "ios";
  if (ua.includes("win")) return "windows";
  if (ua.includes("mac")) return "mac";
  return "linux";
}

function getSavedSubscriber() {
  try {
    const raw = localStorage.getItem(SUBSCRIBER_STORAGE_KEY);
    if (!raw) return null;
    const obj = JSON.parse(raw);
    return obj && obj.email && obj.name ? obj : null;
  } catch {
    return null;
  }
}

function saveSubscriber(sub) {
  try {
    localStorage.setItem(SUBSCRIBER_STORAGE_KEY, JSON.stringify(sub));
    const log = JSON.parse(localStorage.getItem(LEADS_LOG_KEY) || "[]");
    if (Array.isArray(log)) {
      log.push(sub);
      localStorage.setItem(LEADS_LOG_KEY, JSON.stringify(log.slice(-50)));
    }
  } catch {}
}

function resolveMobilePwaHref() {
  const host = String(location.hostname || "").toLowerCase();
  if (host.endsWith("github.io")) return "./app/";
  return "../mobile/www/";
}

function setLeadError(msg) {
  if (!leadFormError) return;
  if (!msg) {
    leadFormError.textContent = "";
    leadFormError.classList.add("hidden");
  } else {
    leadFormError.textContent = msg;
    leadFormError.classList.remove("hidden");
  }
}

function showLeadGate(osKey) {
  activeOsKey = OS_GUIDES[osKey] ? osKey : detectOsKey();
  const guide = OS_GUIDES[activeOsKey];
  const existing = getSavedSubscriber();
  if (existing) {
    if (leadNameInput) leadNameInput.value = existing.name || "";
    if (leadLocationInput) leadLocationInput.value = existing.location || "";
    if (leadEmailInput) leadEmailInput.value = existing.email || "";
    if (leadPhoneInput) leadPhoneInput.value = existing.phone || "";
    if (leadDeviceModelInput) leadDeviceModelInput.value = existing.device_model || "";
    if (leadNewsletterInput) leadNewsletterInput.checked = existing.newsletter !== false;
  }
  if (leadDeviceModelInput && !leadDeviceModelInput.value.trim()) {
    detectDeviceInfo().then((info) => {
      if (leadDeviceModelInput && !leadDeviceModelInput.value.trim() && info.device_model) {
        leadDeviceModelInput.value = info.device_model;
      }
    });
  }
  setLeadError("");
  if (downloadModalOsLabel) downloadModalOsLabel.textContent = `Kpedenu AI v1.0.2 · ${guide.title}`;
  if (downloadModalTitle) downloadModalTitle.textContent = "Quick Sign-Up to Download";
  if (leadGateStep) leadGateStep.classList.remove("hidden");
  if (downloadUnlockedStep) downloadUnlockedStep.classList.add("hidden");
  if (downloadModal) downloadModal.classList.remove("hidden");
}

function showUnlockedDownload(osKey, autoTrigger = false) {
  activeOsKey = OS_GUIDES[osKey] ? osKey : detectOsKey();
  const guide = OS_GUIDES[activeOsKey];
  const sub = getSavedSubscriber();
  modalCmdText = guide.cmd;

  const liveUrl = liveAssetUrls[activeOsKey] || "";
  if (downloadModalOsLabel) {
    downloadModalOsLabel.textContent = liveUrl
      ? "Kpedenu AI v1.0.2 · Direct Download Ready"
      : "Kpedenu AI v1.0.2 · Release Pending Push";
  }
  if (downloadModalTitle) downloadModalTitle.textContent = guide.title;
  if (leadWelcomeBanner) {
    const first = sub && sub.name ? sub.name.trim().split(/\s+/)[0] : "";
    leadWelcomeBanner.textContent = first
      ? `Welcome${autoTrigger ? "" : " back"}, ${first}! Your download is unlocked.`
      : "Your download is unlocked.";
  }

  const isAndroid = activeOsKey === "android";
  const isIos = activeOsKey === "ios";
  if (directDownloadWrap && directDownloadLink) {
    if (liveUrl && !isIos) {
      directDownloadLink.href = liveUrl;
      directDownloadLink.textContent = isAndroid ? "Download Android .apk (v1.0.2)" : `Download ${guide.title}`;
      directDownloadLink.className = "btn btn-primary btn-block";
      directDownloadWrap.classList.remove("hidden");
    } else {
      directDownloadWrap.classList.add("hidden");
    }
  }
  if (releasePendingNotice) {
    releasePendingNotice.classList.toggle("hidden", Boolean(liveUrl) || isAndroid || isIos);
  }
  if (openMobilePwaWrap && openMobilePwaBtn) {
    openMobilePwaBtn.href = resolveMobilePwaHref();
    openMobilePwaBtn.textContent = isIos ? "Open iPhone / iPad Web App" : "On iPhone? Open Web App Instead";
    openMobilePwaBtn.className = isIos ? "btn btn-primary btn-block" : "btn btn-secondary btn-block";
    openMobilePwaWrap.classList.toggle("hidden", !isAndroid && !isIos);
  }
  if (androidEasyGuide) {
    androidEasyGuide.classList.toggle("hidden", !isAndroid);
  }
  if (modalCmdBlock) {
    modalCmdBlock.classList.toggle("hidden", isAndroid || isIos);
  }

  if (downloadModalCmdLabel) downloadModalCmdLabel.textContent = guide.label;
  if (downloadModalCmd) downloadModalCmd.textContent = guide.cmd;
  if (downloadModalNote) downloadModalNote.textContent = guide.note;

  if (leadGateStep) leadGateStep.classList.add("hidden");
  if (downloadUnlockedStep) downloadUnlockedStep.classList.remove("hidden");
  if (downloadModal) downloadModal.classList.remove("hidden");

  if (autoTrigger && liveUrl) {
    const a = document.createElement("a");
    a.href = liveUrl;
    a.setAttribute("download", "");
    a.rel = "noopener noreferrer";
    document.body.appendChild(a);
    a.click();
    a.remove();
  }
}

function openDownloadModal(osKey) {
  const targetOs = OS_GUIDES[osKey] ? osKey : detectOsKey();
  if (getSavedSubscriber()) {
    showUnlockedDownload(targetOs, false);
  } else {
    showLeadGate(targetOs);
  }
}

function closeDownloadModal() {
  if (downloadModal) downloadModal.classList.add("hidden");
}

async function submitLeadToWebhook(payload) {
  if (!LEAD_WEBHOOK_URL) return;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 4000);
  try {
    await fetch(LEAD_WEBHOOK_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload),
      signal: ctrl.signal,
    });
  } catch {
    // Do not block the user's download on flaky/offline connections
  } finally {
    clearTimeout(timer);
  }
}

if (leadForm) {
  leadForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = String((leadNameInput && leadNameInput.value) || "").trim();
    const loc = String((leadLocationInput && leadLocationInput.value) || "").trim();
    const email = String((leadEmailInput && leadEmailInput.value) || "").trim();
    const phone = String((leadPhoneInput && leadPhoneInput.value) || "").trim();
    const deviceModel = String((leadDeviceModelInput && leadDeviceModelInput.value) || "").trim();
    const newsletter = Boolean(leadNewsletterInput && leadNewsletterInput.checked);
    const digits = phone.replace(/\D/g, "");

    if (name.length < 2) return setLeadError("Please enter your full name.");
    if (loc.length < 2) return setLeadError("Please enter your city and country.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setLeadError("Please enter a valid email address.");
    if (digits.length < 7) return setLeadError("Please enter a valid phone or WhatsApp number.");
    if (deviceModel.length < 2) return setLeadError("Please enter your device model.");

    setLeadError("");
    const devInfo = await detectDeviceInfo();
    const payload = {
      name,
      location: loc,
      email,
      phone,
      device_model: deviceModel,
      device_os: devInfo.device_os,
      device_type: devInfo.device_type,
      screen_resolution: devInfo.screen_resolution,
      timezone: devInfo.timezone,
      newsletter,
      platform: activeOsKey,
      version: "1.0.2",
      submitted_at: new Date().toISOString(),
    };
    if (leadSubmitBtn) {
      leadSubmitBtn.disabled = true;
      leadSubmitBtn.textContent = "Unlocking download...";
    }
    saveSubscriber(payload);
    await submitLeadToWebhook(payload);
    if (leadSubmitBtn) {
      leadSubmitBtn.disabled = false;
      leadSubmitBtn.textContent = "Unlock & Download Free →";
    }
    showUnlockedDownload(activeOsKey, true);
  });
}

if (editLeadBtn) {
  editLeadBtn.addEventListener("click", () => showLeadGate(activeOsKey));
}

if (downloadModalCopyBtn) {
  downloadModalCopyBtn.addEventListener("click", () => copyText(modalCmdText, downloadModalCopyBtn));
}
if (downloadModalClose) downloadModalClose.addEventListener("click", closeDownloadModal);
if (downloadModalDoneBtn) downloadModalDoneBtn.addEventListener("click", closeDownloadModal);
if (downloadModal) {
  downloadModal.addEventListener("click", (e) => {
    if (e.target === downloadModal) closeDownloadModal();
  });
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && downloadModal && !downloadModal.classList.contains("hidden")) {
    closeDownloadModal();
  }
});

// EVERY download button routes through the registration gate first
document.querySelectorAll("a[data-download-os]").forEach((btn) => {
  btn.addEventListener("click", (e) => {
    e.preventDefault();
    openDownloadModal(btn.dataset.downloadOs);
  });
});

document.querySelectorAll('[data-open-download="smart"]').forEach((btn) => {
  btn.addEventListener("click", (e) => {
    e.preventDefault();
    openDownloadModal(detectOsKey());
  });
});

if (location.hash === "#get-app") {
  openDownloadModal(detectOsKey());
}

function matchAssetUrl(assets, osKey) {
  if (!Array.isArray(assets)) return "";
  const suffixes = {
    windows: [".exe", ".msi"],
    mac: [".dmg", ".zip"],
    linux: [".appimage", ".deb"],
    android: [".apk"],
  }[osKey] || [];
  for (const suffix of suffixes) {
    const hit = assets.find((a) => String((a && a.name) || "").toLowerCase().endsWith(suffix) && a.browser_download_url);
    if (hit) return hit.browser_download_url;
  }
  return "";
}

fetch("https://api.github.com/repos/immanuelpromise18-oss/kpedenu-ai/releases/latest", {
  headers: { Accept: "application/vnd.github+json" },
})
  .then((res) => (res.ok ? res.json() : null))
  .then((release) => {
    if (!release || !Array.isArray(release.assets)) return;
    ["windows", "mac", "linux", "android"].forEach((osKey) => {
      const url = matchAssetUrl(release.assets, osKey);
      if (!url) return;
      liveAssetUrls[osKey] = url;
      const link = document.querySelector(`a[data-download-os="${osKey}"]`);
      const badge = document.querySelector(`.dl-live-badge[data-badge-os="${osKey}"]`);
      if (link) link.href = url;
      if (badge) badge.classList.remove("hidden");
    });
  })
  .catch(() => {});

if (androidInstantInstallBtn) {
  androidInstantInstallBtn.href = resolveMobilePwaHref();
}

renderSpecialists();
