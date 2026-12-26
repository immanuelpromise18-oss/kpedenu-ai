const SPECIALISTS = [
  { id: "default", name: "Openskill Agent", category: "Leadership", role: "General offline-first AI partner with core files, memory, queue, and skill tools.", prompt: "Help me organize this project folder and pick the best specialist for our launch." },
  { id: "team-lead", name: "Team Lead (Coordinator)", category: "Leadership", role: "Decomposes complex goals into live checklists, delegates subtasks, and delivers one cohesive output.", prompt: "Break our v1.0.2 desktop and Android launch into a checklist and delegate QA reviews." },
  { id: "planner", name: "Master Planner", category: "Leadership", role: "Strategic project planner: milestones, roadmaps, risk matrices, and daily schedules.", prompt: "Create a realistic 30-day execution roadmap with weekly milestones and risks." },
  { id: "business-planner", name: "Business & Launch Planner", category: "Leadership", role: "Business plans, 3-tier offers, pricing, launch checklists, and 30/60/90-day plans.", prompt: "Design a 3-tier pricing structure for our School Management System in Ghana." },
  { id: "product-manager", name: "Product Manager", category: "Leadership", role: "PRDs, user stories, RICE/MoSCoW prioritization, roadmaps, and product KPIs.", prompt: "Prioritize QR Phone Pairing, Openskill-1.7B, and Custom Themes using RICE." },
  { id: "recommendation-advisor", name: "Recommendation Advisor", category: "Leadership", role: "Compares tools, architectures, and vendors objectively with one decisive #1 pick.", prompt: "Compare Qwen3-1.7B vs Qwen3-4B for our offline-first app and pick one." },

  { id: "contact-researcher", name: "Contact Finder", category: "Growth & Leads", role: "Researches verified publicly listed business contacts without ever fabricating numbers.", prompt: "Find real public contact listings for private schools in Accra without a website." },
  { id: "client-finder", name: "Client Finder & Prospector", category: "Growth & Leads", role: "ICP research, offer positioning, lead lists, and personalized outreach drafts.", prompt: "Build an ICP profile and draft 3 respectful outreach messages in Drafts Inbox." },
  { id: "social-media-marketer", name: "Social Media Marketer", category: "Growth & Leads", role: "Organic growth hooks, YouTube/TikTok/Reels scripts, SEO titles, and audience funnels.", prompt: "Write 5 scroll-stopping hooks for a 45-second demo of Openskill Agent." },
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
  if (ua.includes("android")) return { key: "android", label: "Download for Android (.apk)" };
  if (ua.includes("win")) return { key: "windows", label: "Download for Windows (.exe)" };
  if (ua.includes("mac")) return { key: "mac", label: "Download for macOS (.dmg)" };
  if (ua.includes("linux")) return { key: "linux", label: "Download for Linux (.AppImage)" };
  return { key: "", label: "Download v1.0.2 Free" };
}
const detected = detectOS();
const smartBtn = document.getElementById("smartDownloadBtn");
if (smartBtn) smartBtn.textContent = detected.label;
if (detected.key) {
  const card = document.querySelector(`.dl-card[data-os="${detected.key}"]`);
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
    renderSpecialists();
  });
});

if (searchInput) searchInput.addEventListener("input", renderSpecialists);

function copyText(text, btn) {
  if (!text) return;
  navigator.clipboard?.writeText(text).then(() => {
    const orig = btn.textContent;
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = orig; }, 1400);
  }).catch(() => {});
}

document.querySelectorAll(".copy-btn[data-copy]").forEach((btn) => {
  btn.addEventListener("click", () => copyText(btn.dataset.copy, btn));
});
if (copyPromptBtn) {
  copyPromptBtn.addEventListener("click", () => copyText(currentPromptText, copyPromptBtn));
}

renderSpecialists();
