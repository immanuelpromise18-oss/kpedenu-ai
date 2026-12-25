---
name: offline-curator
description: Hermes-style post-task learning loop that proposes long-term memory updates and reusable SKILL.md drafts for user approval.
---

## When to use
After completing a complex multi-step workflow that is likely to be repeated.

## Steps
1. Summarize reusable facts, preferences, or pitfalls discovered during the task.
2. Save non-sensitive preferences via `memory.add`.
3. Draft a concise `SKILL.md` procedure and ask the user for approval before saving it under `skills/`.

## Pitfalls
- Never store API keys, passwords, or private credentials in memory or skills.
