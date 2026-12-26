"""Pure-stdlib async Telegram Bot long-polling gateway."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Any, Callable

from engine.channels.router import ChannelRouter, chunk_message

TelegramApiFn = Callable[[str, str, dict[str, Any]], dict[str, Any]]


def _default_telegram_api(bot_token: str, method: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    timeout = float(payload.get("timeout", 25)) + 10.0 if method == "getUpdates" else 15.0
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


class TelegramGateway:
    def __init__(self, router: ChannelRouter, api_call: TelegramApiFn | None = None) -> None:
        self.router = router
        self.api_call = api_call or _default_telegram_api
        self._bot_token = ""
        self._offset = 0
        self._task: asyncio.Task[None] | None = None
        self._stopping = False
        self.status = "disconnected"
        self.bot_username = ""
        self.last_error = ""

    def runtime_state(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "bot_username": self.bot_username,
            "error": self.last_error,
        }

    async def start(self, bot_token: str) -> dict[str, Any]:
        await self.stop()
        token = str(bot_token or "").strip()
        if not token:
            self.status = "error"
            self.last_error = "Missing Telegram Bot Token."
            return {"ok": False, "error": self.last_error}
        self._bot_token = token
        self._stopping = False
        self.last_error = ""
        try:
            me = await asyncio.to_thread(self.api_call, token, "getMe", {})
            if not me.get("ok"):
                self.status = "error"
                self.last_error = str(me.get("description") or "Telegram rejected bot token.")
                return {"ok": False, "error": self.last_error}
            self.bot_username = str((me.get("result") or {}).get("username") or "")
        except Exception as exc:  # noqa: BLE001
            self.status = "error"
            self.last_error = str(exc)
            return {"ok": False, "error": self.last_error}

        self.status = "connected"
        self._task = asyncio.create_task(self._poll_loop())
        return {"ok": True, "bot_username": self.bot_username}

    async def stop(self) -> None:
        self._stopping = True
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        self.status = "disconnected"

    async def send_message(self, chat_id: str, text: str) -> None:
        if not self._bot_token:
            return
        for part in chunk_message(text):
            await asyncio.to_thread(
                self.api_call,
                self._bot_token,
                "sendMessage",
                {"chat_id": chat_id, "text": part},
            )

    async def poll_once(self, timeout_s: int = 20) -> int:
        if not self._bot_token:
            return 0
        resp = await asyncio.to_thread(
            self.api_call,
            self._bot_token,
            "getUpdates",
            {"offset": self._offset, "timeout": timeout_s, "allowed_updates": ["message"]},
        )
        if not resp.get("ok"):
            return 0
        updates = list(resp.get("result") or [])
        handled = 0
        for upd in updates:
            uid = int(upd.get("update_id") or 0)
            if uid >= self._offset:
                self._offset = uid + 1
            msg = upd.get("message") or {}
            chat_id = str((msg.get("chat") or {}).get("id") or "").strip()
            text = str(msg.get("text") or "").strip()
            if not chat_id or not text:
                continue

            async def _send(reply: str, cid: str = chat_id) -> None:
                await self.send_message(cid, reply)

            asyncio.create_task(self.router.handle_incoming("telegram", chat_id, text, _send))
            handled += 1
        return handled

    async def _poll_loop(self) -> None:
        backoff = 2.0
        while not self._stopping:
            try:
                await self.poll_once(timeout_s=20)
                if self.status != "connected":
                    self.status = "connected"
                    self.last_error = ""
                backoff = 2.0
            except asyncio.CancelledError:
                break
            except (urllib.error.URLError, OSError, Exception) as exc:  # noqa: BLE001
                self.last_error = str(exc)
                try:
                    await asyncio.sleep(backoff)
                except asyncio.CancelledError:
                    break
                backoff = min(30.0, backoff * 1.5)
