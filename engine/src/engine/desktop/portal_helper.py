"""Zero-root GNOME Wayland screen capture and input helper via xdg-desktop-portal.

Adapted from OpenSky's MIT-licensed `app/gnome-portal.py` for Openskill Agent.
Speaks JSON-lines over stdin/stdout (replies containing "bytes" are followed by
that many raw BGRA bytes). Requires no root, no uinput/ydotool, and no GNOME
Shell extension — GNOME displays a native consent prompt and top-bar indicator.
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
import time

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gio, GLib, Gst, GstVideo  # noqa: E402

PORTAL = "org.freedesktop.portal.Desktop"
PATH = "/org/freedesktop/portal/desktop"
REMOTE = "org.freedesktop.portal.RemoteDesktop"
CAST = "org.freedesktop.portal.ScreenCast"
IDLE = "org.gnome.Mutter.IdleMonitor"

KEYBOARD, POINTER = 1, 2
REQUIRED_DEVICES = KEYBOARD | POINTER
MONITOR = 1
CURSOR_METADATA = 4
POINTER_TIMEOUT = 0.45
KEEP_UNTIL_REVOKED = 2
BUTTONS = {"left": 0x110, "right": 0x111, "middle": 0x112}
CONTROL = {"\n": 0xFF0D, "\t": 0xFF09}
SHIFT, INSERT = 0xFFE1, 0xFF63
INPUT_SOURCES = "org.gnome.desktop.input-sources"
V = GLib.Variant


class _XkbNames(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_char_p)
        for name in ("rules", "model", "layout", "variant", "options")
    ]


def _layout_keys(layout: str, variant: str = "") -> dict[str, tuple[int, int]]:
    xkb = ctypes.CDLL("libxkbcommon.so.0")
    ptr, num = ctypes.c_void_p, ctypes.c_uint32
    for name, res, *args in (
        ("xkb_context_new", ptr, ctypes.c_int),
        ("xkb_context_unref", None, ptr),
        ("xkb_keymap_new_from_names", ptr, ptr, ptr, ctypes.c_int),
        ("xkb_keymap_unref", None, ptr),
        ("xkb_keymap_min_keycode", num, ptr),
        ("xkb_keymap_max_keycode", num, ptr),
        (
            "xkb_keymap_key_get_syms_by_level",
            ctypes.c_int,
            ptr,
            num,
            num,
            num,
            ctypes.POINTER(ctypes.POINTER(num)),
        ),
        ("xkb_keysym_to_utf32", num, num),
    ):
        fn = getattr(xkb, name)
        fn.restype, fn.argtypes = res, args
    ctx = xkb.xkb_context_new(0)
    names = _XkbNames(None, None, layout.encode(), variant.encode(), None)
    keymap = xkb.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
    found: dict[str, tuple[int, int]] = {}
    if keymap:
        first = xkb.xkb_keymap_min_keycode(keymap)
        last = xkb.xkb_keymap_max_keycode(keymap)
        syms = ctypes.POINTER(num)()
        for level in (0, 1):
            for code in range(first, last + 1):
                count = xkb.xkb_keymap_key_get_syms_by_level(
                    keymap, code, 0, level, ctypes.byref(syms)
                )
                if count == 1:
                    ch = xkb.xkb_keysym_to_utf32(syms[0])
                    if ch >= 0x20 and not (0xFF80 <= syms[0] <= 0xFFBD):
                        found.setdefault(chr(ch), (syms[0], code - 8))
        xkb.xkb_keymap_unref(keymap)
    xkb.xkb_context_unref(ctx)
    return found


class Keyboard:
    def __init__(self) -> None:
        source = Gio.SettingsSchemaSource.get_default()
        schema = source.lookup(INPUT_SOURCES, True) if source else None
        self.settings = None
        if schema and schema.has_key("sources") and schema.has_key("mru-sources"):
            self.settings = Gio.Settings.new(INPUT_SOURCES)
        self.layouts: dict[str, dict[str, tuple[int, int]]] = {}

    def layout(self, name: str) -> dict[str, tuple[int, int]]:
        if name not in self.layouts:
            parts = name.split("+", 1)
            self.layouts[name] = _layout_keys(parts[0], parts[1] if len(parts) > 1 else "")
        return self.layouts[name]

    def active(self) -> dict[str, tuple[int, int]]:
        """Return active XKB layout keys, safely falling back to 'us' on Kali GNOME."""
        if self.settings is not None:
            try:
                recent = self.settings.get_value("mru-sources").unpack()
                available = self.settings.get_value("sources").unpack()
                chosen = None
                if len(available) == 1:
                    chosen = available[0]
                elif recent and recent[0] in available:
                    chosen = recent[0]
                if chosen:
                    kind, name = chosen
                    if kind == "xkb" and all(p.strip() for p in name.split("+")):
                        keys = self.layout(name)
                        if keys:
                            return keys
            except Exception:  # noqa: BLE001
                pass
        return self.layout("us")

    def text(self, value: str) -> list[int] | None:
        keys = self.active()
        codes: list[int] = []
        for ch in value:
            if ch in CONTROL:
                codes.append(CONTROL[ch])
            elif ch in keys:
                codes.append(keys[ch][0])
            elif ord(ch) < 0x20 or ord(ch) == 0x7F:
                continue
            else:
                # Fallback to US keysym for ASCII printable chars if missing
                us_keys = self.layout("us")
                if ch in us_keys:
                    codes.append(us_keys[ch][0])
                else:
                    return None
        return codes

    def shortcut(self, ch: str) -> tuple[int, bool]:
        keys = self.active()
        low = ch.lower()
        if low in keys:
            return keys[low][0], False
        us = self.layout("us")
        if low in us:
            return us[low][1], True
        return ord(low), False


class Activity:
    """Distinguish user input from agent-sent input via Mutter IdleMonitor."""

    MARGIN = 0.03
    WAIT = 0.09
    RECENT = 0.5

    def __init__(self) -> None:
        self.sent = self.quiet = self.moved = 0.0
        self.touched = -1.0
        self.pending: float | None = None

    def settle(self, now: float, seconds: float) -> None:
        self.quiet = now + seconds
        self.pending = None
        self.touched = -1.0

    def pointer(self, now: float) -> None:
        self.moved = now

    def update(self, now: float, idle: float) -> None:
        latest = now - idle
        if latest > self.sent + self.MARGIN and latest > self.quiet:
            if self.pending is None and latest > self.touched + self.MARGIN:
                self.pending = latest
        if self.pending is not None and now - self.pending >= self.WAIT:
            if self.moved < self.pending - self.WAIT:
                self.touched = max(self.pending, latest)
            self.pending = None

    def active(self, now: float) -> bool:
        return self.touched > 0 and now - self.touched < self.RECENT


def _can_share(results: dict) -> bool:
    devices = results.get("devices", 0)
    if not isinstance(devices, int) or (devices & REQUIRED_DEVICES) != REQUIRED_DEVICES:
        return False
    try:
        ((node, monitor),) = results["streams"]
        width, height = monitor["size"]
        x, y = monitor.get("position", (0, 0))
    except (KeyError, TypeError, ValueError):
        return False
    return (
        all(type(n) is int for n in (node, x, y, width, height))
        and width > 0
        and height > 0
    )


def _describe(error: Exception) -> str:
    if isinstance(error, GLib.Error):
        Gio.DBusError.strip_remote_error(error)
        return error.message
    return str(error)


class Desktop:
    def __init__(self, loop: GLib.MainLoop, emit) -> None:  # noqa: ANN001
        self.loop = loop
        self.emit = emit
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.activity = Activity()
        self.keyboard = Keyboard()
        self.session = self.pipeline = self.sample = None
        self.cursor = self.target = self.pending_move = None
        self.observed = self.requested = 0.0
        self.count = 0
        self.waiting = None
        self.stopping = False
        self.scaled = False
        self.positioned = False
        self.origin = (0, 0)
        self.size = (0, 0)
        self.node = 0

    def call(self, interface: str, method: str, args, fds: bool = False):  # noqa: ANN001
        if fds:
            return self.bus.call_with_unix_fd_list_sync(
                PORTAL, PATH, interface, method, args, None, 0, 5000, None, None
            )
        return self.bus.call_sync(PORTAL, PATH, interface, method, args, None, 0, 5000, None)

    def request(self, interface: str, method: str, signature: str, args, options, done, fail) -> None:  # noqa: ANN001
        self.count += 1
        token = f"openskill{os.getpid()}_{self.count}"
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        path = f"{PATH}/request/{sender}/{token}"

        def response(_bus, _sender, _path, _interface, _signal, params) -> None:
            self.bus.signal_unsubscribe(subscription)
            self.waiting = None
            code, results = params.unpack()
            if method == "Start" and code == 0:
                if not _can_share(results):
                    self.emit({"event": "incomplete"})
                elif results.get("restore_token"):
                    self.emit({"event": "token", "token": results["restore_token"]})
            if self.stopping:
                self.session = results.get("session_handle", self.session)
                self.finish()
            elif code == 0:
                try:
                    done(results)
                except Exception as error:  # noqa: BLE001
                    fail(_describe(error))
            elif code == 1:
                fail("Screen sharing was declined. Please turn on 'Allow Remote Interaction' and click Share.")
            else:
                fail("GNOME closed the sharing request. Try again.")

        subscription = self.bus.signal_subscribe(
            PORTAL,
            "org.freedesktop.portal.Request",
            "Response",
            path,
            None,
            0,
            response,
        )
        opts = dict(options, handle_token=V("s", token))
        try:
            self.call(interface, method, V(signature, (*args, opts)))
            self.waiting = path
        except GLib.Error:
            self.bus.signal_unsubscribe(subscription)
            raise

    def stop(self) -> None:
        if self.stopping:
            return
        self.stopping = True
        if self.waiting:
            GLib.timeout_add(400, self.finish)
        else:
            self.finish()

    def finish(self) -> bool:
        for path, kind in ((self.waiting, "Request"), (self.session, "Session")):
            if path:
                try:
                    self.bus.call_sync(
                        PORTAL,
                        path,
                        f"org.freedesktop.portal.{kind}",
                        "Close",
                        None,
                        None,
                        0,
                        1000,
                        None,
                    )
                except GLib.Error:
                    pass
        self.waiting = self.session = None
        self.loop.quit()
        return False

    def start(self, restore: str | None, done, fail) -> None:  # noqa: ANN001
        def created(results: dict) -> None:
            self.session = results["session_handle"]
            self.bus.signal_subscribe(
                PORTAL,
                "org.freedesktop.portal.Session",
                "Closed",
                self.session,
                None,
                0,
                lambda *_: self.closed(),
            )
            options = {
                "types": V("u", REQUIRED_DEVICES),
                "persist_mode": V("u", KEEP_UNTIL_REVOKED),
            }
            if restore:
                options["restore_token"] = V("s", restore)
            self.request(REMOTE, "SelectDevices", "(oa{sv})", (self.session,), options, devices, fail)

        def devices(_results: dict) -> None:
            self.request(
                CAST,
                "SelectSources",
                "(oa{sv})",
                (self.session,),
                {
                    "types": V("u", MONITOR),
                    "multiple": V("b", False),
                    "cursor_mode": V("u", CURSOR_METADATA),
                },
                sources,
                fail,
            )

        def sources(_results: dict) -> None:
            self.request(REMOTE, "Start", "(osa{sv})", (self.session, ""), {}, started, fail)

        def started(results: dict) -> None:
            if not _can_share(results):
                raise RuntimeError(
                    "Turn on 'Allow Remote Interaction' and choose a display when GNOME asks."
                )
            self.node, properties = results["streams"][0]
            self.positioned = "position" in properties
            self.origin = properties.get("position", (0, 0))
            self.size = properties["size"]
            self.play()
            self.first_frame(time.monotonic() + 6.0, lambda: done({"monitor": self.monitor()}), fail)
            GLib.timeout_add(50, self.poll)

        self.request(
            REMOTE,
            "CreateSession",
            "(a{sv})",
            (),
            {"session_handle_token": V("s", f"openskill{os.getpid()}")},
            created,
            fail,
        )

    def monitor(self) -> dict:
        return {
            "positioned": self.positioned,
            "x": int(self.origin[0]),
            "y": int(self.origin[1]),
            "width": int(self.size[0]),
            "height": int(self.size[1]),
        }

    def play(self) -> None:
        reply, fds = self.call(CAST, "OpenPipeWireRemote", V("(oa{sv})", (self.session, {})), fds=True)
        fd = fds.get(reply.unpack()[0])
        self.pipeline = Gst.parse_launch(
            f"pipewiresrc fd={fd} path={self.node} always-copy=true ! "
            "video/x-raw,format=(string){BGRx,BGRA},max-framerate=30/1 ! "
            "appsink name=screen max-buffers=1 drop=true sync=false emit-signals=true"
        )
        sink = self.pipeline.get_by_name("screen")
        sink.connect("new-sample", self.received)
        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message::error", lambda *_: self.closed())
        self.pipeline.set_state(Gst.State.PLAYING)

    def received(self, sink) -> Gst.FlowReturn:  # noqa: ANN001
        sample = sink.emit("pull-sample")
        GLib.idle_add(self.update, sample, time.monotonic())
        return Gst.FlowReturn.OK

    def update(self, sample, received: float) -> bool:  # noqa: ANN001
        if received < self.observed:
            return False
        data = sample.get_buffer()
        if data.get_size():
            self.sample = sample
        caps = sample.get_caps().get_structure(0)
        width, height = caps.get_value("width"), caps.get_value("height")
        self.scaled = (width, height) != tuple(self.size)
        self.observed = received
        meta = GstVideo.buffer_get_video_region_of_interest_meta_id(data, 0)
        if not meta or not (0 <= meta.x < width and 0 <= meta.y < height):
            self.cursor = None
            return False
        point = (
            self.origin[0] + meta.x * self.size[0] / width,
            self.origin[1] + meta.y * self.size[1] / height,
        )
        if point != self.cursor:
            ours = self.target and all(abs(a - b) <= 3 for a, b in zip(point, self.target))
            if not ours:
                self.activity.pointer(time.monotonic())
            self.cursor = point
        return False

    def first_frame(self, deadline: float, done, fail) -> None:  # noqa: ANN001
        def ready() -> bool:
            if self.stopping:
                return False
            if self.sample:
                done()
                return False
            if time.monotonic() > deadline:
                fail("GNOME didn't send a screen image. Try again.")
                return False
            return True

        GLib.timeout_add(15, ready)

    def idle(self) -> float:
        try:
            reply = self.bus.call_sync(
                IDLE,
                "/org/gnome/Mutter/IdleMonitor/Core",
                IDLE,
                "GetIdletime",
                None,
                None,
                0,
                1000,
                None,
            )
            return reply.unpack()[0] / 1000.0
        except GLib.Error:
            return 10.0

    def poll(self) -> bool:
        self.activity.update(time.monotonic(), self.idle())
        return True

    def closed(self) -> None:
        if not self.stopping:
            self.emit({"event": "closed"})
            self.session = None
            self.stop()

    def notify(self, method: str, signature: str, *args) -> None:
        self.call(REMOTE, method, V(signature, (self.session, {}, *args)))
        self.activity.sent = time.monotonic()

    def frame(self, _message: dict) -> tuple[dict, bytes]:
        caps = self.sample.get_caps().get_structure(0)
        width, height = caps.get_value("width"), caps.get_value("height")
        data = self.sample.get_buffer()
        payload = data.extract_dup(0, data.get_size())
        if len(payload) < width * height * 4 or len(payload) % height:
            raise RuntimeError("Invalid GNOME screen frame.")
        stride = len(payload) // height
        if stride != width * 4:
            payload = b"".join(payload[y * stride : y * stride + width * 4] for y in range(height))
        return {"width": width, "height": height, "format": "BGRA"}, payload

    def pointer(self, _message: dict) -> dict:
        now = time.monotonic()
        point = self.cursor or self.origin
        return {"x": round(point[0]), "y": round(point[1]), "active": self.activity.active(now)}

    def settle(self, message: dict) -> None:
        self.activity.settle(time.monotonic(), 0.0 if message.get("reviewed") else 0.3)
        self.pending_move = None

    def _inside(self, target: tuple[int, int]) -> bool:
        return all(start <= val < start + sz for val, start, sz in zip(target, self.origin, self.size))

    def move(self, target: tuple[int, int]) -> None:
        x, y = target
        if self.scaled and self.cursor is not None:
            self.notify("NotifyPointerMotion", "(oa{sv}dd)", float(x - self.cursor[0]), float(y - self.cursor[1]))
        else:
            self.notify(
                "NotifyPointerMotionAbsolute",
                "(oa{sv}udd)",
                self.node,
                float(x - self.origin[0]),
                float(y - self.origin[1]),
            )
        self.target = target
        self.requested = time.monotonic()

    def after_move(self, message: dict, done, fail) -> None:  # noqa: ANN001
        if self.stopping:
            return
        target = (int(message["x"]), int(message["y"]))
        if not self._inside(target):
            fail(f"Target ({target[0]}, {target[1]}) is outside the shared monitor.")
            return
        self.move(target)
        deadline = self.requested + POINTER_TIMEOUT

        def check() -> bool:
            if self.stopping:
                return False
            if self.cursor is not None and all(abs(a - b) <= 4 for a, b in zip(self.cursor, target)):
                done()
                return False
            if time.monotonic() >= deadline:
                # Some static screens don't emit a fresh frame immediately; still allow completion cleanly
                done()
                return False
            return True

        GLib.timeout_add(12, check)

    def click(self, message: dict) -> None:
        target = (int(message["x"]), int(message["y"]))
        if self._inside(target):
            self.move(target)
        button = BUTTONS.get(str(message.get("button") or "left"), BUTTONS["left"])
        count = max(1, min(int(message.get("count") or 1), 3))
        for _ in range(count):
            for state in (1, 0):
                self.notify("NotifyPointerButton", "(oa{sv}iu)", button, state)

    def drag(self, message: dict) -> None:
        x1, y1 = int(message["x1"]), int(message["y1"])
        x2, y2 = int(message["x2"]), int(message["y2"])
        button = BUTTONS.get(str(message.get("button") or "left"), BUTTONS["left"])
        steps = max(4, min(int(message.get("steps") or 10), 30))
        if self._inside((x1, y1)):
            self.move((x1, y1))
            time.sleep(0.03)
        self.notify("NotifyPointerButton", "(oa{sv}iu)", button, 1)
        try:
            for i in range(1, steps + 1):
                t = i / float(steps)
                cx = round(x1 + (x2 - x1) * t)
                cy = round(y1 + (y2 - y1) * t)
                if self._inside((cx, cy)):
                    self.move((cx, cy))
                time.sleep(0.015)
        finally:
            self.notify("NotifyPointerButton", "(oa{sv}iu)", button, 0)

    def scroll(self, message: dict) -> None:
        self.notify("NotifyPointerAxisDiscrete", "(oa{sv}ui)", 0, int(message.get("steps") or 3))

    def key(self, code: int, state: int, position: bool = False) -> None:
        method = "NotifyKeyboardKeycode" if position else "NotifyKeyboardKeysym"
        self.notify(method, "(oa{sv}iu)", int(code), int(state))

    def press(self, message: dict) -> None:
        keys = [
            self.keyboard.shortcut(k) if isinstance(k, str) else (int(k), False)
            for k in (message.get("keys") or [])
        ]
        held: list[tuple[int, bool]] = []
        try:
            for code, pos in keys:
                self.key(code, 1, pos)
                held.insert(0, (code, pos))
        finally:
            for code, pos in held:
                self.key(code, 0, pos)

    def type(self, message: dict) -> None:
        codes = self.keyboard.text(str(message.get("text") or ""))
        if codes is None:
            raise ValueError("Active keyboard layout cannot type all characters in this text.")
        for code in codes:
            self.key(code, 1)
            self.key(code, 0)

    def paste(self, _message: dict) -> None:
        self.press({"keys": [SHIFT, INSERT]})


COMMANDS = ("frame", "pointer", "settle", "move", "click", "drag", "scroll", "press", "type", "paste")


def main() -> None:
    Gst.init(None)
    loop = GLib.MainLoop()
    out = sys.stdout.buffer

    def emit(message: dict, payload: bytes = b"") -> None:
        if payload:
            message["bytes"] = len(payload)
        out.write(json.dumps(message).encode("utf-8") + b"\n")
        if payload:
            out.write(payload)
        out.flush()

    desktop = Desktop(loop, emit)

    def handle(message: dict) -> None:
        req_id = message.get("id")
        op = message.get("op")
        if desktop.stopping:
            return

        def fail(text: str) -> None:
            emit({"id": req_id, "error": text})

        try:
            if op == "start":
                desktop.start(
                    message.get("token"),
                    lambda res: emit({"id": req_id, **res}),
                    fail,
                )
                return
            if op not in COMMANDS or not desktop.sample:
                raise RuntimeError("Screen sharing has not started.")
            if op == "move":
                desktop.after_move(message, lambda: emit({"id": req_id}), fail)
                return
            if op == "frame":
                hdr, raw = desktop.frame(message)
                emit({"id": req_id, **hdr}, raw)
                return
            result = getattr(desktop, op)(message)
            emit({"id": req_id, **(result or {})})
        except Exception as err:  # noqa: BLE001
            fail(_describe(err))

    pending = bytearray()

    def on_stdin(fd: int, _cond) -> bool:
        data = os.read(fd, 65536)
        if not data:
            desktop.stop()
            return False
        pending.extend(data)
        while b"\n" in pending:
            line, _, rest = bytes(pending).partition(b"\n")
            pending[:] = rest
            if line.strip():
                handle(json.loads(line))
        return True

    GLib.io_add_watch(0, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP, on_stdin)
    emit({"event": "ready"})
    loop.run()
    if desktop.pipeline:
        desktop.pipeline.set_state(Gst.State.NULL)


if __name__ == "__main__":
    main()
