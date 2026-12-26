---
name: daw-music-production
description: Create real multi-track MIDI arrangements (.mid) and open/arrange/mix them live inside FL Studio 2026 or SoundCraft on the user's desktop.
---

## When to use
When the user asks to make a beat, reggae/highlife/worship/afrobeat track, create MIDI patterns, assign sounds, or mix inside their real DAW (FL Studio 2026 or SoundCraft).

## Steps
1. **Create real MIDI:** Call `music.create_midi(title, genre, bpm, bars)` to generate a genuine SMF Type 1 `.mid` file with Tempo, GM Drums (Ch 10), Bass, Chords/Skank Guitar, and Organ Bubble/Keys.
2. **Launch inside the real DAW:** Call `music.open_in_daw(midi_path, daw="flstudio" | "soundcraft" | "auto")`. This automatically passes a Wine `Z:\...` path for FL Studio 2026 or the POSIX path for SoundCraft.
3. **Wait & visually inspect:** Call `desktop.see_screen` (use `desktop.wait(seconds=3)` if the splash screen is still open) until the main DAW window is visible.
4. **Arrange & mix live on screen:** Confirm any MIDI import prompt, press `F6` (Channel Rack), `F7` (Piano Roll), and `F9` (Mixer) in FL Studio, click controls with `desktop.click`, and smoothly adjust mixer faders/knobs/notes with `desktop.drag`.
5. **Play & verify:** Press `Space` via `desktop.press_keys(["space"])` to play the real DAW instruments and verify with `desktop.see_screen`.

## Pitfalls
- Never generate raw `math.sin` WAV beep scripts, `aplay` previews, or fake HTML studio pages.
- If `desktop.see_screen` reports sharing was declined or disconnected, ask the user to click **Live Desktop** (top right), enable **Allow Remote Interaction**, and click **Share**.
