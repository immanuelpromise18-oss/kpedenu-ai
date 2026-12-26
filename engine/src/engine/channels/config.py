"""Persistent configuration & pairing-code store for Telegram, WhatsApp & Wi-Fi Phone Remote."""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from engine.channels.qr_helper import make_qr_data_url


def generate_pairing_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def generate_verify_token() -> str:
    return f"osa_{secrets.token_urlsafe(12)}"


def _mask_secret(value: str) -> tuple[bool, str]:
    clean = str(value or "").strip()
    if not clean:
        return False, ""
    if len(clean) <= 6:
        return True, "••••"
    return True, f"...{clean[-4:]}"


def _default_config() -> dict[str, Any]:
    return {
        "telegram": {
            "enabled": False,
            "bot_token": "",
            "allowed_chat_ids": [],
            "pairing_code": generate_pairing_code(),
            "active_agent_id": "default",
            "notify_proactive": True,
        },
        "whatsapp": {
            "enabled": False,
            "mode": "cloud_api",  # "cloud_api" | "local_bridge"
            "phone_number_id": "",
            "access_token": "",
            "verify_token": generate_verify_token(),
            "app_secret": "",
            "webhook_port": 8765,
            "bridge_send_url": "http://127.0.0.1:8766/send",
            "allowed_numbers": [],
            "pairing_code": generate_pairing_code(),
            "active_agent_id": "default",
            "notify_proactive": True,
        },
        "web_remote": {
            "enabled": False,
            "port": 8788,
            "secret_token": secrets.token_urlsafe(16),
            "active_agent_id": "default",
        },
    }


def _normalize_peer_id(raw: str) -> str:
    return str(raw or "").strip()


