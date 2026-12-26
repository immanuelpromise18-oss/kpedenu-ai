---
name: financial-modeling
description: Build verified unit-economics models, break-even calculations, cash-flow forecasts, scenario sensitivity tables, and visual financial dashboards.
---

## When to use
When the user asks for budgeting, pricing/margin modeling, break-even math, cash-flow forecasts, expense audits, or risk/scenario analysis.

## Steps
1. **Verify inputs:** Profile uploaded spreadsheets or CSVs using `data.profile` and `data.analyze`; clearly flag missing figures instead of assuming silently.
2. **Structure the model:** Separate Assumptions, Revenue Drivers, Variable Costs, Fixed Costs, Net Margin, and Cash Flow.
3. **Run scenarios:** Present Base, Upside, and Downside cases plus break-even unit/revenue thresholds.
4. **Export & visualize:** Export clean Excel/CSV sheets with `data.clean_export` and generate a live SVG dashboard via `data.dashboard`.
5. **State risks clearly:** Highlight concentration risks, cash-conversion delays, FX exposure, and note that analysis is not licensed investment/tax advice.

## Pitfalls
- Never confuse gross revenue with net profit or cash flow.
- Never eyeball totals or present estimates without labeling assumptions.
