"""Hermes-inspired transparent Markdown + SQLite FTS5 memory store (100% offline)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryStore:
    def __init__(self, db_path: Path, memory_dir: Path) -> None:
        self.db_path = db_path
        self.memory_dir = memory_dir
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            PRAGMA journal_mode=WAL;

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_calls TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            );

            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                scope TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL,
                importance INTEGER NOT NULL DEFAULT 5,
                created_at TEXT NOT NULL,
                last_used_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pending_online_queue (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                instructions TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                memory_id UNINDEXED,
                content,
                tags
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                session_id UNINDEXED,
                role UNINDEXED,
                content
            );
            """
        )
        self._conn.commit()

    # --- Markdown memory tier (USER.md & MEMORY.md) ---

    def load_markdown_context(self) -> str:
        sections: list[str] = []
        for fname in ("USER.md", "MEMORY.md"):
            fpath = self.memory_dir / fname
            if fpath.is_file():
                text = fpath.read_text(encoding="utf-8").strip()
                if text:
                    sections.append(f"### {fname}\n{text}")
        return "\n\n".join(sections)

    # --- Sessions & messages ---

    def create_session(self, agent_id: str = "default", title: str = "New Session") -> str:
        sid = uuid.uuid4().hex[:12]
        now = _utc_now()
        self._conn.execute(
            "INSERT INTO sessions (id, agent_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (sid, agent_id, title, now, now),
        )
        self._conn.commit()
        return sid

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
    ) -> None:
        now = _utc_now()
        tc_json = json.dumps(tool_calls) if tool_calls else None
        self._conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_calls, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, tc_json, now),
        )
        self._conn.execute(
            "INSERT INTO messages_fts (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )
        self._conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        self._conn.commit()

    def get_recent_messages(self, session_id: str, limit: int = 30) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT role, content, tool_calls FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        result: list[dict[str, Any]] = []
        for row in reversed(rows):
            msg: dict[str, Any] = {"role": row["role"], "content": row["content"]}
            if row["tool_calls"]:
                msg["tool_calls"] = json.loads(row["tool_calls"])
            result.append(msg)
        return result

    # --- Long-term FTS5 memory ---

    def add_memory(self, content: str, tags: list[str] | None = None, scope: str = "shared", importance: int = 5) -> str:
        mid = uuid.uuid4().hex[:12]
        now = _utc_now()
        tag_str = ", ".join(tags or [])
        self._conn.execute(
            "INSERT INTO memories (id, scope, content, tags, importance, created_at, last_used_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (mid, scope, content, tag_str, importance, now, now),
        )
        self._conn.execute(
            "INSERT INTO memories_fts (memory_id, content, tags) VALUES (?, ?, ?)",
            (mid, content, tag_str),
        )
        self._conn.commit()
        return mid

    def search_memories(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        safe_q = " ".join(tok for tok in query.replace('"', "").split() if tok)
        if not safe_q:
            return []
        rows = self._conn.execute(
            """
            SELECT m.id, m.scope, m.content, m.tags, m.importance, m.created_at
            FROM memories_fts f
            JOIN memories m ON m.id = f.memory_id
            WHERE memories_fts MATCH ?
            ORDER BY bm25(memories_fts), m.importance DESC
            LIMIT ?
            """,
            (safe_q, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # --- Offline -> Online Task Queue ---

    def enqueue_online_task(self, title: str, instructions: str) -> str:
        tid = uuid.uuid4().hex[:10]
        self._conn.execute(
            "INSERT INTO pending_online_queue (id, title, instructions, status, created_at) VALUES (?, ?, ?, 'pending', ?)",
            (tid, title, instructions, _utc_now()),
        )
        self._conn.commit()
        return tid

    def list_online_tasks(self, status: str = "pending") -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, title, instructions, status, created_at FROM pending_online_queue WHERE status = ? ORDER BY created_at ASC",
            (status,),
        ).fetchall()
        return [dict(r) for r in rows]