class ChannelConfigStore:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self.data: dict[str, Any] = _default_config()
        self.load()

    def load(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        defaults = _default_config()
        if self.config_path.is_file():
            try:
                raw = json.loads(self.config_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for chan in ("telegram", "whatsapp", "web_remote"):
                        src = raw.get(chan)
                        if isinstance(src, dict):
                            merged = {**defaults[chan], **src}
                            if chan in ("telegram", "whatsapp") and not merged.get("pairing_code"):
                                merged["pairing_code"] = generate_pairing_code()
                            if chan == "whatsapp" and not merged.get("verify_token"):
                                merged["verify_token"] = generate_verify_token()
                            if chan == "whatsapp" and merged.get("mode") not in ("cloud_api", "local_bridge"):
                                merged["mode"] = "cloud_api"
                            if chan == "web_remote" and not merged.get("secret_token"):
                                merged["secret_token"] = secrets.token_urlsafe(16)
                            defaults[chan] = merged
            except Exception:  # noqa: BLE001
                pass
        self.data = defaults
        self.save()

    def save(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")

    def get(self, channel: str) -> dict[str, Any]:
        if channel not in ("telegram", "whatsapp", "web_remote"):
            raise ValueError(f"Unknown channel: {channel}")
        return dict(self.data[channel])

    def _allowlist_key(self, channel: str) -> str:
        return "allowed_chat_ids" if channel == "telegram" else "allowed_numbers"

    def is_paired(self, channel: str, peer_id: str) -> bool:
        pid = _normalize_peer_id(peer_id)
        if not pid:
            return False
        allowlist = [str(x).strip() for x in self.data[channel].get(self._allowlist_key(channel), [])]
        return pid in allowlist

    def approve_peer_direct(self, channel: str, peer_id: str) -> bool:
        if channel not in ("telegram", "whatsapp"):
            return False
        pid = _normalize_peer_id(peer_id)
        if not pid:
            return False
        key = self._allowlist_key(channel)
        items = [str(x).strip() for x in self.data[channel].get(key, []) if str(x).strip()]
        if pid not in items:
            items.append(pid)
        self.data[channel][key] = items
        self.data[channel]["pairing_code"] = generate_pairing_code()
        self.save()
        return True

    def pair_peer(self, channel: str, peer_id: str, code: str) -> bool:
        pid = _normalize_peer_id(peer_id)
        supplied = str(code or "").strip()
        expected = str(self.data[channel].get("pairing_code") or "").strip()
        if not pid or not supplied or not expected or not secrets.compare_digest(supplied, expected):
            return False
        return self.approve_peer_direct(channel, pid)

    def revoke_peer(self, channel: str, peer_id: str) -> bool:
        if channel not in ("telegram", "whatsapp"):
            return False
        pid = _normalize_peer_id(peer_id)
        key = self._allowlist_key(channel)
        items = [str(x).strip() for x in self.data[channel].get(key, []) if str(x).strip()]
        if pid not in items:
            return False
        self.data[channel][key] = [x for x in items if x != pid]
        self.save()
        return True

    def regenerate_pairing(self, channel: str) -> str:
        if channel not in ("telegram", "whatsapp"):
            raise ValueError(f"Unknown channel: {channel}")
        new_code = generate_pairing_code()
        self.data[channel]["pairing_code"] = new_code
        self.save()
        return new_code

    def regenerate_web_token(self) -> str:
        tok = secrets.token_urlsafe(16)
        self.data["web_remote"]["secret_token"] = tok
        self.save()
        return tok

    def set_active_agent(self, channel: str, agent_id: str) -> None:
        if channel not in ("telegram", "whatsapp", "web_remote"):
            return
        self.data[channel]["active_agent_id"] = str(agent_id or "default").strip() or "default"
        self.save()

    def update_telegram(self, payload: dict[str, Any]) -> dict[str, Any]:
        cfg = self.data["telegram"]
        if "enabled" in payload:
            cfg["enabled"] = bool(payload["enabled"])
        raw_token = str(payload.get("bot_token") or "").strip()
        if raw_token:
            cfg["bot_token"] = raw_token
        if "notify_proactive" in payload:
            cfg["notify_proactive"] = bool(payload["notify_proactive"])
        if payload.get("active_agent_id"):
            cfg["active_agent_id"] = str(payload["active_agent_id"]).strip()
        self.save()
        return dict(cfg)

    def update_whatsapp(self, payload: dict[str, Any]) -> dict[str, Any]:
        cfg = self.data["whatsapp"]
        if "enabled" in payload:
            cfg["enabled"] = bool(payload["enabled"])
        if payload.get("mode") in ("cloud_api", "local_bridge"):
            cfg["mode"] = str(payload["mode"])
        if "phone_number_id" in payload:
            cfg["phone_number_id"] = str(payload["phone_number_id"] or "").strip()
        raw_tok = str(payload.get("access_token") or "").strip()
        if raw_tok:
            cfg["access_token"] = raw_tok
        raw_secret = str(payload.get("app_secret") or "").strip()
        if raw_secret:
            cfg["app_secret"] = raw_secret
        raw_verify = str(payload.get("verify_token") or "").strip()
        if raw_verify:
            cfg["verify_token"] = raw_verify
        if "webhook_port" in payload:
            try:
                port = int(payload["webhook_port"])
                if 1 <= port <= 65535:
                    cfg["webhook_port"] = port
            except (TypeError, ValueError):
                pass
        if "bridge_send_url" in payload and str(payload["bridge_send_url"] or "").strip():
            cfg["bridge_send_url"] = str(payload["bridge_send_url"]).strip()
        if "notify_proactive" in payload:
            cfg["notify_proactive"] = bool(payload["notify_proactive"])
        if payload.get("active_agent_id"):
            cfg["active_agent_id"] = str(payload["active_agent_id"]).strip()
        self.save()
        return dict(cfg)

    def update_web_remote(self, payload: dict[str, Any]) -> dict[str, Any]:
        cfg = self.data["web_remote"]
        if "enabled" in payload:
            cfg["enabled"] = bool(payload["enabled"])
        if "port" in payload:
            try:
                port = int(payload["port"])
                if 1 <= port <= 65535:
                    cfg["port"] = port
            except (TypeError, ValueError):
                pass
        if payload.get("active_agent_id"):
            cfg["active_agent_id"] = str(payload["active_agent_id"]).strip()
        self.save()
        return dict(cfg)

    def masked_public_view(
        self,
        tg_runtime: dict[str, Any] | None = None,
        wa_runtime: dict[str, Any] | None = None,
        web_runtime: dict[str, Any] | None = None,
        pending_requests: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        tg = self.data["telegram"]
        wa = self.data["whatsapp"]
        wr = self.data["web_remote"]
        tg_has_tok, tg_tok_hint = _mask_secret(tg.get("bot_token", ""))
        wa_has_tok, wa_tok_hint = _mask_secret(wa.get("access_token", ""))
        wa_has_sec, _ = _mask_secret(wa.get("app_secret", ""))
        tg_rt = tg_runtime or {"status": "disconnected", "bot_username": "", "error": ""}
        bot_user = str(tg_rt.get("bot_username") or "").lstrip("@").strip()
        pcode = str(tg.get("pairing_code") or "")
        tg_deep_link = f"https://t.me/{bot_user}?start=pair_{pcode}" if (bot_user and pcode) else ""
        tg_qr = make_qr_data_url(tg_deep_link) if tg_deep_link else ""

        return {
            "pending_requests": list(pending_requests or []),
            "telegram": {
                "enabled": bool(tg.get("enabled", False)),
                "has_token": tg_has_tok,
                "token_hint": tg_tok_hint,
                "allowed_chat_ids": list(tg.get("allowed_chat_ids") or []),
                "pairing_code": pcode,
                "tg_deep_link": tg_deep_link,
                "tg_qr_data_url": tg_qr,
                "active_agent_id": str(tg.get("active_agent_id") or "default"),
                "notify_proactive": bool(tg.get("notify_proactive", True)),
                **tg_rt,
            },
            "whatsapp": {
                "enabled": bool(wa.get("enabled", False)),
                "mode": str(wa.get("mode") or "cloud_api"),
                "phone_number_id": str(wa.get("phone_number_id") or ""),
                "has_access_token": wa_has_tok,
                "token_hint": wa_tok_hint,
                "has_app_secret": wa_has_sec,
                "verify_token": str(wa.get("verify_token") or ""),
                "webhook_port": int(wa.get("webhook_port") or 8765),
                "bridge_send_url": str(wa.get("bridge_send_url") or ""),
                "allowed_numbers": list(wa.get("allowed_numbers") or []),
                "pairing_code": str(wa.get("pairing_code") or ""),
                "active_agent_id": str(wa.get("active_agent_id") or "default"),
                "notify_proactive": bool(wa.get("notify_proactive", True)),
                **(wa_runtime or {"status": "disconnected", "listening_port": 0, "error": ""}),
            },
            "web_remote": {
                "enabled": bool(wr.get("enabled", False)),
                "port": int(wr.get("port") or 8788),
                "active_agent_id": str(wr.get("active_agent_id") or "default"),
                **(web_runtime or {"status": "disconnected", "listening_port": 0, "url": "", "qr_data_url": "", "error": ""}),
            },
        }
