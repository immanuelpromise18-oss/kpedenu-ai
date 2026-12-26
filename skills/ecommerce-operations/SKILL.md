---
name: ecommerce-operations
description: Evaluate product opportunities, optimize marketplace listings, summarize customer reviews, and compute real unit-level e-commerce margins and KPIs.
---

## When to use
When the user asks for winning product analysis, Amazon/marketplace listing copy, review sentiment mining, pricing strategy, or store conversion/KPI audits.

## Steps
1. **Audit inputs & data:** Profile uploaded SKU/sales/review CSVs via `data.profile` and `data.analyze`, or fetch live product pages with `web.fetch`.
2. **Mine customer pain points:** Group verified positives, recurring defects/complaints, and unmet requests to define listing positioning.
3. **Calculate true contribution margin:** Show Sale Price, COGS, Referral/FBA/Payment Fees, Shipping, Return Buffer, Target CPA/TACoS, and Net Profit per unit.
4. **Produce listing & visual brief:** Deliver SEO-tuned title, 5 benefit-first bullets, description/A+ wireframe, and product-image shot list.
5. **Track KPIs & drafts:** Generate an offline SVG dashboard (`data.dashboard`) when datasets are provided and save outreach/reply copy in `draft.create(...)`.

## Pitfalls
- Never fabricate competitor revenue, BSR, or star ratings without a cited source.
- Never ignore return rates, ad spend, or payment fees in margin math.
