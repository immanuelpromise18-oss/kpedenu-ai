"""Progressive-disclosure SKILL.md loader (compatible with agentskills.io)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class SkillMeta:
    name: str
    description: str
    path: Path


class SkillRegistry:
    def __init__(self, skills_dir: Path) -> None:
        self.skills_dir = skills_dir
        self._skills: dict[str, SkillMeta] = {}
        self.reload()

    def reload(self) -> None:
        self._skills.clear()
        if not self.skills_dir.is_dir():
            return
        for skill_md in sorted(self.skills_dir.glob("*/SKILL.md")):
            meta = self._parse_frontmatter(skill_md)
            if meta:
                self._skills[meta.name] = meta

    def list_index(self) -> list[SkillMeta]:
        return list(self._skills.values())

    def read_skill(self, name: str) -> str:
        meta = self._skills.get(name)
        if not meta:
            raise KeyError(f"Unknown skill: {name}")
        return meta.path.read_text(encoding="utf-8")

    def format_prompt_index(self) -> str:
        if not self._skills:
            return ""
        lines = ["Available skills (call skill.read to load full instructions):"]
        for s in self._skills.values():
            lines.append(f"- {s.name}: {s.description}")
        return "\n".join(lines)

    @staticmethod
    def _parse_frontmatter(path: Path) -> SkillMeta | None:
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---"):
            return SkillMeta(name=path.parent.name, description="", path=path)
        parts = text.split("---", 2)
        if len(parts) < 3:
            return None
        name = path.parent.name
        desc = ""
        for line in parts[1].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                k, v = k.strip().lower(), v.strip().strip('"').strip("'")
                if k == "name" and v:
                    name = v
                elif k == "description":
                    desc = v
        return SkillMeta(name=name, description=desc, path=path)
