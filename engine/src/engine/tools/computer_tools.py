"""Agent Computer tool registrations (isolated virtual browser + workspace terminal)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from engine.computer import AgentComputer
from engine.tools.registry import ToolRegistry, ToolSpec


def register_computer_tools(
    registry: ToolRegistry,
    computer: AgentComputer,
    workspace_getter: Callable[[], Path] | None = None,
) -> None:
    async def computer_open_url(args: dict[str, Any]) -> str:
        res = await computer.open_url(str(args["url"]))
        return json.dumps(res, indent=2)

    async def computer_preview_file(args: dict[str, Any]) -> str:
        extra = [workspace_getter()] if workspace_getter else None
        res = await computer.preview_file(
            str(args["path"]),
            title=str(args.get("title") or ""),
            extra_roots=extra,
        )
        return json.dumps(res, indent=2)

    async def computer_click(args: dict[str, Any]) -> str:
        res = await computer.click(int(args["x"]), int(args["y"]))
        return json.dumps(res, indent=2)

    async def computer_click_text(args: dict[str, Any]) -> str:
        res = await computer.click_text(str(args["text"]))
        return json.dumps(res, indent=2)

    async def computer_type(args: dict[str, Any]) -> str:
        res = await computer.type_text(str(args["text"]), submit=bool(args.get("submit", False)))
        return json.dumps(res, indent=2)

    async def computer_scroll(args: dict[str, Any]) -> str:
        res = await computer.scroll(int(args.get("dy", 500)))
        return json.dumps(res, indent=2)

    async def computer_screenshot(_: dict[str, Any]) -> str:
        res = await computer.screenshot()
        return json.dumps(res, indent=2)

    async def computer_run_terminal(args: dict[str, Any]) -> str:
        res = await computer.run_terminal(
            str(args["command"]),
            timeout_s=float(args.get("timeout_s") or 30.0),
        )
        return json.dumps(res, indent=2)

    async def computer_list_uploads(_: dict[str, Any]) -> str:
        uploads_dir = computer.repo_root / ".agent_computer" / "uploads"
        if not uploads_dir.is_dir():
            return json.dumps({"ok": True, "uploads_dir": str(uploads_dir), "files": []}, indent=2)
        files = []
        for p in sorted(uploads_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.is_file():
                files.append({"name": p.name, "path": str(p.resolve()), "size": p.stat().st_size})
        return json.dumps({"ok": True, "uploads_dir": str(uploads_dir), "files": files}, indent=2)

    specs = [
        ToolSpec(
            "computer.open_url",
            "Open a URL (or local file:// path) on the isolated Agent Computer browser so the user can watch live without touching their own mouse.",
            {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
            computer_open_url,
        ),
        ToolSpec(
            "computer.preview_file",
            "Render a local CSV, TSV, HTML, Markdown, or text file live on the Agent Computer screen (ideal for showing spreadsheets/tables without starting an HTTP server).",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "title": {"type": "string"},
                },
                "required": ["path"],
            },
            computer_preview_file,
        ),
        ToolSpec(
            "computer.click",
            "Click coordinates (x, y) inside the isolated 1280x720 Agent Computer browser and stream a live screenshot.",
            {
                "type": "object",
                "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
                "required": ["x", "y"],
            },
            computer_click,
        ),
        ToolSpec(
            "computer.click_text",
            "Click a visible button or link by its text inside the isolated Agent Computer browser.",
            {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
            computer_click_text,
        ),
        ToolSpec(
            "computer.type",
            "Type text into the focused field inside the isolated Agent Computer browser (optionally press Enter).",
            {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "submit": {"type": "boolean"},
                },
                "required": ["text"],
            },
            computer_type,
        ),
        ToolSpec(
            "computer.scroll",
            "Scroll up or down inside the isolated Agent Computer browser (positive dy scrolls down).",
            {"type": "object", "properties": {"dy": {"type": "integer"}}},
            computer_scroll,
        ),
        ToolSpec(
            "computer.screenshot",
            "Capture and stream a fresh live screenshot of the isolated Agent Computer.",
            {"type": "object", "properties": {}},
            computer_screenshot,
        ),
        ToolSpec(
            "computer.run_terminal",
            "Run a shell command inside the isolated Agent Computer workspace and stream output to the live terminal pane.",
            {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout_s": {"type": "number"},
                },
                "required": ["command"],
            },
            computer_run_terminal,
        ),
        ToolSpec(
            "computer.list_uploads",
            "List files uploaded by the user into .agent_computer/uploads/ so you can read or analyze them.",
            {"type": "object", "properties": {}},
            computer_list_uploads,
        ),
    ]
    for spec in specs:
        registry.register(spec)
