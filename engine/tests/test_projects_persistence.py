"""Tests for persistent project folders, session resumption, and dynamic workspace switching."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from engine.memory import MemoryStore
from engine.safety import SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry, register_builtin_tools


class TestProjectsPersistence(unittest.TestCase):
    def test_project_folder_and_session_persist_across_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "myagent.db"
            mem_dir = root / "memory"
            mem_dir.mkdir()
            proj_dir = root / "Ghana School Leads"

            store = MemoryStore(db_path, mem_dir)
            proj = store.create_or_open_project("Ghana School Leads", str(proj_dir))
            self.assertTrue(proj_dir.is_dir())
            sid = store.create_session(agent_id="contact-researcher", title="Accra Schools", project_id=proj["id"])
            store.touch_project_session(proj["id"], sid, "contact-researcher")
            store.append_message(sid, "user", "Find schools in Accra without a website")
            store.append_message(sid, "assistant", "", tool_calls=[{"id": "c1", "type": "function"}])
            store.append_message(sid, "assistant", "Found 12 verified schools with real phone numbers.")
            store.close()

            reopened = MemoryStore(db_path, mem_dir)
            try:
                state = reopened.get_last_state()
                self.assertTrue(state["prompt_resume"])
                self.assertIsNotNone(state["active_project"])
                self.assertEqual(state["active_project"]["name"], "Ghana School Leads")
                self.assertEqual(state["active_project"]["folder_path"], str(proj_dir.resolve()))
                self.assertEqual(state["last_session"]["id"], sid)
                self.assertEqual(state["last_session"]["agent_id"], "contact-researcher")
                self.assertIn("Found 12 verified schools", state["last_session"]["last_message_preview"])
                # Empty tool-call assistant row must be omitted from display messages
                self.assertEqual(len(state["messages"]), 2)
                self.assertEqual(state["messages"][0]["role"], "user")
                self.assertEqual(state["messages"][1]["role"], "assistant")
            finally:
                reopened.close()

    def test_dynamic_workspace_and_sentinel_root_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_a = root / "proj_a"
            proj_b = root / "proj_b"
            proj_a.mkdir()
            proj_b.mkdir()
            active = proj_a

            mem = MemoryStore(root / "test.db", root / "mem")
            skills = SkillRegistry(root / "skills")
            sentinel = SentinelPolicy(proj_a)
            tools = ToolRegistry()
            register_builtin_tools(tools, lambda: active, mem, skills)

            try:
                write_tool = tools.get("fs.write")
                read_tool = tools.get("fs.read")
                assert write_tool and read_tool

                asyncio.run(write_tool.handler({"path": "notes.md", "content": "inside A"}))
                self.assertTrue((proj_a / "notes.md").is_file())

                active = proj_b
                sentinel.set_allowed_root(proj_b)
                asyncio.run(write_tool.handler({"path": "notes.md", "content": "inside B"}))
                self.assertTrue((proj_b / "notes.md").is_file())
                self.assertEqual(asyncio.run(read_tool.handler({"path": "notes.md"})), "inside B")
                self.assertEqual(sentinel.evaluate("fs.write", {"path": "notes.md"}).risk.value, "medium")
                self.assertEqual(
                    sentinel.evaluate("fs.write", {"path": str(proj_a / "notes.md")}).risk.value,
                    "high",
                )
            finally:
                mem.close()


if __name__ == "__main__":
    unittest.main()
