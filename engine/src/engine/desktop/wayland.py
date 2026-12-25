"""Zero-root GNOME Wayland desktop adapter via xdg-desktop-portal (inspired by OpenSky)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any


PORTAL_BUS = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
REMOTE_DESKTOP_IFACE = "org.freedesktop.portal.RemoteDesktop"
SCREENCAST_IFACE = "org.freedesktop.portal.ScreenCast"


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
    """Stub-safe wrapper around xdg-desktop-portal RemoteDesktop/ScreenCast."""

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
