---
name: data-analysis
description: Profile, clean, analyze, and visualize CSV/Excel/JSON datasets with verified Python calculations, executive summaries, and live Agent Computer dashboards.
---

## When to use
When the user uploads a spreadsheet/CSV/JSON file or asks to clean leads, compute statistics, compare segments, spot trends or anomalies, build KPI dashboards, or export Excel-ready reports.

## Steps
1. **Locate & profile the real data:** Check user uploads (`computer.list_uploads`) and workspace files (`fs.list`), then call `data.profile(path)` to get exact row/column counts, duplicates, missing values, types, and numeric stats.
2. **Analyze accurately:** Call `data.analyze(...)` for filtered views, group-by breakdowns, sums, means, medians, and rankings (use Python via `computer.run_terminal` only for custom calculations beyond `data.analyze`).
3. **Clean & export:** Call `data.clean_export(path, format="xlsx" | "csv")` to remove duplicates/blank rows transparently and save an Excel-ready file inside the active project workspace.
4. **Build & show live visual dashboard:** Call `data.dashboard(path, title=..., group_by=..., value_column=...)` to generate an offline dark-mode HTML/SVG chart dashboard and open it live on the Agent Computer.
5. **Summarize clearly:** Present verified key findings, actionable recommendations, sample size, and any data caveats in a short scannable brief.

## Pitfalls
- Never eyeball math, estimate aggregates, or fabricate missing rows/values.
- Never start a background `http.server` or run `pkill` — always use `computer.preview_file`.
- Never silently drop rows without stating how many were removed and why.
