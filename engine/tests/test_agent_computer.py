"""Tests for the isolated Agent Computer sandbox and human neural voice helpers."""

from __future__ import annotations

import asyncio
import base64
import tempfile
import unittest
from pathlib import Path

from engine.computer import AgentComputer
from engine.protocol import Event
from engine.safety import RiskLevel, SentinelPolicy
from engine.voice import clean_for_speech, pcm_to_wav_data_url


class TestAgentComputerAndVoice(unittest.TestCase):
    def test_isolated_workspace_and_terminal_stream(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            events: list[Event] = []

            async def emit(ev: Event) -> None:
                events.append(ev)

            comp = AgentComputer(root, emit=emit)
            self.assertTrue(comp.workspace_dir.is_dir())
            res = asyncio.run(comp.run_terminal("pwd"))
            self.assertTrue(res["ok"])
            self.assertIn(str(comp.workspace_dir), res["output"])
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].type, "computer.terminal")

    def test_live_chromium_frame_capture_offline(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            events: list[Event] = []

            async def emit(ev: Event) -> None:
                events.append(ev)

            async def _run() -> dict:
                comp = AgentComputer(root, emit=emit)
                try:
                    return await comp.open_url("data:text/html,<h1>Agent Computer Live</h1>")
                finally:
                    await comp.close()

            res = asyncio.run(_run())
            self.assertTrue(res["ok"])
            self.assertIn("Agent Computer Live", res["text_preview"])
            frames = [e for e in events if e.type == "computer.frame"]
            self.assertGreaterEqual(len(frames), 1)
            self.assertTrue(frames[0].payload["image"].startswith("data:image/jpeg;base64,"))
            self.assertEqual(frames[0].payload["width"], 1280)
            self.assertEqual(frames[0].payload["height"], 720)

    def test_sentinel_rules_for_agent_computer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = SentinelPolicy(Path(tmp))
            browse_v = sentinel.evaluate("computer.open_url", {"url": "https://example.com"})
            self.assertEqual(browse_v.risk, RiskLevel.LOW)
            self.assertFalse(browse_v.requires_approval)

            rm_v = sentinel.evaluate("computer.run_terminal", {"command": "rm -rf /"})
            self.assertEqual(rm_v.risk, RiskLevel.HIGH)
            self.assertTrue(rm_v.requires_approval)
            self.assertFalse(rm_v.allow_voice_approval)
            self.assertEqual(rm_v.human_title, "Delete files permanently")

            web_cmd = "python3 -c \"import urllib.request; urllib.request.urlopen('https://lite.duckduckgo.com/lite/')\""
            comp_web_v = sentinel.evaluate("computer.run_terminal", {"command": web_cmd})
            self.assertEqual(comp_web_v.risk, RiskLevel.LOW)
            self.assertFalse(comp_web_v.requires_approval)

            web_v = sentinel.evaluate("shell.run", {"command": web_cmd})
            self.assertEqual(web_v.risk, RiskLevel.MEDIUM)
            self.assertTrue(web_v.requires_approval)
            self.assertEqual(web_v.human_title, "Fetch data from the web")
            self.assertIn("lite.duckduckgo.com", web_v.human_message)

    def test_pcm_to_wav_and_clean_for_speech(self) -> None:
        fake_pcm = b"\x00\x00" * 240  # 10ms silence at 24 kHz 16-bit mono
        url = pcm_to_wav_data_url(fake_pcm, sample_rate=24000)
        self.assertTrue(url.startswith("data:audio/wav;base64,"))
        raw = base64.b64decode(url.split(",", 1)[1])
        self.assertEqual(raw[:4], b"RIFF")
        self.assertEqual(raw[8:12], b"WAVE")

        cleaned = clean_for_speech("## Hello **Promise**! Check [this link](https://example.com) and `code`.")
        self.assertNotIn("**", cleaned)
        self.assertNotIn("https://", cleaned)
        self.assertIn("Hello Promise", cleaned)
        self.assertIn("this link", cleaned)

    def test_list_uploads_and_format_attachments(self) -> None:
        import json
        from engine.computer import AgentComputer
        from engine.server import _format_attachments
        from engine.tools import ToolRegistry
        from engine.tools.computer_tools import register_computer_tools

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            uploads = root / ".agent_computer" / "uploads"
            uploads.mkdir(parents=True)
            txt = uploads / "contract.md"
            txt.write_text("# NDA Draft\nConfidentiality term: 2 years.", encoding="utf-8")
            pdf = uploads / "deck.pdf"
            pdf.write_bytes(b"%PDF-1.4 fake")

            outside = root / "secret.txt"
            outside.write_text("TOP_SECRET_DO_NOT_INLINE", encoding="utf-8")

            comp = AgentComputer(root)
            tools = ToolRegistry()
            register_computer_tools(tools, comp)
            spec = tools.get("computer.list_uploads")
            assert spec is not None
            listed = json.loads(asyncio.run(spec.handler({})))
            self.assertTrue(listed["ok"])
            names = {f["name"] for f in listed["files"]}
            self.assertEqual(names, {"contract.md", "deck.pdf"})

            formatted = _format_attachments(
                [
                    {"name": "contract.md", "path": str(txt), "size": txt.stat().st_size},
                    {"name": "deck.pdf", "path": str(pdf), "size": pdf.stat().st_size},
                    {"name": "secret.txt", "path": str(outside), "size": outside.stat().st_size},
                ],
                uploads,
            )
            self.assertIn("Confidentiality term: 2 years.", formatted)
            self.assertIn("deck.pdf", formatted)
            self.assertNotIn("TOP_SECRET_DO_NOT_INLINE", formatted)

    def test_preview_csv_file_and_pkill_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_file = root / "accra_schools.csv"
            csv_file.write_text(
                "Name,Phone,City\nNova Hill School,+233 54 391 0329,Accra\nUniversal Preparatory,0242009999,Accra\n",
                encoding="utf-8",
            )

            sentinel = SentinelPolicy(root)
            pkill_v = sentinel.evaluate("computer.run_terminal", {"command": "pkill -f python3"})
            self.assertEqual(pkill_v.risk, RiskLevel.HIGH)
            self.assertTrue(pkill_v.requires_approval)
            self.assertFalse(pkill_v.allow_voice_approval)

            prev_v = sentinel.evaluate("computer.preview_file", {"path": "leads.csv"})
            self.assertEqual(prev_v.risk, RiskLevel.LOW)
            self.assertFalse(prev_v.requires_approval)

            events: list[Event] = []

            async def emit(ev: Event) -> None:
                events.append(ev)

            async def _run() -> dict:
                comp = AgentComputer(root, emit=emit)
                try:
                    return await comp.preview_file(str(csv_file), title="Accra Schools")
                finally:
                    await comp.close()

            res = asyncio.run(_run())
            self.assertTrue(res["ok"])
            self.assertTrue(res["url"].startswith("file://"))
            self.assertIn("Nova Hill School", res["text_preview"])
            self.assertIn("+233 54 391 0329", res["text_preview"])
            frames = [e for e in events if e.type == "computer.frame"]
            self.assertGreaterEqual(len(frames), 1)
            self.assertFalse(str(frames[0].payload.get("url") or "").startswith("chrome-error://"))

    def test_transcribe_human_audio_strips_mime_and_handles_silence(self) -> None:
        import json
        from unittest.mock import patch
        from engine.voice import LocalVoiceEngine

        class _FakeResp:
            def __init__(self, text: str) -> None:
                self._raw = json.dumps(
                    {"candidates": [{"content": {"parts": [{"text": text}]}}]}
                ).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *_: object) -> None:
                return None

        engine = LocalVoiceEngine()
        captured_mimes: list[str] = []
        captured_prompts: list[str] = []

        def fake_speech(req, timeout=25.0):  # noqa: ANN001
            payload = json.loads(req.data.decode("utf-8"))
            captured_prompts.append(payload["contents"][0]["parts"][0]["text"])
            captured_mimes.append(payload["contents"][0]["parts"][1]["inlineData"]["mimeType"])
            return _FakeResp("Hello Kpedenu")

        fake_b64 = base64.b64encode(b"fake-audio-bytes").decode("ascii")
        with patch("urllib.request.urlopen", side_effect=fake_speech):
            res = asyncio.run(
                engine.transcribe_human_audio(
                    f"data:audio/webm;codecs=opus;base64,{fake_b64}",
                    "audio/webm;codecs=opus",
                    "AQ.test-key",
                )
            )
        self.assertTrue(res["ok"])
        self.assertEqual(res["text"], "Hello Kpedenu")
        self.assertFalse(res["silent"])
        self.assertEqual(captured_mimes, ["audio/webm"])
        self.assertIn("ONLY English", captured_prompts[0])
        self.assertIn("Hindi", captured_prompts[0])

        with patch("urllib.request.urlopen", side_effect=lambda req, timeout=25.0: _FakeResp("SILENT")):
            silent_res = asyncio.run(
                engine.transcribe_human_audio(fake_b64, "audio/wav", "AQ.test-key")
            )
        self.assertTrue(silent_res["ok"])
        self.assertTrue(silent_res["silent"])
        self.assertEqual(silent_res["text"], "")


if __name__ == "__main__":
    unittest.main()
