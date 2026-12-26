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

            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                folder_path TEXT NOT NULL UNIQUE,
                last_session_id TEXT,
                last_agent_id TEXT NOT NULL DEFAULT 'default',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                title TEXT NOT NULL,
                project_id TEXT NOT NULL DEFAULT '',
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
        cols = {row["name"] for row in self._conn.execute("PRAGMA table_info(sessions)").fetchall()}
        if "project_id" not in cols:
            self._conn.execute("ALTER TABLE sessions ADD COLUMN project_id TEXT NOT NULL DEFAULT ''")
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

    # --- App state & Persistent Projects ---

    def set_state(self, key: str, value: str) -> None:
        now = _utc_now()
        self._conn.execute(
            """
            INSERT INTO app_state (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, value, now),
        )
        self._conn.commit()

    def get_state(self, key: str, default: str = "") -> str:
        row = self._conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def create_or_open_project(self, name: str, folder_path: str) -> dict[str, Any]:
        resolved = Path(folder_path).expanduser().resolve()
        resolved.mkdir(parents=True, exist_ok=True)
        path_str = str(resolved)
        display_name = str(name or "").strip() or resolved.name or "Project"
        now = _utc_now()

        existing = self._conn.execute("SELECT * FROM projects WHERE folder_path = ?", (path_str,)).fetchone()
        if existing:
            next_name = display_name if str(name or "").strip() else str(existing["name"])
            self._conn.execute(
                "UPDATE projects SET name = ?, updated_at = ? WHERE id = ?",
                (next_name, now, existing["id"]),
            )
            self._conn.commit()
            proj_id = str(existing["id"])
        else:
            proj_id = uuid.uuid4().hex[:10]
            self._conn.execute(
                """
                INSERT INTO projects (id, name, folder_path, last_session_id, last_agent_id, created_at, updated_at)
                VALUES (?, ?, ?, '', 'default', ?, ?)
                """,
                (proj_id, display_name, path_str, now, now),
            )
            self._conn.commit()

        self.set_state("last_project_id", proj_id)
        proj = self.get_project(proj_id)
        assert proj is not None
        return proj

    def list_projects(self, limit: int = 30) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM projects ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        if not project_id:
            return None
        row = self._conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return dict(row) if row else None

    def touch_project_session(self, project_id: str, session_id: str, agent_id: str = "default") -> None:
        now = _utc_now()
        if project_id:
            self._conn.execute(
                "UPDATE projects SET last_session_id = ?, last_agent_id = ?, updated_at = ? WHERE id = ?",
                (session_id, agent_id or "default", now, project_id),
            )
            self._conn.commit()
            self.set_state("last_project_id", project_id)
        if session_id:
            self.set_state("last_session_id", session_id)

    # --- Sessions & messages ---

    def create_session(self, agent_id: str = "default", title: str = "New Session", project_id: str = "") -> str:
        sid = uuid.uuid4().hex[:12]
        now = _utc_now()
        self._conn.execute(
            "INSERT INTO sessions (id, agent_id, title, project_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (sid, agent_id, title, project_id, now, now),
        )
        self._conn.commit()
        return sid

    def update_session_title(self, session_id: str, title: str) -> None:
        clean = str(title or "").strip()
        if not session_id or not clean:
            return
        self._conn.execute(
            "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
            (clean[:80], _utc_now(), session_id),
        )
        self._conn.commit()

    def get_display_messages(self, session_id: str, limit: int = 60) -> list[dict[str, Any]]:
        if not session_id:
            return []
        rows = self._conn.execute(
            """
            SELECT role, content, created_at
            FROM messages
            WHERE session_id = ? AND role IN ('user', 'assistant') AND trim(content) != ''
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
        return [
            {"role": str(r["role"]), "content": str(r["content"]), "created_at": str(r["created_at"])}
            for r in reversed(rows)
        ]

    def get_session_info(self, session_id: str) -> dict[str, Any] | None:
        if not session_id:
            return None
        row = self._conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            return None
        info = dict(row)
        last_msg = self._conn.execute(
            """
            SELECT content FROM messages
            WHERE session_id = ? AND role IN ('user', 'assistant') AND trim(content) != ''
            ORDER BY id DESC
            LIMIT 1
            """,
            (session_id,),
        ).fetchone()
        preview = str(last_msg["content"]).replace("\n", " ").strip()[:140] if last_msg else ""
        info["last_message_preview"] = preview
        return info

    def get_last_state(self) -> dict[str, Any]:
        projects = self.list_projects()
        last_proj_id = self.get_state("last_project_id")
        active_project = self.get_project(last_proj_id) if last_proj_id else None
        if active_project is None and projects:
            active_project = projects[0]

        last_sid = ""
        if active_project and active_project.get("last_session_id"):
            last_sid = str(active_project["last_session_id"])
        if not last_sid:
            last_sid = self.get_state("last_session_id")
        if not last_sid:
            row = self._conn.execute(
                """
                SELECT s.id
                FROM sessions s
                WHERE EXISTS (
                    SELECT 1 FROM messages m
                    WHERE m.session_id = s.id AND m.role IN ('user', 'assistant') AND trim(m.content) != ''
                )
                ORDER BY s.updated_at DESC
                LIMIT 1
                """
            ).fetchone()
            if row:
                last_sid = str(row["id"])

        session_info = self.get_session_info(last_sid) if last_sid else None
        display_msgs = self.get_display_messages(last_sid) if session_info else []
        return {
            "active_project": active_project,
            "projects": projects,
            "last_session": session_info,
            "messages": display_msgs,
            "prompt_resume": bool(active_project or (session_info and display_msgs)),
        }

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

    def get_online_task(self, task_id: str) -> dict[str, Any] | None:
        if not task_id:
            return None
        row = self._conn.execute(
            "SELECT id, title, instructions, status, created_at FROM pending_online_queue WHERE id = ?",
            (task_id,),
        ).fetchone()
        return dict(row) if row else None

    def update_online_task_status(self, task_id: str, status: str) -> bool:
        if not task_id or not status:
            return False
        cur = self._conn.execute(
            "UPDATE pending_online_queue SET status = ? WHERE id = ?",
            (status, task_id),
        )
        self._conn.commit()
        return cur.rowcount > 0
