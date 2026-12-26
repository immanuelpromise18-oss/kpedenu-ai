"""Offline unit & integration tests for MyAgent M1 engine."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from typing import Any

from engine.config import EngineConfig, ProviderEndpoint
from engine.loop import AgentLoop
from engine.memory import MemoryStore
from engine.protocol import Event
from engine.providers import ChatResponse, ModelRouter, ToolCall
from engine.safety import ApprovalDecision, PolicyVerdict, RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry, register_builtin_tools


class FakeRouter(ModelRouter):
    def __init__(self, responses: list[ChatResponse]) -> None:
        super().__init__([])
        self._responses = list(responses)

    async def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None, prefer_local: bool = False) -> ChatResponse:
        return self._responses.pop(0)


class TestM1Engine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "memory").mkdir()
        (self.root / "memory" / "USER.md").write_text("Offline 6am-7pm daily.", encoding="utf-8")
        (self.root / "skills" / "demo").mkdir(parents=True)
        (self.root / "skills" / "demo" / "SKILL.md").write_text(
            "---\nname: demo\ndescription: Demo skill\n---\n## Steps\n1. Say hi.\n",
            encoding="utf-8",
        )
        (self.root / "agents" / "default").mkdir(parents=True)
        (self.root / "agents" / "default" / "system.md").write_text("Be helpful.", encoding="utf-8")

        self.config = EngineConfig(
            repo_root=self.root,
            workspace_dir=self.root,
            db_path=self.root / "test.db",
            memory_dir=self.root / "memory",
            skills_dir=self.root / "skills",
            agents_dir=self.root / "agents",
        )
        self.memory = MemoryStore(self.config.db_path, self.config.memory_dir)
        self.skills = SkillRegistry(self.config.skills_dir)
        self.tools = ToolRegistry()
        register_builtin_tools(self.tools, self.root, self.memory, self.skills)
        self.sentinel = SentinelPolicy(self.root)

    def tearDown(self) -> None:
        self.memory.close()
        self.tmp.cleanup()

    def test_memory_fts5_and_offline_queue(self) -> None:
        self.memory.add_memory("User prefers OmniRoute with Ollama offline fallback.", tags=["routing", "offline"])
        hits = self.memory.search_memories("OmniRoute")
        self.assertEqual(len(hits), 1)
        self.assertIn("Ollama", hits[0]["content"])

        tid = self.memory.enqueue_online_task("Upload video", "Upload Part 2 to YouTube at 7pm")
        pending = self.memory.list_online_tasks()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["id"], tid)

    def test_skills_progressive_disclosure(self) -> None:
        idx = self.skills.format_prompt_index()
        self.assertIn("demo: Demo skill", idx)
        self.assertIn("## Steps", self.skills.read_skill("demo"))

    def test_sentinel_safety_rules(self) -> None:
        self.assertFalse(self.sentinel.evaluate("fs.read", {"path": "README.md"}).requires_approval)
        self.assertFalse(self.sentinel.evaluate("shell.run", {"command": "ls"}).requires_approval)

        rm_verdict = self.sentinel.evaluate("shell.run", {"command": "rm -rf /tmp/x"})
        self.assertEqual(rm_verdict.risk, RiskLevel.HIGH)
        self.assertTrue(rm_verdict.requires_approval)
        self.assertFalse(rm_verdict.allow_voice_approval)

        pay_verdict = self.sentinel.evaluate("stripe.pay_invoice", {})
        self.assertEqual(pay_verdict.risk, RiskLevel.BLOCKED)

    def test_agent_loop_with_tool_and_approval_gate(self) -> None:
        router = FakeRouter(
            [
                ChatResponse(
                    content="",
                    tool_calls=[
                        ToolCall("c1", "fs.write", {"path": "hello.txt", "content": "hello world"}),
                        ToolCall("c2", "shell.run", {"command": "rm -rf /"}),
                    ],
                    provider_name="ollama-coder",
                    model="qwen2.5-coder:7b",
                ),
                ChatResponse(
                    content="Created hello.txt and respected denial of rm -rf.",
                    provider_name="ollama-coder",
                    model="qwen2.5-coder:7b",
                ),
            ]
        )
        loop = AgentLoop(self.config, router, self.memory, self.skills, self.tools, self.sentinel)
        sid = self.memory.create_session()
        events: list[Event] = []

        async def emit(ev: Event) -> None:
            events.append(ev)

        async def approve(tool: str, args: dict[str, Any], verdict: PolicyVerdict) -> ApprovalDecision:
            return ApprovalDecision.ALLOW if tool == "fs.write" else ApprovalDecision.DENY

        answer = asyncio.run(loop.run_turn(sid, "Create hello.txt", emit, approve))
        self.assertIn("Created hello.txt", answer)
        self.assertEqual((self.root / "hello.txt").read_text(encoding="utf-8"), "hello world")
        results = [e for e in events if e.type == "tool.result"]
        self.assertTrue(results[0].payload["ok"])
        self.assertFalse(results[1].payload["ok"])

    def test_protocol_roundtrip(self) -> None:
        ev = Event("chat.send", "s1", {"text": "hi"})
        parsed = Event.from_json_line(ev.to_json_line())
        self.assertEqual(parsed.type, "chat.send")
        self.assertEqual(parsed.session_id, "s1")
        self.assertEqual(parsed.payload["text"], "hi")

    def test_thought_signature_preserved_in_tool_history(self) -> None:
        raw_tc = [
            {
                "id": "call_sig_1",
                "type": "function",
                "function": {"name": "fs.list", "arguments": "{}"},
                "extra_content": {"google": {"thought_signature": "sig_abc123"}},
            }
        ]
        seen_messages: list[list[dict[str, Any]]] = []

        class SpyRouter(ModelRouter):
            def __init__(self) -> None:
                super().__init__([])
                self.calls = 0

            async def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None, prefer_local: bool = False) -> ChatResponse:
                seen_messages.append(list(messages))
                self.calls += 1
                if self.calls == 1:
                    return ChatResponse("", [ToolCall("call_sig_1", "fs.list", {})], raw_tool_calls=raw_tc, provider_name="gemini", model="gemini-3.5-flash-lite")
                return ChatResponse("Done listing.", provider_name="gemini", model="gemini-3.5-flash-lite")

        loop = AgentLoop(self.config, SpyRouter(), self.memory, self.skills, self.tools, self.sentinel)
        sid = self.memory.create_session()

        async def emit(_: Event) -> None:
            pass

        async def approve(_: str, __: dict[str, Any], ___: PolicyVerdict) -> ApprovalDecision:
            return ApprovalDecision.ALLOW

        ans = asyncio.run(loop.run_turn(sid, "list files", emit, approve))
        self.assertEqual(ans, "Done listing.")
        assistant_msgs = [m for m in seen_messages[1] if m["role"] == "assistant" and m.get("tool_calls")]
        self.assertEqual(assistant_msgs[0]["tool_calls"][0]["extra_content"]["google"]["thought_signature"], "sig_abc123")


if __name__ == "__main__":
    unittest.main()
