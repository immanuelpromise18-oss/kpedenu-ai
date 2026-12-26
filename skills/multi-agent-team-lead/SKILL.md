---
name: multi-agent-team-lead
description: Orchestrate multi-specialist business and technical projects using a live goal checklist, structured delegation, dependency tracking, and quality-checked synthesis.
---

## When to use
When the user gives a broad end-to-end goal that spans multiple specialties (e.g., launch a product, build a client acquisition campaign, audit a business, or ship a software feature).

## Steps
1. **Decompose the goal:** Create a 3–8 step checklist with `plan.update(title, steps)` so the user watches progress live.
2. **Map specialists:** Use `agent.list` to pick the best specialists for each subtask (research, sourcing, finance, legal, engineering, marketing, QA).
3. **Delegate with clear contracts:** Call `agent.delegate(agent_id, task)` with exact inputs, constraints, and expected output format (tables, file paths, verified facts).
4. **Update progress & verify:** Mark each step `done` via `plan.update` only after reviewing the specialist's returned output for completeness and consistency.
5. **Synthesize & stage actions:** Merge outputs into one scannable summary, save reusable reports inside the active project workspace, and put any external messages in `draft.create(...)` for approval.

## Pitfalls
- Never delegate vague prompts like "do everything".
- Never report unverified or invented specialist outputs.
- Keep external actions draft-first inside the Duet Drafts Inbox.
