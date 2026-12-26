---
name: product-sourcing
description: Discover and vet B2B suppliers, compare MOQs, certifications, OEM options, and landed costs, and draft ready-to-approve RFQ inquiries.
---

## When to use
When the user wants to source products, compare wholesale suppliers or manufacturers, check MOQ/customization/certifications, estimate landed unit cost, or prepare RFQs.

## Steps
1. **Define sourcing brief:** Confirm product specs, target unit price, MOQ budget, customization/branding needs, destination market, and required certifications.
2. **Gather real suppliers:** Use `places.find_contacts`, `web.fetch`, and direct public B2B pages (avoid bot-blocked search engines). Label unverified items explicitly.
3. **Score & compare:** Build a structured comparison table (Supplier, Country, Verified Contact/URL, Unit Price, MOQ, OEM/ODM, Certifications, Lead Time, Risk Notes).
4. **Estimate landed cost:** Break down EXW/FOB unit price, shipping, duties, inspection, and packaging — separate verified quotes from planning estimates.
5. **Stage RFQs:** Save concise RFQ templates containing exact spec questions (MOQ tiers, sample cost, lead time, Incoterms, certs) into `draft.create(...)` for user approval.

## Pitfalls
- Never invent supplier phone numbers, ratings, or quotes.
- Never recommend 100% upfront unescrowed wire transfers to unvetted suppliers.
