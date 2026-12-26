"""Dedicated isolated 'Agent Computer' using headless Chromium (CDP pipe) + workspace terminal.

Drives Chromium directly via its official `--remote-debugging-pipe` Chrome DevTools
Protocol transport (FD 3/4, null-terminated JSON) with zero external driver dependencies.
Streams live 1280x720 JPEG frames, cursor position, URL bar, action captions, and
terminal output into the Openskill Agent Watch-Mode Split Screen without ever touching
or stealing the user's personal mouse or keyboard.
"""

from __future__ import annotations

import asyncio
import csv
import html
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from engine.protocol import Event

EventSink = Callable[[Event], Awaitable[None]]

VIEWPORT_W = 1280
VIEWPORT_H = 720


def _find_chromium_executable() -> str | None:
    for name in ("chromium", "google-chrome", "chromium-browser", "google-chrome-stable"):
        found = shutil.which(name)
        if found:
            return found
    return None


class CDPPipeBrowser:
    """Minimal, zero-dependency async-friendly Chromium CDP pipe client."""

    def __init__(self, profile_dir: Path, exec_path: str) -> None:
        self.profile_dir = profile_dir
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self.exec_path = exec_path
        self._proc: subprocess.Popen[bytes] | None = None
        self._to_browser_fd: int | None = None
        self._from_browser_fd: int | None = None
        self._buf = bytearray()
        self._next_id = 0
        self._lock = threading.Lock()
        self._session_id: str | None = None

    def start(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return

        to_r, to_w = os.pipe()
        from_r, from_w = os.pipe()

        def _setup_fds() -> None:
            r_fd, w_fd = to_r, from_w
            if r_fd == 4:
                r_fd = os.dup(r_fd)
            if w_fd == 3:
                w_fd = os.dup(w_fd)
            if r_fd != 3:
                os.dup2(r_fd, 3)
            if w_fd != 4:
                os.dup2(w_fd, 4)
            os.set_inheritable(3, True)
            os.set_inheritable(4, True)
            os.closerange(5, 1024)

        env = {
            **os.environ,
            "XDG_CONFIG_HOME": str(self.profile_dir),
            "XDG_CACHE_HOME": str(self.profile_dir),
        }
        cmd = [
            self.exec_path,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--disable-crash-reporter",
            f"--window-size={VIEWPORT_W},{VIEWPORT_H}",
            f"--user-data-dir={self.profile_dir}",
            "--remote-debugging-pipe",
            "about:blank",
        ]
        try:
            # close_fds=False because Python closes non-pass_fds AFTER preexec_fn;
            # _setup_fds keeps only FDs 0,1,2,3,4 open for Chromium's --remote-debugging-pipe.
            self._proc = subprocess.Popen(
                cmd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=False,
                preexec_fn=_setup_fds,
                start_new_session=True,
            )
        finally:
            for fd in (to_r, from_w):
                try:
                    os.close(fd)
                except OSError:
                    pass

        self._to_browser_fd = to_w
        self._from_browser_fd = from_r
        self._buf.clear()

        # Attach to first page target or create one
        targets_res = self._send_sync("Target.getTargets", timeout_s=15.0)
        targets = targets_res.get("targetInfos") or []
        page_target = next((t for t in targets if t.get("type") == "page"), None)
        if page_target:
            target_id = str(page_target["targetId"])
        else:
            created = self._send_sync("Target.createTarget", {"url": "about:blank"}, timeout_s=15.0)
            target_id = str(created["targetId"])

        attached = self._send_sync(
            "Target.attachToTarget",
            {"targetId": target_id, "flatten": True},
            timeout_s=15.0,
        )
        self._session_id = str(attached["sessionId"])
        self._send_sync("Page.enable", session_id=self._session_id, timeout_s=10.0)
        self._send_sync(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": VIEWPORT_W,
                "height": VIEWPORT_H,
                "deviceScaleFactor": 1,
                "mobile": False,
            },
            session_id=self._session_id,
            timeout_s=10.0,
        )

    def _read_frame_sync(self, deadline: float) -> dict[str, Any]:
        if self._from_browser_fd is None:
            raise RuntimeError("CDP pipe closed.")
        while True:
            nul_idx = self._buf.find(b"\x00")
            if nul_idx != -1:
                raw = bytes(self._buf[:nul_idx])
                del self._buf[: nul_idx + 1]
                if raw:
                    return json.loads(raw.decode("utf-8", errors="replace"))
                continue
            if time.monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for Chromium CDP response.")
            chunk = os.read(self._from_browser_fd, 65536)
            if not chunk:
                raise RuntimeError("Chromium closed the CDP pipe unexpectedly.")
            self._buf.extend(chunk)

    def _send_sync(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        session_id: str | None = None,
        timeout_s: float = 20.0,
    ) -> dict[str, Any]:
        with self._lock:
            if self._to_browser_fd is None:
                raise RuntimeError("CDP pipe is not open.")
            self._next_id += 1
            req_id = self._next_id
            payload: dict[str, Any] = {"id": req_id, "method": method}
            if params is not None:
                payload["params"] = params
            if session_id is not None:
                payload["sessionId"] = session_id

            data = json.dumps(payload).encode("utf-8") + b"\x00"
            view = memoryview(data)
            written = 0
            while written < len(data):
                written += os.write(self._to_browser_fd, view[written:])

            deadline = time.monotonic() + timeout_s
            while True:
                msg = self._read_frame_sync(deadline)
                if msg.get("id") == req_id:
                    if "error" in msg:
                        raise RuntimeError(f"CDP error ({method}): {msg['error']}")
                    return dict(msg.get("result") or {})

    async def send(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        timeout_s: float = 20.0,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            self._send_sync, method, params, self._session_id, timeout_s
        )

    def close(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3.0)
            except Exception:  # noqa: BLE001
                try:
                    self._proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        self._proc = None
        for attr in ("_to_browser_fd", "_from_browser_fd"):
            fd = getattr(self, attr)
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
                setattr(self, attr, None)
        self._session_id = None


