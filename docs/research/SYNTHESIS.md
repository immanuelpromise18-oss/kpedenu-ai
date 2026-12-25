# Phase 0 (M0) Synthesis — What We Borrow vs. What We Reject

**Status:** M0 Complete — Ready for M1 Implementation  
**Research Notes:** `opensky.md` · `hermes.md` · `antigravity.md` · `opencode.md` · `cloud_agents.md`

---

## Master Synthesis Matrix

| Subsystem | Primary Inspiration | What We Borrow | What We Reject / Improve |
|---|---|---|---|
| **Process Split** | Antigravity (REA) + OpenCode | Thin Electron+React shell ↔ separate Python 3.12 engine over JSON-lines stdio/socket | Reject single-process Node core (OpenSky); harden Electron production fuses in M3. |
| **Brain & Routing** | OpenCode + OmniRoute | **OmniRoute** (`localhost:20128/v1`) pooling both Google accounts + free cloud pools + automatic failover to local **Ollama** (6 AM – 7 PM offline) | Reject paid-only or cloud-only lock-in (Duet/Muse). |
| **Reasoning Loop** | Antigravity + Meta Muse | `Plan → Execute → Reflect → Adapt` loop with live task checklists, step budgets, and context compaction | Reject unstructured single-shot prompts. |
| **Safety & Approvals** | Meta Muse ("Sentinel") + OpenSky | Decoupled deterministic policy engine *outside* the LLM; ask only on consequential actions; 24s auto-cancel; separate approval modal focused on Cancel; **voice approval blocked for pay/delete** | Reject relying on LLM self-policing or spamming approvals on harmless reads. |
| **Desktop Hands** | OpenSky (`gnome-portal.py`, `input-guard.js`) | Priority: Direct tools/MCP → **Playwright browser** → **OS Accessibility** (`xdg-desktop-portal` zero-root on GNOME Wayland, UIA on Win, AX on Mac) → Pixel fallback; batch validation + takeover pause + no auto-retry clicks | Reject requiring root/`uinput` on GNOME Wayland. |
| **Memory & Skills** | Hermes Agent | 100% offline **Markdown (`MEMORY.md`, `USER.md`) + SQLite FTS5** (BM25 search, zero vector DB) + `agentskills.io` `SKILL.md` progressive disclosure + approval-gated Curator loop | Reject heavy external vector DBs; add `pending_online_queue` for 6 AM – 7 PM offline tasks. |
| **Voice & Creative Studio** | Grok + OpenSky + User Workflows | Local `faster-whisper` STT + local neural TTS (barge-in); bundled **Design** (HTML/SVG/PDF/image) and **Video** (`ffmpeg` + Playwright studio automation) skills | Reject cloud-only voice that breaks offline. |
| **Agent Factory** | Hermes + MyAgent Vision | Natural-language meta-agent generating schema-validated `agent.yaml` + `system.md` + `SKILL.md` with **strict permission inheritance caps** | Reject unrestricted self-modifying agents. |

---

## M1 Scope (Ready to Build Next)
Build `engine/` (Python 3.12, `asyncio`, zero external heavy dependencies for core):
1. `shared/protocol/` — JSON-lines message schemas (`chat.send`, `token`, `tool.call`, `tool.result`, `approval.request`, `approval.resolve`, `plan.update`, `done`/`error`).
2. `engine/src/engine/providers/` — Unified OpenAI-compatible client supporting **OmniRoute** (`localhost:20128/v1`), **OpenCode free**, and **automatic offline Ollama failover**.
3. `engine/src/engine/safety/` — Sentinel-style policy engine + default-deny approval gate.
4. `engine/src/engine/memory/` — SQLite + FTS5 (`sessions`, `messages`, `memories`, `pending_online_queue`) + `MEMORY.md`/`USER.md` loader.
5. `engine/src/engine/tools/` — Tool registry + core tools (`shell.run`, `fs.read/write/list/search`, `memory.search/add`, `queue.add_online_task`).
6. `engine/src/engine/loop.py` + CLI runner — Working interactive terminal harness (`python -m engine.cli`) with streaming, tool approvals, and persistent sessions!
