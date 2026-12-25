---
name: design-studio
description: Design posters, thumbnails, UI mockups, and polished PDF reports 100% offline using HTML, SVG, CSS, and WeasyPrint/Chromium.
---

## When to use
When the user asks to design a thumbnail, brand kit, study guide PDF, landing page, or visual diagram.

## Steps
1. Establish visual hierarchy: high-contrast typography, consistent spacing tokens, and clean layout grid.
2. Author clean self-contained HTML + CSS + SVG inside the project directory.
3. Render to PDF via `weasyprint` or PNG/PDF via headless Chromium (100% offline).
4. Visually inspect the rendered output and refine alignment/contrast before delivering.

## Pitfalls
- Avoid tiny unreadable fonts (<13px) or cramped margins.
