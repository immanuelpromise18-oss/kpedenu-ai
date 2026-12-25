"""Video Learning Engine: extract transcripts from YouTube or local videos & save implementation reports."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from engine.memory import MemoryStore
from engine.tools.registry import ToolRegistry, ToolSpec
from engine.voice import LocalVoiceEngine

_YT_ID_RE = re.compile(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})")


def parse_youtube_id(url: str) -> str | None:
    m = _YT_ID_RE.search(url)
    return m.group(1) if m else None


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "video-report"


def _fetch_youtube_metadata_and_captions(url: str) -> dict[str, Any]:
    vid = parse_youtube_id(url)
    if not vid:
        return {"ok": False, "error": f"Could not parse YouTube video ID from: {url}"}

    watch_url = f"https://www.youtube.com/watch?v={vid}"
    req = urllib.request.Request(
        watch_url,
        headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"},
    )
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")

    title_match = re.search(r"<title>(.*?)</title>", html, re.DOTALL)
    title = title_match.group(1).replace(" - YouTube", "").strip() if title_match else f"YouTube {vid}"

    # Look for ytInitialPlayerResponse captionTracks
    cap_match = re.search(r'"captionTracks":(\[.*?\])', html)
    if not cap_match:
        return {
            "ok": False,
            "video_id": vid,
            "title": title,
            "error": "No public captions found on page (try installing yt-dlp or downloading the video for local Whisper transcription).",
        }

    tracks = json.loads(cap_match.group(1))
    chosen = next((t for t in tracks if str(t.get("languageCode", "")).startswith("en")), tracks[0])
    base_url = chosen.get("baseUrl", "")
    if not base_url:
        return {"ok": False, "video_id": vid, "title": title, "error": "Caption track missing URL."}

    cap_xml = urllib.request.urlopen(base_url, timeout=20).read().decode("utf-8", errors="replace")
    root = ET.fromstring(cap_xml)
    lines = ["".join(node.itertext()).strip() for node in root.findall(".//text") if "".join(node.itertext()).strip()]
    transcript = " ".join(lines)
    return {
        "ok": True,
        "source": watch_url,
        "video_id": vid,
        "title": title,
        "language": chosen.get("languageCode", "en"),
        "transcript": transcript[:30000],
    }


def register_video_learner_tools(
    registry: ToolRegistry,
    workspace: Path,
    memory: MemoryStore,
) -> None:
    ws = workspace.resolve()
    voice = LocalVoiceEngine()

    async def video_extract_transcript(args: dict[str, Any]) -> str:
        source = str(args["source"]).strip()
        if source.startswith("http://") or source.startswith("https://"):
            if parse_youtube_id(source):
                # Try direct YouTube caption extraction first (zero dependencies)
                try:
                    res = await asyncio.to_thread(_fetch_youtube_metadata_and_captions, source)
                    if res.get("ok"):
                        return json.dumps(res, indent=2)
                except Exception as exc:  # noqa: BLE001
                    res = {"ok": False, "error": str(exc)}

                # Fallback to yt-dlp if installed
                ytdlp = shutil.which("yt-dlp")
                if ytdlp:
                    with tempfile.TemporaryDirectory() as tmp:
                        proc = await asyncio.create_subprocess_exec(
                            ytdlp,
                            "--skip-download",
                            "--write-auto-sub",
                            "--sub-lang",
                            "en",
                            "--convert-subs",
                            "srt",
                            "-o",
                            f"{tmp}/vid.%(ext)s",
                            source,
                            stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.PIPE,
                        )
                        await proc.communicate()
                        srts = list(Path(tmp).glob("*.srt"))
                        if srts:
                            raw = srts[0].read_text(encoding="utf-8", errors="replace")
                            cleaned = re.sub(r"\d+\n\d{2}:\d{2}:\d{2},\d{3} --> .*?\n", "", raw)
                            cleaned = re.sub(r"\s+", " ", cleaned).strip()
                            return json.dumps({"ok": True, "source": source, "transcript": cleaned[:30000]}, indent=2)
                return json.dumps(res, indent=2)
            return json.dumps({"ok": False, "error": "URL is not a recognized YouTube video URL."})

        # Local video/audio file -> ffmpeg + local faster-whisper (100% offline!)
        path = Path(source)
        if not path.is_absolute():
            path = (ws / path).resolve()
        if not path.is_file():
            return json.dumps({"ok": False, "error": f"Local video file not found: {path}"})

        if path.suffix.lower() in (".wav", ".mp3", ".m4a", ".ogg"):
            res = await voice.transcribe(path)
            return json.dumps(res, indent=2)

        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            return json.dumps({"ok": False, "error": "ffmpeg is required to extract audio from local video files."})

        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "audio.wav"
            proc = await asyncio.create_subprocess_exec(
                ffmpeg, "-y", "-i", str(path), "-ar", "16000", "-ac", "1", str(wav_path),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            if not wav_path.is_file():
                return json.dumps({"ok": False, "error": "ffmpeg failed to extract audio track."})
            res = await voice.transcribe(wav_path)
            res["source"] = str(path)
            return json.dumps(res, indent=2)

    async def video_save_report(args: dict[str, Any]) -> str:
        title = str(args["title"]).strip()
        source = str(args.get("source") or "").strip()
        summary = str(args["summary"]).strip()
        key_lessons = list(args.get("key_lessons") or [])
        implementation_steps = list(args.get("implementation_steps") or [])

        reports_dir = ws / "docs" / "video_reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        out_path = reports_dir / f"{_slugify(title)}.md"

        md_lines = [
            f"# Video Learning Report: {title}",
            f"**Source:** {source}" if source else "",
            "",
            "## Executive Summary",
            summary,
            "",
            "## Key Lessons & Techniques",
            *[f"- {item}" for item in key_lessons],
            "",
            "## Implementation Plan",
            *[f"{i}. {step}" for i, step in enumerate(implementation_steps, 1)],
        ]
        out_path.write_text("\n".join(line for line in md_lines if line is not None) + "\n", encoding="utf-8")

        # Persist learned knowledge into long-term SQLite FTS5 memory!
        mem_summary = f"Video '{title}' ({source}): {summary[:300]}"
        mid = memory.add_memory(mem_summary, tags=["video-learning", _slugify(title)], importance=7)
        return json.dumps({"ok": True, "report_path": str(out_path), "memory_id": mid}, indent=2)

    registry.register(
        ToolSpec(
            "video.extract_transcript",
            "Extract the transcript from a YouTube URL or a local video/audio file (offline via ffmpeg + faster-whisper).",
            {
                "type": "object",
                "properties": {
                    "source": {"type": "string", "description": "YouTube video URL or path to a local video/audio file"},
                },
                "required": ["source"],
            },
            video_extract_transcript,
        )
    )
    registry.register(
        ToolSpec(
            "video.save_report",
            "Save a structured Video Learning Report to docs/video_reports/ and store key lessons in long-term memory.",
            {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "source": {"type": "string"},
                    "summary": {"type": "string"},
                    "key_lessons": {"type": "array", "items": {"type": "string"}},
                    "implementation_steps": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "summary", "key_lessons", "implementation_steps"],
            },
            video_save_report,
        )
    )
