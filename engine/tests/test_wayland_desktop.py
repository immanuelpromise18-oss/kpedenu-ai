"""Offline-safe unit tests for GNOME Wayland live desktop vision and input tools."""

from __future__ import annotations

import json
import py_compile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.desktop.wayland import (
    KEYSYM_MAP,
    WaylandPortalClient,
    analyze_screen_with_vision,
    bgra_to_jpeg_data_url,
    normalize_keys,
)
from engine.factory import AgentFactory
from engine.safety import RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry
from engine.tools.hands_and_factory import register_hands_and_factory_tools


class _FakeHTTPResp:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> "_FakeHTTPResp":
        return self

    def __exit__(self, *_: object) -> None:
        return None


class TestWaylandDesktop(unittest.TestCase):
    def test_portal_helper_compiles(self) -> None:
        helper_path = Path(__file__).resolve().parents[1] / "src" / "engine" / "desktop" / "portal_helper.py"
        py_compile.compile(str(helper_path), doraise=True)

    def test_normalize_keys(self) -> None:
        self.assertEqual(normalize_keys(["ctrl", "s"]), [KEYSYM_MAP["ctrl"], "s"])
        self.assertEqual(normalize_keys(["alt", "tab"]), [KEYSYM_MAP["alt"], KEYSYM_MAP["tab"]])
        self.assertEqual(normalize_keys(["enter", "space"]), [KEYSYM_MAP["enter"], KEYSYM_MAP["space"]])

    def test_bgra_to_jpeg_and_downscale(self) -> None:
        w, h = 1600, 900
        bgra = bytes([40, 20, 10, 255]) * (w * h)
        jpeg_bytes, data_url, out_w, out_h = bgra_to_jpeg_data_url(bgra, w, h, max_width=1280)
        self.assertEqual(jpeg_bytes[:2], b"\xff\xd8")
        self.assertTrue(data_url.startswith("data:image/jpeg;base64,"))
        self.assertEqual(out_w, 1280)
        self.assertEqual(out_h, 720)

    def test_analyze_screen_gemini_and_ollama_fallback(self) -> None:
        fake_jpeg = b"\xff\xd8\xff\xe0fake"
        captured_prompt: list[str] = []

        def fake_gemini(req, timeout=25.0):  # noqa: ANN001
            body = json.loads(req.data.decode("utf-8"))
            captured_prompt.append(body["contents"][0]["parts"][0]["text"])
            return _FakeHTTPResp(
                {"candidates": [{"content": {"parts": [{"text": "SoundCraft open. Play at (640, 680)."}]}}]}
            )

        with patch("urllib.request.urlopen", side_effect=fake_gemini):
            res = analyze_screen_with_vision(fake_jpeg, 1920, 1080, "Where is Play?", "AQ.test-key")
        self.assertTrue(res["ok"])
        self.assertIn("SoundCraft", res["analysis"])
        self.assertTrue(res["backend"].startswith("gemini-vision:"))
        self.assertIn("(x, y)", captured_prompt[0])
        self.assertIn("Next Best Action", captured_prompt[0])

        with patch(
            "urllib.request.urlopen",
            return_value=_FakeHTTPResp(
                {"model": "qwen3-vl:2b-instruct", "message": {"content": "Desktop visible."}}
            ),
        ):
            res_off = analyze_screen_with_vision(fake_jpeg, 1920, 1080, "What is open?", "")
        self.assertTrue(res_off["ok"])
        self.assertEqual(res_off["analysis"], "Desktop visible.")
        self.assertTrue(res_off["backend"].startswith("ollama-vision:"))

    def test_registration_and_sentinel(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        reg = ToolRegistry()
        register_hands_and_factory_tools(
            reg,
            AgentFactory(repo_root / "agents", repo_root / "skills"),
            SkillRegistry(repo_root / "skills"),
            wayland_client=WaylandPortalClient(),
        )
        expected = ("desktop.see_screen", "desktop.click", "desktop.type", "desktop.press_keys", "desktop.scroll", "desktop.wait")
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = SentinelPolicy(Path(tmp))
            for name in expected:
                self.assertIsNotNone(reg.get(name), f"Missing tool: {name}")
                v = sentinel.evaluate(name, {"x": 100, "y": 100, "text": "hi", "keys": ["enter"]})
                self.assertEqual(v.risk, RiskLevel.LOW)
                self.assertFalse(v.requires_approval)


if __name__ == "__main__":
    unittest.main()
