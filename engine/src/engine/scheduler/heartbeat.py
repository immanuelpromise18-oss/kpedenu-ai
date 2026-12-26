"""Background proactive heartbeat for scheduled jobs and offline->online reconnect detection."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Awaitable, Callable

from engine.memory import MemoryStore
from engine.protocol import Event
from engine.scheduler.jobs import JobScheduler

EventSink = Callable[[Event], Awaitable[None]]
JobRunner = Callable[[dict[str, Any]], Awaitable[str]]
ConnectivityProbe = Callable[[], Awaitable[bool]]


async def _default_connectivity_probe() -> bool:
    for host, port in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=2.0)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:  # noqa: BLE001
                pass
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


class ProactiveHeartbeat:
    def __init__(
        self,
        scheduler: JobScheduler,
        memory: MemoryStore,
        emit: EventSink,
        run_job_fn: JobRunner | None = None,
        is_busy_fn: Callable[[], bool] | None = None,
        tick_seconds: float = 30.0,
        connectivity_probe: ConnectivityProbe | None = None,
    ) -> None:
        self.scheduler = scheduler
        self.memory = memory
        self.emit = emit
        self.run_job_fn = run_job_fn
        self.is_busy_fn = is_busy_fn
        self.tick_seconds = max(1.0, float(tick_seconds))
        self.connectivity_probe = connectivity_probe or _default_connectivity_probe
        self._was_online: bool | None = None
        self._task: asyncio.Task[None] | None = None
        self._stopping = False

    def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stopping = False
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stopping = True
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            try:
                await self.tick()
            except Exception:  # noqa: BLE001
                pass
            try:
                await asyncio.sleep(self.tick_seconds)
            except asyncio.CancelledError:
                break

    async def tick(self, now_local: datetime | None = None) -> list[dict[str, Any]]:
        """Run one proactive check: connectivity reconnect + due scheduled jobs."""
        triggered: list[dict[str, Any]] = []

        # 1. Detect Offline -> Online transition and notify about queued tasks
        try:
            is_online = bool(await self.connectivity_probe())
        except Exception:  # noqa: BLE001
            is_online = False

        if self._was_online is False and is_online:
            pending = self.memory.list_online_tasks("pending")
            if pending:
                payload = {
                    "kind": "online_reconnected",
                    "title": "Back Online — Queued Tasks Ready",
                    "message": f"{len(pending)} offline task(s) are ready to run.",
                    "online_queue_count": len(pending),
                    "briefing": self.scheduler.generate_briefing_data(),
                    "notify": True,
                }
                await self.emit(Event("duet.proactive", "", payload))
                triggered.append(payload)
        self._was_online = is_online

        # 2. Run due scheduled jobs if idle
        if self.is_busy_fn and self.is_busy_fn():
            return triggered

        due = self.scheduler.due_jobs(now_local=now_local)
        for job in due:
            self.scheduler.mark_job_run(str(job["id"]))
            status = "completed"
            priority = "normal"
            try:
                if self.run_job_fn is not None:
                    summary = await self.run_job_fn(job)
                else:
                    summary = self.scheduler.generate_briefing()
            except Exception as exc:  # noqa: BLE001
                summary = f"Scheduled job failed: {exc}"
                status = "error"
                priority = "urgent"

            self.scheduler.record_job_run(
                job_id=str(job["id"]),
                job_name=str(job["name"]),
                summary=summary,
                status=status,
                priority=priority,
            )
            payload = {
                "kind": "job_completed",
                "job_id": str(job["id"]),
                "title": f"Briefing Ready: {job['name']}",
                "message": str(summary)[:240],
                "status": status,
                "briefing": self.scheduler.generate_briefing_data(),
                "notify": True,
            }
            await self.emit(Event("duet.proactive", "", payload))
            triggered.append(payload)

        return triggered
