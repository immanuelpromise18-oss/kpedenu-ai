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
    human_title: str = ""
    human_message: str = ""


_URL_HOST_RE = re.compile(r"https?://([^/\s'\"\\]+)", re.IGNORECASE)


def _describe_shell_command(tool_name: str, cmd: str, is_dangerous: bool) -> tuple[str, str]:
    where = "on its isolated Agent Computer" if tool_name == "computer.run_terminal" else "on your computer"
    low = cmd.lower()
    if is_dangerous:
        if re.search(r"\bsudo\b", low):
            return (
                "Run an administrator command",
                f"Openskill Agent wants to run a privileged administrator command {where}. Only allow this if you trust it.",
            )
        if re.search(r"\brm\s+", low):
            return (
                "Delete files permanently",
                f"Openskill Agent wants to delete files {where}. This cannot be undone.",
            )
        return (
            "Run a high-risk command",
            f"Openskill Agent wants to run a potentially destructive command {where}.",
        )

    hosts: list[str] = []
    for host in _URL_HOST_RE.findall(cmd):
        if host not in hosts:
            hosts.append(host)
        if len(hosts) >= 2:
            break
    if hosts:
        return (
            "Fetch data from the web",
            f"Openskill Agent wants to run a script {where} to contact {', '.join(hosts)}.",
        )
    if low.startswith(("python ", "python3 ", "node ")):
        return ("Run a script", f"Openskill Agent wants to run a script {where}.")
    if low.startswith("git "):
        return ("Run a Git action", f"Openskill Agent wants to run a Git command {where}.")
    if low.startswith(("pip ", "pip3 ", "npm ", "apt ", "apt-get ")):
        return ("Install software packages", f"Openskill Agent wants to install packages {where}.")
    return ("Run a terminal command", f"Openskill Agent wants to run a command {where}.")


_DANGEROUS_SHELL_PATTERNS = [
    re.compile(r"\brm\s+(-[rf]+\s+|/)", re.IGNORECASE),
    re.compile(r"\bsudo\b", re.IGNORECASE),
    re.compile(r"\bmkfs\b|\bdd\s+if=", re.IGNORECASE),
    re.compile(r"\bchmod\s+777\b|\bchown\b", re.IGNORECASE),
    re.compile(r"\bcurl\b.*\|\s*(sh|bash)\b", re.IGNORECASE),
    re.compile(r"\bgit\s+push\b.*--force", re.IGNORECASE),
    re.compile(r"\bpkill\b|\bkillall\b", re.IGNORECASE),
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
    "desktop.list_apps",
    "desktop.pointer",
    "desktop.see_screen",
    "desktop.click",
    "desktop.drag",
    "desktop.type",
    "desktop.press_keys",
    "desktop.scroll",
    "desktop.wait",
    "music.create_midi",
    "music.open_in_daw",
    "app.get_guide",
    "app.research_app",
    "app.save_guide",
    "video.extract_transcript",
    "video.save_report",
    "computer.open_url",
    "computer.click",
    "computer.click_text",
    "computer.type",
    "computer.scroll",
    "computer.screenshot",
    "computer.preview_file",
    "computer.list_uploads",
    "places.find_contacts",
    "web.fetch",
    "web.search_wiki",
    "data.profile",
    "data.analyze",
    "data.clean_export",
    "draft.create",
    "draft.list",
    "plan.update",
    "channels.status",
    "channels.open_setup",
    "channels.connect_telegram",
    "channels.send_phone_message",
    "data.dashboard",
}

DEFAULT_TRUST_LEVELS: dict[str, str] = {
    "files": "ask",
    "shell": "ask",
    "web": "trusted",
    "desktop": "trusted",
    "external": "draft_first",
}
VALID_TRUST_LEVELS = ("ask", "draft_first", "trusted")

_MCP_READ_VERBS = ("list", "get", "read", "search", "find", "fetch", "ping", "query", "status")
_WEB_TOOLS = {"web.fetch", "computer.open_url", "browser.open"}
_DESKTOP_ACTION_TOOLS = {
    "desktop.click",
    "desktop.drag",
    "desktop.type",
    "desktop.press_keys",
    "desktop.open_app",
}


