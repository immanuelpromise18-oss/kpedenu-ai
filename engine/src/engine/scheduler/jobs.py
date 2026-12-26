"""Persistent SQLite job scheduler, drafts inbox, run history & Claude Duet-style briefings."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from engine.memory import MemoryStore

_DAILY_RE = re.compile(r"^daily\s+(\d{1,2}):(\d{2})$", re.IGNORECASE)
_EVERY_RE = re.compile(r"^every\s+(\d+)\s*(m|min|mins|minute|minutes|h|hr|hrs|hour|hours)$", re.IGNORECASE)
_VALID_DRAFT_DECISIONS = {"approved", "discarded", "executed", "pending"}
_VALID_PRIORITIES = {"low", "normal", "urgent"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _cron_field_matches(field: str, value: int) -> bool:
    field = field.strip()
    if field == "*":
        return True
    if field.startswith("*/"):
        try:
            step = int(field[2:])
            return step > 0 and value % step == 0
        except ValueError:
            return False
    for part in field.split(","):
        part = part.strip()
        if part.isdigit() and int(part) == value:
            return True
    return False


def is_schedule_due(schedule: str, last_run_iso: str | None, now_local: datetime | None = None) -> bool:
    """Evaluate whether a human-readable schedule or simple cron expression is due."""
    now = now_local or datetime.now().astimezone()
    if now.tzinfo is None:
        now = now.astimezone()
    last_dt = _parse_iso(last_run_iso)
    last_local = last_dt.astimezone(now.tzinfo) if last_dt else None
    text = str(schedule or "").strip()
    if not text:
        return False

    m_daily = _DAILY_RE.match(text)
    if m_daily:
        hour, minute = int(m_daily.group(1)), int(m_daily.group(2))
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return False
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if now < target:
            return False
        return last_local is None or last_local < target

    m_every = _EVERY_RE.match(text)
    if m_every:
        amount = int(m_every.group(1))
        unit = m_every.group(2).lower()
        if amount <= 0:
            return False
        delta = timedelta(hours=amount) if unit.startswith("h") else timedelta(minutes=amount)
        if last_local is None:
            return True
        return (now - last_local) >= delta

    parts = text.split()
    if len(parts) == 5:
        minute_f, hour_f = parts[0], parts[1]
        if _cron_field_matches(minute_f, now.minute) and _cron_field_matches(hour_f, now.hour):
            if last_local is not None and (
                last_local.year == now.year
                and last_local.month == now.month
                and last_local.day == now.day
                and last_local.hour == now.hour
                and last_local.minute == now.minute
            ):
                return False
            return True
    return False


class JobScheduler:
    def __init__(self, db_path: Path, memory: MemoryStore) -> None:
        self.db_path = db_path
        self.memory = memory
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                name TEXT NOT NULL,
                schedule TEXT NOT NULL,
                prompt TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                last_run TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS drafts (
                id TEXT PRIMARY KEY,
                channel TEXT NOT NULL,
                recipient TEXT NOT NULL DEFAULT '',
                subject TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'normal',
                status TEXT NOT NULL DEFAULT 'pending',
                agent_id TEXT NOT NULL DEFAULT 'default',
                metadata TEXT NOT NULL DEFAULT '{}',
                result_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS job_runs (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                job_name TEXT NOT NULL,
                status TEXT NOT NULL,
                summary TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'normal',
                created_at TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    # --- Scheduled Jobs ---

    def create_job(self, name: str, schedule: str, prompt: str, agent_id: str = "default") -> str:
        jid = uuid.uuid4().hex[:10]
        self._conn.execute(
            "INSERT INTO jobs (id, agent_id, name, schedule, prompt, enabled, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
            (jid, agent_id, name, schedule, prompt, _utc_now()),
        )
        self._conn.commit()
        return jid

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        if not job_id:
            return None
        row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

    def list_jobs(self, include_disabled: bool = False) -> list[dict[str, Any]]:
        if include_disabled:
            rows = self._conn.execute("SELECT * FROM jobs ORDER BY created_at ASC").fetchall()
        else:
            rows = self._conn.execute("SELECT * FROM jobs WHERE enabled = 1 ORDER BY created_at ASC").fetchall()
        return [dict(r) for r in rows]

    def cancel_job(self, job_id: str) -> bool:
        cur = self._conn.execute("UPDATE jobs SET enabled = 0 WHERE id = ?", (job_id,))
        self._conn.commit()
        return cur.rowcount > 0

    def mark_job_run(self, job_id: str, now_iso: str | None = None) -> None:
        ts = now_iso or _utc_now()
        self._conn.execute("UPDATE jobs SET last_run = ? WHERE id = ?", (ts, job_id))
        self._conn.commit()

    def due_jobs(self, now_local: datetime | None = None) -> list[dict[str, Any]]:
        now = now_local or datetime.now().astimezone()
        return [job for job in self.list_jobs() if is_schedule_due(str(job.get("schedule") or ""), job.get("last_run"), now)]

    # --- Background Run History ---

    def record_job_run(
        self,
        job_id: str,
        job_name: str,
        summary: str,
        status: str = "completed",
        priority: str = "normal",
    ) -> dict[str, Any]:
        rid = uuid.uuid4().hex[:10]
        prio = priority if priority in _VALID_PRIORITIES else "normal"
        now = _utc_now()
        self._conn.execute(
            "INSERT INTO job_runs (id, job_id, job_name, status, summary, priority, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rid, job_id, job_name, status, summary, prio, now),
        )
        self._conn.commit()
        row = self._conn.execute("SELECT * FROM job_runs WHERE id = ?", (rid,)).fetchone()
        return dict(row) if row else {}

    def list_recent_runs(self, limit: int = 15) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM job_runs ORDER BY created_at DESC LIMIT ?",
            (max(1, min(100, limit)),),
        ).fetchall()
        return [dict(r) for r in rows]

    # --- Draft-First Action Inbox ---

    def _row_to_draft(self, row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        raw_meta = item.get("metadata") or "{}"
        try:
            item["metadata"] = json.loads(raw_meta) if isinstance(raw_meta, str) else dict(raw_meta)
        except json.JSONDecodeError:
            item["metadata"] = {}
        return item

    def create_draft(
        self,
        channel: str,
        recipient: str,
        subject: str,
        body: str,
        priority: str = "normal",
        agent_id: str = "default",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        did = uuid.uuid4().hex[:10]
        now = _utc_now()
        clean_prio = str(priority or "normal").lower()
        if clean_prio not in _VALID_PRIORITIES:
            clean_prio = "normal"
        clean_channel = str(channel or "email").strip().lower() or "email"
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        self._conn.execute(
            """
            INSERT INTO drafts
                (id, channel, recipient, subject, body, priority, status, agent_id, metadata, result_note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, '', ?, ?)
            """,
            (
                did,
                clean_channel,
                str(recipient or "").strip(),
                str(subject or "").strip(),
                str(body or ""),
                clean_prio,
                str(agent_id or "default"),
                meta_json,
                now,
                now,
            ),
        )
        self._conn.commit()
        draft = self.get_draft(did)
        assert draft is not None
        return draft

    def get_draft(self, draft_id: str) -> dict[str, Any] | None:
        if not draft_id:
            return None
        row = self._conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        return self._row_to_draft(row) if row else None

    def list_drafts(self, status: str = "pending", limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(200, limit))
        if status == "all":
            rows = self._conn.execute(
                "SELECT * FROM drafts ORDER BY updated_at DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM drafts WHERE status = ? ORDER BY updated_at DESC LIMIT ?",
                (status, safe_limit),
            ).fetchall()
        return [self._row_to_draft(r) for r in rows]

    def update_draft(
        self,
        draft_id: str,
        *,
        recipient: str | None = None,
        subject: str | None = None,
        body: str | None = None,
        priority: str | None = None,
    ) -> dict[str, Any] | None:
        existing = self.get_draft(draft_id)
        if existing is None:
            return None
        next_recipient = existing["recipient"] if recipient is None else str(recipient)
        next_subject = existing["subject"] if subject is None else str(subject)
        next_body = existing["body"] if body is None else str(body)
        next_prio = existing["priority"] if priority is None else str(priority).lower()
        if next_prio not in _VALID_PRIORITIES:
            next_prio = existing["priority"]
        self._conn.execute(
            """
            UPDATE drafts
            SET recipient = ?, subject = ?, body = ?, priority = ?, updated_at = ?
            WHERE id = ?
            """,
            (next_recipient, next_subject, next_body, next_prio, _utc_now(), draft_id),
        )
        self._conn.commit()
        return self.get_draft(draft_id)

    def resolve_draft(self, draft_id: str, decision: str, result_note: str = "") -> dict[str, Any] | None:
        existing = self.get_draft(draft_id)
        if existing is None:
            return None
        clean_decision = str(decision or "").strip().lower()
        if clean_decision not in _VALID_DRAFT_DECISIONS:
            raise ValueError(f"Invalid draft decision: {decision}")
        self._conn.execute(
            "UPDATE drafts SET status = ?, result_note = ?, updated_at = ? WHERE id = ?",
            (clean_decision, str(result_note or ""), _utc_now(), draft_id),
        )
        self._conn.commit()
        return self.get_draft(draft_id)

    # --- Structured & Markdown Daily Briefings ---

    def generate_briefing_data(self) -> dict[str, Any]:
        """Build a structured Duet-style briefing separating urgent decisions, queue, and runs."""
        generated_at = _utc_now()
        queued = self.memory.list_online_tasks("pending")
        jobs = self.list_jobs()
        pending_drafts = self.list_drafts("pending")
        recent_runs = self.list_recent_runs(limit=12)

        urgent_items: list[dict[str, Any]] = []
        for draft in pending_drafts:
            if draft.get("priority") == "urgent":
                urgent_items.append(
                    {
                        "kind": "draft",
                        "id": draft["id"],
                        "title": draft.get("subject") or f"Urgent {draft.get('channel', 'message')} draft",
                        "detail": draft.get("recipient") or draft.get("body", "")[:120],
                    }
                )
        for run in recent_runs:
            if run.get("priority") == "urgent" or run.get("status") == "error":
                urgent_items.append(
                    {
                        "kind": "run",
                        "id": run["id"],
                        "title": run.get("job_name") or "Background task",
                        "detail": str(run.get("summary") or "")[:140],
                    }
                )

        lines = [
            "# Openskill Agent — Daily Briefing",
            f"_Generated: {generated_at}_",
            "",
        ]
        if urgent_items:
            lines.append(f"## Needs Your Decision ({len(urgent_items)} urgent)")
            for item in urgent_items:
                lines.append(f"- **[{item['id']}] {item['title']}** — {item['detail']}")
            lines.append("")

        lines.append(f"## Drafts Awaiting Approval ({len(pending_drafts)} items)")
        if pending_drafts:
            for d in pending_drafts:
                label = d.get("subject") or f"{d.get('channel', 'draft')} message"
                to_str = f" → {d['recipient']}" if d.get("recipient") else ""
                lines.append(f"- **[{d['id']}] {label}**{to_str} (`{d.get('channel')}`, `{d.get('priority')}`)")
        else:
            lines.append("- No pending drafts waiting for your approval.")

        lines.append("")
        lines.append(f"## Pending Online Queue ({len(queued)} items)")
        if queued:
            for item in queued:
                lines.append(f"- **[{item['id']}] {item['title']}** — {item['instructions']}")
        else:
            lines.append("- No tasks waiting for internet reconnection.")

        lines.append("")
        lines.append(f"## Active Scheduled Jobs ({len(jobs)})")
        if jobs:
            for job in jobs:
                lines.append(f"- **[{job['id']}] {job['name']}** (`{job['schedule']}`, agent: `{job['agent_id']}`)")
        else:
            lines.append("- No active scheduled jobs.")

        if recent_runs:
            lines.append("")
            lines.append(f"## Completed in Background ({len(recent_runs)} recent)")
            for run in recent_runs[:5]:
                lines.append(f"- **{run['job_name']}** (`{run['status']}`) — {str(run['summary'])[:120]}")

        return {
            "generated_at": generated_at,
            "urgent_items": urgent_items,
            "pending_drafts": pending_drafts,
            "online_queue": queued,
            "active_jobs": jobs,
            "recent_runs": recent_runs,
            "markdown": "\n".join(lines),
        }

    def generate_briefing(self) -> str:
        """Build a concise Duet-style briefing covering queued online tasks, drafts, and jobs."""
        return self.generate_briefing_data()["markdown"]
