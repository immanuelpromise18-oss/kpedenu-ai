---
name: deal-negotiation
description: Prepare B2B supplier and client negotiations with BATNA, MOQ/price counteroffer ladders, Incoterms comparisons, payment-term safeguards, and editable drafts.
---

## When to use
When the user needs to negotiate supplier quotes, lower MOQs, improve client contract rates, compare Incoterms, or respond to a tough counteroffer.

## Steps
1. **Map positions & BATNA:** Clarify both sides' priorities (unit price, MOQ, cash flow, delivery date, exclusivity, volume upside) and define the walk-away limit.
2. **Audit hidden terms:** Check Incoterms (`EXW`, `FOB`, `CIF`, `DDP`), freight/packaging exclusions, sample refund credits, QC inspection rights, and defect warranty.
3. **Build counteroffer ladder:** Provide 3 clear rounds (Anchor, Target, Final) with concrete trade-offs (e.g., commit to higher forecast in exchange for lower pilot MOQ).
4. **Draft message safely:** Save a polite, firm, ready-to-edit message via `draft.create(channel, recipient, subject, body)` in the Duet Drafts Inbox.

## Pitfalls
- Never trade away quality/QC inspection clauses just for a lower sticker price.
- Flag legal-contract redlines for review by `legal-counsel`.
