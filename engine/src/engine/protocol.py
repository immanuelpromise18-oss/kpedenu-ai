"""JSON-lines protocol messages shared between the Electron shell and Python engine."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Event:
    type: str
    session_id: str = ""
    payload: dict[str, Any] = field(default_factory=dict)

    def to_json_line(self) -> str:
        return json.dumps(
            {
                "type": self.type,
                "session_id": self.session_id,
                "payload": self.payload,
            },
            ensure_ascii=False,
        )

    @classmethod
    def from_json_line(cls, line: str) -> "Event":
        raw = json.loads(line)
        return cls(
            type=str(raw.get("type", "")),
            session_id=str(raw.get("session_id", "")),
            payload=dict(raw.get("payload") or {}),
        )
