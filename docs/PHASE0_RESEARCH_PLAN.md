# Phase 0 (M0) — Reference Agent Research Plan

**Goal:** Study the top desktop & personal AI agents before writing M1 code, producing one concise research note per target (`docs/research/<agent>.md`) and a final **What We Borrow / What We Reject** decision matrix.

---

## 1. Targets & Study Method (Following the REA Rule)

> **REA Rule:** Use **REA** on shipped/packaged artifacts (Electron `app.asar`, release binaries, desktop bundles). For full open-source repositories, read the source directly with normal repo tools. For closed cloud products, study public docs and UX patterns.

| Target | Type | Study Method | Key Questions to Answer |
|---|---|---|---|
| **Antigravity** (`~/Apps/Antigravity`) | Local packaged Electron app | **REA** (`analyze-javascript-application` / `inspect_artifact` on `app.asar`) | Agent loop state machine, tool permission/approval gating, prompt & skill assembly, subagent/artifact UX, Electron IPC & packaging layout. |
| **OpenSky** (`opensky-custom` + release builds) | MIT open-source desktop agent | **Direct source study** (+ REA if inspecting shipped release binaries) | Screenshot → action loop timing, coordinate grid/scaling, unsafe-action classifier, transparent overlay protocol, Electron ↔ Python JSON-lines contract, voice pipeline. |
| **Hermes Agent** (Nous Research) | MIT open-source local agent | **Direct source study** (+ REA on desktop app bundle if present) | SQLite + FTS5 memory schema, `SKILL.md` auto-creation prompt & learning loop, subagent delegation, cron scheduler, provider routing. |
| **OpenCode** (v2.5.1 local) | Open-source coding agent | **Direct source study / REA** (if inspecting packaged binary) | Free-tier + Ollama provider routing, tool calling loop, multi-file editing & terminal harness, MCP integration. |
| **Claude Duet** (Anthropic) | Closed cloud product | **Public docs & UX analysis** | Proactive morning briefings, connector/permission UX, draft-and-approve boundaries, "treat like a new hire" workflow. |
| **Meta Muse** | Closed cloud product | **Public docs & UX analysis** | Goal → multi-step plan UX, messaging-first interface, data isolation boundaries. |
| **Grok** (xAI) | Closed cloud product | **Public docs & UX analysis** | Real-time web/social research synthesis, natural conversational voice mode & barge-in UX. |

---

## 2. Deliverables for M0 Sign-Off
1. `docs/research/opensky.md` — Hands, overlay, Electron ↔ Python JSON-lines contract, voice.
2. `docs/research/hermes.md` — Memory schema, `SKILL.md` learning loop, subagents, scheduler.
3. `docs/research/antigravity.md` — REA-evidenced Electron shell, permissions, loop, prompt assembly.
4. `docs/research/opencode.md` — Provider routing (free + Ollama), MCP, coding/shell harness.
5. `docs/research/cloud_agents.md` — Claude Duet, Meta Muse, and Grok UX & proactive patterns.
6. `docs/research/SYNTHESIS.md` — Final **What We Borrow / What We Reject** matrix that directly feeds M1 (`engine/` + `shared/protocol/`).
