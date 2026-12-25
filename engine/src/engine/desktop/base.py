"""Cross-platform desktop session detection and OpenSky-inspired TakeoverGuard."""

from __future__ import annotations

import math
import os
import platform
import shutil
from dataclasses import dataclass


@dataclass
class DesktopCapabilities:
    os_name: str
    session_type: str
    browser_playwright: bool
    wayland_portal_ready: bool
    x11_tools_ready: bool
    recommended_mode: str


def detect_capabilities() -> DesktopCapabilities:
    sys_name = platform.system().lower()
    if sys_name == "linux":
        session = os.environ.get("XDG_SESSION_TYPE", "").lower() or ("wayland" if os.environ.get("WAYLAND_DISPLAY") else "x11")
    elif sys_name == "darwin":
        session = "quartz"
    elif sys_name == "windows":
        session = "win32"
    else:
        session = "unknown"

    try:
        import playwright  # noqa: F401
        has_playwright = True
    except ImportError:
        has_playwright = False

    has_gi = False
    if sys_name == "linux":
        try:
            import gi  # noqa: F401
            has_gi = True
        except ImportError:
            has_gi = False

    has_x11 = bool(shutil.which("xdotool"))

    if has_playwright:
        rec = "Playwright browser hands + OS portal/a11y fallback"
    elif session == "wayland" and has_gi:
        rec = "GNOME xdg-desktop-portal (zero-root Wayland)"
    elif session == "x11" and has_x11:
        rec = "X11 xdotool + AT-SPI"
    else:
        rec = "Install Playwright for universal browser hands; use xdg-desktop-portal on GNOME Wayland"

    return DesktopCapabilities(
        os_name=sys_name,
        session_type=session,
        browser_playwright=has_playwright,
        wayland_portal_ready=(session == "wayland" and has_gi),
        x11_tools_ready=(session == "x11" and has_x11),
        recommended_mode=rec,
    )


class TakeoverGuard:
    """OpenSky-inspired pointer takeover detection: user movement always pauses the agent."""

    def __init__(self, tolerance_px: float = 8.0) -> None:
        self.tolerance_px = tolerance_px
        self._expected: tuple[float, float] | None = None

    def set_expected(self, x: float, y: float) -> None:
        self._expected = (x, y)

    def user_took_over(self, current_x: float, current_y: float) -> bool:
        if self._expected is None:
            return False
        dist = math.hypot(current_x - self._expected[0], current_y - self._expected[1])
        return dist > self.tolerance_px

    @staticmethod
    def validate_batch(actions: list[dict[str, object]], max_batch: int = 10) -> tuple[bool, str]:
        if not actions:
            return False, "Empty action batch"
        if len(actions) > max_batch:
            return False, f"Batch exceeds limit ({len(actions)} > {max_batch})"
        allowed_kinds = {"click", "double_click", "type", "key", "scroll", "wait", "screenshot"}
        for idx, act in enumerate(actions):
            kind = str(act.get("action") or "")
            if kind not in allowed_kinds:
                return False, f"Invalid action at index {idx}: {kind}"
        return True, "ok"
