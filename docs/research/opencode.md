# Phase 0 Research Note — OpenCode

**Target:** OpenCode (open-source terminal-first AI coding agent, v2.5.1 installed locally)  
**Method:** Architecture & documentation analysis

---

## 1. Core Architectural Pillars
- **Client-Server Decoupling:** The TUI/desktop client is strictly a presentation layer (prompts, diffs, streaming events, approval modals); the local engine server owns session state, LLM routing, LSP code intelligence, and tool execution.
- **Model-Agnostic Provider Routing:** Supports 200+ providers (free cloud pools, BYOK, local Ollama, and custom OpenAI-compatible routers like **OmniRoute**) with automatic fallback chains and intent-based routing (fast/cheap models for quick checks, strong models for complex reasoning).
- **MCP as a First-Class Process Boundary:** External tools run as isolated MCP servers (`stdio` or HTTP/SSE) with their own credentials and lifecycle, gated by the local permission engine.
- **Resumable SQLite Sessions:** Sessions and tool outputs persist locally in SQLite so users can close, resume, or fork tasks anytime.

---

## 2. What We Borrow for MyAgent
- **OmniRoute + Intent-Based Routing + Offline Failover:** Route through `http://localhost:20128/v1` (pooling both Google AI Studio accounts + free-tier models + OpenCode free) when online, and automatically fail over to local **Ollama** (`qwen2.5-coder:7b` for code/tools, `qwen3.5:9b` for planning, `qwen3-vl:2b` for vision) when offline (6 AM – 7 PM).
- **Strict MCP Process Isolation:** Treat MCP servers as isolated child processes gated by our deterministic Safety/Policy engine.
- **Resumable & Forkable SQLite Sessions:** Essential for daily 6 AM – 7 PM offline work.
