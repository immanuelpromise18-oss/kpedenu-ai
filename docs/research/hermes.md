# Phase 0 Research Note — Hermes Agent (Nous Research)

**Target:** Hermes Agent (MIT-licensed local autonomous agent harness)  
**Method:** Architecture & public documentation analysis

---

## 1. Core Architectural Pillars
- **Local-First Persistent Home (`~/.hermes/`):** Designed as a long-lived local partner rather than a stateless chat wrapper.
- **Transparent Two-Tier Memory (No Vector DB Required):**
  1. **Human-Readable Markdown Tier (`memory/`):** `MEMORY.md` + `USER.md` (high-priority preferences & environment facts) + categorized folders (`projects/`, `people/`, `procedures/`, `journals/`). Inspectable with `cat`/`grep` and 100% offline!
  2. **SQLite + FTS5 (`index.db`):** Full session/message history indexed with SQLite's built-in **FTS5** (BM25 keyword/phrase ranking) — blazing fast, zero embedding model overhead on a 13 GB no-GPU laptop!
- **Closed Learning Loop & `SKILL.md` (`agentskills.io` compatible):**
  - After completing a non-trivial workflow, the agent synthesizes a structured `SKILL.md` procedure under `skills/`.
  - A periodic "Curator" pass refines existing skills and proposes memory updates.
- **Context-Isolated Subagents:** Main agent delegates parallel or specialized subtasks to subagents with tailored toolsets, returning concise summaries to keep the main context window clean.

---

## 2. What We Borrow for MyAgent
- **Exact Memory Architecture:** `MEMORY.md` + `USER.md` + SQLite FTS5 (`sessions`, `messages`, `memories`, `pending_online_queue`) — 100% offline-friendly and human-editable!
- **Progressive Disclosure `SKILL.md` + Curator Loop:** Inject only skill names/descriptions in the system prompt; load full `SKILL.md` on demand; propose new/updated skills with **explicit user approval** before writing.
- **Subagent Delegation:** Parallel isolated workers with concise summary return.

## 3. What We Improve
- **Strict Permission Inheritance Cap:** Generated agents/skills in our **Agent Factory** can never grant themselves more tools or permissions than their creator.
- **Offline-First Multi-Account Routing:** Add OmniRoute + automatic Ollama failover on top of Hermes's provider-agnostic model layer.
