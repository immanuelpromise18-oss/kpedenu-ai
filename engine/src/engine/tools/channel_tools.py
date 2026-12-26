"""Tools exposing built-in Telegram & WhatsApp mobile control gateways to all specialists."""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable

from engine.channels import ChannelManager
from engine.protocol import Event
from engine.tools.registry import ToolRegistry, ToolSpec

EventSink = Callable[[Event], Awaitable[None]]
StateEmitter = Callable[[], Awaitable[None]]


def register_channel_tools(
    registry: ToolRegistry,
    channel_manager: ChannelManager,
    emit: EventSink,
    emit_state: StateEmitter,
) -> None:
    async def channels_status(_: dict[str, Any]) -> str:
        return json.dumps(channel_manager.get_public_state(), indent=2, ensure_ascii=False)

    async def channels_open_setup(args: dict[str, Any]) -> str:
        channel = str(args.get("channel") or "telegram").strip().lower()
        if channel not in ("telegram", "whatsapp"):
            channel = "telegram"
        await emit_state()
        await emit(Event("duet.open_hub", "", {"tab": "channels"}))
        state = channel_manager.get_public_state()[channel]
        if channel == "telegram":
            steps = [
                "1. On your phone, open Telegram and message @BotFather -> send /newbot -> copy the bot token.",
                "2. Paste the token in the opened Duet Hub -> Phone (TG / WA) tab and click 'Save & Connect' (or paste it to me in chat).",
                f"3. Message your new bot on Telegram with: /pair {state.get('pairing_code', '')}",
            ]
        else:
            steps = [
                f"1. Choose Meta WhatsApp Cloud API or Local QR Bridge in Duet Hub -> Phone (TG / WA) (webhook: http://127.0.0.1:{state.get('webhook_port', 8765)}/webhook/whatsapp).",
                "2. Fill in credentials (or bridge URL) and click 'Save & Start'.",
                f"3. Message your WhatsApp bot with: /pair {state.get('pairing_code', '')}",
            ]
        return json.dumps(
            {
                "ok": True,
                "opened_tab": "Duet Hub -> Phone (TG / WA)",
                "channel": channel,
                "status": state.get("status", "disconnected"),
                "pairing_code": state.get("pairing_code", ""),
                "setup_steps": steps,
            },
            indent=2,
            ensure_ascii=False,
        )

    async def channels_connect_telegram(args: dict[str, Any]) -> str:
        bot_token = str(args.get("bot_token") or "").strip()
        res = await channel_manager.configure_telegram({"enabled": True, "bot_token": bot_token})
        await emit_state()
        tg = channel_manager.get_public_state()["telegram"]
        return json.dumps(
            {
                "ok": bool(res.get("ok")),
                "status": tg.get("status"),
                "bot_username": tg.get("bot_username", ""),
                "pairing_code": tg.get("pairing_code", ""),
                "pair_instruction": f"Send /pair {tg.get('pairing_code', '')} to your bot on Telegram.",
                "error": res.get("error", tg.get("error", "")),
            },
            indent=2,
            ensure_ascii=False,
        )

    async def channels_send_phone_message(args: dict[str, Any]) -> str:
        channel = str(args.get("channel") or "telegram").strip().lower()
        text = str(args.get("text") or "").strip()
        if not text:
            return json.dumps({"ok": False, "error": "Message text is required."})
        if channel not in ("telegram", "whatsapp"):
            return json.dumps({"ok": False, "error": f"Unsupported channel: {channel}"})

        cfg = channel_manager.store.get(channel)
        if channel == "telegram":
            peers = list(cfg.get("allowed_chat_ids") or [])
            if channel_manager.telegram.status != "connected":
                return json.dumps({"ok": False, "error": "Telegram is not connected yet. Call channels.open_setup(channel='telegram') first."})
            if not peers:
                return json.dumps({"ok": False, "error": f"No phone is paired on Telegram yet. Ask user to send /pair {cfg.get('pairing_code', '')} to the bot."})
            for chat_id in peers:
                await channel_manager.telegram.send_message(str(chat_id), text)
            return json.dumps({"ok": True, "channel": "telegram", "sent_to": len(peers)})

        peers = list(cfg.get("allowed_numbers") or [])
        if channel_manager.whatsapp.status != "connected":
            return json.dumps({"ok": False, "error": "WhatsApp gateway is not running yet. Call channels.open_setup(channel='whatsapp') first."})
        if not peers:
            return json.dumps({"ok": False, "error": f"No number is paired on WhatsApp yet. Ask user to send /pair {cfg.get('pairing_code', '')}."})
        for num in peers:
            await channel_manager.whatsapp.send_message(str(num), text)
        return json.dumps({"ok": True, "channel": "whatsapp", "sent_to": len(peers)})

    registry.register(
        ToolSpec(
            "channels.status",
            "Check live Telegram and WhatsApp phone remote-control status, paired devices, and 6-digit pairing codes.",
            {"type": "object", "properties": {}},
            channels_status,
        )
    )
    registry.register(
        ToolSpec(
            "channels.open_setup",
            "Open the built-in Duet Hub -> Phone (TG / WA) setup panel on screen and return the live 6-digit pairing code and steps.",
            {
                "type": "object",
                "properties": {"channel": {"type": "string", "enum": ["telegram", "whatsapp"]}},
            },
            channels_open_setup,
        )
    )
    registry.register(
        ToolSpec(
            "channels.connect_telegram",
            "Connect the built-in Telegram Bot gateway using a BotFather token (or the saved token) so the user can control Openskill Agent from Telegram.",
            {
                "type": "object",
                "properties": {"bot_token": {"type": "string", "description": "Telegram BotFather token (optional if already saved)"}},
            },
            channels_connect_telegram,
        )
    )
    registry.register(
        ToolSpec(
            "channels.send_phone_message",
            "Send a message directly to the user's already-paired phone on Telegram or WhatsApp.",
            {
                "type": "object",
                "properties": {
                    "channel": {"type": "string", "enum": ["telegram", "whatsapp"]},
                    "text": {"type": "string"},
                },
                "required": ["text"],
            },
            channels_send_phone_message,
        )
    )
