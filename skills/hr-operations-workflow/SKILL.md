---
name: hr-operations-workflow
description: Build job descriptions, structured interview rubrics, onboarding checklists, SOPs, logistics checklists, and recurring operational briefings.
---

## When to use
When the user asks for hiring materials, interview questions, onboarding plans, business SOPs, vendor/logistics workflows, or recurring operational check-ins.

## Steps
1. **Clarify role or process:** Identify responsibilities, deliverables, success criteria, owners, tools, and cadence.
2. **Structure cleanly:** Use consistent templates (Role Summary → Responsibilities → Requirements → Scorecard, or Trigger → Steps → QA Check → Escalation).
3. **Track & schedule:** Use `plan.update(...)` for active rollouts and `job.create(...)` for recurring operational briefings.
4. **Stage communications:** Save candidate emails, memos, or vendor logistics notices via `draft.create(...)` inside the Duet Drafts Inbox.

## Pitfalls
- Never send hiring rejections or legal employment notices automatically — always draft-first.
- Recommend `legal-counsel` review for contracts, NDAs, and jurisdiction-specific labor compliance.
