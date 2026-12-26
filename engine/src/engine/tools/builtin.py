"""Built-in M1 tools: filesystem, shell, memory, skills, and offline->online queue."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Callable

from engine.memory import MemoryStore
from engine.skills import SkillRegistry
from engine.tools.registry import ToolRegistry, ToolSpec


def register_builtin_tools(
    registry: ToolRegistry,
    workspace: Path | Callable[[], Path],
    memory: MemoryStore,
    skills: SkillRegistry,
) -> None:
    def _ws() -> Path:
        return (workspace() if callable(workspace) else workspace).resolve()

    def _resolve_path(raw: str) -> Path:
        p = Path(raw)
        return p.resolve() if p.is_absolute() else (_ws() / p).resolve()

    async def fs_read(args: dict[str, Any]) -> str:
        target = _resolve_path(str(args["path"]))
        if not target.is_file():
            return f"Error: file not found: {target}"
        text = target.read_text(encoding="utf-8", errors="replace")
        return text[:20000]

    async def fs_write(args: dict[str, Any]) -> str:
        target = _resolve_path(str(args["path"]))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(args["content"]), encoding="utf-8")
        return f"Wrote {len(str(args['content']))} bytes to {target}"

    async def fs_list(args: dict[str, Any]) -> str:
        target = _resolve_path(str(args.get("path") or "."))
        if not target.is_dir():
            return f"Error: not a directory: {target}"
        entries = sorted(p.name + ("/" if p.is_dir() else "") for p in target.iterdir())
        return "\n".join(entries[:200]) or "(empty)"

    async def fs_search(args: dict[str, Any]) -> str:
        ws = _ws()
        query = str(args["query"]).lower()
        root = _resolve_path(str(args.get("path") or "."))
        hits: list[str] = []
        for path in root.rglob("*"):
            if path.is_file() and ".git" not in path.parts and "__pycache__" not in path.parts:
                try:
                    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                        if query in line.lower():
                            hits.append(f"{path.relative_to(ws)}:{lineno}: {line.strip()[:140]}")
                            if len(hits) >= 40:
                                return "\n".join(hits)
                except OSError:
                    continue
        return "\n".join(hits) or "No matches found."

    async def shell_run(args: dict[str, Any]) -> str:
        cmd = str(args["command"])
        timeout = float(args.get("timeout_s") or 30.0)
        proc = await asyncio.create_subprocess_shell(
            cmd,
            cwd=str(_ws()),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            return f"Error: command timed out after {timeout}s"
        combined = out.decode("utf-8", errors="replace")
        err_text = err.decode("utf-8", errors="replace")
        if err_text:
            combined += f"\n[stderr]\n{err_text}"
        return f"exit_code={proc.returncode}\n{combined[:12000]}"

    async def memory_search(args: dict[str, Any]) -> str:
        rows = memory.search_memories(str(args["query"]), limit=int(args.get("limit") or 8))
        return json.dumps(rows, indent=2) if rows else "No matching memories."

    async def memory_add(args: dict[str, Any]) -> str:
        mid = memory.add_memory(
            content=str(args["content"]),
            tags=list(args.get("tags") or []),
            scope=str(args.get("scope") or "shared"),
            importance=int(args.get("importance") or 5),
        )
        return f"Saved memory {mid}"

    async def queue_add(args: dict[str, Any]) -> str:
        tid = memory.enqueue_online_task(str(args["title"]), str(args["instructions"]))
        return f"Queued online task {tid}: {args['title']}"

    async def queue_list(args: dict[str, Any]) -> str:
        rows = memory.list_online_tasks(str(args.get("status") or "pending"))
        return json.dumps(rows, indent=2) if rows else "No pending online tasks."

    async def skill_list(_: dict[str, Any]) -> str:
        return skills.format_prompt_index() or "No skills installed."

    async def skill_read(args: dict[str, Any]) -> str:
        return skills.read_skill(str(args["name"]))

    async def skill_improve(args: dict[str, Any]) -> str:
        name = str(args["name"]).strip()
        lesson = str(args["improvement"]).strip()
        meta = skills._skills.get(name)  # noqa: SLF001
        if not meta:
            return f"Error: unknown skill '{name}'"
        existing = meta.path.read_text(encoding="utf-8").rstrip()
        section = "\n\n## Learned Improvements\n"
        if "## Learned Improvements" in existing:
            updated = existing + f"\n- {lesson}\n"
        else:
            updated = existing + section + f"- {lesson}\n"
        meta.path.write_text(updated, encoding="utf-8")
        skills.reload()
        return f"Upgraded skill '{name}' with learned improvement."

    specs = [
        ToolSpec("fs.read", "Read a UTF-8 text file.", {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}, fs_read),
        ToolSpec("fs.write", "Write a UTF-8 text file.", {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}, fs_write),
        ToolSpec("fs.list", "List entries in a directory.", {"type": "object", "properties": {"path": {"type": "string"}}}, fs_list),
        ToolSpec("fs.search", "Search text across workspace files.", {"type": "object", "properties": {"query": {"type": "string"}, "path": {"type": "string"}}, "required": ["query"]}, fs_search),
        ToolSpec("shell.run", "Execute a shell command in the workspace.", {"type": "object", "properties": {"command": {"type": "string"}, "timeout_s": {"type": "number"}}, "required": ["command"]}, shell_run),
        ToolSpec("memory.search", "Full-text search across long-term memories.", {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]}, memory_search),
        ToolSpec("memory.add", "Save a curated long-term memory.", {"type": "object", "properties": {"content": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}, "importance": {"type": "integer"}}, "required": ["content"]}, memory_add),
        ToolSpec("queue.add_online_task", "Queue a task that requires internet to run when back online.", {"type": "object", "properties": {"title": {"type": "string"}, "instructions": {"type": "string"}}, "required": ["title", "instructions"]}, queue_add),
        ToolSpec("queue.list_online_tasks", "List tasks waiting in the offline-to-online queue.", {"type": "object", "properties": {"status": {"type": "string"}}}, queue_list),
        ToolSpec("skill.list", "List available skills.", {"type": "object", "properties": {}}, skill_list),
        ToolSpec("skill.read", "Load the full SKILL.md instructions for a named skill.", {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}, skill_read),
        ToolSpec(
            "skill.improve",
            "Append a verified learned improvement or pitfall to an existing SKILL.md so future runs perform better.",
            {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Existing skill name"},
                    "improvement": {"type": "string", "description": "Concrete lesson or refined step learned"},
                },
                "required": ["name", "improvement"],
            },
            skill_improve,
        ),
    ]
    for spec in specs:
        registry.register(spec)
