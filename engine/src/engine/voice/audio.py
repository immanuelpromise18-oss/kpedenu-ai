"""Local offline Speech-to-Text and Text-to-Speech with barge-in support."""

from __future__ import annotations

import asyncio
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class VoiceCapabilities:
    stt_backend: str
    tts_backend: str
    offline_ready: bool


def detect_voice_capabilities() -> VoiceCapabilities:
    stt = "none"
    try:
        import faster_whisper  # noqa: F401
        stt = "faster-whisper"
    except ImportError:
        if shutil.which("whisper"):
            stt = "whisper-cli"

    tts = "none"
    for candidate in ("piper", "espeak-ng", "espeak", "spd-say", "say"):
        if shutil.which(candidate):
            tts = candidate
            break

    return VoiceCapabilities(
        stt_backend=stt,
        tts_backend=tts,
        offline_ready=(stt != "none" or tts != "none"),
    )


class LocalVoiceEngine:
    """Runs local offline TTS/STT with instant barge-in cancellation."""

    def __init__(self) -> None:
        self._active_tts: asyncio.subprocess.Process | None = None

    def stop_speaking(self) -> bool:
        """Barge-in: immediately interrupt active speech."""
        if self._active_tts and self._active_tts.returncode is None:
            self._active_tts.terminate()
            self._active_tts = None
            return True
        return False

    async def speak(self, text: str) -> dict[str, Any]:
        self.stop_speaking()
        caps = detect_voice_capabilities()
        if caps.tts_backend == "none":
            return {
                "ok": False,
                "error": "No local TTS binary found. Install piper or espeak-ng for 100% offline voice.",
            }
        clean = text.strip()[:1200]
        if not clean:
            return {"ok": False, "error": "Empty text"}

        cmd: list[str]
        if caps.tts_backend in ("espeak-ng", "espeak"):
            cmd = [caps.tts_backend, clean]
        elif caps.tts_backend == "spd-say":
            cmd = ["spd-say", "--wait", clean]
        elif caps.tts_backend == "say":
            cmd = ["say", clean]
        else:
            return {"ok": False, "error": f"Configure voice model path for {caps.tts_backend}"}

        self._active_tts = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, err = await self._active_tts.communicate()
        rc = self._active_tts.returncode
        self._active_tts = None
        return {"ok": rc == 0, "backend": caps.tts_backend, "stderr": err.decode("utf-8", errors="replace")[:200]}

    async def transcribe(self, audio_path: Path) -> dict[str, Any]:
        if not audio_path.is_file():
            return {"ok": False, "error": f"Audio file not found: {audio_path}"}
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            return {
                "ok": False,
                "error": "faster-whisper is not installed. Run: pip install faster-whisper",
            }

        def _run() -> str:
            model = WhisperModel("base", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(str(audio_path))
            return " ".join(seg.text.strip() for seg in segments).strip()

        text = await asyncio.to_thread(_run)
        return {"ok": True, "backend": "faster-whisper", "text": text}
