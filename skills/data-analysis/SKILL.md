---
name: data-analysis
description: Profile, clean, analyze, and visualize CSV/Excel/JSON datasets with verified Python calculations, executive summaries, and live Agent Computer dashboards.
---

## When to use
When the user uploads a spreadsheet/CSV/JSON file or asks to clean leads, compute statistics, compare segments, spot trends or anomalies, build KPI dashboards, or export Excel-ready reports.

## Steps
1. **Locate & load the real data:** Check user uploads (`computer.list_uploads`) and workspace files (`fs.list`). Read schemas/sample rows before transforming anything.
2. **Profile & clean:** Run a Python script via `computer.run_terminal` to count rows/columns, flag missing values, invalid formats, and exact duplicates, and save a cleaned Excel-ready `.csv` inside the active project folder. Report exact before/after counts.
3. **Compute verified metrics:** Calculate all sums, averages, medians, rates, groupings, top/bottom rankings, and trends in Python. Print the verified numbers and double-check totals.
4. **Build visual output:** Generate a clean, self-contained dark-mode HTML report with crisp tables and inline SVG bar/trend charts (no external CDN scripts needed so it works 100% offline).
5. **Show live on Agent Computer:** Call `computer.preview_file` on the exported `.csv` or `.html` dashboard so the user can inspect it live.
6. **Summarize clearly:** Present key findings, actionable recommendations, sample size, and any data caveats in a short scannable brief.

## Pitfalls
- Never eyeball math, estimate aggregates, or fabricate missing rows/values.
- Never start a background `http.server` or run `pkill` — always use `computer.preview_file`.
- Never silently drop rows without stating how many were removed and why.
