"""Core Plan -> Execute -> Reflect agent loop with Sentinel approval gating."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable

from engine.config import EngineConfig
from engine.memory import MemoryStore
from engine.protocol import Event
from engine.providers import ModelRouter
from engine.safety import ApprovalDecision, PolicyVerdict, RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry

EventSink = Callable[[Event], Awaitable[None]]
ApprovalCallback = Callable[[str, dict[str, Any], PolicyVerdict], Awaitable[ApprovalDecision]]


class AgentLoop:
    def __init__(
        self,
        config: EngineConfig,
        router: ModelRouter,
        memory: MemoryStore,
        skills: SkillRegistry,
        tools: ToolRegistry,
        sentinel: SentinelPolicy,
    ) -> None:
        self.config = config
        self.router = router
        self.memory = memory
        self.skills = skills
        self.tools = tools
        self.sentinel = sentinel
        self._cancel_flag = False

    def cancel(self) -> None:
        self._cancel_flag = True

    def _build_system_prompt(self) -> str:
        parts: list[str] = []
        default_prompt = self.config.agents_dir / "default" / "system.md"
        if default_prompt.is_file():
            parts.append(default_prompt.read_text(encoding="utf-8").strip())
        md_mem = self.memory.load_markdown_context()
        if md_mem:
            parts.append("## Long-Term Memory Context\n" + md_mem)
        skill_idx = self.skills.format_prompt_index()
        if skill_idx:
            parts.append("## Skills\n" + skill_idx)
        return "\n\n".join(parts)

    async def run_turn(
        self,
        session_id: str,
        user_text: str,
        emit: EventSink,
        request_approval: ApprovalCallback,
        prefer_local: bool = False,
    ) -> str:
        self._cancel_flag = False
        self.memory.append_message(session_id, "user", user_text)

        messages: list[dict[str, Any]] = [{"role": "system", "content": self._build_system_prompt()}]
        messages.extend(self.memory.get_recent_messages(session_id, limit=24))
        tool_schemas = self.tools.openai_schemas()

        for step in range(1, self.config.max_steps + 1):
            if self._cancel_flag:
                await emit(Event("done", session_id, {"reason": "cancelled"}))
                return "Cancelled by user."

            resp = await self.router.complete(messages, tools=tool_schemas, prefer_local=prefer_local)
            await emit(Event("status", session_id, {"step": step, "provider": resp.provider_name, "model": resp.model}))

            if not resp.tool_calls:
                self.memory.append_message(session_id, "assistant", resp.content)
                await emit(Event("token", session_id, {"delta": resp.content}))
                await emit(Event("done", session_id, {"reason": "completed", "provider": resp.provider_name}))
                return resp.content

            raw_calls = resp.raw_tool_calls or [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                }
                for tc in resp.tool_calls
            ]
            messages.append({"role": "assistant", "content": resp.content or "", "tool_calls": raw_calls})
            self.memory.append_message(session_id, "assistant", resp.content or "", tool_calls=raw_calls)

            for tc in resp.tool_calls:
                if self._cancel_flag:
                    await emit(Event("done", session_id, {"reason": "cancelled"}))
                    return "Cancelled by user."

                await emit(Event("tool.call", session_id, {"call_id": tc.id, "tool": tc.name, "args": tc.arguments}))
                spec = self.tools.get(tc.name)
                if not spec:
                    result_text = f"Error: unknown tool '{tc.name}'"
                    ok = False
                else:
                    verdict = self.sentinel.evaluate(tc.name, tc.arguments)
                    if verdict.risk == RiskLevel.BLOCKED:
                        result_text = f"Blocked by Sentinel policy: {verdict.reason}"
                        ok = False
                    else:
                        approved = True
                        if verdict.requires_approval:
                            try:
                                decision = await asyncio.wait_for(
                                    request_approval(tc.name, tc.arguments, verdict),
                                    timeout=self.config.approval_timeout_s,
                                )
                            except asyncio.TimeoutError:
                                decision = ApprovalDecision.DENY
                            if decision == ApprovalDecision.ALWAYS:
                                self.sentinel.remember_always(tc.name, f"write:{self.sentinel.allowed_root}")
                            approved = decision in (ApprovalDecision.ALLOW, ApprovalDecision.ALWAYS)

                        if not approved:
                            result_text = f"Denied by user (or timed out after {int(self.config.approval_timeout_s)}s): {verdict.target_summary}"
                            ok = False
                        else:
                            try:
                                result_text = await spec.handler(tc.arguments)
                                ok = True
                            except Exception as exc:  # noqa: BLE001
                                result_text = f"Tool error: {exc}"
                                ok = False

                await emit(Event("tool.result", session_id, {"call_id": tc.id, "ok": ok, "summary": result_text[:400]}))
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result_text})

        msg = f"Stopped after reaching step budget ({self.config.max_steps})."
        await emit(Event("done", session_id, {"reason": "step_budget"}))
        return msg
