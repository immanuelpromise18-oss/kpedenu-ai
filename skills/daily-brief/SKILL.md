---
name: daily-brief
description: Produce a concise daily status brief and review any queued offline tasks when internet reconnects.
---

## When to use
When the user asks for a morning/evening brief or reconnects after being offline.

## Steps
1. Check `memory.search` for active projects and pending tasks.
2. List any items in `pending_online_queue`.
3. Present a concise, prioritized summary and ask approval before executing external actions.

## Pitfalls
- Never send external messages or trigger paid/destructive actions without explicit approval.
