"""Tests for Openskill Agent v1.0.2 cross-platform release (PWA, Android Capacitor, CI)."""

from __future__ import annotations

import asyncio
import base64
import json
from pathlib import Path

from engine.channels import WebRemoteGateway
from engine.factory import AgentFactory
from engine.memory import MemoryStore
from engine.scheduler import JobScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_v102_version_consistency_and_mobile_files() -> None:
    assert 'version = "1.0.2"' in (REPO_ROOT / "engine" / "pyproject.toml").read_text(encoding="utf-8")
    assert json.loads((REPO_ROOT / "shell" / "package.json").read_text(encoding="utf-8"))["version"] == "1.0.2"
    assert json.loads((REPO_ROOT / "mobile" / "package.json").read_text(encoding="utf-8"))["version"] == "1.0.2"
    assert "v1.0.2" in (REPO_ROOT / "shell" / "renderer" / "index.html").read_text(encoding="utf-8")

    cap_cfg = json.loads((REPO_ROOT / "mobile" / "capacitor.config.json").read_text(encoding="utf-8"))
    assert cap_cfg["appId"] == "com.openskill.agent"
    assert cap_cfg["webDir"] == "www"
    assert cap_cfg["android"]["allowMixedContent"] is True

    mobile_js = (REPO_ROOT / "mobile" / "www" / "app.js").read_text(encoding="utf-8")
    factory = AgentFactory(REPO_ROOT / "agents", REPO_ROOT / "skills")
    for ag in factory.list_agents():
        assert f'id: "{ag["id"]}"' in mobile_js, f"Missing specialist in mobile app: {ag['id']}"

    workflow = (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    for expected in ("ubuntu-latest", "windows-latest", "macos-latest", "build-android", "publish-release", "OpenskillAgent-v1.0.2-android.apk"):
        assert expected in workflow


def test_pwa_assets_cors_voice_and_upload(tmp_path: Path) -> None:
    mem = MemoryStore(tmp_path / "agent.db", tmp_path / "memory")
    sched = JobScheduler(tmp_path / "agent.db", mem)
    factory = AgentFactory(REPO_ROOT / "agents", REPO_ROOT / "skills")
    uploads_dir = tmp_path / "uploads"

    async def echo_turn(channel: str, peer_id: str, agent_id: str, text: str, _cb) -> str:
        return f"OK:{text}"

    async def fake_transcribe(b64: str, mime: str) -> dict:
        assert b64 and mime == "audio/webm"
        return {"ok": True, "text": "Open my briefing"}

    async def _run() -> None:
        gw = WebRemoteGateway(
            factory,
            sched,
            echo_turn,
            lambda: None,
            uploads_dir=uploads_dir,
            transcribe_fn=fake_transcribe,
        )
        res = await gw.start(port=0, secret_token="tok_v102")
        assert res["ok"] is True
        port = res["listening_port"]

        async def _raw(req: str, body: bytes = b"") -> tuple[int, str, str]:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(req.encode("utf-8") + body)
            await writer.drain()
            raw = await reader.read()
            writer.close()
            await writer.wait_closed()
            head, _, rbody = raw.decode("utf-8", errors="replace").partition("\r\n\r\n")
            status = int(head.split(" ")[1])
            return status, head, rbody

        # Public PWA assets require NO auth token
        st_m, h_m, body_m = await _raw(f"GET /manifest.json HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n")
        assert st_m == 200 and json.loads(body_m)["name"] == "Openskill Agent"
        assert "Access-Control-Allow-Origin: *" in h_m

        st_i, _, body_i = await _raw(f"GET /icon.svg HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n")
        assert st_i == 200 and "<svg" in body_i

        st_sw, _, body_sw = await _raw(f"GET /sw.js HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n")
        assert st_sw == 200 and "serviceWorker" in body_sw or "addEventListener" in body_sw

        # CORS preflight
        st_opt, _, _ = await _raw(f"OPTIONS /api/chat HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n")
        assert st_opt == 204

        # Upload with path traversal safely sanitized
        up_payload = json.dumps(
            {"name": "../../evil/data.csv", "data_b64": base64.b64encode(b"a,b\n1,2\n").decode("ascii")}
        ).encode("utf-8")
        st_up, _, body_up = await _raw(
            f"POST /api/upload HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
            f"X-Openskill-Token: tok_v102\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(up_payload)}\r\nConnection: close\r\n\r\n",
            up_payload,
        )
        assert st_up == 200
        up_json = json.loads(body_up)
        assert up_json["ok"] is True and up_json["name"] == "data.csv"
        assert Path(up_json["path"]).parent == uploads_dir.resolve()

        # Voice endpoint
        v_payload = json.dumps({"audio_b64": base64.b64encode(b"AUD").decode("ascii"), "mime_type": "audio/webm"}).encode("utf-8")
        st_v, _, body_v = await _raw(
            f"POST /api/voice HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
            f"X-Openskill-Token: tok_v102\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(v_payload)}\r\nConnection: close\r\n\r\n",
            v_payload,
        )
        assert st_v == 200 and json.loads(body_v)["text"] == "Open my briefing"
        await gw.stop()

    try:
        asyncio.run(_run())
    finally:
        sched.close()
        mem.close()
