"""Cross-source Linux desktop app discovery (Flatpak + .desktop launchers + $PATH)."""

from __future__ import annotations

import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

_DESKTOP_PLACEHOLDERS = {
    "%f", "%F", "%u", "%U", "%i", "%c", "%k", "%d", "%D", "%n", "%N", "%v", "%m",
}


@dataclass
class InstalledApp:
    name: str
    app_id: str
    source: str  # "flatpak" | "desktop" | "path"
    exec_cmd: list[str]


def _parse_flatpak_output(text: str) -> list[InstalledApp]:
    apps: list[InstalledApp] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or "\t" not in line:
            continue
        name, app_id = (part.strip() for part in line.split("\t", 1))
        if not name or not app_id or name.lower() == "name":
            continue
        apps.append(
            InstalledApp(
                name=name,
                app_id=app_id,
                source="flatpak",
                exec_cmd=["flatpak", "run", app_id],
            )
        )
    return apps


def _parse_desktop_file(path: Path) -> InstalledApp | None:
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

    in_entry = False
    name = ""
    exec_raw = ""
    no_display = False
    hidden = False

    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            in_entry = line == "[Desktop Entry]"
            continue
        if not in_entry or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if k == "Name" and not name:
            name = v
        elif k == "Exec" and not exec_raw:
            exec_raw = v
        elif k == "NoDisplay" and v.lower() == "true":
            no_display = True
        elif k == "Hidden" and v.lower() == "true":
            hidden = True

    if no_display or hidden or not name or not exec_raw:
        return None

    try:
        parts = shlex.split(exec_raw)
    except ValueError:
        parts = exec_raw.split()
    cmd = [p for p in parts if p not in _DESKTOP_PLACEHOLDERS]
    if not cmd:
        return None

    return InstalledApp(
        name=name,
        app_id=path.stem,
        source="desktop",
        exec_cmd=cmd,
    )


def discover_installed_apps(
    extra_desktop_dirs: list[Path] | None = None,
    include_flatpak: bool = True,
) -> list[InstalledApp]:
    apps: list[InstalledApp] = []
    seen: set[tuple[str, str]] = set()

    def _add(app: InstalledApp) -> None:
        key = (app.name.lower(), app.app_id.lower())
        if key not in seen:
            seen.add(key)
            apps.append(app)

    if include_flatpak and shutil.which("flatpak"):
        try:
            proc = subprocess.run(
                ["flatpak", "list", "--app", "--columns=name,application"],
                capture_output=True,
                text=True,
                timeout=5.0,
                check=False,
            )
            if proc.returncode == 0:
                for app in _parse_flatpak_output(proc.stdout):
                    _add(app)
        except (OSError, subprocess.SubprocessError):
            pass

    home = Path.home()
    dirs: list[Path] = [
        home / ".local" / "share" / "applications",
        home / ".local" / "share" / "flatpak" / "exports" / "share" / "applications",
        Path("/var/lib/flatpak/exports/share/applications"),
        Path("/usr/share/applications"),
    ]
    if extra_desktop_dirs:
        dirs = list(extra_desktop_dirs) + dirs

    for d in dirs:
        if not d.is_dir():
            continue
        for desktop_file in sorted(d.glob("*.desktop")):
            parsed = _parse_desktop_file(desktop_file)
            if parsed is not None:
                _add(parsed)
    return apps


def find_matching_app(query: str, apps: list[InstalledApp]) -> InstalledApp | None:
    q = str(query or "").strip().lower()
    if not q:
        return None
    q_compact = q.replace(" ", "").replace("-", "").replace("_", "")

    scored: list[tuple[int, int, int, InstalledApp]] = []
    for app in apps:
        name_low = app.name.lower()
        id_low = app.app_id.lower()
        tail_low = id_low.rsplit(".", 1)[-1]
        name_compact = name_low.replace(" ", "").replace("-", "").replace("_", "")
        src_bonus = 0 if app.source == "flatpak" else (1 if app.source == "desktop" else 2)

        score: int | None = None
        if q in (name_low, id_low, tail_low) or q_compact == name_compact:
            score = 0
        elif name_low.startswith(q) or tail_low.startswith(q) or name_compact.startswith(q_compact):
            score = 1
        elif q in name_low or q in id_low or q_compact in name_compact:
            score = 2

        if score is not None:
            scored.append((score, src_bonus, len(app.name), app))

    if not scored:
        return None
    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    return scored[0][3]


def resolve_app_command(
    raw_name: str,
    url: str = "",
    aliases: dict[str, list[str]] | None = None,
) -> tuple[list[str] | None, str]:
    cleaned = str(raw_name or "").strip()
    if not cleaned:
        return None, ""

    if aliases:
        candidates = aliases.get(cleaned.lower(), [])
        for cand in candidates:
            found = shutil.which(cand)
            if found:
                cmd = [found, url] if url else [found]
                return cmd, found

    apps = discover_installed_apps()
    matched = find_matching_app(cleaned, apps)
    if matched is not None:
        cmd = list(matched.exec_cmd)
        if url:
            cmd.append(url)
        return cmd, f"{matched.name} [{matched.source}: {matched.app_id}]"

    direct = shutil.which(cleaned.lower())
    if direct:
        cmd = [direct, url] if url else [direct]
        return cmd, direct

    return None, ""
