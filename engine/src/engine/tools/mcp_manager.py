"""Live MCP Connectors Manager backed by StdioMCPClient and mcp_servers.json."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from engine.tools.mcp_client import MCPServerConfig, StdioMCPClient
from engine.tools.registry import ToolRegistry, ToolSpec

_SAFE_ID_RE = re.compile(r"[^a-z0-9_-]+")

STARTER_CONNECTORS: list[dict[str, Any]] = [
    {
        "id": "gmail",
        "name": "Gmail",
        "description": "Read inbox threads and send approved email replies via MCP.",
        "command": ["npx", "-y", "@gongrzhe/server-gmail-autoauth-mcp"],
        "env": {},
        "enabled": False,
        "category": "email",
    },
    {
        "id": "google-calendar",
        "name": "Google Calendar",
        "description": "Check your daily schedule and create calendar events via MCP.",
        "command": ["npx", "-y", "@cocal/google-calendar-mcp"],
        "env": {},
        "enabled": False,
        "category": "calendar",
    },
    {
        "id": "github",
        "name": "GitHub",
        "description": "Browse issues, PRs, and repositories via the official GitHub MCP server.",
        "command": ["npx", "-y", "@modelcontextprotocol/server-github"],
        "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": ""},
        "enabled": False,
        "category": "dev",
    },
    {
        "id": "filesystem-extra",
        "name": "Extra Folder Access",
        "description": "Grant read/write access to an additional local folder via MCP.",
        "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", str(Path.home() / "Documents")],
        "env": {},
        "enabled": False,
        "category": "files",
    },
]


def _slugify(raw: str) -> str:
    clean = _SAFE_ID_RE.sub("-", str(raw or "").strip().lower()).strip("-")
    return clean or "custom-mcp"


class MCPManager:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self._configs: dict[str, dict[str, Any]] = {}
        self._clients: dict[str, StdioMCPClient] = {}
        self._status: dict[str, dict[str, Any]] = {}
        self._load_or_seed()

    def _load_or_seed(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        if self.config_path.is_file():
            try:
                raw = json.loads(self.config_path.read_text(encoding="utf-8"))
                items = raw.get("connectors", []) if isinstance(raw, dict) else []
                for item in items:
                    if isinstance(item, dict) and item.get("id"):
                        cid = _slugify(str(item["id"]))
                        self._configs[cid] = {
                            "id": cid,
                            "name": str(item.get("name") or cid),
                            "description": str(item.get("description") or ""),
                            "command": list(item.get("command") or []),
                            "env": dict(item.get("env") or {}),
                            "enabled": bool(item.get("enabled", False)),
                            "category": str(item.get("category") or "custom"),
                        }
                        self._status[cid] = {"status": "disconnected", "tools": [], "error": ""}
                return
            except Exception:  # noqa: BLE001
                pass

        for tmpl in STARTER_CONNECTORS:
            cid = tmpl["id"]
            self._configs[cid] = dict(tmpl)
            self._status[cid] = {"status": "disconnected", "tools": [], "error": ""}
        self._save()

    def _save(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"connectors": list(self._configs.values())}
        self.config_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def list_connectors(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for cid, cfg in self._configs.items():
            st = self._status.get(cid) or {"status": "disconnected", "tools": [], "error": ""}
            result.append(
                {
                    **cfg,
                    "status": st["status"],
                    "tools": list(st["tools"]),
                    "tool_count": len(st["tools"]),
                    "error": st["error"],
                }
            )
        return result

    def upsert_connector(self, data: dict[str, Any]) -> dict[str, Any]:
        cid = _slugify(str(data.get("id") or data.get("name") or "custom-mcp"))
        raw_cmd = data.get("command")
        if isinstance(raw_cmd, str):
            cmd = [part for part in raw_cmd.split() if part]
        elif isinstance(raw_cmd, list):
            cmd = [str(part) for part in raw_cmd if str(part).strip()]
        else:
            cmd = []
        raw_env = data.get("env")
        env_dict: dict[str, str] = {}
        if isinstance(raw_env, dict):
            env_dict = {str(k): str(v) for k, v in raw_env.items() if str(k).strip()}
        elif isinstance(raw_env, str) and raw_env.strip():
            parsed = json.loads(raw_env)
            if isinstance(parsed, dict):
                env_dict = {str(k): str(v) for k, v in parsed.items() if str(k).strip()}

        existing = self._configs.get(cid) or {}
        cfg = {
            "id": cid,
            "name": str(data.get("name") or existing.get("name") or cid).strip(),
            "description": str(data.get("description") if data.get("description") is not None else existing.get("description", "")).strip(),
            "command": cmd if cmd else list(existing.get("command") or []),
            "env": env_dict if data.get("env") is not None else dict(existing.get("env") or {}),
            "enabled": bool(data.get("enabled", existing.get("enabled", False))),
            "category": str(data.get("category") or existing.get("category") or "custom"),
        }
        self._configs[cid] = cfg
        self._status.setdefault(cid, {"status": "disconnected", "tools": [], "error": ""})
        self._save()
        return cfg

    def delete_connector(self, cid: str) -> bool:
        key = _slugify(cid)
        if key not in self._configs:
            return False
        self._configs.pop(key, None)
        self._status.pop(key, None)
        self._save()
        return True

    async def connect(self, cid: str, registry: ToolRegistry) -> dict[str, Any]:
        key = _slugify(cid)
        cfg = self._configs.get(key)
        if not cfg:
            return {"ok": False, "error": f"Unknown connector: {cid}"}
        await self.disconnect(key, registry)
        cmd = list(cfg.get("command") or [])
        if not cmd:
            self._status[key] = {"status": "error", "tools": [], "error": "Missing command."}
            return {"ok": False, "error": "Missing command."}

        merged_env = dict(os.environ)
        for k, v in (cfg.get("env") or {}).items():
            if v:
                merged_env[str(k)] = str(v)

        client = StdioMCPClient(MCPServerConfig(name=key, command=cmd, env=merged_env))
        try:
            await client.start()
            await client.initialize()
            tools = await client.list_tools()
        except Exception as exc:  # noqa: BLE001
            await client.close()
            self._status[key] = {"status": "error", "tools": [], "error": str(exc)}
            return {"ok": False, "error": str(exc)}

        registered_names: list[str] = []
        for tool in tools:
            raw_name = str(tool.get("name") or "").strip()
            if not raw_name:
                continue
            full_name = f"mcp.{key}.{raw_name}"
            desc = str(tool.get("description") or f"MCP tool {raw_name} from {cfg['name']}")
            schema = dict(tool.get("inputSchema") or {"type": "object", "properties": {}})

            def _make_handler(c: StdioMCPClient, tname: str):
                async def _handler(args: dict[str, Any]) -> str:
                    res = await c.call_tool(tname, args)
                    return json.dumps(res, indent=2, ensure_ascii=False)

                return _handler

            registry.register(ToolSpec(full_name, desc, schema, _make_handler(client, raw_name)))
            registered_names.append(full_name)

        self._clients[key] = client
        self._status[key] = {"status": "connected", "tools": registered_names, "error": ""}
        return {"ok": True, "tools": registered_names}

    async def disconnect(self, cid: str, registry: ToolRegistry) -> None:
        key = _slugify(cid)
        client = self._clients.pop(key, None)
        if client is not None:
            try:
                await client.close()
            except Exception:  # noqa: BLE001
                pass
        registry.unregister_prefix(f"mcp.{key}.")
        if key in self._status:
            self._status[key] = {"status": "disconnected", "tools": [], "error": ""}

    async def toggle(self, cid: str, enabled: bool, registry: ToolRegistry) -> dict[str, Any]:
        key = _slugify(cid)
        cfg = self._configs.get(key)
        if not cfg:
            return {"ok": False, "error": f"Unknown connector: {cid}"}
        cfg["enabled"] = bool(enabled)
        self._save()
        if enabled:
            return await self.connect(key, registry)
        await self.disconnect(key, registry)
        return {"ok": True, "tools": []}

    async def connect_enabled(self, registry: ToolRegistry) -> None:
        for cid, cfg in list(self._configs.items()):
            if cfg.get("enabled"):
                await self.connect(cid, registry)

    async def close_all(self) -> None:
        for cid, client in list(self._clients.items()):
            try:
                await client.close()
            except Exception:  # noqa: BLE001
                pass
            self._clients.pop(cid, None)
