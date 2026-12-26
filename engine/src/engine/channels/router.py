"""Shared Hermes-style phone command router with pairing codes, inline buttons & remote approval gating."""

from __future__ import annotations

import asyncio
import secrets
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from engine.channels.config import ChannelConfigStore
from engine.factory import AgentFactory
from engine.safety import ApprovalDecision, PolicyVerdict, RiskLevel
from engine.scheduler import JobScheduler

SendFn = Callable[[str], Awaitable[None]]
SendPhotoFn = Callable[[bytes, str], Awaitable[None]]
SendButtonsFn = Callable[[str, list[list[dict[str, str]]]], Awaitable[None]]
ApprovalCallback = Callable[[str, dict[str, Any], PolicyVerdict], Awaitable[ApprovalDecision]]
RunTurnFn = Callable[[str, str, str, str, ApprovalCallback], Awaitable[str]]
DraftApproveFn = Callable[[str], Awaitable[str]]
ScreenshotFn = Callable[[], Awaitable[tuple[bytes, str] | None]]


def chunk_message(text: str, limit: int = 3800) -> list[str]:
    clean = str(text or "").strip()
    if not clean:
        return ["(empty response)"]
    if len(clean) <= limit:
        return [clean]
    chunks: list[str] = []
    remaining = clean
    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, limit)
        if split_at < limit // 2:
            split_at = remaining.rfind(" ", 0, limit)
        if split_at < limit // 2:
            split_at = limit
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    return [c for c in chunks if c]


