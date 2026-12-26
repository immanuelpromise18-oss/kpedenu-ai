"""Claude Duet-style Draft-First Inbox & Live Goal Checklist tool registrations."""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable

from engine.protocol import Event
from engine.scheduler import JobScheduler
from engine.tools.registry import ToolRegistry, ToolSpec

EventSink = Callable[[Event], Awaitable[None]]

_VALID_STEP_STATUSES = {"pending", "in_progress", "done", "blocked"}


def register_duet_tools(
    registry: ToolRegistry,
    scheduler: JobScheduler,
    emit: EventSink,
) -> None:
    async def draft_create(args: dict[str, Any]) -> str:
        draft = scheduler.create_draft(
            channel=str(args.get("channel") or "email"),
            recipient=str(args.get("recipient") or ""),
            subject=str(args.get("subject") or ""),
            body=str(args.get("body") or ""),
            priority=str(args.get("priority") or "normal"),
            agent_id=str(args.get("agent_id") or "default"),
        )
        pending_count = len(scheduler.list_drafts("pending"))
        await emit(
            Event(
                "duet.drafts",
                "",
                {
                    "drafts": scheduler.list_drafts("all"),
                    "pending_count": pending_count,
                    "new_draft": draft,
                },
            )
        )
        return json.dumps(
            {
                "status": "draft_saved_awaiting_approval",
                "note": "Draft saved to Duet Hub -> Drafts Inbox. It has NOT been sent yet.",
                "draft": draft,
            },
            indent=2,
            ensure_ascii=False,
        )

    async def draft_list(args: dict[str, Any]) -> str:
        status = str(args.get("status") or "pending")
        rows = scheduler.list_drafts(status=status)
        return json.dumps(rows, indent=2, ensure_ascii=False) if rows else "No drafts found."

    async def plan_update(args: dict[str, Any]) -> str:
        title = str(args.get("title") or "Current Goal").strip()
        raw_steps = args.get("steps") or []
        normalized: list[dict[str, str]] = []
        if isinstance(raw_steps, list):
            for step in raw_steps[:12]:
                if isinstance(step, dict):
                    st = str(step.get("status") or "pending").strip().lower()
                    if st not in _VALID_STEP_STATUSES:
                        st = "pending"
                    normalized.append(
                        {
                            "title": str(step.get("title") or "Step").strip()[:120],
                            "status": st,
                        }
                    )
                elif isinstance(step, str) and step.strip():
                    normalized.append({"title": step.strip()[:120], "status": "pending"})
        await emit(Event("plan.update", "", {"title": title, "steps": normalized}))
        return f"Plan checklist updated ({len(normalized)} steps)."

    registry.register(
        ToolSpec(
            "draft.create",
            "Save an editable Draft-First card (email, outreach, WhatsApp, calendar invite, social post) in the Duet Inbox for user review before sending.",
            {
                "type": "object",
                "properties": {
                    "channel": {"type": "string", "description": "email, whatsapp, sms, calendar, social, or outreach"},
                    "recipient": {"type": "string", "description": "Recipient name, email, phone, or handle"},
                    "subject": {"type": "string", "description": "Short subject or title"},
                    "body": {"type": "string", "description": "Full editable draft content"},
                    "priority": {"type": "string", "enum": ["low", "normal", "urgent"]},
                },
                "required": ["channel", "body"],
            },
            draft_create,
        )
    )
    registry.register(
        ToolSpec(
            "draft.list",
            "List saved drafts in the Duet Inbox.",
            {"type": "object", "properties": {"status": {"type": "string", "enum": ["pending", "approved", "discarded", "all"]}}},
            draft_list,
        )
    )
    registry.register(
        ToolSpec(
            "plan.update",
            "Display or update the live pinned Goal Checklist above the chat box so the user sees step-by-step progress.",
            {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "steps": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "status": {"type": "string", "enum": ["pending", "in_progress", "done", "blocked"]},
                            },
                            "required": ["title", "status"],
                        },
                    },
                },
                "required": ["title", "steps"],
            },
            plan_update,
        )
    )
