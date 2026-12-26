---
name: contract-review
description: Review contracts, NDAs, client agreements, and Terms of Service to extract obligations, payment/IP/termination terms, red flags, and redline suggestions.
---

## When to use
When the user wants a plain-English breakdown, risk review, or balanced redline suggestions for a contract, NDA, freelance/agency agreement, sponsorship deal, or Terms of Service.

## Steps
1. **Identify Basics:** Note the parties, agreement type, governing jurisdiction, effective date, and renewal/term length.
2. **Extract Key Clauses:** Summarize scope of deliverables, payment schedule & late fees, intellectual property (IP) ownership/licensing, confidentiality, termination rights, indemnification, and liability caps.
3. **Flag Risks & Redlines:** Rate risky or ambiguous clauses (`High` / `Medium` / `Low`), explain the practical impact in plain English, and propose concrete balanced alternative wording.
4. **Save Structured Notes:** When requested, write the review summary and redlines to `docs/legal/<contract>-review.md` via `fs.write`.

## Pitfalls
- Always state clearly that the output is **legal information and drafting support, not formal legal advice from a licensed attorney**, and flag jurisdiction-specific or high-stakes clauses for attorney sign-off before signing.
- Never approve or sign a binding agreement on the user's behalf.
