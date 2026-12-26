"""Interactive CLI harness for MyAgent M1 (offline-first with Sentinel approvals)."""

from __future__ import annotations

import asyncio
import sys
from typing import Any

from engine.config import EngineConfig
from engine.computer import AgentComputer
from engine.factory import AgentFactory
from engine.loop import AgentLoop
from engine.memory import MemoryStore
from engine.protocol import Event
from engine.providers import ModelRouter
from engine.safety import ApprovalDecision, PolicyVerdict, SentinelPolicy
from engine.scheduler import JobScheduler
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry, register_builtin_tools
from engine.tools.app_knowledge import register_app_knowledge_tools
from engine.tools.computer_tools import register_computer_tools
from engine.tools.data_tools import register_data_tools
from engine.tools.hands_and_factory import register_hands_and_factory_tools
from engine.tools.music_tools import register_music_tools
from engine.tools.research_tools import register_research_tools
from engine.tools.video_learner import register_video_learner_tools
from engine.tools.voice_and_scheduler import register_voice_and_scheduler_tools


async def run_cli(prefer_local: bool = False) -> None:
    config = EngineConfig.default()
    memory = MemoryStore(config.db_path, config.memory_dir)
    scheduler = JobScheduler(config.db_path, memory)
    skills = SkillRegistry(config.skills_dir)
    factory = AgentFactory(config.agents_dir, config.skills_dir)
    computer = AgentComputer(config.repo_root, emit=None)
    tools = ToolRegistry()
    register_builtin_tools(tools, config.workspace_dir, memory, skills)
    register_hands_and_factory_tools(tools, factory, skills)
    register_voice_and_scheduler_tools(tools, scheduler)
    register_video_learner_tools(tools, config.workspace_dir, memory)
    register_research_tools(tools)
    register_computer_tools(tools, computer)
    register_data_tools(tools, computer=computer, workspace_getter=lambda: config.workspace_dir, repo_root=config.repo_root)
    register_music_tools(tools, workspace_getter=lambda: config.workspace_dir)
    register_app_knowledge_tools(tools, memory_dir=config.memory_dir)
    sentinel = SentinelPolicy(config.workspace_dir)
    router = ModelRouter(config.providers)
    loop = AgentLoop(config, router, memory, skills, tools, sentinel)
    session_id = memory.create_session(title="CLI Session")

    print(f"Openskill Agent CLI | workspace: {config.workspace_dir}")
    print("Routing: OmniRoute (online) -> local Ollama (offline). Type 'exit' to quit.\n")

    async def emit(ev: Event) -> None:
        if ev.type == "tool.call":
            print(f"  [tool] {ev.payload['tool']} {ev.payload['args']}")
        elif ev.type == "tool.result":
            status = "ok" if ev.payload["ok"] else "blocked/err"
            print(f"  [result:{status}] {ev.payload['summary'][:160]}")
        elif ev.type == "token":
            print(f"\nOpenskill Agent> {ev.payload['delta']}\n")
        elif ev.type == "status":
            print(f"  [brain] {ev.payload.get('provider')} ({ev.payload.get('model')})")

    async def request_approval(tool: str, args: dict[str, Any], verdict: PolicyVerdict) -> ApprovalDecision:
        print(f"\n[SENTINEL APPROVAL | risk={verdict.risk.value}] {tool}")
        print(f"  Target: {verdict.target_summary}")
        print(f"  Reason: {verdict.reason}")
        ans = await asyncio.to_thread(input, "  Allow? [y/N/always]: ")
        ans = ans.strip().lower()
        if ans == "always":
            return ApprovalDecision.ALWAYS
        if ans in ("y", "yes", "allow"):
            return ApprovalDecision.ALLOW
        return ApprovalDecision.DENY

    try:
        while True:
            try:
                user_text = await asyncio.to_thread(input, "You> ")
            except EOFError:
                break
            if user_text.strip().lower() in ("exit", "quit"):
                break
            if not user_text.strip():
                continue
            try:
                await loop.run_turn(session_id, user_text, emit, request_approval, prefer_local=prefer_local)
            except Exception as exc:  # noqa: BLE001
                print(f"\n[Error] {exc}\n")
    finally:
        memory.close()


def main() -> None:
    prefer_local = "--offline" in sys.argv
    asyncio.run(run_cli(prefer_local=prefer_local))


if __name__ == "__main__":
    main()
