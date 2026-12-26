"""Tests for Hermes-style Telegram & WhatsApp mobile control gateways."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
from pathlib import Path

from engine.channels import (
    ChannelConfigStore,
    ChannelRouter,
    TelegramGateway,
    WhatsAppGateway,
    chunk_message,
    extract_whatsapp_messages,
    verify_meta_signature,
)
from engine.factory import AgentFactory
from engine.memory import MemoryStore
from engine.safety import ApprovalDecision, PolicyVerdict, RiskLevel
from engine.scheduler import JobScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_router(tmp_path: Path):
    mem = MemoryStore(tmp_path / "agent.db", tmp_path / "memory")
    sched = JobScheduler(tmp_path / "agent.db", mem)
    store = ChannelConfigStore(tmp_path / "channels.json")
    factory = AgentFactory(REPO_ROOT / "agents", REPO_ROOT / "skills")
    cancelled = {"count": 0}
    turns: list[tuple[str, str, str]] = []

    async def run_turn(channel: str, peer_id: str, agent_id: str, text: str, _approval_cb) -> str:
        turns.append((channel, agent_id, text))
        return f"[{agent_id}] Echo: {text}"

    def cancel_fn() -> None:
        cancelled["count"] += 1

    router = ChannelRouter(store, factory, sched, run_turn, cancel_fn)
    return mem, sched, store, router, turns, cancelled


def test_pairing_secret_masking_and_rotation(tmp_path: Path) -> None:
    mem, sched, store, router, turns, _ = _make_router(tmp_path)
    sent: list[str] = []

    async def send(msg: str) -> None:
        sent.append(msg)

    try:
        store.update_telegram({"bot_token": "123456:SECRETTOKEN9999", "enabled": True})
        view = store.masked_public_view()
        assert view["telegram"]["has_token"] is True
        assert view["telegram"]["token_hint"] == "...9999"
        assert "SECRETTOKEN" not in json.dumps(view)

        code1 = store.get("telegram")["pairing_code"]
        # Unpaired phone blocked from reaching LLM
        asyncio.run(router.handle_incoming("telegram", "chat1", "hello", send))
        assert turns == []
        assert "not paired" in sent[-1].lower()

        # Wrong code rejected
        asyncio.run(router.handle_incoming("telegram", "chat1", "/pair 000000", send))
        assert not store.is_paired("telegram", "chat1")

        # Valid code pairs & rotates immediately
        asyncio.run(router.handle_incoming("telegram", "chat1", f"/pair {code1}", send))
        assert store.is_paired("telegram", "chat1")
        assert store.get("telegram")["pairing_code"] != code1

        # Persistence across reload
        reloaded = ChannelConfigStore(tmp_path / "channels.json")
        assert reloaded.is_paired("telegram", "chat1")

        # Revoke works
        assert store.revoke_peer("telegram", "chat1") is True
        assert not store.is_paired("telegram", "chat1")
    finally:
        sched.close()
        mem.close()


def test_slash_commands_and_chat_routing(tmp_path: Path) -> None:
    mem, sched, store, router, turns, cancelled = _make_router(tmp_path)
    sent: list[str] = []

    async def send(msg: str) -> None:
        sent.append(msg)

    try:
        code = store.get("telegram")["pairing_code"]
        store.pair_peer("telegram", "999", code)
        draft = sched.create_draft("email", "client@test.com", "Proposal", "Hi!")

        asyncio.run(router.handle_incoming("telegram", "999", "/agents", send))
        assert "team-lead" in sent[-1]

        asyncio.run(router.handle_incoming("telegram", "999", "/agent team-lead", send))
        assert store.get("telegram")["active_agent_id"] == "team-lead"

        asyncio.run(router.handle_incoming("telegram", "999", "/briefing", send))
        assert "Daily Briefing" in sent[-1]

        asyncio.run(router.handle_incoming("telegram", "999", "/drafts", send))
        assert draft["id"] in sent[-1]

        asyncio.run(router.handle_incoming("telegram", "999", f"/approve {draft['id']}", send))
        assert sched.get_draft(draft["id"])["status"] == "approved"

        asyncio.run(router.handle_incoming("telegram", "999", "/stop", send))
        assert cancelled["count"] == 1

        asyncio.run(router.handle_incoming("telegram", "999", "Build my launch plan", send))
        assert turns[-1] == ("telegram", "team-lead", "Build my launch plan")
        assert "[team-lead] Echo: Build my launch plan" in sent[-1]
    finally:
        sched.close()
        mem.close()


def test_remote_approvals_and_safety_locks(tmp_path: Path) -> None:
    mem, sched, store, router, _, _ = _make_router(tmp_path)
    sent: list[str] = []

    async def send(msg: str) -> None:
        sent.append(msg)

    try:
        code = store.get("telegram")["pairing_code"]
        store.pair_peer("telegram", "42", code)
        cb = router.make_remote_approval_cb("telegram", "42", send)

        # High-risk / non-voice / payment actions are ALWAYS denied remotely
        high_v = PolicyVerdict(RiskLevel.HIGH, True, False, "sudo", "sudo ls", "Admin command", "Needs admin")
        assert asyncio.run(cb("shell.run", {"command": "sudo ls"}, high_v)) == ApprovalDecision.DENY
        assert "blocked remotely" in sent[-1].lower()

        pay_v = PolicyVerdict(RiskLevel.BLOCKED, True, False, "pay", "pay", "Payment", "Blocked")
        assert asyncio.run(cb("stripe.pay", {}, pay_v)) == ApprovalDecision.DENY

        # Medium-risk approval resolves with YES <code>
        async def _test_yes() -> ApprovalDecision:
            med_v = PolicyVerdict(RiskLevel.MEDIUM, True, True, "write", "a.md", "Save file", "Save a.md")
            task = asyncio.create_task(cb("fs.write", {"path": "a.md"}, med_v))
            await asyncio.sleep(0.05)
            # Extract 4-digit code from sent prompt
            prompt = sent[-1]
            tok = [w for w in prompt.split() if w.isdigit() and len(w) == 4][0]
            await router.handle_incoming("telegram", "42", f"YES {tok}", send)
            return await task

        assert asyncio.run(_test_yes()) == ApprovalDecision.ALLOW
    finally:
        sched.close()
        mem.close()


def test_telegram_polling_and_chunking(tmp_path: Path) -> None:
    mem, sched, store, router, _, _ = _make_router(tmp_path)
    calls: list[tuple[str, dict]] = []

    def fake_api(_token: str, method: str, payload: dict) -> dict:
        calls.append((method, payload))
        if method == "getMe":
            return {"ok": True, "result": {"username": "openskill_test_bot"}}
        if method == "getUpdates":
            return {
                "ok": True,
                "result": [
                    {"update_id": 10, "message": {"chat": {"id": 777}, "text": "/help"}},
                ],
            }
        return {"ok": True, "result": {}}

    async def _run() -> None:
        code = store.get("telegram")["pairing_code"]
        store.pair_peer("telegram", "777", code)
        gw = TelegramGateway(router, api_call=fake_api)
        res = await gw.start("fake-token")
        assert res["ok"] is True and res["bot_username"] == "openskill_test_bot"
        count = await gw.poll_once(timeout_s=0)
        assert count == 1
        await asyncio.sleep(0.05)
        await gw.stop()

    try:
        asyncio.run(_run())
        assert any(m == "sendMessage" and "Remote Control" in p.get("text", "") for m, p in calls)
        assert len(chunk_message("A" * 8000, limit=3800)) == 3
    finally:
        sched.close()
        mem.close()


def test_whatsapp_webhook_and_signature(tmp_path: Path) -> None:
    mem, sched, store, router, _, _ = _make_router(tmp_path)
    outbound: list[tuple[str, dict]] = []

    def fake_post(url: str, payload: dict, _headers: dict) -> dict:
        outbound.append((url, payload))
        return {"ok": True}

    raw_meta = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {"from": "+233501234567", "type": "text", "text": {"body": "/help"}},
                            ]
                        }
                    }
                ]
            }
        ]
    }
    assert extract_whatsapp_messages(raw_meta) == [("+233501234567", "/help")]
    assert extract_whatsapp_messages({"from": "+233500000000", "text": "hi"}) == [("+233500000000", "hi")]

    secret = "my_meta_secret"
    body_bytes = json.dumps(raw_meta).encode("utf-8")
    good_sig = "sha256=" + hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()
    assert verify_meta_signature(body_bytes, good_sig, secret) is True
    assert verify_meta_signature(body_bytes, "sha256=bad", secret) is False

    async def _run() -> None:
        code = store.get("whatsapp")["pairing_code"]
        store.pair_peer("whatsapp", "+233501234567", code)
        gw = WhatsAppGateway(router, http_post=fake_post)
        res = await gw.start(
            {
                "mode": "local_bridge",
                "webhook_port": 0,
                "verify_token": "vt_123",
                "app_secret": secret,
                "bridge_send_url": "http://127.0.0.1:9999/send",
            }
        )
        assert res["ok"] is True
        port = res["listening_port"]

        async def _raw_http(req_text: str, body: bytes = b"") -> tuple[int, str]:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(req_text.encode("utf-8") + body)
            await writer.drain()
            raw_resp = await reader.read()
            writer.close()
            await writer.wait_closed()
            head, _, resp_body = raw_resp.decode("utf-8", errors="replace").partition("\r\n\r\n")
            status_code = int(head.split(" ")[1])
            return status_code, resp_body

        st_get, body_get = await _raw_http(
            f"GET /webhook/whatsapp?hub.mode=subscribe&hub.verify_token=vt_123&hub.challenge=CHAL99 HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n"
        )
        assert st_get == 200 and body_get == "CHAL99"

        st_post, _ = await _raw_http(
            f"POST /webhook/whatsapp HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\n"
            f"Content-Type: application/json\r\n"
            f"X-Hub-Signature-256: {good_sig}\r\n"
            f"Content-Length: {len(body_bytes)}\r\n"
            f"Connection: close\r\n\r\n",
            body_bytes,
        )
        assert st_post == 200
        await asyncio.sleep(0.08)
        await gw.stop()

    try:
        asyncio.run(_run())
        assert outbound and outbound[0][1]["to"] == "+233501234567"
        assert "Remote Control" in outbound[0][1]["text"]
    finally:
        sched.close()
        mem.close()
