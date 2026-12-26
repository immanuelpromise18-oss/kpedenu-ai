"""Local offline Speech-to-Text and Text-to-Speech with barge-in support."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import re
import shutil
import tempfile
import urllib.error
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def pcm_to_wav_data_url(pcm_bytes: bytes, sample_rate: int = 24000) -> str:
    """Wrap raw 16-bit signed LE mono PCM bytes into a playable WAV data URL."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:audio/wav;base64,{b64}"


def clean_for_speech(text: str, max_chars: int = 700) -> str:
    """Strip markdown syntax so spoken replies sound natural instead of reading punctuation."""
    s = text.strip()
    s = re.sub(r"```[\s\S]*?```", " I put the code in the chat for you. ", s)
    s = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"[*_#~>|]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_chars:
        cut = s[:max_chars].rsplit(".", 1)[0]
        s = (cut + ".") if len(cut) > 120 else s[:max_chars].rsplit(" ", 1)[0] + "..."
    return s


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
            segments, _ = model.transcribe(str(audio_path), language="en")
            return " ".join(seg.text.strip() for seg in segments).strip()

        text = await asyncio.to_thread(_run)
        return {"ok": True, "backend": "faster-whisper", "text": text}

    async def synthesize_human_audio(
        self,
        text: str,
        api_key: str,
        voice_name: str = "Kore",
        timeout_s: float = 25.0,
    ) -> dict[str, Any]:
        """Generate natural human-sounding speech via Gemini neural TTS (24 kHz WAV data URL)."""
        key = api_key.strip()
        if not key:
            return {"ok": False, "error": "No API key configured for neural TTS."}
        spoken = clean_for_speech(text)
        if not spoken:
            return {"ok": False, "error": "Empty text"}

        def _request_tts() -> str:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash-preview-tts:generateContent?key={key}"
            )
            body = json.dumps(
                {
                    "contents": [{"parts": [{"text": spoken}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {"voiceName": voice_name}
                            }
                        },
                    },
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            parts = data["candidates"][0]["content"]["parts"]
            b64_pcm = parts[0]["inlineData"]["data"]
            pcm_bytes = base64.b64decode(b64_pcm)
            return pcm_to_wav_data_url(pcm_bytes, sample_rate=24000)

        try:
            data_url = await asyncio.to_thread(_request_tts)
            return {
                "ok": True,
                "audio": data_url,
                "text": spoken,
                "voice": voice_name,
                "backend": "gemini-neural-tts",
            }
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "text": spoken, "error": str(exc)}

    STT_MODELS = (
        "gemini-3.1-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.5-flash-lite",
    )

    async def transcribe_human_audio(
        self,
        audio_b64: str,
        mime_type: str,
        api_key: str,
        timeout_s: float = 25.0,
    ) -> dict[str, Any]:
        """Transcribe recorded microphone audio via Gemini multimodal STT, with faster-whisper fallback."""
        raw_b64 = str(audio_b64 or "").strip()
        if "," in raw_b64 and raw_b64.startswith("data:"):
            raw_b64 = raw_b64.split(",", 1)[1].strip()
        if not raw_b64:
            return {"ok": False, "error": "No audio captured."}

        clean_mime = str(mime_type or "audio/webm").split(";", 1)[0].strip().lower() or "audio/webm"
        key = str(api_key or "").strip()
        last_err = ""

        if key.startswith(("AIza", "AQ.")):
            prompt = (
                "Transcribe ONLY English speech spoken by the user accurately and verbatim in plain English text. "
                "Completely ignore Hindi or any other non-English language, background voices, TV, or music. "
                "Return ONLY the English words with natural punctuation. "
                "If there is no English speech (only silence, noise, or non-English audio), return exactly: SILENT"
            )

            def _try_gemini(model_name: str) -> str:
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_name}:generateContent?key={key}"
                )
                body = json.dumps(
                    {
                        "contents": [
                            {
                                "parts": [
                                    {"text": prompt},
                                    {"inlineData": {"mimeType": clean_mime, "data": raw_b64}},
                                ]
                            }
                        ]
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                parts = data["candidates"][0]["content"]["parts"]
                return str(parts[0].get("text") or "").strip()

            for model_name in self.STT_MODELS:
                try:
                    transcript = await asyncio.to_thread(_try_gemini, model_name)
                    if not transcript or transcript.upper().strip(".! ") == "SILENT":
                        return {
                            "ok": True,
                            "text": "",
                            "silent": True,
                            "backend": f"gemini-stt:{model_name}",
                        }
                    return {
                        "ok": True,
                        "text": transcript,
                        "silent": False,
                        "backend": f"gemini-stt:{model_name}",
                    }
                except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
                    last_err = f"{model_name}: {exc}"
                    continue

        # Offline fallback if faster-whisper is installed locally
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            return {
                "ok": False,
                "error": last_err
                or "Voice transcription requires internet (Gemini API) or local faster-whisper for offline use.",
            }

        ext = ".webm"
        if "ogg" in clean_mime:
            ext = ".ogg"
        elif "wav" in clean_mime:
            ext = ".wav"
        tmp_path: Path | None = None
        try:
            audio_bytes = base64.b64decode(raw_b64)
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
                tf.write(audio_bytes)
                tmp_path = Path(tf.name)
            return await self.transcribe(tmp_path)
        finally:
            if tmp_path is not None and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
