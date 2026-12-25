"""Lightweight stdio JSON-RPC 2.0 MCP (Model Context Protocol) client."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any


@dataclass
class MCPServerConfig:
    name: str
    command: list[str]
    env: dict[str, str] | None = None


class StdioMCPClient:
    """Connects to an isolated MCP server over stdio using JSON-RPC 2.0."""

    def __init__(self, config: MCPServerConfig) -> None:
        self.config = config
        self._proc: asyncio.subprocess.Process | None = None
        self._req_id = 0

    async def start(self) -> None:
        self._proc = await asyncio.create_subprocess_exec(
            *self.config.command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self.config.env,
        )

    async def close(self) -> None:
        if self._proc and self._proc.returncode is None:
            self._proc.terminate()
            try:
                await asyncio.wait_for(self._proc.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                self._proc.kill()
        self._proc = None

    async def request(self, method: str, params: dict[str, Any] | None = None, timeout_s: float = 15.0) -> dict[str, Any]:
        if not self._proc or not self._proc.stdin or not self._proc.stdout:
            raise RuntimeError(f"MCP server '{self.config.name}' is not running.")
        self._req_id += 1
        req_id = self._req_id
        payload = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}
        self._proc.stdin.write((json.dumps(payload) + "\n").encode("utf-8"))
        await self._proc.stdin.drain()

        raw = await asyncio.wait_for(self._proc.stdout.readline(), timeout=timeout_s)
        if not raw:
            raise RuntimeError(f"MCP server '{self.config.name}' closed stdout unexpectedly.")
        msg = json.loads(raw.decode("utf-8", errors="replace"))
        if "error" in msg:
            raise RuntimeError(f"MCP error ({method}): {msg['error']}")
        return dict(msg.get("result") or {})

    async def initialize(self) -> dict[str, Any]:
        return await self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "openskill-agent", "version": "0.1.0"},
            },
        )

    async def list_tools(self) -> list[dict[str, Any]]:
        res = await self.request("tools/list")
        return list(res.get("tools") or [])

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return await self.request("tools/call", {"name": name, "arguments": arguments})