class AgentComputer:
    def __init__(self, repo_root: Path, emit: EventSink | None = None) -> None:
        self.repo_root = repo_root.resolve()
        self.workspace_dir = self.repo_root / ".agent_computer" / "workspace"
        self.profile_dir = self.repo_root / ".agent_computer" / "profile"
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._emit = emit
        self._cdp: CDPPipeBrowser | None = None

    async def ensure_browser(self) -> CDPPipeBrowser:
        if self._cdp is not None and self._cdp._proc is not None and self._cdp._proc.poll() is None:
            return self._cdp
        exec_path = _find_chromium_executable()
        if not exec_path:
            raise RuntimeError("No Chromium/Chrome executable found for Agent Computer.")
        self._cdp = CDPPipeBrowser(self.profile_dir, exec_path)
        await asyncio.to_thread(self._cdp.start)
        return self._cdp

    async def _eval_js(self, expression: str) -> Any:
        cdp = await self.ensure_browser()
        res = await cdp.send("Runtime.evaluate", {"expression": expression, "returnByValue": True})
        return res.get("result", {}).get("value")

    async def _page_summary(self, limit: int = 3000) -> dict[str, str]:
        expr = (
            "JSON.stringify({"
            "url: location.href, "
            "title: document.title || '', "
            f"text: ((document.body && document.body.innerText) || '').slice(0, {int(limit)})"
            "})"
        )
        raw = await self._eval_js(expr)
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
                return {
                    "url": str(parsed.get("url") or ""),
                    "title": str(parsed.get("title") or ""),
                    "text_preview": str(parsed.get("text") or ""),
                }
            except json.JSONDecodeError:
                pass
        return {"url": "", "title": "", "text_preview": ""}

    async def _emit_frame(
        self,
        action: str,
        cursor: tuple[int, int] | None = None,
        url_override: str | None = None,
    ) -> str:
        cdp = await self.ensure_browser()
        res = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 70})
        b64 = str(res.get("data") or "")
        data_url = f"data:image/jpeg;base64,{b64}" if b64 else ""
        if self._emit is not None and data_url:
            summary = await self._page_summary(limit=100)
            shown_url = summary["url"]
            if url_override is not None:
                shown_url = url_override
            elif shown_url.startswith("chrome-error://"):
                shown_url = ""
            payload: dict[str, Any] = {
                "image": data_url,
                "url": shown_url,
                "title": summary["title"],
                "action": action,
                "cursor": {"x": int(cursor[0]), "y": int(cursor[1])} if cursor else None,
                "width": VIEWPORT_W,
                "height": VIEWPORT_H,
            }
            await self._emit(Event("computer.frame", "", payload))
        return data_url

    async def open_url(self, url: str) -> dict[str, Any]:
        target = url.strip()
        if not target.startswith(("http://", "https://", "file://", "data:", "about:")):
            local_path = Path(target).expanduser()
            if local_path.is_file():
                target = local_path.resolve().as_uri()
            else:
                target = "https://" + target
        cdp = await self.ensure_browser()
        nav_res = await cdp.send("Page.navigate", {"url": target}, timeout_s=25.0)
        await asyncio.sleep(0.8)
        summary = await self._page_summary(limit=4000)
        err_text = str(nav_res.get("errorText") or "")
        is_chrome_err = summary["url"].startswith("chrome-error://")
        if err_text or is_chrome_err:
            reason = err_text or "connection failed"
            await self._emit_frame(f"Could not load page ({reason})", url_override=target)
            return {
                "ok": False,
                "error": err_text or "Page failed to load",
                "requested_url": target,
                **summary,
            }
        await self._emit_frame(f"Opened {target[:80]}")
        return {"ok": True, **summary}

    async def preview_file(
        self,
        file_path: str,
        title: str = "",
        extra_roots: list[Path] | None = None,
    ) -> dict[str, Any]:
        raw = str(file_path or "").strip()
        if not raw:
            return {"ok": False, "error": "File path is required."}
        candidate = Path(raw).expanduser()
        resolved: Path | None = None
        if candidate.is_absolute():
            if candidate.is_file():
                resolved = candidate.resolve()
        else:
            roots: list[Path] = []
            if extra_roots:
                roots.extend(extra_roots)
            roots.extend([self.workspace_dir, self.repo_root])
            for root in roots:
                p = (root / candidate).resolve()
                if p.is_file():
                    resolved = p
                    break
        if resolved is None:
            return {"ok": False, "error": f"File not found: {raw}"}

        suffix = resolved.suffix.lower()
        if suffix in (".html", ".htm"):
            return await self.open_url(resolved.as_uri())

        heading = html.escape(title.strip() or resolved.name)
        style = (
            "body{margin:0;padding:20px;background:#070b14;color:#e2e8f0;"
            "font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;}"
            "h1{margin:0 0 6px;font-size:18px;color:#f8fafc;}"
            ".meta{font-size:12px;color:#94a3b8;margin-bottom:14px;}"
            "table{width:100%;border-collapse:collapse;background:#0f1629;font-size:13px;}"
            "th,td{border:1px solid #24304a;padding:8px 10px;text-align:left;vertical-align:top;}"
            "th{background:#17213a;color:#93c5fd;font-weight:600;position:sticky;top:0;}"
            "tr:nth-child(even) td{background:#0b1222;}"
            "pre{background:#0f1629;border:1px solid #24304a;border-radius:8px;"
            "padding:14px;white-space:pre-wrap;word-wrap:break-word;font-size:12.5px;line-height:1.5;}"
        )

        if suffix in (".csv", ".tsv"):
            delim = "\t" if suffix == ".tsv" else ","
            with resolved.open("r", encoding="utf-8", errors="replace", newline="") as fh:
                rows = list(csv.reader(fh, delimiter=delim))
            total_rows = max(0, len(rows) - 1) if rows else 0
            shown_rows = rows[:201]
            if shown_rows:
                thead = "".join(f"<th>{html.escape(c)}</th>" for c in shown_rows[0])
                tbody_parts = [
                    "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>"
                    for r in shown_rows[1:]
                ]
                body_html = f"<table><thead><tr>{thead}</tr></thead><tbody>{''.join(tbody_parts)}</tbody></table>"
            else:
                body_html = "<pre>(empty spreadsheet)</pre>"
            doc = (
                f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{heading}</title>"
                f"<style>{style}</style></head><body>"
                f"<h1>{heading}</h1>"
                f"<div class='meta'>{html.escape(resolved.name)} &middot; {total_rows} row(s)</div>"
                f"{body_html}</body></html>"
            )
        else:
            text = resolved.read_text(encoding="utf-8", errors="replace")[:40000]
            doc = (
                f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{heading}</title>"
                f"<style>{style}</style></head><body>"
                f"<h1>{heading}</h1>"
                f"<div class='meta'>{html.escape(str(resolved))}</div>"
                f"<pre>{html.escape(text)}</pre></body></html>"
            )

        preview_path = self.workspace_dir / ".preview_last.html"
        preview_path.write_text(doc, encoding="utf-8")
        return await self.open_url(preview_path.as_uri())

    async def click(self, x: int, y: int) -> dict[str, Any]:
        cdp = await self.ensure_browser()
        cx, cy = int(x), int(y)
        await cdp.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy})
        await cdp.send(
            "Input.dispatchMouseEvent",
            {"type": "mousePressed", "x": cx, "y": cy, "button": "left", "clickCount": 1},
        )
        await cdp.send(
            "Input.dispatchMouseEvent",
            {"type": "mouseReleased", "x": cx, "y": cy, "button": "left", "clickCount": 1},
        )
        await asyncio.sleep(0.5)
        await self._emit_frame(f"Clicked ({cx}, {cy})", cursor=(cx, cy))
        summary = await self._page_summary(limit=3000)
        return {"ok": True, "cursor": {"x": cx, "y": cy}, **summary}

    async def click_text(self, text: str) -> dict[str, Any]:
        needle = json.dumps(text.lower())
        expr = f"""
        (() => {{
            const needle = {needle};
            const els = Array.from(document.querySelectorAll('a,button,input,label,[role="button"],h1,h2,h3,span,div,p'));
            for (const el of els) {{
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0) continue;
                const txt = (el.innerText || el.textContent || el.value || '').trim().toLowerCase();
                if (txt && txt.includes(needle)) {{
                    el.scrollIntoView({{block: 'center', inline: 'center'}});
                    const r = el.getBoundingClientRect();
                    return JSON.stringify({{x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2)}});
                }}
            }}
            return null;
        }})()
        """
        raw = await self._eval_js(expr)
        if not raw:
            return {"ok": False, "error": f"Could not find visible element matching text: {text}"}
        coords = json.loads(raw)
        res = await self.click(int(coords["x"]), int(coords["y"]))
        res["clicked"] = text
        return res

    async def type_text(self, text: str, submit: bool = False) -> dict[str, Any]:
        cdp = await self.ensure_browser()
        await cdp.send("Input.insertText", {"text": text})
        if submit:
            for kind in ("keyDown", "keyUp"):
                await cdp.send(
                    "Input.dispatchKeyEvent",
                    {
                        "type": kind,
                        "key": "Enter",
                        "code": "Enter",
                        "windowsVirtualKeyCode": 13,
                        "nativeVirtualKeyCode": 13,
                    },
                )
        await asyncio.sleep(0.6)
        label = f"Typed '{text[:30]}'" + (" + Enter" if submit else "")
        await self._emit_frame(label)
        summary = await self._page_summary(limit=3000)
        return {"ok": True, **summary}

    async def scroll(self, dy: int = 500) -> dict[str, Any]:
        cdp = await self.ensure_browser()
        await cdp.send(
            "Input.dispatchMouseEvent",
            {"type": "mouseWheel", "x": 640, "y": 360, "deltaX": 0, "deltaY": int(dy)},
        )
        await asyncio.sleep(0.4)
        direction = "down" if dy >= 0 else "up"
        await self._emit_frame(f"Scrolled {direction}")
        summary = await self._page_summary(limit=3000)
        return {"ok": True, **summary}

    async def screenshot(self) -> dict[str, Any]:
        await self.ensure_browser()
        data_url = await self._emit_frame("Captured screen")
        summary = await self._page_summary(limit=4000)
        return {"ok": True, "frame_bytes": len(data_url), **summary}

    async def run_terminal(self, command: str, timeout_s: float = 30.0) -> dict[str, Any]:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=str(self.workspace_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
        except asyncio.TimeoutError:
            proc.kill()
            output = f"Error: command timed out after {timeout_s}s"
            rc = -1
        else:
            combined = out.decode("utf-8", errors="replace")
            err_text = err.decode("utf-8", errors="replace")
            if err_text:
                combined += f"\n[stderr]\n{err_text}"
            output = combined[:4000]
            rc = proc.returncode if proc.returncode is not None else -1

        if self._emit is not None:
            await self._emit(
                Event(
                    "computer.terminal",
                    "",
                    {"command": command, "output": output, "exit_code": rc},
                )
            )
        return {"ok": rc == 0, "exit_code": rc, "output": output}

    async def close(self) -> None:
        if self._cdp is not None:
            await asyncio.to_thread(self._cdp.close)
            self._cdp = None
