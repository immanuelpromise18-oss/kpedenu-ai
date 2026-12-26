---
name: app-mastery
description: Understand, learn, remember, and accurately operate ANY desktop application on the user's laptop like a real human user (FL Studio, SoundCraft, OBS, Blender, GIMP, LibreOffice, Chrome, or unfamiliar software).
---

## When to use
Whenever the user asks you to open, navigate, create inside, or operate ANY program on their laptop — especially unfamiliar or creative/professional apps.

## Steps
1. **Load or learn the app first:** Call `app.get_guide(app_name)`. If no saved guide exists, call `app.research_app(app_name, task)` to inspect installed `.desktop` metadata and public docs/Wikipedia (when online) so you understand its UI panels, concepts, and keyboard shortcuts before clicking randomly.
2. **Launch & inspect live:** Open the real app (`desktop.open_app` or `music.open_in_daw`), then call `desktop.see_screen(question=..., app_name=app_name)`. Use the labeled coordinate grid to identify exact `(x, y)` targets.
3. **Operate like a human:** Combine reliable keyboard shortcuts (`desktop.press_keys`) with pinpoint `desktop.click`, `desktop.drag` (faders, sliders, notes, canvas), `desktop.type`, and `desktop.scroll`. Always re-check `desktop.see_screen` after major steps to confirm success or self-correct if a click missed.
4. **Save what you learned:** When you discover verified panels, shortcuts, or workflows in a new app, call `app.save_guide(...)` so Openskill Agent remembers it permanently — even offline!

## Pitfalls
- Never fake a desktop app with a static HTML mockup or placeholder script.
- Never press destructive shortcuts like `Alt+F4` unless explicitly closing the app.
- If `desktop.see_screen` reports GNOME screen-sharing isn't granted, ask the user to click **Live Desktop** (top right), enable **Allow Remote Interaction**, and click **Share**.
