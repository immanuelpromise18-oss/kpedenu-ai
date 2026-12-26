"""Tests for the full specialist agent suite, persona switching, and server reload list."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from engine.config import EngineConfig
from engine.factory import AgentFactory
from engine.loop import AgentLoop
from engine.memory import MemoryStore
from engine.providers import ModelRouter
from engine.safety import RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_AGENTS = {
    "default",
    "research-analyst",
    "data-analyst",
    "music-producer",
    "planner",
    "business-planner",
    "content-planner",
    "software-engineer",
    "recommendation-advisor",
    "security-expert",
    "social-media-marketer",
    "contact-researcher",
    "client-finder",
    "video-editor",
    "brand-designer",
    "video-learner",
    "legal-counsel",
    "compliance-officer",
    "team-lead",
    "sourcing-expert",
    "ecommerce-expert",
    "shopify-dropshipper",
    "deal-negotiator",
    "product-manager",
    "financial-expert",
    "code-reviewer",
    "seo-geo-specialist",
    "hr-operations",
}


class TestSpecialists(unittest.TestCase):
    def test_all_16_specialist_agents_exist(self) -> None:
        factory = AgentFactory(REPO_ROOT / "agents", REPO_ROOT / "skills")
        found = {a["id"] for a in factory.list_agents()}
        missing = EXPECTED_AGENTS - found
        self.assertEqual(missing, set(), f"Missing specialist agents: {missing}")
        self.assertGreaterEqual(len(found), 28)

    def test_new_skills_load_in_registry(self) -> None:
        skills = SkillRegistry(REPO_ROOT / "skills")
        names = {s.name for s in skills.list_index()}
        self.assertTrue(
            {
                "data-analysis",
                "daw-music-production",
                "recommendation-engine",
                "business-planning",
                "contact-finder",
                "contract-review",
                "legal-compliance",
                "multi-agent-team-lead",
                "product-sourcing",
                "ecommerce-operations",
                "shopify-store-builder",
                "deal-negotiation",
                "product-management",
                "financial-modeling",
                "code-document-review",
                "seo-geo-growth",
                "hr-operations-workflow",
            }.issubset(names)
        )

    def test_loop_loads_specialist_prompt_and_blocks_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = EngineConfig(
                repo_root=REPO_ROOT,
                workspace_dir=root,
                db_path=root / "t.db",
                memory_dir=REPO_ROOT / "memory",
                skills_dir=REPO_ROOT / "skills",
                agents_dir=REPO_ROOT / "agents",
            )
            mem = MemoryStore(cfg.db_path, cfg.memory_dir)
            try:
                loop = AgentLoop(cfg, ModelRouter([]), mem, SkillRegistry(cfg.skills_dir), ToolRegistry(), SentinelPolicy(root))
                prompt = loop._build_system_prompt("contact-researcher")
                self.assertIn("Client & Customer Contact Finder", prompt)
                self.assertIn("Active Agent", prompt)
                self.assertIn("contact-researcher", prompt)

                data_prompt = loop._build_system_prompt("data-analyst")
                self.assertIn("Data Analyst", data_prompt)
                self.assertIn("computer.preview_file", data_prompt)

                tl_prompt = loop._build_system_prompt("team-lead")
                self.assertIn("Team Lead", tl_prompt)
                self.assertIn("plan.update", tl_prompt)

                src_prompt = loop._build_system_prompt("sourcing-expert")
                self.assertIn("Product Sourcing Expert", src_prompt)
                self.assertIn("draft.create", src_prompt)

                # Path traversal must safely fall back to default persona
                safe_prompt = loop._build_system_prompt("../etc")
                self.assertIn("Openskill Agent", safe_prompt)
                self.assertNotIn("Active Agent", safe_prompt)
            finally:
                mem.close()

    def test_sentinel_allows_agent_delegate_tool(self) -> None:
        sentinel = SentinelPolicy(REPO_ROOT)
        verdict = sentinel.evaluate("agent.delegate", {"agent_id": "research-analyst", "task": "Summarize"})
        self.assertEqual(verdict.risk, RiskLevel.LOW)
        self.assertFalse(verdict.requires_approval)

    def test_stdio_server_reload_returns_agents_list(self) -> None:
        async def _run() -> dict:
            env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "engine" / "src"), "PYTHONUNBUFFERED": "1"}
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "engine.server",
                cwd=str(REPO_ROOT),
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                assert proc.stdin and proc.stdout
                msg = json.dumps({"type": "agent.reload", "session_id": "spec-1", "payload": {}}) + "\n"
                proc.stdin.write(msg.encode("utf-8"))
                await proc.stdin.drain()
                line = await asyncio.wait_for(proc.stdout.readline(), timeout=5.0)
                return json.loads(line.decode("utf-8"))
            finally:
                proc.terminate()
                await proc.wait()

        resp = asyncio.run(_run())
        self.assertEqual(resp["type"], "status")
        self.assertTrue(resp["payload"]["reloaded"])
        self.assertGreaterEqual(len(resp["payload"].get("agents", [])), 28)


if __name__ == "__main__":
    unittest.main()
