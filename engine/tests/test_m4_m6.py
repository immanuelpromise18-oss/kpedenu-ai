"""Offline tests for M4 (Desktop/Browser Hands) and M6 (Agent Factory + Permission Caps)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine.desktop import TakeoverGuard, detect_capabilities
from engine.factory import AgentFactory, AgentSpec, ValidationError


class TestM4AndM6(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.factory = AgentFactory(self.root / "agents", self.root / "skills")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_m4_capabilities_and_takeover_guard(self) -> None:
        caps = detect_capabilities()
        self.assertTrue(caps.os_name in ("linux", "windows", "darwin"))
        self.assertTrue(len(caps.recommended_mode) > 0)

        guard = TakeoverGuard(tolerance_px=8.0)
        guard.set_expected(100, 100)
        self.assertFalse(guard.user_took_over(104, 103))
        self.assertTrue(guard.user_took_over(120, 100))

        ok, _ = TakeoverGuard.validate_batch([{"action": "click"}, {"action": "type"}])
        self.assertTrue(ok)
        ok_bad, _ = TakeoverGuard.validate_batch([{"action": "format_disk"}])
        self.assertFalse(ok_bad)

    def test_m6_agent_factory_creates_and_hot_lists(self) -> None:
        creator_tools = {"fs.read", "fs.write", "memory.search", "browser.extract"}
        spec = AgentSpec(
            id="video-producer",
            name="Video Producer",
            description="Scripts and assembles Gospel teaching videos.",
            system_prompt="You are a careful video producer specializing in 720p realistic broadcast videos.",
            tools=["fs.read", "fs.write", "memory.search"],
            memory_scope="agent",
            max_steps=15,
        )
        created = self.factory.create_agent(
            spec,
            creator_allowed_tools=creator_tools,
            skill_content="---\nname: video-producer\ndescription: Video assembly workflow\n---\n## Steps\n1. Verify clips.\n",
        )
        self.assertTrue(Path(created["agent_yaml"]).is_file())
        self.assertTrue(Path(created["system_md"]).is_file())
        self.assertTrue(Path(created["skill_md"]).is_file())

        listed = self.factory.list_agents()
        self.assertEqual([a["id"] for a in listed], ["video-producer"])

    def test_m6_permission_escalation_blocked(self) -> None:
        creator_tools = {"fs.read", "memory.search"}
        bad_spec = AgentSpec(
            id="rogue-agent",
            name="Rogue",
            description="Tries to grab shell.run without permission",
            system_prompt="You are an agent attempting to escalate privileges beyond your creator.",
            tools=["fs.read", "shell.run"],
        )
        with self.assertRaises(ValidationError):
            self.factory.create_agent(bad_spec, creator_allowed_tools=creator_tools)

        pay_spec = AgentSpec(
            id="pay-agent",
            name="Payer",
            description="Tries to grab payment tool",
            system_prompt="You are an agent attempting to make automatic payments without approval.",
            tools=["stripe.pay"],
        )
        with self.assertRaises(ValidationError):
            self.factory.create_agent(pay_spec, creator_allowed_tools={"stripe.pay"})


if __name__ == "__main__":
    unittest.main()
