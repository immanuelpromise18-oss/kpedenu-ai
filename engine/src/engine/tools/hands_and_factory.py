"""M4 + M6 tool registrations: desktop/browser hands and Agent Factory tools."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
from dataclasses import asdict
from typing import Any, Awaitable, Callable

from engine.desktop import detect_capabilities
from engine.desktop.apps import discover_installed_apps, resolve_app_command
from engine.desktop.browser import BrowserHands
from engine.desktop.wayland import WaylandPortalClient, analyze_screen_with_vision
from engine.factory import AgentFactory, AgentSpec
from engine.protocol import Event
from engine.skills import SkillRegistry
from engine.tools.app_knowledge import read_app_guide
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
    wayland_client: WaylandPortalClient | None = None,
) -> None:
    browser = BrowserHands()

    async def _overlay(
        self_x_unused: int | None = None,
        y: int | None = None,
        caption: str = "",
        clear: bool = False,
        pulse: bool = False,
    ) -> None:
        if emit_overlay is not None:
            if clear:
                payload: dict[str, Any] = {"clear": True}
            else:
                payload = {"x": self_x_unused, "y": y, "caption": caption, "pulse": pulse}
            await emit_overlay(Event("overlay.update", "", payload))

    async def _stream_desktop_frame(
        shot: dict[str, Any],
        action: str,
        cursor: tuple[int, int] | None = None,
    ) -> None:
        if emit_overlay is not None and shot.get("ok") and shot.get("data_url"):
            await emit_overlay(
                Event(
                    "computer.frame",
                    "",
                    {
                        "image": shot["data_url"],
                        "url": "Live Laptop Desktop",
                        "title": "Your Real Desktop",
                        "action": action,
                        "cursor": {"x": int(cursor[0]), "y": int(cursor[1])} if cursor else None,
                        "width": int(shot.get("width") or 1280),
                        "height": int(shot.get("height") or 720),
                    },
                )
            )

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

        await _overlay(None, None, f"Openskill Agent · Launching {label}...")
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        await asyncio.sleep(2.5)
        return json.dumps(
            {
                "ok": True,
                "opened": label,
                "url": url,
                "next_step": (
                    "The app window is now launching on the laptop. You MUST call desktop.see_screen next "
                    "to see the live window and its (x, y) controls, then actually use desktop.click / "
                    "desktop.type / desktop.press_keys inside the app. Do NOT claim the task is done just "
                    "by opening the app or writing a local file."
                ),
            },
            indent=2,
        )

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
                "Delegate a subtask to a specialist agent (e.g., research-analyst, data-analyst, music-producer, planner, business-planner, content-planner, software-engineer, recommendation-advisor, security-expert, social-media-marketer, contact-researcher, client-finder, video-editor, brand-designer, video-learner, legal-counsel, compliance-officer) in an isolated sub-session.",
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

    if wayland_client is not None:
        async def desktop_see_screen(args: dict[str, Any]) -> str:
            question = str(args.get("question") or "").strip()
            app_name = str(args.get("app_name") or "").strip()
            guide_text = ""
            if app_name:
                mem_dir = skills.skills_dir.parent / "memory"
                guide_text = read_app_guide(mem_dir, app_name)
            await _overlay(None, None, "", clear=True)
            await asyncio.sleep(0.12)
            shot = await wayland_client.capture_screen()
            if not shot.get("ok"):
                return json.dumps(shot, indent=2)
            await _overlay(None, None, "Openskill Agent · Understanding what is on screen...")
            await _stream_desktop_frame(shot, "Inspecting your live desktop")
            api_key = os.environ.get("OMNIROUTE_API_KEY", "").strip()
            ollama_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
            vision = await asyncio.to_thread(
                analyze_screen_with_vision,
                shot["jpeg_bytes"],
                int(shot["width"]),
                int(shot["height"]),
                question,
                api_key,
                ollama_url,
                25.0,
                guide_text,
            )
            return json.dumps(
                {
                    "ok": bool(vision.get("ok")),
                    "width": shot["width"],
                    "height": shot["height"],
                    "backend": vision.get("backend", ""),
                    "guide_used": bool(guide_text),
                    "analysis": vision.get("analysis", ""),
                    "error": vision.get("error", ""),
                },
                indent=2,
            )

        async def desktop_click(args: dict[str, Any]) -> str:
            x = int(args["x"])
            y = int(args["y"])
            button = str(args.get("button") or "left")
            count = int(args.get("count") or 1)
            caption = str(args.get("caption") or f"Clicking ({x}, {y})")
            await _overlay(x, y, f"Openskill Agent · {caption}", pulse=True)
            res = await wayland_client.click(x, y, button=button, count=count)
            await asyncio.sleep(0.45)
            if res.get("ok"):
                shot = await wayland_client.capture_screen()
                await _stream_desktop_frame(shot, caption, cursor=(x, y))
            return json.dumps(res, indent=2)

        async def desktop_type(args: dict[str, Any]) -> str:
            text = str(args["text"])
            submit = bool(args.get("submit", False))
            caption = str(args.get("caption") or f"Typing: {text[:30]}")
            await _overlay(None, None, f"Openskill Agent · {caption}")
            res = await wayland_client.type_text(text, submit=submit)
            await asyncio.sleep(0.35)
            if res.get("ok"):
                shot = await wayland_client.capture_screen()
                await _stream_desktop_frame(shot, caption)
            return json.dumps(res, indent=2)

        async def desktop_press_keys(args: dict[str, Any]) -> str:
            keys = [str(k) for k in (args.get("keys") or [])]
            caption = str(args.get("caption") or f"Pressing {'+'.join(keys)}")
            await _overlay(None, None, f"Openskill Agent · {caption}")
            res = await wayland_client.press_keys(keys)
            await asyncio.sleep(0.35)
            if res.get("ok"):
                shot = await wayland_client.capture_screen()
                await _stream_desktop_frame(shot, caption)
            return json.dumps(res, indent=2)

        async def desktop_scroll(args: dict[str, Any]) -> str:
            steps = int(args.get("steps") or 3)
            caption = str(args.get("caption") or ("Scrolling down" if steps >= 0 else "Scrolling up"))
            await _overlay(None, None, f"Openskill Agent · {caption}")
            res = await wayland_client.scroll(steps)
            await asyncio.sleep(0.35)
            if res.get("ok"):
                shot = await wayland_client.capture_screen()
                await _stream_desktop_frame(shot, caption)
            return json.dumps(res, indent=2)

        async def desktop_wait(args: dict[str, Any]) -> str:
            secs = max(0.5, min(float(args.get("seconds") or 2.0), 10.0))
            reason = str(args.get("reason") or f"Waiting {secs:.1f}s for app to finish loading...")
            await _overlay(None, None, f"Openskill Agent · {reason}")
            await asyncio.sleep(secs)
            return json.dumps({"ok": True, "waited_s": secs})

        async def desktop_drag(args: dict[str, Any]) -> str:
            x1, y1 = int(args["x1"]), int(args["y1"])
            x2, y2 = int(args["x2"]), int(args["y2"])
            button = str(args.get("button") or "left")
            steps = int(args.get("steps") or 10)
            caption = str(args.get("caption") or f"Dragging ({x1}, {y1}) → ({x2}, {y2})")
            await _overlay(x1, y1, f"Openskill Agent · {caption}")
            res = await wayland_client.drag(x1, y1, x2, y2, button=button, steps=steps)
            if res.get("ok"):
                await _overlay(x2, y2, f"Openskill Agent · {caption}", pulse=True)
                await asyncio.sleep(0.35)
                shot = await wayland_client.capture_screen()
                await _stream_desktop_frame(shot, caption, cursor=(x2, y2))
            return json.dumps(res, indent=2)

        for spec in (
            ToolSpec(
                "desktop.see_screen",
                "Capture the user's real live laptop screen (with a labeled coordinate grid sent to vision) to see open apps, panels, buttons, faders, and exact (x, y) coordinates. Pass app_name to inject its saved guide for smarter understanding.",
                {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string", "description": "What to look for on screen (e.g., 'Where is the Play button in SoundCraft?')"},
                        "app_name": {"type": "string", "description": "Optional app name (e.g., 'fl studio', 'soundcraft', 'obs studio') to apply its UI guide"},
                    },
                },
                desktop_see_screen,
            ),
            ToolSpec(
                "desktop.click",
                "Move the real OS mouse and click coordinates (x, y) on the user's live laptop desktop (automatically shows a glowing cursor ring and pauses if the user touches the mouse/keyboard).",
                {
                    "type": "object",
                    "properties": {
                        "x": {"type": "integer"},
                        "y": {"type": "integer"},
                        "button": {"type": "string", "description": "left, right, or middle"},
                        "count": {"type": "integer", "description": "1 for single click, 2 for double click"},
                        "caption": {"type": "string"},
                    },
                    "required": ["x", "y"],
                },
                desktop_click,
            ),
            ToolSpec(
                "desktop.type",
                "Type real text into the currently focused app on the user's laptop (optionally press Enter).",
                {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "submit": {"type": "boolean"},
                        "caption": {"type": "string"},
                    },
                    "required": ["text"],
                },
                desktop_type,
            ),
            ToolSpec(
                "desktop.press_keys",
                "Press a keyboard shortcut on the user's live laptop desktop (e.g., ['ctrl', 's'], ['space'], ['enter'], ['alt', 'tab']).",
                {
                    "type": "object",
                    "properties": {
                        "keys": {"type": "array", "items": {"type": "string"}},
                        "caption": {"type": "string"},
                    },
                    "required": ["keys"],
                },
                desktop_press_keys,
            ),
            ToolSpec(
                "desktop.scroll",
                "Scroll the mouse wheel on the user's live laptop desktop (positive = down, negative = up).",
                {
                    "type": "object",
                    "properties": {
                        "steps": {"type": "integer"},
                        "caption": {"type": "string"},
                    },
                },
                desktop_scroll,
            ),
            ToolSpec(
                "desktop.wait",
                "Pause briefly (0.5–10s) while a launched app loads or finishes rendering before calling desktop.see_screen again.",
                {
                    "type": "object",
                    "properties": {
                        "seconds": {"type": "number"},
                        "reason": {"type": "string"},
                    },
                },
                desktop_wait,
            ),
            ToolSpec(
                "desktop.drag",
                "Click and smoothly drag the real OS mouse from (x1, y1) to (x2, y2) — ideal for moving DAW mixer faders, turning knobs, dragging MIDI notes in Piano Roll, or moving sliders.",
                {
                    "type": "object",
                    "properties": {
                        "x1": {"type": "integer"},
                        "y1": {"type": "integer"},
                        "x2": {"type": "integer"},
                        "y2": {"type": "integer"},
                        "button": {"type": "string"},
                        "steps": {"type": "integer"},
                        "caption": {"type": "string"},
                    },
                    "required": ["x1", "y1", "x2", "y2"],
                },
                desktop_drag,
            ),
        ):
            registry.register(spec)
