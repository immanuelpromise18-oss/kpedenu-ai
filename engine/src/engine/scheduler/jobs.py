"""Persistent SQLite job scheduler & Claude Duet-style offline/online briefings."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.memory import MemoryStore


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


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
            """
        )
        self._conn.commit()

    def create_job(self, name: str, schedule: str, prompt: str, agent_id: str = "default") -> str:
        jid = uuid.uuid4().hex[:10]
        self._conn.execute(
            "INSERT INTO jobs (id, agent_id, name, schedule, prompt, enabled, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
            (jid, agent_id, name, schedule, prompt, _utc_now()),
        )
        self._conn.commit()
        return jid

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

    def generate_briefing(self) -> str:
        """Build a concise Duet-style briefing covering queued online tasks, active jobs, and memory."""
        queued = self.memory.list_online_tasks("pending")
        jobs = self.list_jobs()

        lines = [
            "# Openskill Agent — Daily Briefing",
            f"_Generated: {_utc_now()}_",
            "",
            f"## Pending Online Queue ({len(queued)} items)",
        ]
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

        return "\n".join(lines)
