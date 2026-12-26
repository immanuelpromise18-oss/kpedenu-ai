# FL Studio 2026

## Summary
Professional Digital Audio Workstation (DAW) installed on this laptop via Wine (`/home/promise/.local/bin/flstudio`). Used for making beats, reggae, gospel/highlife, arranging MIDI patterns, recording vocals, mixing, and mastering.

## UI Layout & Panels
- **Top Toolbar:** Menu bar (`File`, `Edit`, `Add`, `Patterns`, `View`, `Options`, `Tools`, `Help`), Transport (`Play`/`Pause`, `Stop`, `Record`), `PAT`/`SONG` mode switch, **BPM Tempo box** (drag up/down or right-click to change tempo), Pattern selector, and quick panel buttons (`Playlist`, `Piano Roll`, `Channel Rack`, `Mixer`, `Browser`).
- **Left Browser:** Sample packs, Instruments, Effects, Projects, and drag-and-drop audio/MIDI files.
- **Channel Rack (`F6`):** Horizontal list of instruments/generators (Kick, Clap, Hat, Snare, Bass, Keys, Guitar, FLEX, Sytrus, FPC) with the 16-step sequencer grid.
- **Piano Roll (`F7`):** Detailed MIDI note editor (pitch vertical, time horizontal; click to place notes, drag edges to resize, drag body to move).
- **Playlist (`F5`):** Full song timeline where patterns, audio clips, and automation clips are arranged.
- **Mixer (`F9`):** Vertical channel strips (`Master` + `Insert 1..125`), each with volume fader, pan knob, mute/solo LED, and **10 Effect Slots** on the right panel.

## Key Keyboard Shortcuts
- **`Ctrl+Shift+M`** — Import MIDI file (opens Windows/Wine file picker where `Z:\...` maps to Linux `/`).
- **`F5`** — Toggle **Playlist** (song arrangement).
- **`F6`** — Toggle **Channel Rack** (instruments & step sequencer).
- **`F7`** — Toggle **Piano Roll** (MIDI note editor).
- **`F9`** — Toggle **Mixer** (faders, EQ, reverb, delay).
- **`Space`** — Play / Stop transport.
- **`Ctrl+L`** — Route the selected Channel Rack instrument to the next free Mixer track.
- **`Ctrl+S`** — Save project (`.flp`).
- **`Ctrl+Z`** — Undo last action.
- **Warning:** NEVER press `Alt+F4` unless explicitly closing the app.

## Stock Plugins & Mixing Tools
- **Instruments:** `FLEX` (rich modern guitars, bass, organs, brass, pianos), `FL Keys` (piano/electric piano), `BooBass` (warm electric bass), `FPC` (acoustic drum kits), `Sytrus`, `3x Osc` (sub-bass).
- **Mixer Effects:** `Fruity Parametric EQ 2` (clean mud / carve bass), `Fruity Delay 3` (classic reggae dub echo), `Fruity Reeverb 2` (spring/room space), `Fruity Limiter` (master loudness & ceiling).

## Roots Reggae Production Workflow (72–74 BPM, G Minor)
1. Call `music.create_midi(title=..., genre="roots-reggae", bpm=74, bars=8)` to create a real multi-track `.mid` (Drums Ch 10 + Bass + Skank Guitar + Organ Bubble).
2. Call `music.open_in_daw(midi_path=..., daw="flstudio")` (automatically passes the Wine `Z:\...` path).
3. Wait & inspect with `desktop.see_screen(app_name="fl studio")` until the main FL Studio window is ready.
4. Confirm any **Import MIDI data** dialog (tick *"Create one channel per track"* and *"Start new project"* or click **Accept / Enter**).
5. Open **Channel Rack (`F6`)** to verify BPM is 72–74 and check loaded instruments; replace dull MIDI-out channels with `FLEX` / `FL Keys` / `BooBass` / `FPC` if desired.
6. Press **`F7`** to show the **Piano Roll** notes live, **`F9`** to show the **Mixer**, drag volume faders smoothly with `desktop.drag` (keep bass strong, skank crisp and slightly panned), and add `Fruity Delay 3` on dub throws.
7. Press **`Space`** so the user hears the real FL Studio instruments live!

## Learned Tips
- Always click inside a target window/field before typing shortcuts or numbers.
- If a FL Studio dialog or welcome hint covers the workspace, inspect it with `desktop.see_screen` and close/accept it cleanly before pressing `F6`/`F7`/`F9`.
