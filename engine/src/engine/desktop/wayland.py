"""Zero-root GNOME Wayland desktop adapter + live portal client & vision helper."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

PORTAL_BUS = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
REMOTE_DESKTOP_IFACE = "org.freedesktop.portal.RemoteDesktop"
SCREENCAST_IFACE = "org.freedesktop.portal.ScreenCast"

KEYSYM_MAP: dict[str, int] = {
    "ctrl": 0xFFE3,
    "control": 0xFFE3,
    "shift": 0xFFE1,
    "alt": 0xFFE9,
    "super": 0xFFEB,
    "meta": 0xFFEB,
    "enter": 0xFF0D,
    "return": 0xFF0D,
    "tab": 0xFF09,
    "esc": 0xFF1B,
    "escape": 0xFF1B,
    "space": 0x0020,
    "backspace": 0xFF08,
    "delete": 0xFFFF,
    "del": 0xFFFF,
    "up": 0xFF52,
    "down": 0xFF54,
    "left": 0xFF51,
    "right": 0xFF53,
    "home": 0xFF50,
    "end": 0xFF57,
    "pageup": 0xFF55,
    "pagedown": 0xFF56,
    **{f"f{i}": 0xFFBD + i for i in range(1, 13)},
}

VISION_MODELS = (
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-flash-lite-latest",
)


@dataclass
class PortalStatus:
    is_wayland: bool
    has_pygobject: bool
    portal_available: bool
    note: str


def check_wayland_portal_status() -> PortalStatus:
    is_wayland = (
        os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
        or bool(os.environ.get("WAYLAND_DISPLAY"))
    )
    try:
        import gi  # noqa: F401
        has_gi = True
    except ImportError:
        has_gi = False

    if not is_wayland:
        return PortalStatus(False, has_gi, False, "Session is not Wayland; use X11/Win32/Quartz adapter.")
    if not has_gi:
        return PortalStatus(True, False, False, "Install python3-gi + gstreamer for zero-root GNOME portal.")
    return PortalStatus(
        True,
        True,
        True,
        "GNOME xdg-desktop-portal ready (zero-root RemoteDesktop + ScreenCast, no uinput/ydotool required).",
    )


class WaylandPortalAdapter:
    """Stub-safe status wrapper around xdg-desktop-portal RemoteDesktop/ScreenCast."""

    def status(self) -> dict[str, Any]:
        st = check_wayland_portal_status()
        return {
            "is_wayland": st.is_wayland,
            "has_pygobject": st.has_pygobject,
            "portal_available": st.portal_available,
            "bus": PORTAL_BUS,
            "interfaces": [REMOTE_DESKTOP_IFACE, SCREENCAST_IFACE],
            "note": st.note,
        }


def normalize_keys(keys: list[str]) -> list[int | str]:
    """Convert friendly key names ('ctrl', 'enter', 's') to portal keysyms or 1-char strings."""
    out: list[int | str] = []
    for raw in keys:
        k = str(raw or "").strip().lower()
        if not k:
            continue
        if k in KEYSYM_MAP:
            out.append(KEYSYM_MAP[k])
        elif len(k) == 1:
            out.append(k)
    return out


def bgra_to_jpeg_data_url(
    bgra_bytes: bytes,
    width: int,
    height: int,
    max_width: int = 1280,
    quality: int = 72,
) -> tuple[bytes, str, int, int]:
    """Convert raw BGRA desktop frame to compressed JPEG bytes and data URL."""
    from PIL import Image

    img = Image.frombuffer("RGBA", (int(width), int(height)), bgra_bytes, "raw", "BGRA", 0, 1).convert("RGB")
    out_w, out_h = img.size
    if out_w > max_width:
        scale = max_width / float(out_w)
        out_w = max_width
        out_h = max(1, int(round(img.size[1] * scale)))
        img = img.resize((out_w, out_h), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=int(quality))
    jpeg_bytes = buf.getvalue()
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    return jpeg_bytes, f"data:image/jpeg;base64,{b64}", out_w, out_h


def draw_coordinate_grid_overlay(
    jpeg_bytes: bytes,
    logical_w: int,
    logical_h: int,
    step: int = 200,
) -> bytes:
    """Draw a labeled logical coordinate grid onto a vision copy of the screenshot."""
    from PIL import Image, ImageDraw

    img = Image.open(io.BytesIO(jpeg_bytes)).convert("RGBA")
    img_w, img_h = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    sx = img_w / float(max(1, logical_w))
    sy = img_h / float(max(1, logical_h))
    grid_color = (91, 140, 255, 95)
    label_bg = (7, 11, 20, 195)
    label_fg = (248, 250, 252, 255)

    for lx in range(step, logical_w, step):
        px = int(round(lx * sx))
        draw.line([(px, 0), (px, img_h)], fill=grid_color, width=1)
        txt = str(lx)
        tw = max(24, len(txt) * 7 + 6)
        draw.rectangle([(px - tw // 2, 2), (px + tw // 2, 17)], fill=label_bg)
        draw.text((px - tw // 2 + 3, 3), txt, fill=label_fg)

    for ly in range(step, logical_h, step):
        py = int(round(ly * sy))
        draw.line([(0, py), (img_w, py)], fill=grid_color, width=1)
        txt = str(ly)
        tw = max(24, len(txt) * 7 + 6)
        draw.rectangle([(2, py - 8), (2 + tw, py + 7)], fill=label_bg)
        draw.text((5, py - 7), txt, fill=label_fg)

    for lx in range(step, logical_w, step * 2):
        for ly in range(step, logical_h, step * 2):
            px = int(round(lx * sx))
            py = int(round(ly * sy))
            tag = f"{lx},{ly}"
            tw = len(tag) * 6 + 6
            draw.rectangle([(px + 3, py + 3), (px + 3 + tw, py + 17)], fill=(7, 11, 20, 150))
            draw.text((px + 6, py + 4), tag, fill=(147, 197, 253, 240))

    merged = Image.alpha_composite(img, overlay).convert("RGB")
    buf = io.BytesIO()
    merged.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def analyze_screen_with_vision(
    jpeg_bytes: bytes,
    logical_w: int,
    logical_h: int,
    question: str,
    api_key: str,
    ollama_url: str = "http://127.0.0.1:11434",
    timeout_s: float = 25.0,
    app_guide: str = "",
) -> dict[str, Any]:
    """Inspect a desktop screenshot (with labeled coordinate grid) via Gemini Vision or local Ollama."""
    try:
        annotated = draw_coordinate_grid_overlay(jpeg_bytes, logical_w, logical_h)
    except Exception:  # noqa: BLE001
        annotated = jpeg_bytes
    b64 = base64.b64encode(annotated).decode("ascii")
    user_q = str(question or "Describe the active window, visible buttons, menus, and layout.").strip()
    guide_section = ""
    if str(app_guide or "").strip():
        guide_section = f"\n\nKnown App Guide excerpt (use this to recognize panels & shortcuts):\n{app_guide.strip()[:1800]}\n"
    prompt = (
        f"You are controlling the user's live Linux desktop. "
        f"Logical screen resolution is {logical_w}x{logical_h} "
        f"(top-left is (0, 0), bottom-right is ({logical_w}, {logical_h})). "
        f"A labeled blue coordinate grid is drawn onto this image every 200 logical pixels — "
        f"read exact (x, y) center coordinates DIRECTLY from the grid labels for pinpoint clicks/drags."
        f"{guide_section}\n"
        f"Respond concisely and specifically:\n"
        f"1. **Window State:** What app/window is open and focused right now? (loading/splash vs ready workspace, or any modal/dialog blocking it).\n"
        f"2. **Clickable Controls:** List up to 12 visible buttons, tabs, menus, faders, or text inputs with exact label and logical (x, y) center coordinates read from the grid.\n"
        f"3. **Next Best Action:** Recommend the single best concrete next tool call (`desktop.click(x, y)`, `desktop.drag(x1, y1, x2, y2)`, `desktop.type(...)`, `desktop.press_keys(...)`, or `desktop.wait(...)`) to progress toward: {user_q}"
    )

    key = str(api_key or "").strip()
    last_err = ""
    if key.startswith(("AIza", "AQ.")):
        for model_name in VISION_MODELS:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={key}"
            )
            body = json.dumps(
                {
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt},
                                {"inlineData": {"mimeType": "image/jpeg", "data": b64}},
                            ]
                        }
                    ]
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                text = str(data["candidates"][0]["content"]["parts"][0].get("text") or "").strip()
                if text:
                    return {"ok": True, "analysis": text, "backend": f"gemini-vision:{model_name}"}
            except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
                last_err = f"{model_name}: {exc}"
                continue

    # Offline fallback: local Ollama vision model (qwen3-vl:2b-instruct)
    try:
        base = ollama_url.rstrip("/")
        if base.endswith("/v1"):
            base = base[:-3]
        body = json.dumps(
            {
                "model": os.environ.get("OLLAMA_VISION_MODEL", "qwen3-vl:2b-instruct"),
                "messages": [{"role": "user", "content": prompt, "images": [b64]}],
                "stream": False,
                "options": {"num_ctx": 4096},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{base}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = str((data.get("message") or {}).get("content") or "").strip()
        if text:
            return {"ok": True, "analysis": text, "backend": f"ollama-vision:{data.get('model', 'qwen3-vl:2b-instruct')}"}
    except Exception as exc:  # noqa: BLE001
        last_err = f"{last_err}; ollama-vision: {exc}".strip("; ")

    return {"ok": False, "error": last_err or "No vision model available."}


class WaylandPortalClient:
    """Async client managing `engine.desktop.portal_helper` over stdin/stdout."""

    def __init__(self, memory: Any | None = None) -> None:
        self._memory = memory
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._ready_ev: asyncio.Event = asyncio.Event()
        self._pending: dict[int, asyncio.Future[tuple[dict[str, Any], bytes]]] = {}
        self._next_id = 0
        self.monitor: dict[str, int] | None = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return bool(self._connected and self._proc is not None and self._proc.returncode is None and self.monitor)

    def _get_restore_token(self) -> str:
        if self._memory is not None and hasattr(self._memory, "get_state"):
            return str(self._memory.get_state("wayland_restore_token", "") or "")
        return ""

    def _save_restore_token(self, token: str) -> None:
        if token and self._memory is not None and hasattr(self._memory, "set_state"):
            self._memory.set_state("wayland_restore_token", token)

    async def _read_loop(self) -> None:
        assert self._proc and self._proc.stdout
        try:
            while True:
                raw_line = await self._proc.stdout.readline()
                if not raw_line:
                    break
                msg = json.loads(raw_line.decode("utf-8", errors="replace"))
                byte_len = int(msg.get("bytes") or 0)
                payload = b""
                if byte_len > 0:
                    payload = await self._proc.stdout.readexactly(byte_len)

                ev_name = msg.get("event")
                if ev_name == "ready":
                    self._ready_ev.set()
                    continue
                if ev_name == "token":
                    self._save_restore_token(str(msg.get("token") or ""))
                    continue
                if ev_name == "closed":
                    self._connected = False
                    self.monitor = None
                    continue

                req_id = msg.get("id")
                if req_id is not None and int(req_id) in self._pending:
                    fut = self._pending.pop(int(req_id))
                    if not fut.done():
                        fut.set_result((msg, payload))
        except Exception as exc:  # noqa: BLE001
            for fut in self._pending.values():
                if not fut.done():
                    fut.set_exception(exc)
            self._pending.clear()
        finally:
            self._connected = False
            self.monitor = None

    async def _send_cmd(self, payload: dict[str, Any], timeout_s: float = 20.0) -> tuple[dict[str, Any], bytes]:
        if not self._proc or not self._proc.stdin:
            raise RuntimeError("Wayland portal helper is not running.")
        self._next_id += 1
        req_id = self._next_id
        fut: asyncio.Future[tuple[dict[str, Any], bytes]] = asyncio.get_running_loop().create_future()
        self._pending[req_id] = fut
        line = json.dumps({"id": req_id, **payload}) + "\n"
        self._proc.stdin.write(line.encode("utf-8"))
        await self._proc.stdin.drain()
        msg, raw = await asyncio.wait_for(fut, timeout=timeout_s)
        if msg.get("error"):
            raise RuntimeError(str(msg["error"]))
        return msg, raw

    async def ensure_connected(self, timeout_s: float = 45.0) -> dict[str, Any]:
        st = check_wayland_portal_status()
        if not st.portal_available:
            return {"ok": False, "error": st.note}

        if self._connected and self._proc and self._proc.returncode is None and self.monitor:
            return {"ok": True, "monitor": self.monitor}

        if not self._proc or self._proc.returncode is not None:
            self._ready_ev = asyncio.Event()
            repo_src = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            env = {**os.environ, "PYTHONPATH": repo_src, "PYTHONUNBUFFERED": "1"}
            self._proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "engine.desktop.portal_helper",
                env=env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=64 * 1024 * 1024,
            )
            self._reader_task = asyncio.create_task(self._read_loop())
            await asyncio.wait_for(self._ready_ev.wait(), timeout=10.0)

        try:
            msg, _ = await self._send_cmd(
                {"op": "start", "token": self._get_restore_token() or None},
                timeout_s=timeout_s,
            )
            self.monitor = dict(msg["monitor"])
            self._connected = True
            return {"ok": True, "monitor": self.monitor}
        except Exception as exc:  # noqa: BLE001
            self._connected = False
            return {"ok": False, "error": str(exc)}

    async def capture_screen(self) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        try:
            hdr, raw = await self._send_cmd({"op": "frame"}, timeout_s=15.0)
            jpeg_bytes, data_url, _, _ = await asyncio.to_thread(
                bgra_to_jpeg_data_url,
                raw,
                int(hdr["width"]),
                int(hdr["height"]),
            )
            mon = self.monitor or {"x": 0, "y": 0, "width": int(hdr["width"]), "height": int(hdr["height"])}
            return {
                "ok": True,
                "jpeg_bytes": jpeg_bytes,
                "data_url": data_url,
                "width": int(mon["width"]),
                "height": int(mon["height"]),
                "origin_x": int(mon["x"]),
                "origin_y": int(mon["y"]),
            }
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def check_takeover(self) -> bool:
        if not self._connected:
            return False
        try:
            msg, _ = await self._send_cmd({"op": "pointer"}, timeout_s=5.0)
            return bool(msg.get("active", False))
        except Exception:  # noqa: BLE001
            return False

    async def click(self, x: int, y: int, button: str = "left", count: int = 1) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        if await self.check_takeover():
            return {"ok": False, "paused": True, "error": "Paused because you moved the mouse or pressed a key."}
        try:
            await self._send_cmd({"op": "move", "x": int(x), "y": int(y)}, timeout_s=10.0)
            await self._send_cmd(
                {"op": "click", "x": int(x), "y": int(y), "button": str(button or "left"), "count": int(count or 1)},
                timeout_s=10.0,
            )
            return {"ok": True, "x": int(x), "y": int(y), "button": button, "count": int(count or 1)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def type_text(self, text: str, submit: bool = False) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        if await self.check_takeover():
            return {"ok": False, "paused": True, "error": "Paused because you moved the mouse or pressed a key."}
        try:
            await self._send_cmd({"op": "type", "text": str(text or "")}, timeout_s=15.0)
            if submit:
                await self._send_cmd({"op": "press", "keys": [KEYSYM_MAP["enter"]]}, timeout_s=10.0)
            return {"ok": True, "typed": str(text or ""), "submitted": bool(submit)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def press_keys(self, keys: list[str]) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        if await self.check_takeover():
            return {"ok": False, "paused": True, "error": "Paused because you moved the mouse or pressed a key."}
        norm = normalize_keys(keys)
        if not norm:
            return {"ok": False, "error": "No valid keys provided."}
        try:
            await self._send_cmd({"op": "press", "keys": norm}, timeout_s=10.0)
            return {"ok": True, "keys": list(keys)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def scroll(self, steps: int = 3) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        if await self.check_takeover():
            return {"ok": False, "paused": True, "error": "Paused because you moved the mouse or pressed a key."}
        try:
            await self._send_cmd({"op": "scroll", "steps": int(steps)}, timeout_s=10.0)
            return {"ok": True, "steps": int(steps)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def drag(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        button: str = "left",
        steps: int = 10,
    ) -> dict[str, Any]:
        conn = await self.ensure_connected()
        if not conn.get("ok"):
            return conn
        if await self.check_takeover():
            return {"ok": False, "paused": True, "error": "Paused because you moved the mouse or pressed a key."}
        try:
            await self._send_cmd(
                {
                    "op": "drag",
                    "x1": int(x1),
                    "y1": int(y1),
                    "x2": int(x2),
                    "y2": int(y2),
                    "button": str(button or "left"),
                    "steps": int(steps or 10),
                },
                timeout_s=15.0,
            )
            return {
                "ok": True,
                "from": [int(x1), int(y1)],
                "to": [int(x2), int(y2)],
                "button": button,
            }
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}

    async def close(self) -> None:
        self._connected = False
        if self._proc is not None and self._proc.returncode is None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
                await asyncio.wait_for(self._proc.wait(), timeout=2.0)
            except Exception:  # noqa: BLE001
                try:
                    self._proc.terminate()
                except Exception:  # noqa: BLE001
                    pass
        if self._reader_task is not None and not self._reader_task.done():
            self._reader_task.cancel()
        self._proc = None
        self.monitor = None
