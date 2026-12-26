# Universal Desktop Apps Guide

## Summary
How to understand, explore, and operate ANY unfamiliar desktop application like an experienced human user.

## UI Layout & Mental Model
- Most desktop apps follow a predictable structure:
  - **Top Menu Bar:** `File` (New/Open/Import/Save/Export), `Edit` (Undo/Redo/Copy/Paste/Preferences), `View` (Panels/Zoom/Fullscreen), `Insert/Add`, `Tools`, `Help`.
  - **Toolbar:** High-frequency icon buttons (Play, New, Save, Brush, Select).
  - **Side Docks / Panels:** File browser, properties inspector, layers/tracks/hierarchy.
  - **Main Canvas / Workspace:** Where content is edited directly.
  - **Status Bar (Bottom):** Active mode, coordinates, tempo, zoom, or progress.

## Universal Keyboard Shortcuts
- **`Ctrl+N`** New · **`Ctrl+O`** Open · **`Ctrl+S`** Save · **`Ctrl+Shift+S`** Save As
- **`Ctrl+Z`** Undo · **`Ctrl+Shift+Z`** / **`Ctrl+Y`** Redo
- **`Ctrl+C` / `Ctrl+V` / `Ctrl+X`** Copy / Paste / Cut · **`Ctrl+A`** Select All
- **`Ctrl+F`** Find / Search · **`Ctrl+K` / `Ctrl+Shift+P`** Command Palette
- **`F1`** Help / Docs · **`Esc`** Close modal/cancel active tool · **`Space`** Play/Pause in media apps

## Human Exploration Workflow
1. Check `app.get_guide(app_name)` — if missing, call `app.research_app(app_name, task)` to learn what it is and its shortcuts.
2. Open the real app (`desktop.open_app`), then call `desktop.see_screen(question=..., app_name=...)`.
3. Read the labeled blue coordinate grid drawn on the vision image to get exact `(x, y)` click/drag targets.
4. Prefer reliable keyboard shortcuts for navigation/panels, and grid-guided `desktop.click` / `desktop.drag` for buttons, faders, and canvas edits.
5. Verify every major step visually with `desktop.see_screen` — if a click missed, read the new frame and adjust coordinates.
6. Call `app.save_guide(...)` once you discover the app's working layout and shortcuts so future runs are instant even offline.
