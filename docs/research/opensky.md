# Phase 0 Research Note — OpenSky (`opensky-custom`)

**Target:** Local MIT repository `/home/promise/.gemini/antigravity/scratch/opensky-custom`  
**Method:** Direct source code analysis (skipped REA per REA rule for full source repos)

---

## 1. Architecture Summary
- **Actual stack:** Electron + Node.js (`app/*.js`) with small OS-native helper processes:
  - **Linux GNOME Wayland:** `app/gnome-portal.py` (Python + GObject/GStreamer talking to `org.freedesktop.portal.RemoteDesktop` + `org.freedesktop.portal.ScreenCast` + `org.gnome.Mutter.IdleMonitor` over **JSON-lines stdin/stdout**).
  - **Windows:** `app/controls/windows-helper.cs` (C# UI Automation + SendInput).
  - **macOS:** `app/controls/mac.js` / `window-mac.js` (Accessibility + CGEvent).
  - **Browser:** `app/browser/index.js` + `control.js`.
- **Voice & Local Vision:** Built-in Whisper (`app/whisper.js`) and local vision (`app/local-vision.js`, `app/minicpm.js`).

---

## 2. High-Value Patterns to Borrow

1. **Zero-Root GNOME Wayland Portal (`app/gnome-portal.py`) — HUGE WIN for our Kali laptop:**
   - Uses `xdg-desktop-portal` (`RemoteDesktop` + `ScreenCast`) + `libxkbcommon` keyboard layout mapping over JSON-lines stdio.
   - Requires **no root, no `uinput`, no `ydotool`, no GNOME shell extension**—GNOME shows a single native "Share your screen" dialog and a persistent top-bar indicator!
   - **Action for MyAgent:** Borrow this exact D-Bus portal approach for `engine/src/engine/desktop/wayland.py`!
2. **Takeover Guard & Batch Validation (`app/input-guard.js`, `AGENTS.md`):**
   - Validate the entire action batch *before* executing the first step.
   - Recheck cancellation, window focus, and target after waits and right before input.
   - Detect user pointer movement (>5–10 logical px) or key presses and **immediately pause**—never fight the user.
   - **Never auto-retry clicks or typing** (a retried click on a shifted window is dangerous).
3. **Human-Centered Approval Safety (`DESIGN.md`):**
   - Ask only for consequential actions (send, move, buy, delete, share, record); don't spam approvals on harmless reads/clicks or users get approval fatigue.
   - **Voice approval allowed EXCEPT for paying or deleting** (because a video/audio playing on the computer could say *"Allow"*!).
   - **24-second timeout → auto-cancel** ("Silence means no").
   - Separate approval window from the floating bar, with default keyboard focus on the **safe/cancel** button.
4. **Safe Workflow Learning (`app/workflow-learning.js`):**
   - Templates learned workflows using placeholders (`{{text}}`, `{{control}}`) instead of recording raw private keystrokes or brittle pixel coordinates.
5. **UX Polish (`DESIGN.md`):**
   - Compact floating bar + transparent overlay that stays out of the way until needed; **Stop** button is always in the exact same position.

---

## 3. What We Reject / Improve in MyAgent
- **Single-process Node core:** OpenSky runs its main agent logic inside Electron/Node. We keep our **separate Python 3.12 engine** (`engine/`) so we get full Python AI/MCP/`ffmpeg`/Playwright/portal power + process isolation.
- **No persistent long-term memory or Agent Factory:** OpenSky only learns linear UI workflows (`WorkflowLesson`). MyAgent adds **SQLite + FTS5 memory**, **agentskills.io `SKILL.md` skills**, **OmniRoute multi-account + offline Ollama failover**, and the **Agent Factory**.
