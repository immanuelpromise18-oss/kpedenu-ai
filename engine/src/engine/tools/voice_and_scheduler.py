"""M5 + M7 tool registrations: local Voice, media inspection, and proactive scheduler/briefings."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from engine.scheduler import JobScheduler
from engine.tools.registry import ToolRegistry, ToolSpec
from engine.voice import LocalVoiceEngine, detect_voice_capabilities


def register_voice_and_scheduler_tools(
    registry: ToolRegistry,
    scheduler: JobScheduler,
) -> None:
    voice = LocalVoiceEngine()

    async def voice_capabilities(_: dict[str, Any]) -> str:
        return json.dumps(asdict(detect_voice_capabilities()), indent=2)

    async def voice_speak(args: dict[str, Any]) -> str:
        res = await voice.speak(str(args["text"]))
        return json.dumps(res, indent=2)

    async def job_create(args: dict[str, Any]) -> str:
        jid = scheduler.create_job(
            name=str(args["name"]),
            schedule=str(args["schedule"]),
            prompt=str(args["prompt"]),
            agent_id=str(args.get("agent_id") or "default"),
        )
        return json.dumps({"job_id": jid, "status": "scheduled"}, indent=2)

    async def job_list(args: dict[str, Any]) -> str:
        rows = scheduler.list_jobs(include_disabled=bool(args.get("include_disabled", False)))
        return json.dumps(rows, indent=2) if rows else "No scheduled jobs."

    async def job_cancel(args: dict[str, Any]) -> str:
        ok = scheduler.cancel_job(str(args["job_id"]))
        return json.dumps({"job_id": args["job_id"], "cancelled": ok}, indent=2)

    async def briefing_generate(_: dict[str, Any]) -> str:
        return scheduler.generate_briefing()

    specs = [
        ToolSpec(
            "voice.capabilities",
            "Check available local offline STT/TTS voice backends.",
            {"type": "object", "properties": {}},
            voice_capabilities,
        ),
        ToolSpec(
            "voice.speak",
            "Speak text aloud using the local offline TTS engine (supports barge-in stop).",
            {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
            voice_speak,
        ),
        ToolSpec(
            "job.create",
            "Schedule a recurring proactive job (e.g. morning or evening briefing).",
            {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "schedule": {"type": "string"},
                    "prompt": {"type": "string"},
                    "agent_id": {"type": "string"},
                },
                "required": ["name", "schedule", "prompt"],
            },
            job_create,
        ),
        ToolSpec(
            "job.list",
            "List scheduled proactive jobs.",
            {"type": "object", "properties": {"include_disabled": {"type": "boolean"}}},
            job_list,
        ),
        ToolSpec(
            "job.cancel",
            "Disable/cancel a scheduled job by id.",
            {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]},
            job_cancel,
        ),
        ToolSpec(
            "briefing.generate",
            "Generate a concise daily briefing of pending offline->online tasks and scheduled jobs.",
            {"type": "object", "properties": {}},
            briefing_generate,
        ),
    ]
    for spec in specs:
        registry.register(spec)
