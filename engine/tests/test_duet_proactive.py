"""Tests for Claude Duet Proactive Partner Suite (drafts, schedules, heartbeat, trust, MCP)."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from engine.memory import MemoryStore
from engine.protocol import Event
from engine.safety import RiskLevel, SentinelPolicy
from engine.scheduler import JobScheduler, ProactiveHeartbeat, is_schedule_due
from engine.tools import ToolRegistry
from engine.tools.duet_tools import register_duet_tools
from engine.tools.mcp_manager import MCPManager


def _make_store(tmp_path: Path) -> tuple[MemoryStore, JobScheduler]:
    mem = MemoryStore(tmp_path / "agent.db", tmp_path / "memory")
    sched = JobScheduler(tmp_path / "agent.db", mem)
    return mem, sched


def test_drafts_runs_and_structured_briefing(tmp_path: Path) -> None:
    mem, sched = _make_store(tmp_path)
    try:
        tid = mem.enqueue_online_task("Check school emails", "Fetch unread replies")
        assert mem.get_online_task(tid)["status"] == "pending"

        d1 = sched.create_draft(
            channel="email",
            recipient="headmaster@example.com",
            subject="SMS Demo Proposal",
            body="Hello, here is our proposal.",
            priority="urgent",
        )
        assert d1["status"] == "pending"
        updated = sched.update_draft(d1["id"], body="Updated body text.")
        assert updated is not None and updated["body"] == "Updated body text."

        jid = sched.create_job("Morning Brief", "daily 07:30", "Summarize priorities")
        assert sched.get_job(jid)["name"] == "Morning Brief"
        sched.record_job_run(jid, "Morning Brief", "All clear", status="completed", priority="normal")

        data = sched.generate_briefing_data()
        assert len(data["urgent_items"]) == 1
        assert len(data["pending_drafts"]) == 1
        assert len(data["online_queue"]) == 1
        assert len(data["active_jobs"]) == 1
        assert len(data["recent_runs"]) == 1
        assert "Needs Your Decision" in data["markdown"]
        assert "Pending Online Queue" in data["markdown"]
        assert "Active Scheduled Jobs" in data["markdown"]

        resolved = sched.resolve_draft(d1["id"], "approved", result_note="Saved to docs")
        assert resolved is not None and resolved["status"] == "approved"
        assert sched.list_drafts("pending") == []
        assert len(sched.list_drafts("all")) == 1

        assert mem.update_online_task_status(tid, "done") is True
        assert mem.list_online_tasks("pending") == []
    finally:
        sched.close()
        mem.close()


def test_schedule_evaluator_and_no_double_fire() -> None:
    tz = timezone.utc
    t_before = datetime(2026, 12, 26, 7, 15, tzinfo=tz)
    t_after = datetime(2026, 12, 26, 7, 35, tzinfo=tz)
    assert is_schedule_due("daily 07:30", None, t_before) is False
    assert is_schedule_due("daily 07:30", None, t_after) is True
    assert is_schedule_due("daily 07:30", t_after.isoformat(), t_after + timedelta(minutes=5)) is False
    assert is_schedule_due("daily 07:30", (t_after - timedelta(days=1)).isoformat(), t_after) is True

    assert is_schedule_due("every 30m", None, t_after) is True
    assert is_schedule_due("every 30m", (t_after - timedelta(minutes=10)).isoformat(), t_after) is False
    assert is_schedule_due("every 30m", (t_after - timedelta(minutes=31)).isoformat(), t_after) is True

    assert is_schedule_due("every 2h", (t_after - timedelta(minutes=119)).isoformat(), t_after) is False
    assert is_schedule_due("every 2h", (t_after - timedelta(minutes=121)).isoformat(), t_after) is True

    t_cron = datetime(2026, 12, 26, 8, 15, tzinfo=tz)
    assert is_schedule_due("15 8 * * *", None, t_cron) is True
    assert is_schedule_due("15 8 * * *", t_cron.isoformat(), t_cron) is False
    assert is_schedule_due("15 8 * * *", None, t_cron + timedelta(minutes=1)) is False


def test_heartbeat_reconnect_and_due_job(tmp_path: Path) -> None:
    mem, sched = _make_store(tmp_path)
    events: list[Event] = []
    online_state = {"val": False}

    async def probe() -> bool:
        return online_state["val"]

    async def emit(ev: Event) -> None:
        events.append(ev)

    async def run_job(job: dict) -> str:
        return f"Ran {job['name']}"

    try:
        mem.enqueue_online_task("Sync leads", "Pull Ghanaian schools")
        sched.create_job("Quick Check", "every 10m", "Check tasks")
        hb = ProactiveHeartbeat(
            sched,
            mem,
            emit=emit,
            run_job_fn=run_job,
            tick_seconds=60.0,
            connectivity_probe=probe,
        )

        # First tick offline: records _was_online=False, runs due job
        t1 = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
        asyncio.run(hb.tick(now_local=t1))
        assert any(e.payload.get("kind") == "job_completed" for e in events)
        assert not any(e.payload.get("kind") == "online_reconnected" for e in events)

        # Second tick online: triggers offline->online reconnect alert
        online_state["val"] = True
        asyncio.run(hb.tick(now_local=t1 + timedelta(minutes=1)))
        reconnect = [e for e in events if e.payload.get("kind") == "online_reconnected"]
        assert len(reconnect) == 1
        assert reconnect[0].payload["online_queue_count"] == 1
        assert len(sched.list_recent_runs()) == 1
    finally:
        sched.close()
        mem.close()


def test_sentinel_trust_levels_and_safety_invariants(tmp_path: Path) -> None:
    ws = tmp_path / "workspace"
    ws.mkdir()
    outside = tmp_path / "outside.txt"
    policy = SentinelPolicy(ws)

    # Defaults: files/shell ask, web/desktop trusted, external draft_first
    assert policy.evaluate("fs.write", {"path": "note.txt"}).requires_approval is True
    assert policy.evaluate("shell.run", {"command": "echo hi"}).requires_approval is True
    assert policy.evaluate("web.fetch", {"url": "https://example.com"}).requires_approval is False
    assert policy.evaluate("mcp.gmail.list_messages", {}).requires_approval is False
    assert policy.evaluate("mcp.gmail.send_email", {"to": "a@b.com"}).requires_approval is True

    # Elevate trust on files, shell, external
    policy.set_trust_level("files", "trusted")
    policy.set_trust_level("shell", "trusted")
    policy.set_trust_level("external", "trusted")
    policy.set_trust_level("web", "ask")
    assert policy.evaluate("fs.write", {"path": "note.txt"}).requires_approval is False
    assert policy.evaluate("shell.run", {"command": "echo hi"}).requires_approval is False
    assert policy.evaluate("mcp.gmail.send_email", {"to": "a@b.com"}).requires_approval is False
    assert policy.evaluate("web.fetch", {"url": "https://example.com"}).requires_approval is True

    # Hard safety invariants NEVER relax even when fully trusted
    assert policy.evaluate("stripe.pay_invoice", {}).risk == RiskLevel.BLOCKED
    assert policy.evaluate("shell.run", {"command": "sudo rm -rf /tmp/x"}).requires_approval is True
    assert policy.evaluate("shell.run", {"command": "sudo rm -rf /tmp/x"}).allow_voice_approval is False
    assert policy.evaluate("fs.write", {"path": str(outside)}).requires_approval is True
    assert policy.evaluate("fs.write", {"path": str(outside)}).allow_voice_approval is False

    with pytest.raises(ValueError):
        policy.set_trust_level("invalid", "trusted")
    with pytest.raises(ValueError):
        policy.set_trust_level("files", "yolo")


def test_duet_tools_emit_events(tmp_path: Path) -> None:
    mem, sched = _make_store(tmp_path)
    events: list[Event] = []
    registry = ToolRegistry()

    async def emit(ev: Event) -> None:
        events.append(ev)

    try:
        register_duet_tools(registry, sched, emit=emit)
        out = asyncio.run(
            registry.get("draft.create").handler(
                {"channel": "whatsapp", "recipient": "Kwame", "subject": "Follow-up", "body": "Hi Kwame!", "priority": "urgent"}
            )
        )
        assert "NOT been sent" in out
        assert any(e.type == "duet.drafts" and e.payload["pending_count"] == 1 for e in events)

        listed = asyncio.run(registry.get("draft.list").handler({"status": "pending"}))
        assert "Follow-up" in listed

        asyncio.run(
            registry.get("plan.update").handler(
                {"title": "Launch SMS", "steps": [{"title": "Research", "status": "done"}, {"title": "Draft", "status": "in_progress"}]}
            )
        )
        plan_ev = [e for e in events if e.type == "plan.update"]
        assert len(plan_ev) == 1
        assert plan_ev[0].payload["steps"][0]["status"] == "done"
    finally:
        sched.close()
        mem.close()


def test_mcp_manager_mock_stdio_server(tmp_path: Path) -> None:
    mock_script = tmp_path / "mock_mcp.py"
    mock_script.write_text(
        """
