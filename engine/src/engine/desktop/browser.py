"""Playwright browser hands (works reliably across Windows, macOS, Linux X11 & Wayland)."""

from __future__ import annotations

import asyncio
from typing import Any

from engine.tools.research_tools import fetch_web_page


class BrowserHands:
    """Lazy Playwright wrapper with automatic stdlib HTTP fallback when Playwright is unavailable."""

    async def fetch_page_text(self, url: str, timeout_ms: int = 20000) -> dict[str, Any]:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return await asyncio.to_thread(fetch_web_page, url, max(5.0, timeout_ms / 1000.0))

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                try:
                    page = await browser.new_page()
                    await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                    title = await page.title()
                    text = await page.inner_text("body")
                    return {"ok": True, "url": page.url, "title": title, "text": text[:12000]}
                finally:
                    await browser.close()
        except Exception:  # noqa: BLE001
            return await asyncio.to_thread(fetch_web_page, url, max(5.0, timeout_ms / 1000.0))
