"""Sentinel policy engine (inspired by Meta Muse Sentinel + OpenSky approval rules).

Runs deterministically outside the LLM loop:
- Harmless read-only tools run without approval fatigue.
- Consequential/destructive actions require explicit human approval.
- Payment and destructive-delete actions NEVER allow voice-only approval.
- Default-deny on timeout (24s silence == deny).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    BLOCKED = "blocked"


class ApprovalDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    ALWAYS = "always"


@dataclass
class PolicyVerdict:
    risk: RiskLevel
    requires_approval: bool
    allow_voice_approval: bool
    reason: str
    target_summary: str


_DANGEROUS_SHELL_PATTERNS = [
    re.compile(r"\brm\s+(-[rf]+\s+|/)", re.IGNORECASE),
    re.compile(r"\bsudo\b", re.IGNORECASE),
    re.compile(r"\bmkfs\b|\bdd\s+if=", re.IGNORECASE),
    re.compile(r"\bchmod\s+777\b|\bchown\b", re.IGNORECASE),
    re.compile(r"\bcurl\b.*\|\s*(sh|bash)\b", re.IGNORECASE),
    re.compile(r"\bgit\s+push\b.*--force", re.IGNORECASE),
]

_SAFE_READ_SHELL_PREFIXES = (
    "ls",
    "pwd",
    "cat ",
    "head ",
    "tail ",
    "git status",
    "git diff",
    "git log",
    "python3 --version",
    "node --version",
)

_SAFE_TOOLS = {
    "fs.read",
    "fs.list",
    "fs.search",
    "memory.search",
    "skill.list",
    "skill.read",
    "queue.list_online_tasks",
    "desktop.capabilities",
    "agent.list",
    "agent.read",
    "agent.delegate",
    "voice.capabilities",
    "job.list",
    "briefing.generate",
    "desktop.open_app",
    "desktop.pointer",
    "video.extract_transcript",
    "video.save_report",
    "computer.open_url",
    "computer.click",
    "computer.click_text",
    "computer.type",
    "computer.scroll",
    "computer.screenshot",
    "computer.list_uploads",
}


class SentinelPolicy:
    def __init__(self, allowed_root: Path) -> None:
        self.allowed_root = allowed_root.resolve()
        self._session_allowlist: set[tuple[str, str]] = set()

    def remember_always(self, tool_name: str, scope: str) -> None:
        self._session_allowlist.add((tool_name, scope))

    def evaluate(self, tool_name: str, args: dict[str, Any]) -> PolicyVerdict:
        # Hard block automatic payments (per Duet & DESIGN.md rules)
        if "pay" in tool_name.lower() or "checkout" in tool_name.lower():
            return PolicyVerdict(
                risk=RiskLevel.BLOCKED,
                requires_approval=True,
                allow_voice_approval=False,
                reason="Automatic payment actions are blocked by policy.",
                target_summary=tool_name,
            )

        if tool_name in _SAFE_TOOLS:
            return PolicyVerdict(
                risk=RiskLevel.LOW,
                requires_approval=False,
                allow_voice_approval=True,
                reason="Read-only tool",
                target_summary=str(args.get("path") or args.get("query") or tool_name),
            )

        if tool_name == "fs.write":
            raw_path = str(args.get("path") or "")
            resolved = (self.allowed_root / raw_path).resolve() if not Path(raw_path).is_absolute() else Path(raw_path).resolve()
            inside_root = self.allowed_root in resolved.parents or resolved == self.allowed_root
            if not inside_root:
                return PolicyVerdict(
                    risk=RiskLevel.HIGH,
                    requires_approval=True,
                    allow_voice_approval=False,
                    reason="Write target is outside the allowed workspace directory.",
                    target_summary=str(resolved),
                )
            scope = f"write:{self.allowed_root}"
            if (tool_name, scope) in self._session_allowlist:
                return PolicyVerdict(RiskLevel.LOW, False, True, "Approved for session", str(resolved))
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Writing file inside workspace",
                target_summary=str(resolved),
            )

        if tool_name in ("shell.run", "computer.run_terminal"):
            cmd = str(args.get("command") or "").strip()
            for pat in _DANGEROUS_SHELL_PATTERNS:
                if pat.search(cmd):
                    return PolicyVerdict(
                        risk=RiskLevel.HIGH,
                        requires_approval=True,
                        allow_voice_approval=False,
                        reason="Destructive or privileged shell command (click/key approval only).",
                        target_summary=cmd,
                    )
            if any(cmd == p.strip() or cmd.startswith(p) for p in _SAFE_READ_SHELL_PREFIXES) and not any(
                op in cmd for op in (";", "&&", "||", "|", ">", "`", "$(")
            ):
                return PolicyVerdict(RiskLevel.LOW, False, True, "Read-only shell inspection", cmd)
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Shell command modifies state or runs arbitrary process.",
                target_summary=cmd,
            )

        if tool_name in {"memory.add", "queue.add_online_task"}:
            return PolicyVerdict(
                risk=RiskLevel.LOW,
                requires_approval=False,
                allow_voice_approval=True,
                reason="Local state append",
                target_summary=str(args.get("content") or args.get("title") or tool_name)[:80],
            )

        return PolicyVerdict(
            risk=RiskLevel.HIGH,
            requires_approval=True,
            allow_voice_approval=False,
            reason="Default-deny for unrecognized or external tool.",
            target_summary=f"{tool_name}({list(args.keys())})",
        )