import json, sys
for line in sys.stdin:
    req = json.loads(line)
    mid = req.get("id")
    method = req.get("method")
    if method == "initialize":
        res = {"protocolVersion": "2024-11-05", "capabilities": {}}
    elif method == "tools/list":
        res = {"tools": [{"name": "ping", "description": "Ping test", "inputSchema": {"type": "object", "properties": {"msg": {"type": "string"}}}}]}
    elif method == "tools/call":
        res = {"content": [{"type": "text", "text": "pong:" + str(req["params"]["arguments"].get("msg", ""))}]}
    else:
        res = {}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": res}) + "\\n")
    sys.stdout.flush()
""",
        encoding="utf-8",
    )

    async def _run() -> None:
        mgr = MCPManager(tmp_path / "mcp_servers.json")
        # Starters are seeded disabled
        starters = {c["id"] for c in mgr.list_connectors()}
        assert {"gmail", "google-calendar", "github", "filesystem-extra"}.issubset(starters)

        mgr.upsert_connector({"id": "mock", "name": "Mock MCP", "command": [sys.executable, str(mock_script)], "enabled": False})
        reg = ToolRegistry()
        conn_res = await mgr.toggle("mock", True, reg)
        assert conn_res["ok"] is True
        assert "mcp.mock.ping" in reg.list_names()

        tool_out = await reg.get("mcp.mock.ping").handler({"msg": "hello"})
        assert "pong:hello" in tool_out

        await mgr.toggle("mock", False, reg)
        assert "mcp.mock.ping" not in reg.list_names()
        await mgr.close_all()

    asyncio.run(_run())
