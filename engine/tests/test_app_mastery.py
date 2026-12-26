"""Offline-safe unit tests for universal desktop App Mastery and coordinate-grid vision."""

from __future__ import annotations

import asyncio
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from engine.desktop.wayland import draw_coordinate_grid_overlay
from engine.safety import RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry
from engine.tools.app_knowledge import register_app_knowledge_tools

REPO_ROOT = Path(__file__).resolve().parents[2]


class TestAppMastery(unittest.TestCase):
    def test_coordinate_grid_overlay_draws_and_preserves_size(self) -> None:
        base = Image.new("RGB", (800, 600), color=(20, 24, 36))
        buf = io.BytesIO()
        base.save(buf, format="JPEG", quality=90)
        raw = buf.getvalue()

        annotated = draw_coordinate_grid_overlay(raw, logical_w=1600, logical_h=1200, step=200)
        self.assertEqual(annotated[:2], b"\xff\xd8")
        out_img = Image.open(io.BytesIO(annotated))
        self.assertEqual(out_img.size, (800, 600))
        self.assertNotEqual(out_img.tobytes(), Image.open(io.BytesIO(raw)).tobytes())

    def test_seeded_fl_studio_guide_and_save_new_guide(self) -> None:
        reg = ToolRegistry()
        register_app_knowledge_tools(reg, memory_dir=REPO_ROOT / "memory")
        get_tool = reg.get("app.get_guide")
        assert get_tool is not None

        res = json.loads(asyncio.run(get_tool.handler({"app_name": "fl studio 2026"})))
        self.assertTrue(res["ok"])
        self.assertTrue(res["found"])
        self.assertEqual(res["guide_id"], "fl-studio-2026")
        self.assertIn("Ctrl+Shift+M", res["guide"])
        self.assertIn("F6", res["guide"])
        self.assertIn("F7", res["guide"])
        self.assertIn("F9", res["guide"])

        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp) / "memory"
            mem.mkdir()
            temp_reg = ToolRegistry()
            register_app_knowledge_tools(temp_reg, memory_dir=mem)
            save_tool = temp_reg.get("app.save_guide")
            temp_get = temp_reg.get("app.get_guide")
            res_tool = temp_reg.get("app.research_app")
            assert save_tool and temp_get and res_tool

            saved = json.loads(
                asyncio.run(
                    save_tool.handler(
                        {
                            "app_name": "Blender 4.2",
                            "summary": "3D modeling and animation suite.",
                            "shortcuts": "G grab, R rotate, S scale",
                        }
                    )
                )
            )
            self.assertTrue(saved["ok"])
            self.assertTrue(Path(saved["guide_path"]).is_file())

            # Traversal names are safely slugified inside memory/app_guides/
            trav = json.loads(
                asyncio.run(save_tool.handler({"app_name": "../../etc/passwd", "summary": "safe"}))
            )
            self.assertTrue(trav["ok"])
            self.assertEqual(Path(trav["guide_path"]).parent, (mem / "app_guides").resolve())

            fetched = json.loads(asyncio.run(temp_get.handler({"app_name": "blender"})))
            self.assertTrue(fetched["found"])
            self.assertIn("G grab", fetched["guide"])

            # Offline research gracefully handles no internet without crashing
            with patch("engine.tools.app_knowledge.search_wikipedia_sync", return_value={"ok": False, "error": "offline", "results": []}):
                research = json.loads(asyncio.run(res_tool.handler({"app_name": "CustomCAD"})))
            self.assertTrue(research["ok"])
            self.assertIn("next_step", research)

            sentinel = SentinelPolicy(Path(tmp))
            for name in ("app.get_guide", "app.research_app", "app.save_guide"):
                v = sentinel.evaluate(name, {"app_name": "blender"})
                self.assertEqual(v.risk, RiskLevel.LOW)
                self.assertFalse(v.requires_approval)

    def test_app_mastery_skill_loads(self) -> None:
        skills = SkillRegistry(REPO_ROOT / "skills")
        names = {s.name for s in skills.list_index()}
        self.assertIn("app-mastery", names)


if __name__ == "__main__":
    unittest.main()