class ChannelRouter:
    def __init__(
        self,
        config_store: ChannelConfigStore,
        factory: AgentFactory,
        scheduler: JobScheduler,
        run_turn_fn: RunTurnFn,
        cancel_fn: Callable[[], None],
        draft_approve_fn: DraftApproveFn | None = None,
        on_state_change: Callable[[], Awaitable[None]] | None = None,
        screenshot_fn: ScreenshotFn | None = None,
        on_pairing_request: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> None:
        self.config_store = config_store
        self.factory = factory
        self.scheduler = scheduler
        self.run_turn_fn = run_turn_fn
        self.cancel_fn = cancel_fn
        self.draft_approve_fn = draft_approve_fn
        self.on_state_change = on_state_change
        self.screenshot_fn = screenshot_fn
        self.on_pairing_request = on_pairing_request
        # Pending remote approvals keyed by (channel, peer_id, code)
        self._pending_approvals: dict[tuple[str, str, str], asyncio.Future[ApprovalDecision]] = {}
        # Pending unpaired phone requests awaiting 1-click laptop approval
        self.pending_requests: dict[tuple[str, str], dict[str, Any]] = {}

    def list_pending_requests(self) -> list[dict[str, Any]]:
        return list(self.pending_requests.values())

    def approve_pending(self, channel: str, peer_id: str) -> bool:
        pid = str(peer_id or "").strip()
        ok = self.config_store.approve_peer_direct(channel, pid)
        self.pending_requests.pop((channel, pid), None)
        return ok

    def dismiss_pending(self, channel: str, peer_id: str) -> bool:
        return self.pending_requests.pop((channel, str(peer_id or "").strip()), None) is not None

    async def _notify_state(self) -> None:
        if self.on_state_change is not None:
            try:
                await self.on_state_change()
            except Exception:  # noqa: BLE001
                pass

    def make_remote_approval_cb(
        self,
        channel: str,
        peer_id: str,
        send_fn: SendFn,
        send_buttons_fn: SendButtonsFn | None = None,
    ) -> ApprovalCallback:
        async def _request_remote(tool: str, _args: dict[str, Any], verdict: PolicyVerdict) -> ApprovalDecision:
            # HARD SAFETY INVARIANT: payments & high-risk non-voice actions NEVER approve remotely
            if verdict.risk == RiskLevel.BLOCKED or not verdict.allow_voice_approval:
                await send_fn(
                    f"Blocked remotely for safety: {verdict.human_title or tool}.\n"
                    "Please approve high-risk actions directly on your laptop."
                )
                return ApprovalDecision.DENY

            code = f"{secrets.randbelow(9000) + 1000}"
            key = (channel, str(peer_id), code)
            fut: asyncio.Future[ApprovalDecision] = asyncio.get_running_loop().create_future()
            self._pending_approvals[key] = fut
            prompt = (
                f"Permission needed: {verdict.human_title or tool}\n"
                f"{verdict.human_message or verdict.reason}"
            )
            if send_buttons_fn is not None:
                buttons = [
                    [
                        {"text": "Allow", "callback_data": f"approve:{code}"},
                        {"text": "Deny", "callback_data": f"deny:{code}"},
                    ]
                ]
                await send_buttons_fn(f"{prompt}\n\n(Tap a button or reply YES {code} / NO {code} within 45s)", buttons)
            else:
                await send_fn(f"{prompt}\n\nReply YES {code} to allow or NO {code} to deny (expires in 45s).")
            try:
                return await asyncio.wait_for(fut, timeout=45.0)
            except asyncio.TimeoutError:
                await send_fn(f"Approval {code} timed out and was denied.")
                return ApprovalDecision.DENY
            finally:
                self._pending_approvals.pop(key, None)

        return _request_remote

    def handle_approval_callback(self, channel: str, peer_id: str, callback_data: str) -> str:
        raw = str(callback_data or "").strip()
        if ":" not in raw:
            return "Invalid action."
        action, code = raw.split(":", 1)
        action = action.strip().lower()
        code = code.strip()
        if action not in ("approve", "deny") or not code.isdigit():
            return "Invalid action."
        key = (channel, str(peer_id), code)
        fut = self._pending_approvals.get(key)
        if fut is None or fut.done():
            return "Expired or already handled."
        decision = ApprovalDecision.ALLOW if action == "approve" else ApprovalDecision.DENY
        fut.set_result(decision)
        return "Approved." if decision == ApprovalDecision.ALLOW else "Denied."

    async def _handle_approval_reply(self, channel: str, peer_id: str, text: str) -> str | None:
        parts = text.strip().split()
        if len(parts) != 2:
            return None
        verb, code = parts[0].upper(), parts[1].strip()
        if verb not in ("YES", "NO") or not code.isdigit():
            return None
        key = (channel, str(peer_id), code)
        fut = self._pending_approvals.get(key)
        if fut is None or fut.done():
            return None
        decision = ApprovalDecision.ALLOW if verb == "YES" else ApprovalDecision.DENY
        fut.set_result(decision)
        return f"Approved ({code})." if decision == ApprovalDecision.ALLOW else f"Denied ({code})."

    async def handle_incoming(
        self,
        channel: str,
        peer_id: str,
        text: str,
        send_fn: SendFn,
        *,
        send_photo_fn: SendPhotoFn | None = None,
        send_buttons_fn: SendButtonsFn | None = None,
        sender_name: str = "",
    ) -> str:
        pid = str(peer_id or "").strip()
        body = str(text or "").strip()
        if not pid or not body:
            return ""

        # 1. Pairing check for unallowlisted phones (supports /pair CODE, /start pair_CODE, or 1-click laptop approve)
        if not self.config_store.is_paired(channel, pid):
            candidate_code = ""
            low_body = body.lower()
            if low_body.startswith("/pair "):
                candidate_code = body[6:].strip()
            elif low_body.startswith("/start pair_"):
                candidate_code = body[12:].strip()
            elif low_body.startswith("/start ") and body[7:].strip().isdigit():
                candidate_code = body[7:].strip()

            if candidate_code:
                if self.config_store.pair_peer(channel, pid, candidate_code):
                    self.pending_requests.pop((channel, pid), None)
                    reply = (
                        "Paired with Openskill Agent!\n"
                        "You can now chat, send voice notes, photos, files, or /screen.\n"
                        "Send /help for commands."
                    )
                    await send_fn(reply)
                    await self._notify_state()
                    return reply
                reply = "Invalid pairing code. Tap 'Allow This Phone' on your laptop or check Duet Hub -> Phone (TG / WA)."
                await send_fn(reply)
                return reply

            # Save pending request so the user can approve in 1 click on their laptop!
            entry = {
                "channel": channel,
                "peer_id": pid,
                "sender_name": str(sender_name or "").strip() or pid,
                "preview": body[:80],
                "seen_at": datetime.now(timezone.utc).isoformat(),
            }
            self.pending_requests[(channel, pid)] = entry
            if len(self.pending_requests) > 10:
                oldest = next(iter(self.pending_requests))
                self.pending_requests.pop(oldest, None)
            await self._notify_state()
            if self.on_pairing_request is not None:
                try:
                    await self.on_pairing_request(entry)
                except Exception:  # noqa: BLE001
                    pass
            reply = (
                "Waiting for approval on your laptop!\n"
                "Open Openskill Agent -> Duet Hub -> Phone (TG / WA) and click 'Allow This Phone' "
                "(or reply /pair <6-digit-code>)."
            )
            await send_fn(reply)
            return reply

        # 2. Check pending remote approval reply (YES <code> / NO <code>)
        approval_ack = await self._handle_approval_reply(channel, pid, body)
        if approval_ack is not None:
            await send_fn(approval_ack)
            return approval_ack

        # 3. Slash commands
        low = body.lower()
        if low in ("/help", "/start"):
            active_id = self.config_store.get(channel).get("active_agent_id", "default")
            reply = (
                f"Openskill Agent Remote Control (active: {active_id})\n"
                "/agents — list all specialist agents\n"
                "/agent <id> — switch specialist (e.g. /agent team-lead)\n"
                "/briefing — get today's Duet briefing\n"
                "/drafts — list pending drafts awaiting approval\n"
                "/approve <id> — approve & save a draft\n"
                "/discard <id> — discard a draft\n"
                "/screen — snap & send a live screenshot\n"
                "/stop — emergency stop active task\n"
                "Also supports voice notes, photos, files & clickable Allow/Deny buttons!"
            )
            await send_fn(reply)
            return reply

        if low == "/screen":
            if self.screenshot_fn is None or send_photo_fn is None:
                reply = "Live screenshot is not available on this channel right now."
                await send_fn(reply)
                return reply
            shot = await self.screenshot_fn()
            if not shot:
                reply = "No active desktop or Agent Computer screen yet. Click 'Live Desktop' or open a page on your laptop first."
                await send_fn(reply)
                return reply
            img_bytes, caption = shot
            await send_photo_fn(img_bytes, caption)
            return f"Sent screenshot: {caption}"

        if low == "/agents":
            agents = self.factory.list_agents()
            lines = [f"Available Specialists ({len(agents)}):"]
            for ag in agents:
                lines.append(f"- {ag['id']}: {ag['name']}")
            reply = "\n".join(lines)
            for part in chunk_message(reply):
                await send_fn(part)
            return reply

        if low.startswith("/agent "):
            wanted = body[7:].strip().lower()
            valid = {a["id"]: a["name"] for a in self.factory.list_agents()}
            if wanted not in valid:
                reply = f"Unknown agent '{wanted}'. Send /agents to see valid IDs."
                await send_fn(reply)
                return reply
            self.config_store.set_active_agent(channel, wanted)
            reply = f"Switched to {valid[wanted]} ({wanted})."
            await send_fn(reply)
            await self._notify_state()
            return reply

        if low == "/briefing":
            reply = self.scheduler.generate_briefing()
            for part in chunk_message(reply):
                await send_fn(part)
            return reply

        if low == "/drafts":
            pending = self.scheduler.list_drafts("pending")
            if not pending:
                reply = "No pending drafts in your Duet Inbox."
            else:
                lines = [f"Pending Drafts ({len(pending)}):"]
                for d in pending[:10]:
                    lines.append(f"- [{d['id']}] ({d['channel']}) {d.get('subject') or 'Untitled'} -> {d.get('recipient') or 'N/A'}")
                lines.append("\nReply /approve <id> or /discard <id>.")
                reply = "\n".join(lines)
            await send_fn(reply)
            return reply

        if low.startswith("/approve "):
            did = body[9:].strip()
            draft = self.scheduler.get_draft(did)
            if draft is None:
                reply = f"Draft '{did}' not found."
            else:
                note = ""
                if self.draft_approve_fn is not None:
                    note = await self.draft_approve_fn(did)
                else:
                    self.scheduler.resolve_draft(did, "approved", result_note="Approved from phone.")
                    note = "Approved from phone."
                reply = f"Draft {did} approved. {note}".strip()
            await send_fn(reply)
            await self._notify_state()
            return reply

        if low.startswith("/discard "):
            did = body[9:].strip()
            res = self.scheduler.resolve_draft(did, "discarded", result_note="Discarded from phone.")
            reply = f"Draft {did} discarded." if res else f"Draft '{did}' not found."
            await send_fn(reply)
            await self._notify_state()
            return reply

        if low == "/stop":
            self.cancel_fn()
            reply = "Emergency Stop sent to Openskill Agent."
            await send_fn(reply)
            return reply

        # 4. Normal message -> route to active specialist
        active_agent = str(self.config_store.get(channel).get("active_agent_id") or "default")
        approval_cb = self.make_remote_approval_cb(channel, pid, send_fn, send_buttons_fn=send_buttons_fn)
        try:
            answer = await self.run_turn_fn(channel, pid, active_agent, body, approval_cb)
        except Exception as exc:  # noqa: BLE001
            answer = f"Error running task: {exc}"
        for part in chunk_message(answer):
            await send_fn(part)
        return answer
