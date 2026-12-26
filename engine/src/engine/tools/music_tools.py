"""Pure-stdlib Standard MIDI File (SMF Type 1) generator for real DAW import.

Creates multi-track `.mid` files (Tempo + GM Drums + Bass + Chords + Organ/Keys)
ready to import directly into FL Studio 2026, SoundCraft, Ardour, Ableton, or BandLab.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Any, Awaitable, Callable

from engine.protocol import Event
from engine.tools.registry import ToolRegistry, ToolSpec

TPQN = 480  # ticks per quarter note


def _vlq(value: int) -> bytes:
    """Encode an integer as a MIDI variable-length quantity."""
    v = max(0, int(value))
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


def _meta_event(delta: int, meta_type: int, data: bytes) -> bytes:
    return _vlq(delta) + bytes([0xFF, meta_type]) + _vlq(len(data)) + data


def _build_track(events: list[tuple[int, bytes]]) -> bytes:
    """Build an MTrk chunk from absolute-tick (tick, raw_event_bytes) pairs."""
    sorted_evs = sorted(events, key=lambda item: item[0])
    payload = bytearray()
    last_tick = 0
    for tick, raw in sorted_evs:
        delta = max(0, int(tick) - last_tick)
        payload.extend(_vlq(delta))
        payload.extend(raw)
        last_tick = max(last_tick, int(tick))
    # End of track
    payload.extend(_meta_event(0, 0x2F, b""))
    return b"MTrk" + struct.pack(">I", len(payload)) + bytes(payload)


def _add_note(events: list[tuple[int, bytes]], channel: int, start_tick: int, dur_tick: int, note: int, velocity: int) -> None:
    ch = channel & 0x0F
    n = max(0, min(127, int(note)))
    vel = max(1, min(127, int(velocity)))
    events.append((start_tick, bytes([0x90 | ch, n, vel])))
    events.append((start_tick + max(10, int(dur_tick)), bytes([0x80 | ch, n, 0])))


def _program_change(channel: int, program: int) -> bytes:
    return bytes([0xC0 | (channel & 0x0F), program & 0x7F])


def _track_name(name: str) -> bytes:
    raw = name.encode("utf-8")[:60]
    return bytes([0xFF, 0x03]) + _vlq(len(raw)) + raw


def _safe_output_path(raw_out: str, workspace_dir: Path, default_name: str) -> Path:
    root = workspace_dir.resolve()
    name = str(raw_out or "").strip() or default_name
    p = Path(name)
    target = (p if p.is_absolute() else (root / p)).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Output path must stay inside the active workspace: {root}")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _generate_genre_events(genre: str, bars: int) -> tuple[int, dict[str, list[tuple[int, bytes]]]]:
    g = genre.strip().lower().replace("_", "-").replace(" ", "-")
    beat = TPQN
    bar_ticks = 4 * beat

    drums: list[tuple[int, bytes]] = [(0, _track_name("Drums"))]
    bass: list[tuple[int, bytes]] = [(0, _track_name("Bass")), (0, _program_change(0, 33))]
    chords: list[tuple[int, bytes]] = [(0, _track_name("Skank Guitar / Chords")), (0, _program_change(1, 27))]
    keys: list[tuple[int, bytes]] = [(0, _track_name("Organ Bubble / Keys")), (0, _program_change(2, 16))]

    if g in ("highlife", "highlife-gospel"):
        default_bpm = 112
        prog = [
            (48, [60, 64, 67]),  # C
            (53, [60, 65, 69]),  # F
            (55, [62, 67, 71]),  # G
            (48, [60, 64, 67]),  # C
        ]
        for b in range(bars):
            bt = b * bar_ticks
            root, chord = prog[b % len(prog)]
            # Highlife groove drums
            for step in range(8):
                _add_note(drums, 9, bt + step * (beat // 2), 90, 42, 86 if step % 2 == 0 else 64)
            _add_note(drums, 9, bt + 0, 120, 36, 110)
            _add_note(drums, 9, bt + 2 * beat, 120, 36, 108)
            _add_note(drums, 9, bt + beat, 100, 38, 96)
            _add_note(drums, 9, bt + 3 * beat, 100, 38, 100)
            # Syncopated bass
            _add_note(bass, 0, bt + 0, beat // 2 + 120, root, 104)
            _add_note(bass, 0, bt + beat + beat // 2, beat // 2, root + 7, 94)
            _add_note(bass, 0, bt + 2 * beat, beat // 2 + 120, root, 100)
            _add_note(bass, 0, bt + 3 * beat + beat // 2, beat // 2, root + 4, 92)
            # Picking chords
            for off in (0, beat + beat // 2, 2 * beat + beat // 2):
                for n in chord:
                    _add_note(chords, 1, bt + off, beat // 2, n, 84)
            # Organ pads
            for n in chord:
                _add_note(keys, 2, bt, bar_ticks - 40, n, 68)
    elif g in ("worship", "twi-worship", "ballad"):
        default_bpm = 68
        prog = [
            (48, [60, 64, 67, 71]),  # Cmaj7
            (45, [60, 64, 69]),      # Am
            (41, [60, 65, 69, 72]),  # Fmaj7
            (43, [59, 62, 67]),      # G
        ]
        for b in range(bars):
            bt = b * bar_ticks
            root, chord = prog[b % len(prog)]
            _add_note(drums, 9, bt, 140, 36, 82)
            _add_note(drums, 9, bt + 2 * beat, 100, 37, 72)
            _add_note(bass, 0, bt, bar_ticks - 60, root, 86)
            for n in chord:
                _add_note(chords, 1, bt, bar_ticks - 80, n, 70)
                _add_note(keys, 2, bt, bar_ticks - 40, n + 12, 56)
    elif g == "afrobeat":
        default_bpm = 105
        prog = [
            (45, [60, 64, 69]),  # Am
            (41, [60, 65, 69]),  # F
            (48, [60, 64, 67]),  # C
            (43, [59, 62, 67]),  # G
        ]
        for b in range(bars):
            bt = b * bar_ticks
            root, chord = prog[b % len(prog)]
            for step in range(8):
                _add_note(drums, 9, bt + step * (beat // 2), 80, 42, 82 if step % 2 == 0 else 58)
            for off in (0, int(1.5 * beat), 3 * beat):
                _add_note(drums, 9, bt + off, 120, 36, 112)
            for off in (int(0.75 * beat), int(2.5 * beat)):
                _add_note(drums, 9, bt + off, 90, 37, 94)
            _add_note(bass, 0, bt, beat, root, 104)
            _add_note(bass, 0, bt + int(1.5 * beat), beat, root + 7, 96)
            _add_note(bass, 0, bt + 3 * beat, beat, root, 100)
            for off in (0, int(1.5 * beat), 3 * beat):
                for n in chord:
                    _add_note(chords, 1, bt + off, beat // 2, n, 82)
            for n in chord:
                _add_note(keys, 2, bt, bar_ticks - 60, n, 60)
    else:
        # Authentic Roots Reggae / One-Drop (G Minor: Gm7 - Gm7 - Ebmaj7 - D7)
        default_bpm = 74
        prog = [
            (43, [55, 58, 62, 65]),  # Gm7
            (43, [55, 58, 62, 65]),  # Gm7
            (39, [55, 58, 62, 63]),  # Ebmaj7
            (38, [54, 57, 60, 62]),  # D7
        ]
        for b in range(bars):
            bt = b * bar_ticks
            root, chord = prog[b % len(prog)]
            # Classic One-Drop: kick + rimshot locked together on beat 3 (plus tight hi-hats)
            for eighth in range(8):
                vel = 78 if eighth % 2 == 0 else 58
                note_hh = 46 if eighth == 7 and b % 2 == 1 else 42
                _add_note(drums, 9, bt + eighth * (beat // 2), 90, note_hh, vel)
            _add_note(drums, 9, bt + 2 * beat, 180, 36, 118)  # Beat 3 kick
            _add_note(drums, 9, bt + 2 * beat, 140, 37, 108)  # Beat 3 rimshot
            if b % 4 == 3:
                _add_note(drums, 9, bt + 3 * beat + beat // 2, 120, 38, 92)  # Turnaround snare pickup

            # Deep dub bassline (leaves breath on beat 1 of odd bars for authentic roots feel)
            _add_note(bass, 0, bt + beat, beat // 2 + 80, root, 112)
            _add_note(bass, 0, bt + 2 * beat, beat, root + 7, 104)
            _add_note(bass, 0, bt + 3 * beat + beat // 2, beat // 2, root + 3 if b % 4 < 2 else root, 96)

            # Guitar skank chops strictly on beats 2 and 4 (and quick double-chop on turnaround)
            for off in (beat, 3 * beat):
                for n in chord:
                    _add_note(chords, 1, bt + off, 140, n, 94)

            # Classic organ bubble on the 16th-note upbeats framing beats 2 and 4
            for off in (beat // 2, int(1.5 * beat), int(2.5 * beat), int(3.5 * beat)):
                for n in chord[:3]:
                    _add_note(keys, 2, bt + off, 110, n + 12, 74)

    return default_bpm, {
        "drums": drums,
        "bass": bass,
        "chords": chords,
        "keys": keys,
    }


def write_midi_file(
    out_path: Path,
    title: str = "Zion Dub",
    genre: str = "roots-reggae",
    bpm: int | None = None,
    bars: int = 8,
) -> dict[str, Any]:
    bar_count = max(1, min(int(bars or 8), 64))
    default_bpm, tracks = _generate_genre_events(genre, bar_count)
    tempo_bpm = max(40, min(int(bpm or default_bpm), 200))
    mpqn = int(round(60_000_000 / tempo_bpm))

    tempo_events: list[tuple[int, bytes]] = [
        (0, _track_name(title.strip() or "Openskill Track")),
        (0, bytes([0xFF, 0x51, 0x03]) + mpqn.to_bytes(3, "big")),
        (0, bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8])),  # 4/4 time
    ]

    chunks = [
        _build_track(tempo_events),
        _build_track(tracks["drums"]),
        _build_track(tracks["bass"]),
        _build_track(tracks["chords"]),
        _build_track(tracks["keys"]),
    ]
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQN)
    out_path.write_bytes(header + b"".join(chunks))
    return {
        "ok": True,
        "path": str(out_path),
        "title": title,
        "genre": genre,
        "bpm": tempo_bpm,
        "bars": bar_count,
        "tracks": ["Tempo/Title", "Drums (Ch 10)", "Bass (Ch 1)", "Skank Guitar / Chords (Ch 2)", "Organ Bubble / Keys (Ch 3)"],
        "bytes": out_path.stat().st_size,
        "note": "Real multi-track Standard MIDI File (SMF Type 1). Import this .mid file into FL Studio 2026, SoundCraft, or Ardour to hear and mix with real instruments.",
    }


def linux_path_to_wine_path(path: Path) -> str:
    """Convert a POSIX path like /home/user/song.mid into Wine Z:\\home\\user\\song.mid."""
    posix = str(path.resolve())
    return "Z:" + posix.replace("/", "\\")


def resolve_daw_launch(daw: str = "auto", midi_path: Path | None = None) -> tuple[list[str] | None, str, str]:
    """Return (exec_cmd, daw_label, passed_path) for FL Studio 2026 or SoundCraft."""
    pref = str(daw or "auto").strip().lower().replace(" ", "")
    fl_candidates = [
        Path.home() / ".local" / "bin" / "flstudio",
        Path("/home/promise/.local/bin/flstudio"),
    ]
    fl_bin: str | None = next((str(p) for p in fl_candidates if p.is_file()), None) or shutil.which("flstudio")
    has_flatpak = bool(shutil.which("flatpak"))

    def _fl_cmd() -> tuple[list[str], str, str]:
        assert fl_bin is not None
        if midi_path is not None:
            wpath = linux_path_to_wine_path(midi_path)
            return [fl_bin, wpath], "FL Studio 2026", wpath
        return [fl_bin], "FL Studio 2026", ""

    def _sc_cmd() -> tuple[list[str], str, str]:
        if midi_path is not None:
            sp = str(midi_path.resolve())
            return ["flatpak", "run", "ai.storyteller.soundcraft", sp], "SoundCraft", sp
        return ["flatpak", "run", "ai.storyteller.soundcraft"], "SoundCraft", ""

    if pref in ("flstudio", "flstudio2026", "fl"):
        if fl_bin:
            return _fl_cmd()
        return None, "", ""
    if pref in ("soundcraft", "sc"):
        if has_flatpak:
            return _sc_cmd()
        return None, "", ""
    # auto: prefer FL Studio 2026 when installed, else SoundCraft
    if fl_bin:
        return _fl_cmd()
    if has_flatpak:
        return _sc_cmd()
    return None, "", ""


def register_music_tools(
    registry: ToolRegistry,
    workspace_getter: Callable[[], Path] | None = None,
    emit_overlay: Callable[[Event], Awaitable[None]] | None = None,
) -> None:
    def _ws() -> Path:
        return workspace_getter().resolve() if workspace_getter else Path.cwd().resolve()

    async def music_create_midi(args: dict[str, Any]) -> str:
        title = str(args.get("title") or "Roots Reggae Session").strip()
        genre = str(args.get("genre") or "roots-reggae").strip()
        bpm_val = int(args["bpm"]) if args.get("bpm") else None
        bars = int(args.get("bars") or 8)
        slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in title.lower()).strip("_") or "track"
        try:
            out_path = _safe_output_path(str(args.get("output_path") or ""), _ws(), f"music/{slug}.mid")
            res = await asyncio.to_thread(write_midi_file, out_path, title, genre, bpm_val, bars)
            return json.dumps(res, indent=2)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    async def music_open_in_daw(args: dict[str, Any]) -> str:
        raw_midi = str(args.get("midi_path") or "").strip()
        daw = str(args.get("daw") or "auto").strip()
        midi_file: Path | None = None
        if raw_midi:
            cand = Path(raw_midi).expanduser()
            resolved = cand.resolve() if cand.is_absolute() else (_ws() / cand).resolve()
            if not resolved.is_file():
                return json.dumps({"ok": False, "error": f"MIDI file not found: {raw_midi}"}, indent=2)
            midi_file = resolved

        cmd, daw_label, passed_path = resolve_daw_launch(daw=daw, midi_path=midi_file)
        if not cmd:
            return json.dumps(
                {"ok": False, "error": f"Could not find requested DAW '{daw}' (checked FL Studio 2026 & SoundCraft)."},
                indent=2,
            )

        if emit_overlay is not None:
            await emit_overlay(Event("overlay.update", "", {"caption": f"Openskill Agent · Opening {daw_label}..."}))

        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        await asyncio.sleep(3.5)

        return json.dumps(
            {
                "ok": True,
                "daw": daw_label,
                "midi_path": str(midi_file) if midi_file else "",
                "passed_path": passed_path,
                "fl_studio_shortcuts": {
                    "import_midi": ["ctrl", "shift", "m"],
                    "channel_rack": ["f6"],
                    "piano_roll": ["f7"],
                    "mixer": ["f9"],
                    "playlist": ["f5"],
                    "play_stop": ["space"],
                },
                "next_step": (
                    f"{daw_label} is now launching on your laptop. You MUST call desktop.see_screen next "
                    "(and desktop.wait if it is still loading) to view the real DAW window, confirm the MIDI "
                    "import dialog or open Piano Roll (F7) & Mixer (F9), drag mixer faders/notes with desktop.drag, "
                    "and press Space to play real DAW instruments. NEVER write Python math.sin WAV scripts."
                ),
            },
            indent=2,
        )

    registry.register(
        ToolSpec(
            "music.create_midi",
            "Generate a real, multi-track Standard MIDI File (.mid, SMF Type 1) with Tempo + GM Drums + Bass + Chords + Organ/Keys ready to import into FL Studio 2026, SoundCraft, or Ardour. Supports genres: roots-reggae, highlife-gospel, worship, afrobeat.",
            {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "genre": {"type": "string", "description": "roots-reggae, highlife-gospel, worship, or afrobeat"},
                    "bpm": {"type": "integer"},
                    "bars": {"type": "integer", "description": "Number of bars (default 8, max 64)"},
                    "output_path": {"type": "string"},
                },
            },
            music_create_midi,
        )
    )
    registry.register(
        ToolSpec(
            "music.open_in_daw",
            "Launch the user's real music DAW (FL Studio 2026 via Wine Z:\\ path or SoundCraft Flatpak) directly with a generated .mid file so you can arrange, mix, and play it live on screen.",
            {
                "type": "object",
                "properties": {
                    "midi_path": {"type": "string", "description": "Path to the .mid file to open in the DAW (optional)"},
                    "daw": {"type": "string", "description": "flstudio, soundcraft, or auto (default auto)"},
                },
            },
            music_open_in_daw,
        )
    )
