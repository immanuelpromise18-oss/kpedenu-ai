"""JSON-lines stdio server for Electron shell <-> Python engine communication."""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from typing import Any

from engine.computer import AgentComputer
from engine.config import EngineConfig
from engine.factory import AgentFactory
from engine.loop import AgentLoop
from engine.memory import MemoryStore
from engine.protocol import Event
from engine.providers import ModelRouter
from engine.safety import ApprovalDecision, PolicyVerdict, SentinelPolicy
from engine.scheduler import JobScheduler
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry, register_builtin_tools
from engine.tools.computer_tools import register_computer_tools
from engine.tools.hands_and_factory import register_hands_and_factory_tools
from engine.tools.video_learner import register_video_learner_tools
from engine.tools.voice_and_scheduler import register_voice_and_scheduler_tools
from engine.voice import LocalVoiceEngine, clean_for_speech


async def serve_stdio() -> None:
    config = EngineConfig.default()
    memory = MemoryStore(config.db_path, config.memory_dir)
    scheduler = JobScheduler(config.db_path, memory)
    skills = SkillRegistry(config.skills_dir)
    factory = AgentFactory(config.agents_dir, config.skills_dir)
    voice_engine = LocalVoiceEngine()
    tools = ToolRegistry()
    async def emit(ev: Event) -> None:
        sys.stdout.write(ev.to_json_line() + "\n")
        sys.stdout.flush()

    computer = AgentComputer(config.repo_root, emit=emit)

    sentinel = SentinelPolicy(config.workspace_dir)
    router = ModelRouter(config.providers)
    loop = AgentLoop(config, router, memory, skills, tools, sentinel)

    pending_approvals: dict[str, asyncio.Future[ApprovalDecision]] = {}

    async def request_approval(tool: str, args: dict[str, Any], verdict: PolicyVerdict) -> ApprovalDecision:
        req_id = uuid.uuid4().hex[:10]
        fut: asyncio.Future[ApprovalDecision] = asyncio.get_running_loop().create_future()
        pending_approvals[req_id] = fut
        await emit(
            Event(
                "approval.request",
                "",
                {
                    "request_id": req_id,
                    "tool": tool,
                    "target": verdict.target_summary,
                    "risk": verdict.risk.value,
                    "reason": verdict.reason,
                    "allow_voice_approval": verdict.allow_voice_approval,
                },
            )
        )
        try:
            return await fut
        finally:
            pending_approvals.pop(req_id, None)

    async def delegate_to_specialist(target_agent_id: str, task: str) -> str:
        from dataclasses import replace

        sub_config = replace(config, max_steps=min(8, config.max_steps))
        sub_loop = AgentLoop(sub_config, router, memory, skills, tools, sentinel)
        sub_sid = memory.create_session(agent_id=target_agent_id, title=f"Subagent: {target_agent_id}")
        return await sub_loop.run_turn(
            sub_sid,
            task,
            emit,
            request_approval,
            prefer_local=False,
            agent_id=target_agent_id,
        )

    register_builtin_tools(tools, config.workspace_dir, memory, skills)
    register_hands_and_factory_tools(tools, factory, skills, emit_overlay=emit, delegate_fn=delegate_to_specialist)
    register_voice_and_scheduler_tools(tools, scheduler)
    register_video_learner_tools(tools, config.workspace_dir, memory)
    register_computer_tools(tools, computer)

    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await asyncio.get_running_loop().connect_read_pipe(lambda: protocol, sys.stdin)

    try:
        while True:
            raw = await reader.readline()
            if not raw:
                break
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            ev = Event.from_json_line(line)
            if ev.type == "approval.resolve":
                req_id = str(ev.payload.get("request_id", ""))
                decision_str = str(ev.payload.get("decision", "deny")).lower()
                fut = pending_approvals.get(req_id)
                if fut and not fut.done():
                    fut.set_result(ApprovalDecision(decision_str))
            elif ev.type == "session.cancel":
                loop.cancel()
            elif ev.type == "agent.reload":
                skills.reload()
                await emit(Event("status", ev.session_id, {"reloaded": True, "agents": factory.list_agents()}))
            elif ev.type == "chat.send":
                agent_id = str(ev.payload.get("agent_id") or "default")
                sid = ev.session_id or memory.create_session(agent_id=agent_id)
                text = str(ev.payload.get("text", ""))
                prefer_local = bool(ev.payload.get("prefer_local", False))
                voice_mode = bool(ev.payload.get("voice_mode", False))

                async def _synthesize_reply(session_id: str, reply_text: str) -> None:
                    spoken = clean_for_speech(reply_text)
                    if not spoken:
                        return
                    api_key = os.environ.get("OMNIROUTE_API_KEY", "").strip()
                    if api_key.startswith(("AIza", "AQ.")):
                        res = await voice_engine.synthesize_human_audio(reply_text, api_key)
                        if res.get("ok"):
                            await emit(
                                Event(
                                    "voice.audio",
                                    session_id,
                                    {
                                        "audio": res["audio"],
                                        "text": res["text"],
                                        "backend": res["backend"],
                                        "voice": res.get("voice", "Kore"),
                                    },
                                )
                            )
                            return
                    await emit(
                        Event(
                            "voice.audio",
                            session_id,
                            {"audio": "", "text": spoken, "backend": "browser-fallback"},
                        )
                    )

                async def _run_safe(
                    session_id: str,
                    prompt_text: str,
                    local_only: bool,
                    active_agent: str,
                    speak_reply: bool,
                ) -> None:
                    await emit(Event("status", session_id, {"thinking": True, "agent_id": active_agent}))
                    try:
                        answer = await loop.run_turn(
                            session_id,
                            prompt_text,
                            emit,
                            request_approval,
                            prefer_local=local_only,
                            agent_id=active_agent,
                        )
                        if speak_reply and answer and answer != "Cancelled by user.":
                            asyncio.create_task(_synthesize_reply(session_id, answer))
                    except Exception as exc:  # noqa: BLE001
                        await emit(Event("error", session_id, {"reason": str(exc)}))
                    finally:
                        await emit(Event("status", session_id, {"thinking": False, "agent_id": active_agent}))

                asyncio.create_task(_run_safe(sid, text, prefer_local, agent_id, voice_mode))
    finally:
        await computer.close()


def main() -> None:
    asyncio.run(serve_stdio())


if __name__ == "__main__":
    main()
