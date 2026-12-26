"""Unified coordinator for Telegram & WhatsApp mobile control gateways."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Awaitable

from engine.channels.config import ChannelConfigStore
from engine.channels.router import ChannelRouter, DraftApproveFn, RunTurnFn, ScreenshotFn
from engine.channels.telegram import TelegramGateway, TranscribeFn
from engine.channels.whatsapp import WhatsAppGateway
from engine.factory import AgentFactory
from engine.scheduler import JobScheduler


class ChannelManager:
    def __init__(
        self,
        config_path: Path,
        factory: AgentFactory,
        scheduler: JobScheduler,
        run_turn_fn: RunTurnFn,
        cancel_fn: Callable[[], None],
        draft_approve_fn: DraftApproveFn | None = None,
        on_state_change: Callable[[], Awaitable[None]] | None = None,
        uploads_dir: Path | None = None,
        transcribe_fn: TranscribeFn | None = None,
        screenshot_fn: ScreenshotFn | None = None,
    ) -> None:
        self.store = ChannelConfigStore(config_path)
        self.router = ChannelRouter(
            self.store,
            factory,
            scheduler,
            run_turn_fn,
            cancel_fn,
            draft_approve_fn=draft_approve_fn,
            on_state_change=on_state_change,
            screenshot_fn=screenshot_fn,
        )
        self.telegram = TelegramGateway(self.router, uploads_dir=uploads_dir, transcribe_fn=transcribe_fn)
        self.whatsapp = WhatsAppGateway(self.router)

    def get_public_state(self) -> dict[str, Any]:
        return self.store.masked_public_view(
            tg_runtime=self.telegram.runtime_state(),
            wa_runtime=self.whatsapp.runtime_state(),
        )

    async def start_enabled(self) -> None:
        tg = self.store.get("telegram")
        if tg.get("enabled") and tg.get("bot_token"):
            await self.telegram.start(str(tg["bot_token"]))
        wa = self.store.get("whatsapp")
        if wa.get("enabled"):
            await self.whatsapp.start(wa)

    async def stop_all(self) -> None:
        await self.telegram.stop()
        await self.whatsapp.stop()

    async def configure_telegram(self, payload: dict[str, Any]) -> dict[str, Any]:
        cfg = self.store.update_telegram(payload)
        if cfg.get("enabled"):
            return await self.telegram.start(str(cfg.get("bot_token") or ""))
        await self.telegram.stop()
        return {"ok": True}

    async def configure_whatsapp(self, payload: dict[str, Any]) -> dict[str, Any]:
        cfg = self.store.update_whatsapp(payload)
        if cfg.get("enabled"):
            return await self.whatsapp.start(cfg)
        await self.whatsapp.stop()
        return {"ok": True}

    def regenerate_pairing(self, channel: str) -> str:
        return self.store.regenerate_pairing(channel)

    def revoke_peer(self, channel: str, peer_id: str) -> bool:
        return self.store.revoke_peer(channel, peer_id)

    async def broadcast_proactive(self, title: str, message: str) -> None:
        text = f"{title}\n{message}".strip()
        if not text:
            return
        tg = self.store.get("telegram")
        if tg.get("enabled") and tg.get("notify_proactive") and self.telegram.status == "connected":
            for chat_id in tg.get("allowed_chat_ids") or []:
                try:
                    await self.telegram.send_message(str(chat_id), text)
                except Exception:  # noqa: BLE001
                    pass
        wa = self.store.get("whatsapp")
        if wa.get("enabled") and wa.get("notify_proactive") and self.whatsapp.status == "connected":
            for num in wa.get("allowed_numbers") or []:
                try:
                    await self.whatsapp.send_message(str(num), text)
                except Exception:  # noqa: BLE001
                    pass
