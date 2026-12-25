"""Strict schema & permission-inheritance validation for Agent Factory outputs."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class ValidationError(ValueError):
    """Raised when a generated agent definition fails schema or safety checks."""


_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
_FORBIDDEN_TOOL_SUBSTRINGS = ("pay", "checkout", "sudo", "root")


@dataclass
class AgentSpec:
    id: str
    name: str
    description: str
    system_prompt: str
    tools: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    memory_scope: str = "agent"
    max_steps: int = 15
    model_provider: str = "auto"
    online_model: str = "auto"
    offline_model: str = "qwen2.5-coder:7b"


def validate_agent_spec(spec: AgentSpec, creator_allowed_tools: set[str]) -> None:
    if not _ID_PATTERN.match(spec.id):
        raise ValidationError(
            f"Invalid agent id '{spec.id}': must be 2-40 lowercase alphanumeric/hyphen chars starting with a letter."
        )
    if spec.id in ("default", "system", "admin"):
        raise ValidationError(f"Reserved agent id: '{spec.id}'")
    if not spec.name.strip():
        raise ValidationError("Agent name must not be empty.")
    if len(spec.system_prompt.strip()) < 20:
        raise ValidationError("Agent system_prompt is too short (minimum 20 characters).")
    if spec.memory_scope not in ("none", "agent", "shared"):
        raise ValidationError(f"Invalid memory_scope: '{spec.memory_scope}'")
    if not (1 <= spec.max_steps <= 40):
        raise ValidationError(f"max_steps must be between 1 and 40 (got {spec.max_steps}).")

    # Safety Cap: a generated agent can NEVER grant itself tools its creator does not hold
    for tool in spec.tools:
        low = tool.lower()
        if any(bad in low for bad in _FORBIDDEN_TOOL_SUBSTRINGS):
            raise ValidationError(f"Forbidden tool requested by generated agent: '{tool}'")
        if tool not in creator_allowed_tools:
            raise ValidationError(
                f"Permission escalation blocked: tool '{tool}' is not in creator's allowed tool set."
            )
