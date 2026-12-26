"""Universal Desktop App Mastery tools (self-learning app guides + online/offline research).

Allows Openskill Agent to understand what ANY installed application is, recall its UI
layout, panels, plugins, and keyboard shortcuts, research unfamiliar software when
online, and save learned guides under `memory/app_guides/` for permanent offline reuse.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

from engine.desktop.apps import discover_installed_apps, find_matching_app
from engine.tools.registry import ToolRegistry, ToolSpec
from engine.tools.research_tools import fetch_web_page, search_wikipedia_sync


def _slugify_app(name: str) -> str:
    raw = str(name or "").strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return slug[:60] or "unknown-app"


def list_guide_names(guides_dir: Path) -> list[str]:
    if not guides_dir.is_dir():
        return []
    return sorted(p.stem for p in guides_dir.glob("*.md") if p.is_file())


def find_guide_file(guides_dir: Path, app_name: str) -> Path | None:
    if not guides_dir.is_dir():
        return None
    slug = _slugify_app(app_name)
    compact = slug.replace("-", "")
    if not slug or slug == "unknown-app":
        return None

    exact = guides_dir / f"{slug}.md"
    if exact.is_file():
        return exact

    # Alias handling for common shorthand like "fl64" or "fl"
    alias_hits = {
        "fl": "fl-studio-2026",
        "fl64": "fl-studio-2026",
        "fl-studio": "fl-studio-2026",
        "flstudio": "fl-studio-2026",
        "flstudio2026": "fl-studio-2026",
        "obs": "obs-studio",
        "sc": "soundcraft",
    }
    if slug in alias_hits:
        p = guides_dir / f"{alias_hits[slug]}.md"
        if p.is_file():
            return p
    if compact in alias_hits:
        p = guides_dir / f"{alias_hits[compact]}.md"
        if p.is_file():
            return p

    files = sorted(guides_dir.glob("*.md"))
    scored: list[tuple[int, int, Path]] = []
    for f in files:
        stem = f.stem.lower()
        stem_compact = stem.replace("-", "")
        if stem.startswith(slug) or slug.startswith(stem):
            scored.append((0, len(stem), f))
        elif slug in stem or stem in slug or (compact and (compact in stem_compact or stem_compact in compact)):
            scored.append((1, len(stem), f))
    if not scored:
        return None
    scored.sort(key=lambda item: (item[0], item[1]))
    return scored[0][2]


def read_app_guide(memory_dir: Path, app_name: str) -> str:
    guides_dir = memory_dir / "app_guides"
    found = find_guide_file(guides_dir, app_name)
    if found is None:
        return ""
    try:
        return found.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _read_desktop_metadata(app_id: str) -> dict[str, str]:
    """Read Comment / GenericName / Categories from matching .desktop file for offline understanding."""
    home = Path.home()
    dirs = [
        home / ".local" / "share" / "applications",
        home / ".local" / "share" / "flatpak" / "exports" / "share" / "applications",
        Path("/var/lib/flatpak/exports/share/applications"),
        Path("/usr/share/applications"),
    ]
    for d in dirs:
        cand = d / f"{app_id}.desktop"
        if not cand.is_file():
            continue
        meta: dict[str, str] = {}
        try:
            in_entry = False
            for raw in cand.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw.strip()
                if line.startswith("[") and line.endswith("]"):
                    in_entry = line == "[Desktop Entry]"
                    continue
                if not in_entry or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k in ("Name", "GenericName", "Comment", "Categories") and k not in meta:
                    meta[k] = v.strip()
        except OSError:
            continue
        if meta:
            return meta
    return {}


def register_app_knowledge_tools(registry: ToolRegistry, memory_dir: Path) -> None:
    guides_dir = (memory_dir / "app_guides").resolve()
    guides_dir.mkdir(parents=True, exist_ok=True)

    async def app_get_guide(args: dict[str, Any]) -> str:
        app_name = str(args["app_name"]).strip()
        found = find_guide_file(guides_dir, app_name)
        available = list_guide_names(guides_dir)
        if found is None:
            return json.dumps(
                {
                    "ok": True,
                    "found": False,
                    "app_name": app_name,
                    "available_guides": available,
                    "universal_guide": read_app_guide(memory_dir, "universal-desktop-apps")[:1500],
                    "next_step": (
                        f"No saved guide yet for '{app_name}'. Call app.research_app(app_name='{app_name}') "
                        "to understand what this app is and how to use it, then save what you learn with app.save_guide."
                    ),
                },
                indent=2,
            )
        content = found.read_text(encoding="utf-8", errors="replace").strip()
        return json.dumps(
            {
                "ok": True,
                "found": True,
                "app_name": app_name,
                "guide_id": found.stem,
                "guide_path": str(found),
                "guide": content,
                "available_guides": available,
            },
            indent=2,
        )

    async def app_research_app(args: dict[str, Any]) -> str:
        app_name = str(args["app_name"]).strip()
        task = str(args.get("task") or "").strip()
        existing_file = find_guide_file(guides_dir, app_name)
        existing_excerpt = existing_file.read_text(encoding="utf-8", errors="replace")[:2000] if existing_file else ""

        apps = await asyncio.to_thread(discover_installed_apps)
        matched = find_matching_app(app_name, apps)
        installed_info: dict[str, Any] = {}
        if matched is not None:
            installed_info = {
                "name": matched.name,
                "app_id": matched.app_id,
                "source": matched.source,
                "metadata": _read_desktop_metadata(matched.app_id),
            }

        online_ref: dict[str, Any] = {"ok": False, "hits": [], "overview": ""}
        try:
            query = f"{app_name} software" + (f" {task}" if task else "")
            wiki = await asyncio.to_thread(search_wikipedia_sync, query, 3)
            if wiki.get("ok") and wiki.get("results"):
                online_ref["ok"] = True
                online_ref["hits"] = wiki["results"]
                first_url = str(wiki["results"][0].get("url") or "")
                if first_url:
                    page = await asyncio.to_thread(fetch_web_page, first_url, 10.0)
                    if page.get("ok"):
                        online_ref["overview"] = str(page.get("text") or "")[:2500]
            elif wiki.get("error"):
                online_ref["error"] = wiki["error"]
        except Exception as exc:  # noqa: BLE001
            online_ref["error"] = str(exc)

        return json.dumps(
            {
                "ok": True,
                "app_name": app_name,
                "task": task,
                "installed_app": installed_info,
                "existing_guide_id": existing_file.stem if existing_file else "",
                "existing_guide": existing_excerpt,
                "online_reference": online_ref,
                "next_step": (
                    "Use this mental model + keyboard shortcuts when opening and operating the app with "
                    "desktop.open_app and desktop.see_screen(app_name=...). Once you learn useful controls or "
                    "workflows on this laptop, save them permanently via app.save_guide."
                ),
            },
            indent=2,
            ensure_ascii=False,
        )

    async def app_save_guide(args: dict[str, Any]) -> str:
        app_name = str(args["app_name"]).strip()
        slug = _slugify_app(app_name)
        target = (guides_dir / f"{slug}.md").resolve()
        if target.parent != guides_dir:
            return json.dumps({"ok": False, "error": "Invalid app guide path."}, indent=2)

        summary = str(args.get("summary") or "").strip()
        ui_layout = str(args.get("ui_layout") or "").strip()
        shortcuts = str(args.get("shortcuts") or "").strip()
        workflows = str(args.get("workflows") or "").strip()
        learned_tips = str(args.get("learned_tips") or "").strip()

        doc = (
            f"# {app_name}\n\n"
            f"## Summary\n{summary or 'Desktop application guide learned by Openskill Agent.'}\n\n"
            f"## UI Layout & Panels\n{ui_layout or '(Inspect live with desktop.see_screen and refine.)'}\n\n"
            f"## Key Keyboard Shortcuts\n{shortcuts or '(Add verified shortcuts here.)'}\n\n"
            f"## Common Workflows\n{workflows or '(Add step-by-step workflows here.)'}\n\n"
            f"## Learned Tips\n{learned_tips or '- Saved automatically from real usage.'}\n"
        )
        target.write_text(doc, encoding="utf-8")
        return json.dumps(
            {
                "ok": True,
                "guide_id": slug,
                "guide_path": str(target),
                "message": f"Saved permanent app guide for '{app_name}' (available offline).",
            },
            indent=2,
        )

    for spec in (
        ToolSpec(
            "app.get_guide",
            "Load Openskill Agent's saved UI layout, panels, keyboard shortcuts, and workflows for any desktop application (e.g., FL Studio 2026, SoundCraft, OBS Studio, Blender, GIMP, Chrome) before operating it.",
            {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string"},
                },
                "required": ["app_name"],
            },
            app_get_guide,
        ),
        ToolSpec(
            "app.research_app",
            "Understand an unfamiliar desktop application on this laptop (checks saved guides, installed .desktop metadata offline, and Wikipedia/public docs when online).",
            {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string"},
                    "task": {"type": "string", "description": "Optional goal inside the app"},
                },
                "required": ["app_name"],
            },
            app_research_app,
        ),
        ToolSpec(
            "app.save_guide",
            "Save or update a permanent Markdown guide for any desktop application in memory/app_guides/ so Openskill Agent remembers how to use it like an expert even offline.",
            {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string"},
                    "summary": {"type": "string"},
                    "ui_layout": {"type": "string"},
                    "shortcuts": {"type": "string"},
                    "workflows": {"type": "string"},
                    "learned_tips": {"type": "string"},
                },
                "required": ["app_name", "summary"],
            },
            app_save_guide,
        ),
    ):
        registry.register(spec)
