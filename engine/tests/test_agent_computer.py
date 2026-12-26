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
        with tempfile.TemporaryDirectory() as tmp:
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


if __name__ == "__main__":
    unittest.main()
