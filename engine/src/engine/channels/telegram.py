"""Pure-stdlib async Telegram Bot long-polling gateway with buttons, voice notes, uploads & /screen."""

from __future__ import annotations

import asyncio
import base64
import json
import re
import secrets
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Awaitable, Callable

from engine.channels.router import ChannelRouter, chunk_message

TelegramApiFn = Callable[[str, str, dict[str, Any]], dict[str, Any]]
FileDownloadFn = Callable[[str, str], tuple[bytes, str]]
PhotoUploadFn = Callable[[str, str, bytes, str, str], dict[str, Any]]
TranscribeFn = Callable[[str, str], Awaitable[dict[str, Any]]]

_MAX_DOWNLOAD_BYTES = 15 * 1024 * 1024
_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def _sanitize_upload_name(raw_name: str, fallback: str = "upload.bin") -> str:
    base = Path(str(raw_name or fallback)).name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or fallback


def _default_telegram_api(bot_token: str, method: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    timeout = float(payload.get("timeout", 25)) + 10.0 if method == "getUpdates" else 15.0
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _default_download_file(bot_token: str, file_id: str) -> tuple[bytes, str]:
    info = _default_telegram_api(bot_token, "getFile", {"file_id": file_id})
    file_path = str((info.get("result") or {}).get("file_path") or "").strip()
    if not file_path:
        raise RuntimeError("Telegram did not return a file_path.")
    url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
    with urllib.request.urlopen(url, timeout=30.0) as resp:
        data = resp.read(_MAX_DOWNLOAD_BYTES + 1)
    if len(data) > _MAX_DOWNLOAD_BYTES:
        raise RuntimeError("Uploaded Telegram file exceeds 15 MB limit.")
    return data, Path(file_path).name


def _build_multipart(fields: dict[str, str], file_field: str, filename: str, content: bytes, mime_type: str) -> tuple[bytes, str]:
    boundary = f"----OpenskillBoundary{secrets.token_hex(8)}"
    parts: list[bytes] = []
    for k, v in fields.items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                f"{v}\r\n"
            ).encode("utf-8")
        )
    safe_fname = _sanitize_upload_name(filename, "screen.jpg")
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{safe_fname}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8")
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _default_send_photo(bot_token: str, chat_id: str, photo_bytes: bytes, caption: str, filename: str) -> dict[str, Any]:
    mime = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
    body, content_type = _build_multipart(
        {"chat_id": str(chat_id), "caption": caption[:1000]},
        "photo",
        filename,
        photo_bytes,
        mime,
    )
    url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": content_type}, method="POST")
    with urllib.request.urlopen(req, timeout=25.0) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


