# Phase 0 Research Note — Cloud Agents (Claude Duet, Meta Muse, Grok)

**Targets:** Claude Duet (Anthropic), Meta Muse (Meta), Grok (xAI)  
**Method:** Public docs & UX pattern analysis (closed cloud products; no local binary for REA)

---

## 1. Key Patterns Observed

### Claude Duet (Anthropic)
- **Proactive Briefings:** Separates urgent interruptions from deferrable work via scheduled morning briefs.
- **MCP Connectors + Draft-First Approval Gates:** Prepares the full draft/payload (email, message, calendar, workflow) and strictly blocks execution at an **Approval Gate** before any irreversible or external action (send, pay, sign, delete).
- **"Treat Like a New Hire":** Earns trust progressively rather than demanding blanket autonomy on day 1.

### Meta Muse (Meta)
- **"Sentinel" Decoupled Safety Layer:** A policy inspector sitting *outside* the LLM loop inspects every sensitive tool/network call; tainted or high-risk actions trigger an interactive **Approval Card** rather than relying on the LLM to police itself.
- **Goal → Plan Decomposition:** Turns broad natural-language goals into explicit multi-step plans/DAGs tracked asynchronously.

### Grok (xAI)
- **Real-Time Research Synthesis:** Fast multi-source web search + concise, up-to-date synthesis.
- **Natural Conversational Voice:** Low-latency, human-feeling voice conversation with natural interruption (barge-in).

---

## 2. What We Borrow for MyAgent
- **Sentinel-Style Policy Engine (`engine/safety/`):** Hard-coded deterministic policy layer *outside* the LLM that intercepts risky tool calls (`shell`, `send`, `delete`, `pay`, `install`) and emits `approval.request` to the UI.
- **Draft-First + Offline Queue (`pending_online_queue`):** Prepare drafts/plans offline (6 AM – 7 PM) and surface an interactive Approval Card when online (after 7 PM) before executing external actions.
- **Goal → Plan UI + Natural Voice Mode:** Explicit live checklist in the sidebar + local STT/TTS with barge-in.

## 3. What We Reject
- **Cloud-only VM lock-in & paid subscriptions:** MyAgent runs locally on your machine, works 100% offline during the day, and routes through free/local models (OmniRoute + OpenCode free + Ollama).
