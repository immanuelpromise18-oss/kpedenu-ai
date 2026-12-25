"""Agent Factory creator & hot-reloading registry (agents/<id>/agent.yaml + system.md)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.factory.schema import AgentSpec, validate_agent_spec


class AgentFactory:
    def __init__(self, agents_dir: Path, skills_dir: Path) -> None:
        self.agents_dir = agents_dir
        self.skills_dir = skills_dir
        self.agents_dir.mkdir(parents=True, exist_ok=True)
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def create_agent(
        self,
        spec: AgentSpec,
        creator_allowed_tools: set[str],
        skill_content: str | None = None,
    ) -> dict[str, str]:
        validate_agent_spec(spec, creator_allowed_tools)

        agent_dir = (self.agents_dir / spec.id).resolve()
        if self.agents_dir.resolve() not in agent_dir.parents:
            raise ValueError("Path traversal blocked in agent creation.")
        agent_dir.mkdir(parents=True, exist_ok=True)

        # Write clean YAML (no external PyYAML dependency required)
        tools_yaml = "\n".join(f"  - {t}" for t in spec.tools) if spec.tools else "  []"
        skills_list = list(spec.skills)
        if skill_content and spec.id not in skills_list:
            skills_list.append(spec.id)
        skills_yaml = "\n".join(f"  - {s}" for s in skills_list) if skills_list else "  []"

        yaml_text = (
            f"id: {spec.id}\n"
            f"name: {json.dumps(spec.name)}\n"
            f"description: {json.dumps(spec.description)}\n"
            f"model:\n"
            f"  provider: {spec.model_provider}\n"
            f"  online_model: {spec.online_model}\n"
            f"  offline_model: {spec.offline_model}\n"
            f"tools:\n{tools_yaml}\n"
            f"skills:\n{skills_yaml}\n"
            f"memory_scope: {spec.memory_scope}\n"
            f"max_steps: {spec.max_steps}\n"
            f"system_prompt: system.md\n"
        )

        yaml_path = agent_dir / "agent.yaml"
        prompt_path = agent_dir / "system.md"
        yaml_path.write_text(yaml_text, encoding="utf-8")
        prompt_path.write_text(spec.system_prompt.strip() + "\n", encoding="utf-8")

        result = {
            "agent_id": spec.id,
            "agent_yaml": str(yaml_path),
            "system_md": str(prompt_path),
        }

        if skill_content:
            skill_dir = (self.skills_dir / spec.id).resolve()
            if self.skills_dir.resolve() not in skill_dir.parents:
                raise ValueError("Path traversal blocked in skill creation.")
            skill_dir.mkdir(parents=True, exist_ok=True)
            skill_path = skill_dir / "SKILL.md"
            skill_path.write_text(skill_content.strip() + "\n", encoding="utf-8")
            result["skill_md"] = str(skill_path)

        return result

    def list_agents(self) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        for yaml_file in sorted(self.agents_dir.glob("*/agent.yaml")):
            agent_id = yaml_file.parent.name
            name = agent_id
            desc = ""
            for line in yaml_file.read_text(encoding="utf-8").splitlines():
                if line.startswith("name:"):
                    name = line.split(":", 1)[1].strip().strip('"')
                elif line.startswith("description:"):
                    desc = line.split(":", 1)[1].strip().strip('"')
            found.append({"id": agent_id, "name": name, "description": desc, "path": str(yaml_file)})
        return found

    def read_agent(self, agent_id: str) -> dict[str, str]:
        agent_dir = (self.agents_dir / agent_id).resolve()
        if self.agents_dir.resolve() not in agent_dir.parents:
            raise ValueError("Invalid agent id")
        yaml_path = agent_dir / "agent.yaml"
        prompt_path = agent_dir / "system.md"
        if not yaml_path.is_file():
            raise KeyError(f"Agent not found: {agent_id}")
        return {
            "id": agent_id,
            "agent_yaml": yaml_path.read_text(encoding="utf-8"),
            "system_md": prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else "",
        }