class TelegramGateway:
    def __init__(
        self,
        router: ChannelRouter,
        api_call: TelegramApiFn | None = None,
        uploads_dir: Path | None = None,
        transcribe_fn: TranscribeFn | None = None,
        file_download_fn: FileDownloadFn | None = None,
        photo_upload_fn: PhotoUploadFn | None = None,
    ) -> None:
        self.router = router
        self.api_call = api_call or _default_telegram_api
        self.uploads_dir = uploads_dir
        self.transcribe_fn = transcribe_fn
        self.file_download_fn = file_download_fn or _default_download_file
        self.photo_upload_fn = photo_upload_fn or _default_send_photo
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

    async def send_message_with_buttons(
        self,
        chat_id: str,
        text: str,
        buttons: list[list[dict[str, str]]],
    ) -> None:
        if not self._bot_token:
            return
        await asyncio.to_thread(
            self.api_call,
            self._bot_token,
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": str(text)[:3800],
                "reply_markup": {"inline_keyboard": buttons},
            },
        )

    async def send_photo(self, chat_id: str, photo_bytes: bytes, caption: str = "", filename: str = "screen.jpg") -> None:
        if not self._bot_token:
            return
        await asyncio.to_thread(
            self.photo_upload_fn,
            self._bot_token,
            chat_id,
            photo_bytes,
            caption,
            filename,
        )

    def _save_upload(self, raw_name: str, data: bytes) -> Path:
        root = (self.uploads_dir or Path.cwd() / ".agent_computer" / "uploads").resolve()
        root.mkdir(parents=True, exist_ok=True)
        safe = _sanitize_upload_name(raw_name, "telegram_file.bin")
        dest = (root / safe).resolve()
        if dest.parent != root:
            dest = root / "telegram_file.bin"
        stem, suffix = dest.stem, dest.suffix
        counter = 1
        while dest.exists():
            dest = root / f"{stem}_{counter}{suffix}"
            counter += 1
        dest.write_bytes(data)
        return dest

    def _make_senders(self, chat_id: str):
        async def _send(reply: str) -> None:
            await self.send_message(chat_id, reply)

        async def _send_photo(img_bytes: bytes, caption: str) -> None:
            ext = "png" if img_bytes[:4] == b"\x89PNG" else "jpg"
            await self.send_photo(chat_id, img_bytes, caption=caption, filename=f"screen.{ext}")

        async def _send_buttons(text: str, buttons: list[list[dict[str, str]]]) -> None:
            await self.send_message_with_buttons(chat_id, text, buttons)

        return _send, _send_photo, _send_buttons

    async def _handle_callback_query(self, cbq: dict[str, Any]) -> None:
        cb_id = str(cbq.get("id") or "")
        data = str(cbq.get("data") or "")
        msg = cbq.get("message") or {}
        chat_id = str((msg.get("chat") or {}).get("id") or "").strip()
        if not chat_id:
            return
        if not self.router.config_store.is_paired("telegram", chat_id):
            reply = "Not paired."
        else:
            reply = self.router.handle_approval_callback("telegram", chat_id, data)
        if cb_id:
            try:
                await asyncio.to_thread(
                    self.api_call,
                    self._bot_token,
                    "answerCallbackQuery",
                    {"callback_query_id": cb_id, "text": reply},
                )
            except Exception:  # noqa: BLE001
                pass
        await self.send_message(chat_id, reply)

    async def _handle_media_message(self, chat_id: str, msg: dict[str, Any]) -> bool:
        _send, _send_photo, _send_buttons = self._make_senders(chat_id)
        if not self.router.config_store.is_paired("telegram", chat_id):
            return False

        # Voice notes & audio files -> English transcription -> route to agent
        media = msg.get("voice") or msg.get("audio")
        if isinstance(media, dict) and media.get("file_id"):
            if self.transcribe_fn is None:
                await _send("Voice note transcription is not configured yet.")
                return True
            try:
                raw_bytes, _fname = await asyncio.to_thread(self.file_download_fn, self._bot_token, str(media["file_id"]))
                mime = str(media.get("mime_type") or "audio/ogg")
                b64 = base64.b64encode(raw_bytes).decode("ascii")
                stt = await self.transcribe_fn(b64, mime)
                text = str(stt.get("text") or "").strip()
                if stt.get("ok") and text:
                    await _send(f'Heard: "{text}"')
                    await self.router.handle_incoming(
                        "telegram",
                        chat_id,
                        text,
                        _send,
                        send_photo_fn=_send_photo,
                        send_buttons_fn=_send_buttons,
                    )
                else:
                    await _send(f"Could not transcribe voice note: {stt.get('error') or 'no English speech detected.'}")
            except Exception as exc:  # noqa: BLE001
                await _send(f"Voice note error: {exc}")
            return True

        # Documents & photos -> save safely in uploads_dir -> route to agent
        doc = msg.get("document")
        photos = msg.get("photo")
        if isinstance(doc, dict) and doc.get("file_id"):
            file_id = str(doc["file_id"])
            raw_name = str(doc.get("file_name") or "telegram_doc.bin")
        elif isinstance(photos, list) and photos:
            best = photos[-1]
            file_id = str(best.get("file_id") or "")
            raw_name = "telegram_photo.jpg"
        else:
            return False

        if not file_id:
            return False
        try:
            raw_bytes, dl_name = await asyncio.to_thread(self.file_download_fn, self._bot_token, file_id)
            saved = self._save_upload(raw_name or dl_name, raw_bytes)
            caption = str(msg.get("caption") or "").strip() or "Please inspect this uploaded file."
            prompt = f"{caption}\n\n[Uploaded File from Telegram: {saved}]"
            await _send(f"Saved file: {saved.name}")
            await self.router.handle_incoming(
                "telegram",
                chat_id,
                prompt,
                _send,
                send_photo_fn=_send_photo,
                send_buttons_fn=_send_buttons,
            )
        except Exception as exc:  # noqa: BLE001
            await _send(f"File upload error: {exc}")
        return True

    async def poll_once(self, timeout_s: int = 20) -> int:
        if not self._bot_token:
            return 0
        resp = await asyncio.to_thread(
            self.api_call,
            self._bot_token,
            "getUpdates",
            {"offset": self._offset, "timeout": timeout_s, "allowed_updates": ["message", "callback_query"]},
        )
        if not resp.get("ok"):
            return 0
        updates = list(resp.get("result") or [])
        handled = 0
        for upd in updates:
            uid = int(upd.get("update_id") or 0)
            if uid >= self._offset:
                self._offset = uid + 1

            cbq = upd.get("callback_query")
            if isinstance(cbq, dict):
                asyncio.create_task(self._handle_callback_query(cbq))
                handled += 1
                continue

            msg = upd.get("message") or {}
            chat_id = str((msg.get("chat") or {}).get("id") or "").strip()
            if not chat_id:
                continue

            if msg.get("voice") or msg.get("audio") or msg.get("document") or msg.get("photo"):
                asyncio.create_task(self._handle_media_message(chat_id, msg))
                handled += 1
                continue

            text = str(msg.get("text") or "").strip()
            if not text:
                continue

            sender_obj = msg.get("from") or {}
            sender_name = str(
                sender_obj.get("first_name")
                or (f"@{sender_obj['username']}" if sender_obj.get("username") else "")
                or chat_id
            ).strip()
            _send, _send_photo, _send_buttons = self._make_senders(chat_id)
            asyncio.create_task(
                self.router.handle_incoming(
                    "telegram",
                    chat_id,
                    text,
                    _send,
                    send_photo_fn=_send_photo,
                    send_buttons_fn=_send_buttons,
                    sender_name=sender_name,
                )
            )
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
