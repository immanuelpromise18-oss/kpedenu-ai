# MyAgent — Locked-In Architecture Decisions & Master Plan

**Status:** Locked in (2026-12-25)  
**Source Plan:** `/home/promise/Desktop/Desktop-AI-Agent-Plan.pdf`

---

## 1. Core Vision
A free, self-hosted, cross-platform desktop AI partner (Windows, macOS, Linux) that thinks, plans, speaks, designs, creates videos, codes, and operates your computer and browser—combining the best capabilities of **OpenSky** (desktop hands + overlay), **Hermes** (memory + self-improving skills + subagents), **Claude Duet** (proactive briefings + approval-gated connectors), **Grok** (real-time web research + natural conversational voice), and **OpenCode** (deep coding + pluggable free/local models), plus an **Agent Factory** that spawns new specialist agents on demand.

---

## 2. Locked-In Stack & Decisions

| Decision | Locked-In Choice | Why |
|---|---|---|
| **Architecture** | **Option B:** Electron (TypeScript) shell + Python 3.12 engine over JSON-lines (stdio / local socket) | Most reliable desktop automation + AI ecosystem; process isolation keeps UI + Emergency Stop alive if a tool hangs. |
| **Renderer UI** | **React + TypeScript** | Most mature Electron ecosystem and fastest reliable UI iteration. |
| **UI Style** | **Hybrid:** Sidebar chat (Hermes/OpenCode style) + transparent click-through overlay (OpenSky style) | Clean everyday workspace + live visual cursor/caption/emergency-stop overlay when hands are active. |
| **Default Brain** | **Offline-First Multi-Account Auto-Router:** **OmniRoute** (`http://localhost:20128/v1`, pooling both Google AI Studio accounts + free-tier providers like Groq/Mistral/OpenRouter + OpenCode free tier) when online, automatic seamless failover to local **Ollama** (`qwen2.5-coder:7b`, `qwen3.5:9b`, `qwen3-vl:2b-instruct`) when offline (6 AM – 7 PM) | Never runs out of models or stalls if one account/provider hits rate limits or when you go offline 6 AM – 7 PM. |
| **Offline Queue** | Local SQLite `pending_online_queue` | Tasks needing internet (web research, YouTube/Flow, emails) queue up offline and prompt to run automatically when internet returns at 7 PM. |
| **Tool Extensibility** | Built-in **MCP client** in `engine/tools/` | Plugs into external tools (calendar, email, design, DBs, browsers) without hand-coding every connector. |
| **Hands Priority** | 1. Direct tools (shell/files/MCP) → 2. **Browser (Playwright)** → 3. **OS Accessibility Tree** → 4. Pixel fallback | Maximizes reliability across Windows, macOS, Linux X11, and Wayland. |
| **Wayland Support** | Install `ydotool`, `wtype`, `grim`, `wl-clipboard` at M4; X11 recommended for full OS control | Honest session detection; Playwright works 100% on both Wayland and X11. |
| **Safety Model** | Default-deny approvals (send, pay, delete, install, sudo), Emergency Stop hotkey + mouse-corner pause, untrusted-data framing, permission caps on generated agents | Safe enough to give real hands without risking destructive mistakes. |

---

## 3. Human-Like Capabilities Mapped to Modules

| Capability | Module / Layer | How It Works |
|---|---|---|
| **Human-like Thinking & Planning** | `engine/loop.py` + `engine/memory/` | Plan-before-act loop (`Plan → Execute → Reflect → Adapt`), explicit task checklists, self-correction on failure, episodic + preference memory (SQLite + FTS5). |
| **Natural Speaking & Listening (Voice)** | `shell/` + `engine/voice/` | Local `faster-whisper` (STT) + natural neural TTS (Kokoro local / Edge TTS / OpenAI-compatible voice) with barge-in interruption and push-to-talk / wake mode. |
| **Design (Graphics, UI, Docs)** | `skills/design-*` + `tools/` + MCP | HTML/SVG/Canvas renders, image generation/editing providers, PDF/deck generation (`weasyprint`/Chromium), and Playwright/MCP workflows for Canva/Figma. |
| **Video Creation & Production** | `skills/video-*` + `tools/media.py` + Playwright | Scene scripting, `ffmpeg` editing/stitching/captions/audio mixing, and browser-driven AI video studio workflows (e.g., Google Flow, CapCut, YouTube publishing). |
| **Real-Time Research (Grok-style)** | `tools/web.py` + `agents/researcher/` | Live web search, page extraction, multi-source synthesis, and fact-checked briefs. |
| **Proactive Partner (Duet-style)** | `engine/scheduler/` + MCP connectors | Scheduled morning briefs, inbox/calendar monitoring, draft-first workflow with explicit approval before sending/acting. |
| **Agent Factory** | `engine/factory/` | Natural-language request → generates `agents/<id>/agent.yaml`, `system.md`, and `skills/<id>/SKILL.md` → schema-validated, permission-capped, hot-reloaded. |

---

## 4. Phased Build Roadmap (Vertical Slice First)

- **M1 — Engine MVP (CLI Harness):** Python 3.12 (`uv`), OpenCode free + Ollama providers, `Plan → Execute → Reflect` loop, shell/filesystem/web tools, MCP client, default-deny approval prompts, SQLite session persistence.
- **M2 — Desktop Shell MVP (Linux):** Electron + React sidebar chat talking to the Python engine over JSON-lines, streaming tokens, model picker, approval modal, live task plan panel.
- **M3 — CI Packaging:** GitHub Actions matrix building `.exe`, `.dmg`, and `.AppImage`/`.deb` from one tag.
- **M4 — Hands (M4a Browser → M4b OS Desktop):**
  - **M4a:** Playwright browser hands (works reliably on Wayland, X11, macOS, Windows).
  - **M4b:** OS capture/input/accessibility adapters (`win.py`, `macos.py`, `x11.py`, `wayland.py`) + OpenSky-style transparent cursor overlay + Emergency Stop.
- **M5 — Memory, Skills & Creative Studio:** SQLite FTS5 long-term memory + curated recall, `SKILL.md` progressive disclosure + learning loop, **Voice (STT/TTS)**, and bundled **Design + Video (`ffmpeg` + Flow/browser)** skills.
- **M6 — Agent Factory & Subagents:** Meta-agent creates new specialist agents (`Video Producer`, `Designer`, `Researcher`, `Coder`) with schema validation, permission inheritance caps, and parallel subagent execution.
- **M7 — Proactive Partner & Polish:** Cron scheduler, morning briefings, tray notifications, optional messaging gateways (Telegram/WhatsApp), and code-signing notes.
