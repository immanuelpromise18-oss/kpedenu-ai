"""Offline-safe unit tests for real multi-track MIDI export and Wayland mouse drag."""

from __future__ import annotations

import asyncio
import json
import py_compile
import struct
import tempfile
import unittest
from pathlib import Path

from engine.desktop.wayland import WaylandPortalClient
from engine.factory import AgentFactory
from engine.safety import RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry
from engine.tools.hands_and_factory import register_hands_and_factory_tools
from engine.tools.music_tools import linux_path_to_wine_path, register_music_tools, write_midi_file


class TestMusicAndDrag(unittest.TestCase):
    def test_write_midi_reggae_and_highlife_smf_type1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reggae_path = root / "zion_dub.mid"
            res = write_midi_file(reggae_path, title="Zion Dub", genre="roots-reggae", bpm=74, bars=8)
            self.assertTrue(res["ok"])
            raw = reggae_path.read_bytes()
            self.assertEqual(raw[:4], b"MThd")
            header_len, fmt, n_tracks, tpqn = struct.unpack(">IHHH", raw[4:14])
            self.assertEqual(header_len, 6)
            self.assertEqual(fmt, 1)
            self.assertEqual(n_tracks, 5)  # Tempo + Drums + Bass + Chords + Organ
            self.assertEqual(tpqn, 480)
            self.assertEqual(raw.count(b"MTrk"), 5)

            hl_path = root / "praise_highlife.mid"
            res_hl = write_midi_file(hl_path, title="Praise", genre="highlife-gospel", bars=4)
            self.assertTrue(res_hl["ok"])
            self.assertEqual(res_hl["bpm"], 112)
            self.assertTrue(hl_path.read_bytes().startswith(b"MThd"))

    def test_music_tool_traversal_block_and_sentinel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            reg = ToolRegistry()
            register_music_tools(reg, workspace_getter=lambda: ws)
            tool = reg.get("music.create_midi")
            assert tool is not None
            bad = json.loads(asyncio.run(tool.handler({"title": "X", "output_path": "../evil.mid"})))
            self.assertFalse(bad["ok"])
            self.assertIn("active workspace", bad["error"])

            sentinel = SentinelPolicy(ws)
            v = sentinel.evaluate("music.create_midi", {"genre": "roots-reggae"})
            self.assertEqual(v.risk, RiskLevel.LOW)
            self.assertFalse(v.requires_approval)

            self.assertIsNotNone(reg.get("music.open_in_daw"))
            v_daw = sentinel.evaluate("music.open_in_daw", {"daw": "flstudio"})
            self.assertEqual(v_daw.risk, RiskLevel.LOW)
            self.assertFalse(v_daw.requires_approval)
            self.assertEqual(
                linux_path_to_wine_path(ws / "song.mid"),
                "Z:" + str((ws / "song.mid").resolve()).replace("/", "\\"),
            )

    def test_portal_helper_and_desktop_drag_registered(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        helper = repo_root / "engine" / "src" / "engine" / "desktop" / "portal_helper.py"
        py_compile.compile(str(helper), doraise=True)

        reg = ToolRegistry()
        register_hands_and_factory_tools(
            reg,
            AgentFactory(repo_root / "agents", repo_root / "skills"),
            SkillRegistry(repo_root / "skills"),
            wayland_client=WaylandPortalClient(),
        )
        self.assertIsNotNone(reg.get("desktop.drag"))
        sentinel = SentinelPolicy(repo_root)
        v = sentinel.evaluate("desktop.drag", {"x1": 100, "y1": 200, "x2": 100, "y2": 350})
        self.assertEqual(v.risk, RiskLevel.LOW)
        self.assertFalse(v.requires_approval)


if __name__ == "__main__":
    unittest.main()
