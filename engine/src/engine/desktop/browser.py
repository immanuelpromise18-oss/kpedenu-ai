"""Playwright browser hands (works reliably across Windows, macOS, Linux X11 & Wayland)."""

from __future__ import annotations

from typing import Any


class BrowserHands:
    """Lazy Playwright wrapper so the engine stays zero-dependency until browser tools are invoked."""

    async def fetch_page_text(self, url: str, timeout_ms: int = 20000) -> dict[str, Any]:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return {
                "ok": False,
                "error": "Playwright is not installed. Run: pip install playwright && playwright install chromium",
            }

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
