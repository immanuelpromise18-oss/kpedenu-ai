# SoundCraft

## Summary
Native Linux Flatpak audio & MIDI workstation (`ai.storyteller.soundcraft`, version 0.21.0) for recording, editing, and mixing audio and MIDI directly on this laptop without Wine.

## UI Layout & Panels
- **Top Transport Bar:** Play/Pause, Stop, Record, Tempo (BPM), Time Signature, Loop toggle, Master meter.
- **Track List (Left):** Stacked audio/MIDI tracks with Track Name, Mute (`M`), Solo (`S`), Arm (`R`), Volume slider, and Pan control.
- **Timeline / Clip Area (Center):** Arranged MIDI and audio regions aligned to bars/beats.
- **Inspector / Mixer Panel:** Track instrument/effect controls and volume/pan faders.

## Key Keyboard Shortcuts
- **`Space`** — Play / Pause.
- **`Ctrl+N`** — New project.
- **`Ctrl+O`** — Open / Import project or file.
- **`Ctrl+S`** — Save project.
- **`Ctrl+Z`** — Undo.

## Common Workflows
1. Call `music.create_midi(...)` to build a multi-track `.mid` file.
2. Call `music.open_in_daw(midi_path=..., daw="soundcraft")` to open SoundCraft directly.
3. Inspect the live UI with `desktop.see_screen(app_name="soundcraft")`.
4. If the MIDI wasn't auto-imported, click `File` → `Import` (or `Ctrl+O`) and select the `.mid` file from the active project folder.
5. Drag volume faders cleanly with `desktop.drag` and press `Space` to play.

## Learned Tips
- SoundCraft launches much faster than Wine-based FL Studio 2026 and runs natively on Wayland.
