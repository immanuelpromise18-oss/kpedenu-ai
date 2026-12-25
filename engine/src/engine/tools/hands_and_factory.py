"""M4 + M6 tool registrations: desktop/browser hands and Agent Factory tools."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from engine.desktop import detect_capabilities
from engine.desktop.browser import BrowserHands
from engine.factory import AgentFactory, AgentSpec
from engine.skills import SkillRegistry
from engine.tools.registry import ToolRegistry, ToolSpec


def register_hands_and_factory_tools(
    registry: ToolRegistry,
    factory: AgentFactory,
    skills: SkillRegistry,
) -> None:
    browser = BrowserHands()

    async def desktop_capabilities(_: dict[str, Any]) -> str:
        return json.dumps(asdict(detect_capabilities()), indent=2)

    async def browser_extract(args: dict[str, Any]) -> str:
        res = await browser.fetch_page_text(str(args["url"]))
        return json.dumps(res, indent=2)

    async def agent_list(_: dict[str, Any]) -> str:
        return json.dumps(factory.list_agents(), indent=2)

    async def agent_read(args: dict[str, Any]) -> str:
        return json.dumps(factory.read_agent(str(args["agent_id"])), indent=2)

    async def agent_create(args: dict[str, Any]) -> str:
        # Creator's own registered tools define the strict permission ceiling
        creator_tools = set(registry._tools.keys())  # noqa: SLF001
        spec = AgentSpec(
            id=str(args["id"]),
            name=str(args["name"]),
            description=str(args.get("description") or ""),
            system_prompt=str(args["system_prompt"]),
            tools=list(args.get("tools") or []),
            skills=list(args.get("skills") or []),
            memory_scope=str(args.get("memory_scope") or "agent"),
            max_steps=int(args.get("max_steps") or 15),
        )
        created = factory.create_agent(
            spec,
            creator_allowed_tools=creator_tools,
            skill_content=args.get("skill_md"),
        )
        skills.reload()
        return json.dumps(created, indent=2)

    specs = [
        ToolSpec(
            "desktop.capabilities",
            "Inspect OS, Wayland/X11 session type, and available desktop/browser hand capabilities.",
            {"type": "object", "properties": {}},
            desktop_capabilities,
        ),
        ToolSpec(
            "browser.extract",
            "Open a URL in headless Playwright and extract its title and text.",
            {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
            browser_extract,
        ),
        ToolSpec(
            "agent.list",
            "List all available agents in agents/.",
            {"type": "object", "properties": {}},
            agent_list,
        ),
        ToolSpec(
            "agent.read",
            "Read an agent's agent.yaml and system.md definition.",
            {"type": "object", "properties": {"agent_id": {"type": "string"}}, "required": ["agent_id"]},
            agent_read,
        ),
        ToolSpec(
            "agent.create",
            "Agent Factory: create a schema-validated, permission-capped specialist agent and optional SKILL.md.",
            {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "system_prompt": {"type": "string"},
                    "tools": {"type": "array", "items": {"type": "string"}},
                    "skills": {"type": "array", "items": {"type": "string"}},
                    "memory_scope": {"type": "string"},
                    "max_steps": {"type": "integer"},
                    "skill_md": {"type": "string"},
                },
                "required": ["id", "name", "system_prompt"],
            },
            agent_create,
        ),
    ]
    for spec in specs:
        registry.register(spec)
