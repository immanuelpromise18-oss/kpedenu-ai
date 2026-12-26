"""M4 + M6 tool registrations: desktop/browser hands and Agent Factory tools."""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
from dataclasses import asdict
from typing import Any, Awaitable, Callable

from engine.desktop import detect_capabilities
from engine.desktop.apps import discover_installed_apps, resolve_app_command
from engine.desktop.browser import BrowserHands
from engine.factory import AgentFactory, AgentSpec
from engine.protocol import Event
from engine.skills import SkillRegistry
from engine.tools.registry import ToolRegistry, ToolSpec

_APP_ALIASES: dict[str, list[str]] = {
    "chrome": ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"],
    "google chrome": ["google-chrome", "google-chrome-stable", "chromium"],
    "browser": ["google-chrome", "chromium", "firefox"],
    "firefox": ["firefox"],
    "terminal": ["gnome-terminal", "x-terminal-emulator", "konsole", "xfce4-terminal"],
    "files": ["nautilus", "thunar", "dolphin"],
    "code": ["code"],
    "vscode": ["code"],
    "calculator": ["gnome-calculator", "galculator"],
}


def register_hands_and_factory_tools(
    registry: ToolRegistry,
    factory: AgentFactory,
    skills: SkillRegistry,
    emit_overlay: Callable[[Event], Awaitable[None]] | None = None,
    delegate_fn: Callable[[str, str], Awaitable[str]] | None = None,
) -> None:
    browser = BrowserHands()

    async def _overlay(x: int | None, y: int | None, caption: str, clear: bool = False) -> None:
        if emit_overlay is not None:
            payload: dict[str, Any] = {"clear": True} if clear else {"x": x, "y": y, "caption": caption}
            await emit_overlay(Event("overlay.update", "", payload))

    async def desktop_open_app(args: dict[str, Any]) -> str:
        raw_name = str(args["app_name"]).strip()
        url = str(args.get("url") or "").strip()
        cmd, label = resolve_app_command(raw_name, url=url, aliases=_APP_ALIASES)
        if not cmd:
            installed = discover_installed_apps()
            q = raw_name.lower()
            near = [a.name for a in installed if q in a.name.lower() or q in a.app_id.lower()][:8]
            if not near:
                near = [a.name for a in installed if a.source == "flatpak"][:8]
            hint = f" Similar/installed apps: {', '.join(near)}" if near else ""
            return f"Error: Could not find '{raw_name}' installed on this computer.{hint}"

        await _overlay(640, 360, f"Openskill Agent: Opening {label}...")
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        await asyncio.sleep(1.5)
        await _overlay(None, None, "", clear=True)
        return f"Opened {label}" + (f" at {url}" if url else "")

    async def desktop_list_apps(args: dict[str, Any]) -> str:
        query = str(args.get("query") or "").strip().lower()
        apps = discover_installed_apps()
        if query:
            apps = [a for a in apps if query in a.name.lower() or query in a.app_id.lower()]
        payload = [
            {"name": a.name, "app_id": a.app_id, "source": a.source}
            for a in apps[:40]
        ]
        return json.dumps({"ok": True, "count": len(payload), "apps": payload}, indent=2)

    async def desktop_pointer(args: dict[str, Any]) -> str:
        x = int(args["x"])
        y = int(args["y"])
        caption = str(args.get("caption") or f"Moving cursor to ({x}, {y})")
        await _overlay(x, y, caption)
        # Also move real OS cursor on X11 when xdotool is present
        xdotool = shutil.which("xdotool")
        real_moved = False
        if xdotool:
            proc = await asyncio.create_subprocess_exec(xdotool, "mousemove", str(x), str(y))
            await proc.wait()
            real_moved = proc.returncode == 0
        await asyncio.sleep(1.2)
        await _overlay(None, None, "", clear=True)
        return json.dumps({"ok": True, "x": x, "y": y, "caption": caption, "os_cursor_moved": real_moved})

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
            "desktop.open_app",
            "Open a real installed desktop application on the user's laptop (supports Flatpak apps like ArtCraft Launcher, SoundCraft, OBS Studio, .desktop launchers like FL Studio 2026, and system binaries like chrome, firefox, terminal, files, code).",
            {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "App name like 'ArtCraft', 'SoundCraft', 'FL Studio', 'OBS Studio', 'chrome', 'terminal'"},
                    "url": {"type": "string", "description": "Optional URL to open if launching a browser"},
                },
                "required": ["app_name"],
            },
            desktop_open_app,
        ),
        ToolSpec(
            "desktop.list_apps",
            "List real applications installed on the user's laptop (Flatpak + .desktop launchers). Optionally filter by keyword.",
            {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Optional search filter (e.g., 'artcraft', 'sound', 'studio', 'obs')"},
                },
            },
            desktop_list_apps,
        ),
        ToolSpec(
            "desktop.pointer",
            "Move the visible Openskill Agent cursor ring (and OS cursor on X11) to screen coordinates (x, y) with a live caption.",
            {
                "type": "object",
                "properties": {
                    "x": {"type": "integer"},
                    "y": {"type": "integer"},
                    "caption": {"type": "string"},
                },
                "required": ["x", "y"],
            },
            desktop_pointer,
        ),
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

    if delegate_fn is not None:
        async def agent_delegate(args: dict[str, Any]) -> str:
            target_id = str(args["agent_id"]).strip()
            task = str(args["task"]).strip()
            return await delegate_fn(target_id, task)

        registry.register(
            ToolSpec(
                "agent.delegate",
                "Delegate a subtask to a specialist agent (e.g., research-analyst, data-analyst, planner, business-planner, content-planner, software-engineer, recommendation-advisor, security-expert, social-media-marketer, contact-researcher, client-finder, video-editor, brand-designer, video-learner, legal-counsel, compliance-officer) in an isolated sub-session.",
                {
                    "type": "object",
                    "properties": {
                        "agent_id": {"type": "string", "description": "Specialist agent id from agent.list"},
                        "task": {"type": "string", "description": "Clear subtask prompt for the specialist"},
                    },
                    "required": ["agent_id", "task"],
                },
                agent_delegate,
            )
        )
