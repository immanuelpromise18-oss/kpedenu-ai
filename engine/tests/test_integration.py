"""End-to-end integration tests: stdio JSON-lines server, MCP JSON-RPC client, and Wayland portal."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import unittest
from pathlib import Path

from engine.desktop.wayland import WaylandPortalAdapter
from engine.tools.mcp_client import MCPServerConfig, StdioMCPClient


class TestIntegration(unittest.TestCase):
    def test_stdio_server_reload_roundtrip(self) -> None:
        async def _run() -> dict:
            repo_root = Path(__file__).resolve().parents[2]
            env = {**os.environ, "PYTHONPATH": str(repo_root / "engine" / "src"), "PYTHONUNBUFFERED": "1"}
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "engine.server",
                cwd=str(repo_root),
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                assert proc.stdin and proc.stdout
                msg = json.dumps({"type": "agent.reload", "session_id": "test-1", "payload": {}}) + "\n"
                proc.stdin.write(msg.encode("utf-8"))
                await proc.stdin.drain()
                line = await asyncio.wait_for(proc.stdout.readline(), timeout=5.0)
                return json.loads(line.decode("utf-8"))
            finally:
                proc.terminate()
                await proc.wait()

        resp = asyncio.run(_run())
        self.assertEqual(resp["type"], "status")
        self.assertEqual(resp["session_id"], "test-1")
        self.assertTrue(resp["payload"]["reloaded"])

    def test_stdio_server_handles_large_line_over_64kb(self) -> None:
        async def _run() -> tuple[list[dict], int]:
            repo_root = Path(__file__).resolve().parents[2]
            env = {**os.environ, "PYTHONPATH": str(repo_root / "engine" / "src"), "PYTHONUNBUFFERED": "1"}
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "engine.server",
                cwd=str(repo_root),
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                assert proc.stdin and proc.stdout
                big_msg = json.dumps(
                    {
                        "type": "voice.transcribe",
                        "session_id": "big-1",
                        "payload": {"audio_b64": "", "mime_type": "audio/webm", "padding": "A" * 120000},
                    }
                ) + "\n"
                reload_msg = json.dumps({"type": "agent.reload", "session_id": "big-2", "payload": {}}) + "\n"
                proc.stdin.write(big_msg.encode("utf-8"))
                proc.stdin.write(reload_msg.encode("utf-8"))
                proc.stdin.close()
                await proc.stdin.wait_closed()
                events: list[dict] = []
                while True:
                    line = await asyncio.wait_for(proc.stdout.readline(), timeout=5.0)
                    if not line:
                        break
                    events.append(json.loads(line.decode("utf-8")))
                rc = await asyncio.wait_for(proc.wait(), timeout=5.0)
                return events, rc
            finally:
                if proc.returncode is None:
                    proc.terminate()
                    await proc.wait()

        events, rc = asyncio.run(_run())
        self.assertEqual(rc, 0)
        types = {e["type"] for e in events}
        self.assertIn("voice.transcript", types)
        self.assertIn("status", types)
        reloaded = next(e for e in events if e["type"] == "status")
        self.assertTrue(reloaded["payload"]["reloaded"])

    def test_mcp_stdio_client_with_mock_server(self) -> None:
        mock_server_code = (
            "import json, sys\n"
            "for line in sys.stdin:\n"
            "    req = json.loads(line)\n"
            "    m = req.get('method')\n"
            "    if m == 'initialize':\n"
            "        res = {'serverInfo': {'name': 'mock-mcp'}}\n"
            "    elif m == 'tools/list':\n"
            "        res = {'tools': [{'name': 'ping', 'description': 'Returns pong'}]}\n"
            "    elif m == 'tools/call':\n"
            "        res = {'content': [{'type': 'text', 'text': 'pong'}]}\n"
            "    else:\n"
            "        res = {}\n"
            "    sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': req['id'], 'result': res}) + '\\n')\n"
            "    sys.stdout.flush()\n"
        )

        async def _run() -> tuple[dict, list, dict]:
            client = StdioMCPClient(MCPServerConfig("mock", [sys.executable, "-c", mock_server_code]))
            await client.start()
            try:
                init = await client.initialize()
                tools = await client.list_tools()
                call = await client.call_tool("ping", {})
                return init, tools, call
            finally:
                await client.close()

        init, tools, call = asyncio.run(_run())
        self.assertEqual(init["serverInfo"]["name"], "mock-mcp")
        self.assertEqual(tools[0]["name"], "ping")
        self.assertEqual(call["content"][0]["text"], "pong")

    def test_wayland_portal_status(self) -> None:
        info = WaylandPortalAdapter().status()
        self.assertEqual(info["bus"], "org.freedesktop.portal.Desktop")
        self.assertIn("org.freedesktop.portal.RemoteDesktop", info["interfaces"])


if __name__ == "__main__":
    unittest.main()
