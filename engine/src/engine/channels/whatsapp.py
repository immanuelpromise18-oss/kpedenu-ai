"""Pure-stdlib async WhatsApp gateway supporting Meta Cloud API & Local QR Bridge."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import urllib.parse
import urllib.request
from typing import Any, Callable

from engine.channels.router import ChannelRouter, chunk_message

HttpPostFn = Callable[[str, dict[str, Any], dict[str, str]], dict[str, Any]]


def _default_http_post(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=15.0) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {"ok": True}


def extract_whatsapp_messages(payload: dict[str, Any]) -> list[tuple[str, str]]:
    """Parse both official Meta WhatsApp Cloud API webhooks and simple local bridge JSON."""
    messages: list[tuple[str, str]] = []
    if not isinstance(payload, dict):
        return messages

    # Simple Local Bridge format: {"from": "+233...", "text": "..."}
    if payload.get("from") and payload.get("text"):
        messages.append((str(payload["from"]).strip(), str(payload["text"]).strip()))
        return messages

    # Official Meta Cloud API webhook format
    for entry in payload.get("entry") or []:
        for change in (entry.get("changes") or []):
            val = change.get("value") or {}
            for msg in (val.get("messages") or []):
                sender = str(msg.get("from") or "").strip()
                text_body = ""
                if msg.get("type") == "text":
                    text_body = str((msg.get("text") or {}).get("body") or "").strip()
                elif isinstance(msg.get("text"), dict):
                    text_body = str(msg["text"].get("body") or "").strip()
                if sender and text_body:
                    messages.append((sender, text_body))
    return messages


def verify_meta_signature(raw_body: bytes, header_sig: str, app_secret: str) -> bool:
    if not app_secret:
        return True
    if not header_sig or not header_sig.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header_sig.strip())


class WhatsAppGateway:
    def __init__(self, router: ChannelRouter, http_post: HttpPostFn | None = None) -> None:
        self.router = router
        self.http_post = http_post or _default_http_post
        self._cfg: dict[str, Any] = {}
        self._server: asyncio.AbstractServer | None = None
        self.status = "disconnected"
        self.listening_port = 0
        self.last_error = ""

    def runtime_state(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "listening_port": self.listening_port,
            "error": self.last_error,
        }

    async def start(self, cfg: dict[str, Any]) -> dict[str, Any]:
        await self.stop()
        self._cfg = dict(cfg)
        port = int(cfg.get("webhook_port") if cfg.get("webhook_port") is not None else 8765)
        try:
            self._server = await asyncio.start_server(self._handle_client, "127.0.0.1", port)
            sockets = self._server.sockets or []
            self.listening_port = int(sockets[0].getsockname()[1]) if sockets else port
            self.status = "connected"
            self.last_error = ""
            return {"ok": True, "listening_port": self.listening_port}
        except Exception as exc:  # noqa: BLE001
            self.status = "error"
            self.last_error = str(exc)
            return {"ok": False, "error": self.last_error}

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            try:
                await self._server.wait_closed()
            except Exception:  # noqa: BLE001
                pass
            self._server = None
        self.listening_port = 0
        self.status = "disconnected"

    async def send_message(self, to_number: str, text: str) -> None:
        mode = str(self._cfg.get("mode") or "cloud_api")
        for part in chunk_message(text):
            if mode == "local_bridge":
                url = str(self._cfg.get("bridge_send_url") or "").strip()
                if not url:
                    return
                await asyncio.to_thread(self.http_post, url, {"to": to_number, "text": part}, {})
            else:
                phone_id = str(self._cfg.get("phone_number_id") or "").strip()
                token = str(self._cfg.get("access_token") or "").strip()
                if not phone_id or not token:
                    return
                url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
                payload = {
                    "messaging_product": "whatsapp",
                    "to": to_number,
                    "type": "text",
                    "text": {"body": part},
                }
                headers = {"Authorization": f"Bearer {token}"}
                await asyncio.to_thread(self.http_post, url, payload, headers)

    async def _write_response(self, writer: asyncio.StreamWriter, status_code: int, reason: str, body: str, content_type: str = "text/plain") -> None:
        raw = body.encode("utf-8")
        resp = (
            f"HTTP/1.1 {status_code} {reason}\r\n"
            f"Content-Type: {content_type}; charset=utf-8\r\n"
            f"Content-Length: {len(raw)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("utf-8") + raw
        writer.write(resp)
        await writer.drain()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            header_bytes = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=10.0)
            header_text = header_bytes.decode("utf-8", errors="replace")
            lines = header_text.split("\r\n")
            if not lines or len(lines[0].split(" ")) < 2:
                await self._write_response(writer, 400, "Bad Request", "Malformed request")
                return
            method, target = lines[0].split(" ")[:2]
            headers: dict[str, str] = {}
            for hline in lines[1:]:
                if ":" in hline:
                    k, v = hline.split(":", 1)
                    headers[k.strip().lower()] = v.strip()

            parsed = urllib.parse.urlsplit(target)
            if parsed.path != "/webhook/whatsapp":
                await self._write_response(writer, 404, "Not Found", "Not found")
                return

            if method.upper() == "GET":
                params = urllib.parse.parse_qs(parsed.query)
                mode = (params.get("hub.mode") or [""])[0]
                token = (params.get("hub.verify_token") or [""])[0]
                challenge = (params.get("hub.challenge") or [""])[0]
                expected = str(self._cfg.get("verify_token") or "")
                if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
                    await self._write_response(writer, 200, "OK", challenge)
                else:
                    await self._write_response(writer, 403, "Forbidden", "Verification failed")
                return

            if method.upper() == "POST":
                content_len = int(headers.get("content-length") or "0")
                if content_len > 2 * 1024 * 1024:
                    await self._write_response(writer, 413, "Payload Too Large", "Too large")
                    return
                raw_body = await asyncio.wait_for(reader.readexactly(content_len), timeout=10.0) if content_len > 0 else b"{}"
                app_secret = str(self._cfg.get("app_secret") or "")
                if app_secret and not verify_meta_signature(raw_body, headers.get("x-hub-signature-256", ""), app_secret):
                    await self._write_response(writer, 403, "Forbidden", "Invalid signature")
                    return
                data = json.loads(raw_body.decode("utf-8", errors="replace"))
                msgs = extract_whatsapp_messages(data)
                for sender, text in msgs:
                    async def _send(reply: str, to_num: str = sender) -> None:
                        await self.send_message(to_num, reply)

                    asyncio.create_task(self.router.handle_incoming("whatsapp", sender, text, _send))
                await self._write_response(writer, 200, "OK", json.dumps({"ok": True, "queued": len(msgs)}), "application/json")
                return

            await self._write_response(writer, 405, "Method Not Allowed", "Method not allowed")
        except Exception:  # noqa: BLE001
            try:
                await self._write_response(writer, 500, "Internal Server Error", "Server error")
            except Exception:  # noqa: BLE001
                pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:  # noqa: BLE001
                pass