class SentinelPolicy:
    def __init__(self, allowed_root: Path) -> None:
        self.allowed_root = allowed_root.resolve()
        self._session_allowlist: set[tuple[str, str]] = set()
        self._trust_levels: dict[str, str] = dict(DEFAULT_TRUST_LEVELS)

    def set_allowed_root(self, new_root: Path) -> None:
        self.allowed_root = new_root.resolve()

    def remember_always(self, tool_name: str, scope: str) -> None:
        self._session_allowlist.add((tool_name, scope))

    def get_trust_levels(self) -> dict[str, str]:
        return dict(self._trust_levels)

    def set_trust_level(self, category: str, level: str) -> dict[str, str]:
        cat = str(category or "").strip().lower()
        lvl = str(level or "").strip().lower()
        if cat not in DEFAULT_TRUST_LEVELS:
            raise ValueError(f"Unknown trust category: {category}")
        if lvl not in VALID_TRUST_LEVELS:
            raise ValueError(f"Invalid trust level: {level}")
        self._trust_levels[cat] = lvl
        return dict(self._trust_levels)

    def load_trust_levels(self, data: dict[str, Any] | None) -> None:
        if not isinstance(data, dict):
            return
        for cat in DEFAULT_TRUST_LEVELS:
            val = str(data.get(cat) or "").strip().lower()
            if val in VALID_TRUST_LEVELS:
                self._trust_levels[cat] = val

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

        if tool_name in _WEB_TOOLS and self._trust_levels.get("web") == "ask":
            url = str(args.get("url") or "a website")
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Web access requires approval under current Trust Level.",
                target_summary=url,
                human_title="Access a website",
                human_message=f"Openskill Agent wants to open {url}.",
            )

        if tool_name in _DESKTOP_ACTION_TOOLS and self._trust_levels.get("desktop") == "ask":
            label = str(args.get("app_name") or args.get("caption") or tool_name)
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Desktop control requires approval under current Trust Level.",
                target_summary=label,
                human_title="Control a desktop app",
                human_message=f"Openskill Agent wants to interact with your desktop ({label}).",
            )

        if tool_name.startswith("mcp."):
            parts = tool_name.split(".")
            verb = parts[-1].lower() if parts else ""
            if any(verb == v or verb.startswith(f"{v}_") for v in _MCP_READ_VERBS):
                return PolicyVerdict(
                    risk=RiskLevel.LOW,
                    requires_approval=False,
                    allow_voice_approval=True,
                    reason="Read-only connected MCP tool",
                    target_summary=tool_name,
                )
            connector = parts[1] if len(parts) > 2 else "connected service"
            if self._trust_levels.get("external") == "trusted":
                return PolicyVerdict(
                    risk=RiskLevel.LOW,
                    requires_approval=False,
                    allow_voice_approval=True,
                    reason="External actions trusted by user setting",
                    target_summary=tool_name,
                )
            return PolicyVerdict(
                risk=RiskLevel.HIGH,
                requires_approval=True,
                allow_voice_approval=False,
                reason="External connected-service write/send action requires approval.",
                target_summary=f"{tool_name}({list(args.keys())})",
                human_title=f"Action on {connector}",
                human_message=f"Openskill Agent wants to run '{parts[-1]}' on your connected {connector} account.",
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
            fname = resolved.name or raw_path or "file"
            inside_root = self.allowed_root in resolved.parents or resolved == self.allowed_root
            if not inside_root:
                return PolicyVerdict(
                    risk=RiskLevel.HIGH,
                    requires_approval=True,
                    allow_voice_approval=False,
                    reason="Write target is outside the allowed workspace directory.",
                    target_summary=str(resolved),
                    human_title="Save a file outside workspace",
                    human_message=f'Openskill Agent wants to save "{fname}" outside your workspace folder.',
                )
            scope = f"write:{self.allowed_root}"
            if self._trust_levels.get("files") == "trusted" or (tool_name, scope) in self._session_allowlist:
                return PolicyVerdict(RiskLevel.LOW, False, True, "Approved workspace write", str(resolved))
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Writing file inside workspace",
                target_summary=str(resolved),
                human_title="Save a file",
                human_message=f'Openskill Agent wants to save "{fname}" inside your workspace.',
            )

        if tool_name in ("shell.run", "computer.run_terminal"):
            cmd = str(args.get("command") or "").strip()
            for pat in _DANGEROUS_SHELL_PATTERNS:
                if pat.search(cmd):
                    h_title, h_msg = _describe_shell_command(tool_name, cmd, is_dangerous=True)
                    return PolicyVerdict(
                        risk=RiskLevel.HIGH,
                        requires_approval=True,
                        allow_voice_approval=False,
                        reason="Destructive or privileged shell command (click/key approval only).",
                        target_summary=cmd,
                        human_title=h_title,
                        human_message=h_msg,
                    )
            if tool_name == "computer.run_terminal":
                h_title, h_msg = _describe_shell_command(tool_name, cmd, is_dangerous=False)
                return PolicyVerdict(
                    risk=RiskLevel.LOW,
                    requires_approval=False,
                    allow_voice_approval=True,
                    reason="Isolated Agent Computer task",
                    target_summary=cmd,
                    human_title=h_title,
                    human_message=h_msg,
                )
            if self._trust_levels.get("shell") == "trusted":
                return PolicyVerdict(RiskLevel.LOW, False, True, "Shell trusted by user setting", cmd)
            if any(cmd == p.strip() or cmd.startswith(p) for p in _SAFE_READ_SHELL_PREFIXES) and not any(
                op in cmd for op in (";", "&&", "||", "|", ">", "`", "$(")
            ):
                return PolicyVerdict(RiskLevel.LOW, False, True, "Read-only shell inspection", cmd)
            h_title, h_msg = _describe_shell_command(tool_name, cmd, is_dangerous=False)
            return PolicyVerdict(
                risk=RiskLevel.MEDIUM,
                requires_approval=True,
                allow_voice_approval=True,
                reason="Shell command modifies state or runs arbitrary process.",
                target_summary=cmd,
                human_title=h_title,
                human_message=h_msg,
            )

        if tool_name in {"memory.add", "queue.add_online_task"}:
            return PolicyVerdict(
                risk=RiskLevel.LOW,
                requires_approval=False,
                allow_voice_approval=True,
                reason="Local state append",
                target_summary=str(args.get("content") or args.get("title") or tool_name)[:80],
            )

        if tool_name == "agent.create":
            agent_label = str(args.get("name") or args.get("id") or "new agent")
            return PolicyVerdict(
                risk=RiskLevel.HIGH,
                requires_approval=True,
                allow_voice_approval=False,
                reason="Creating a new specialist agent definition.",
                target_summary=f"{tool_name}({agent_label})",
                human_title="Create a new specialist agent",
                human_message=f'Openskill Agent wants to create a new specialist agent named "{agent_label}".',
            )

        if tool_name == "skill.improve":
            skill_label = str(args.get("name") or "")
            return PolicyVerdict(
                risk=RiskLevel.HIGH,
                requires_approval=True,
                allow_voice_approval=False,
                reason="Updating a saved SKILL.md procedure.",
                target_summary=f"{tool_name}({skill_label})",
                human_title="Upgrade a skill",
                human_message=f'Openskill Agent wants to add a learned improvement to the "{skill_label}" skill.',
            )

        if tool_name == "browser.extract":
            url = str(args.get("url") or "a web page")
            return PolicyVerdict(
                risk=RiskLevel.HIGH,
                requires_approval=True,
                allow_voice_approval=False,
                reason="Reading external web page content.",
                target_summary=url,
                human_title="Read a web page",
                human_message=f"Openskill Agent wants to open and read {url}.",
            )

        return PolicyVerdict(
            risk=RiskLevel.HIGH,
            requires_approval=True,
            allow_voice_approval=False,
            reason="Default-deny for unrecognized or external tool.",
            target_summary=f"{tool_name}({list(args.keys())})",
            human_title="Permission requested",
            human_message=f"Openskill Agent is asking permission to use {tool_name}.",
        )
