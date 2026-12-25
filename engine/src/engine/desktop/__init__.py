"""Cross-platform desktop hands (Browser via Playwright + OS adapters)."""

from .base import DesktopCapabilities, TakeoverGuard, detect_capabilities

__all__ = ["DesktopCapabilities", "TakeoverGuard", "detect_capabilities"]
