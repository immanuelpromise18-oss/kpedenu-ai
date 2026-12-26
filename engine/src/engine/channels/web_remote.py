"""Installable Mobile PWA & zero-setup local Wi-Fi Phone Remote (v1.0.2)."""

from __future__ import annotations

import asyncio
import base64
import hmac
import json
import re
import socket
import urllib.parse
from pathlib import Path
from typing import Any, Awaitable, Callable

from engine.channels.qr_helper import make_qr_data_url
from engine.channels.router import DraftApproveFn, RunTurnFn
from engine.factory import AgentFactory
from engine.safety import ApprovalDecision, PolicyVerdict
from engine.scheduler import JobScheduler

TranscribeFn = Callable[[str, str], Awaitable[dict[str, Any]]]

_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")

_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#5b8cff"/>
      <stop offset="55%" stop-color="#7c5cff"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
  </defs>
  <rect width="192" height="192" rx="44" fill="#0b1020"/>
  <rect x="14" y="14" width="164" height="164" rx="34" fill="url(#g)" opacity="0.22"/>
  <path d="M96 30l16 44a16 16 0 0 0 10 10l44 16-44 16a16 16 0 0 0-10 10l-16 44-16-44a16 16 0 0 0-10-10L26 100l44-16a16 16 0 0 0 10-10z" fill="url(#g)"/>
</svg>
"""

_MANIFEST_JSON = json.dumps(
    {
        "name": "Openskill Agent",
        "short_name": "Openskill",
        "description": "Offline-First AI Studio & 28 Specialist Agents (v1.0.2)",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#070b14",
        "theme_color": "#0b1020",
        "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}],
    },
    indent=2,
)

_SW_JS = """self.addEventListener("install", (e) => { self.skipWaiting(); });
self.addEventListener("activate", (e) => { e.waitUntil(self.clients.claim()); });
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""

_MOBILE_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
  <meta name="theme-color" content="#0b1020" />
  <link rel="manifest" href="/manifest.json" />
  <link rel="icon" type="image/svg+xml" href="/icon.svg" />
  <title>Openskill Agent v1.0.2</title>
  <style>
    :root { --bg:#070b14; --card:#101828; --accent:#5b8cff; --text:#f1f5f9; --muted:#94a3b8; --border:rgba(148,163,184,0.2); }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); display:flex; flex-direction:column; height:100dvh; }
    header { padding:12px 14px; background:var(--card); border-bottom:1px solid var(--border); display:flex; flex-direction:column; gap:8px; }
    .top-row { display:flex; align-items:center; justify-content:space-between; gap:8px; }
    .brand { display:flex; align-items:center; gap:8px; }
    .brand img { width:26px; height:26px; border-radius:7px; }
    h1 { margin:0; font-size:15px; }
    .ver { font-size:10px; color:#bfdbfe; background:rgba(91,140,255,0.2); padding:2px 6px; border-radius:999px; font-weight:700; }
    .badge { font-size:11px; padding:2px 8px; border-radius:999px; background:rgba(34,197,94,0.2); color:#86efac; font-weight:700; }
    .controls { display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
    select, button, textarea { font:inherit; }
    select { flex:1; min-width:140px; background:#04070f; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 10px; font-size:13px; }
    .btn { background:rgba(91,140,255,0.18); color:#bfdbfe; border:1px solid rgba(91,140,255,0.4); border-radius:8px; padding:7px 10px; font-size:12px; font-weight:600; cursor:pointer; }
    .btn.primary { background:var(--accent); color:#fff; border-color:transparent; }
    .btn.danger { background:rgba(239,68,68,0.22); color:#fca5a5; border-color:rgba(239,68,68,0.4); }
    .btn.rec { background:#ef4444; color:#fff; border-color:transparent; }
    #chat { flex:1; overflow-y:auto; padding:12px; display:flex; flex-direction:column; gap:10px; }
    .msg { max-width:90%; padding:10px 12px; border-radius:12px; font-size:14px; line-height:1.45; white-space:pre-wrap; word-break:break-word; }
    .msg.user { align-self:flex-end; background:var(--accent); color:#fff; }
    .msg.assistant { align-self:flex-start; background:var(--card); border:1px solid var(--border); }
    .msg.system { align-self:center; font-size:12px; color:var(--muted); background:rgba(148,163,184,0.08); text-align:center; }
    .draft-card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:10px; display:flex; flex-direction:column; gap:6px; font-size:13px; }
    footer { padding:10px; background:var(--card); border-top:1px solid var(--border); display:flex; gap:6px; align-items:flex-end; }
    textarea { flex:1; background:#04070f; color:var(--text); border:1px solid var(--border); border-radius:10px; padding:9px 10px; font-size:14px; resize:none; max-height:110px; }
    #fileInput { display:none; }
  </style>
</head>
<body>
  <header>
    <div class="top-row">
      <div class="brand">
        <img src="/icon.svg" alt="" />
        <h1>Openskill Agent</h1>
        <span class="ver">v1.0.2</span>
      </div>
      <span class="badge">LIVE</span>
    </div>
    <div class="controls">
      <select id="agentSelect"></select>
      <button type="button" class="btn" id="briefBtn">Briefing</button>
      <button type="button" class="btn" id="draftsBtn">Drafts</button>
      <button type="button" class="btn danger" id="stopBtn">Stop</button>
    </div>
  </header>
  <main id="chat">
    <div class="msg system">Connected directly to your laptop (v1.0.2 PWA). Tap Chrome menu → Install app to add it to your home screen!</div>
  </main>
  <footer>
    <input type="file" id="fileInput" />
    <button type="button" class="btn" id="fileBtn" title="Upload file">File</button>
    <button type="button" class="btn" id="micBtn" title="Voice input">Mic</button>
    <textarea id="input" rows="1" placeholder="Ask any specialist..."></textarea>
    <button type="button" class="btn primary" id="sendBtn">Send</button>
  </footer>
  <script>
    if ("serviceWorker" in navigator) { navigator.serviceWorker.register("/sw.js").catch(() => {}); }
    const TOKEN = new URLSearchParams(location.search).get("token") || "";
    const chat = document.getElementById("chat");
    const agentSelect = document.getElementById("agentSelect");
    const input = document.getElementById("input");
    const micBtn = document.getElementById("micBtn");
    const fileInput = document.getElementById("fileInput");
    let mediaRec = null, chunks = [];
    function addMsg(role, text) {
      const div = document.createElement("div");
      div.className = "msg " + role;
      div.textContent = text;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }
    async function api(path, method = "GET", body = null) {
      const opts = { method, headers: { "X-Openskill-Token": TOKEN } };
      if (body !== null) {
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
      }
      const res = await fetch(path, opts);
      return await res.json();
    }
    async function loadMeta() {
      const data = await api("/api/meta");
      if (!data.ok) { addMsg("system", "Auth error: re-scan QR code from your laptop."); return; }
      agentSelect.innerHTML = "";
      for (const a of (data.agents || [])) {
        const opt = document.createElement("option");
        opt.value = a.id;
        opt.textContent = a.name;
        agentSelect.appendChild(opt);
      }
    }
    async function sendChat(overrideText) {
      const text = (overrideText ?? input.value).trim();
      if (!text) return;
      if (overrideText === undefined) input.value = "";
      addMsg("user", text);
      const wait = document.createElement("div");
      wait.className = "msg system";
      wait.textContent = "Working...";
      chat.appendChild(wait);
      chat.scrollTop = chat.scrollHeight;
      try {
        const data = await api("/api/chat", "POST", { agent_id: agentSelect.value || "default", text });
        wait.remove();
        addMsg("assistant", data.reply || data.error || "(no response)");
      } catch (e) {
        wait.remove();
        addMsg("system", "Connection error: " + e);
      }
    }
    document.getElementById("sendBtn").onclick = () => sendChat();
    input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); } });
    document.getElementById("briefBtn").onclick = async () => {
      const data = await api("/api/meta");
      addMsg("assistant", data.briefing || "No briefing yet.");
    };
    document.getElementById("fileBtn").onclick = () => fileInput.click();
    fileInput.addEventListener("change", async () => {
      const f = fileInput.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = async () => {
        const b64 = String(reader.result || "").split(",")[1] || "";
        const res = await api("/api/upload", "POST", { name: f.name, data_b64: b64 });
        if (res.ok) {
          addMsg("system", "Uploaded: " + res.name);
          sendChat("Please inspect the uploaded file: " + res.path);
        } else {
          addMsg("system", "Upload failed: " + (res.error || "unknown"));
        }
      };
      reader.readAsDataURL(f);
      fileInput.value = "";
    });
    micBtn.onclick = async () => {
      if (mediaRec && mediaRec.state === "recording") {
        mediaRec.stop();
        micBtn.textContent = "Mic";
        micBtn.classList.remove("rec");
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        chunks = [];
        mediaRec = new MediaRecorder(stream);
        mediaRec.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
        mediaRec.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop());
          const blob = new Blob(chunks, { type: mediaRec.mimeType || "audio/webm" });
          const reader = new FileReader();
          reader.onload = async () => {
            const b64 = String(reader.result || "").split(",")[1] || "";
            const res = await api("/api/voice", "POST", { audio_b64: b64, mime_type: blob.type });
            if (res.ok && res.text) sendChat(res.text);
            else addMsg("system", "Voice error: " + (res.error || "No English speech detected"));
          };
          reader.readAsDataURL(blob);
        };
        mediaRec.start();
        micBtn.textContent = "Stop";
        micBtn.classList.add("rec");
      } catch (e) {
        addMsg("system", "Mic permission unavailable over HTTP LAN (use Telegram voice or the Android APK).");
      }
    };
    document.getElementById("draftsBtn").onclick = async () => {
      const data = await api("/api/meta");
      const drafts = data.drafts || [];
      if (!drafts.length) { addMsg("system", "No pending drafts."); return; }
      for (const d of drafts) {
        const card = document.createElement("div");
        card.className = "draft-card";
        const title = document.createElement("strong");
        title.textContent = `${(d.channel || "msg").toUpperCase()}: ${d.subject || "Untitled"} -> ${d.recipient || "N/A"}`;
        const body = document.createElement("div");
        body.textContent = d.body || "";
        const row = document.createElement("div");
        row.style.display = "flex"; row.style.gap = "8px";
        const ap = document.createElement("button");
        ap.className = "btn primary"; ap.textContent = "Approve";
        ap.onclick = async () => { await api("/api/draft/resolve", "POST", { draft_id: d.id, decision: "approved" }); card.remove(); addMsg("system", "Approved draft " + d.id); };
        const di = document.createElement("button");
        di.className = "btn"; di.textContent = "Discard";
        di.onclick = async () => { await api("/api/draft/resolve", "POST", { draft_id: d.id, decision: "discarded" }); card.remove(); addMsg("system", "Discarded draft " + d.id); };
        row.appendChild(ap); row.appendChild(di);
        card.appendChild(title); card.appendChild(body); card.appendChild(row);
        chat.appendChild(card);
      }
      chat.scrollTop = chat.scrollHeight;
    };
    document.getElementById("stopBtn").onclick = async () => {
      await api("/api/stop", "POST", {});
      addMsg("system", "Stop sent to laptop.");
    };
    loadMeta();
  </script>
</body>
</html>
"""


def _sanitize_upload_name(raw_name: str, fallback: str = "mobile_upload.bin") -> str:
    base = Path(str(raw_name or fallback)).name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or fallback


def detect_lan_ip() -> str:
    """Detect local Wi-Fi IP without sending any packet over the network."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except Exception:  # noqa: BLE001
        pass
    return "127.0.0.1"


class WebRemoteGateway:
    def __init__(
        self,
        factory: AgentFactory,
        scheduler: JobScheduler,
        run_turn_fn: RunTurnFn,
        cancel_fn: Callable[[], None],
        draft_approve_fn: DraftApproveFn | None = None,
        uploads_dir: Path | None = None,
        transcribe_fn: TranscribeFn | None = None,
    ) -> None:
        self.factory = factory
        self.scheduler = scheduler
        self.run_turn_fn = run_turn_fn
        self.cancel_fn = cancel_fn
        self.draft_approve_fn = draft_approve_fn
        self.uploads_dir = uploads_dir
        self.transcribe_fn = transcribe_fn
        self._server: asyncio.AbstractServer | None = None
        self._secret_token = ""
        self.status = "disconnected"
        self.listening_port = 0
        self.lan_ip = detect_lan_ip()
        self.last_error = ""

    def current_url(self) -> str:
        if not self.listening_port or not self._secret_token:
            return ""
        return f"http://{self.lan_ip}:{self.listening_port}/?token={urllib.parse.quote(self._secret_token)}"

    def runtime_state(self) -> dict[str, Any]:
        url = self.current_url() if self.status == "connected" else ""
        return {
            "status": self.status,
            "listening_port": self.listening_port,
            "lan_ip": self.lan_ip,
            "url": url,
            "qr_data_url": make_qr_data_url(url) if url else "",
            "error": self.last_error,
        }

    async def start(self, port: int, secret_token: str) -> dict[str, Any]:
        await self.stop()
        self._secret_token = str(secret_token or "").strip()
        self.lan_ip = detect_lan_ip()
        try:
            self._server = await asyncio.start_server(self._handle_client, "0.0.0.0", int(port))
            sockets = self._server.sockets or []
            self.listening_port = int(sockets[0].getsockname()[1]) if sockets else int(port)
            self.status = "connected"
            self.last_error = ""
            return {"ok": True, "url": self.current_url(), "listening_port": self.listening_port}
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

    def _is_authorized(self, headers: dict[str, str], query_params: dict[str, list[str]]) -> bool:
        expected = self._secret_token
        if not expected:
            return False
        provided = headers.get("x-openskill-token") or (query_params.get("token") or [""])[0]
        return bool(provided) and hmac.compare_digest(provided.strip(), expected)

    def _save_upload(self, raw_name: str, data: bytes) -> Path:
        root = (self.uploads_dir or Path.cwd() / ".agent_computer" / "uploads").resolve()
        root.mkdir(parents=True, exist_ok=True)
        safe = _sanitize_upload_name(raw_name)
        dest = (root / safe).resolve()
        if dest.parent != root:
            dest = root / "mobile_upload.bin"
        stem, suffix = dest.stem, dest.suffix
        counter = 1
        while dest.exists():
            dest = root / f"{stem}_{counter}{suffix}"
            counter += 1
        dest.write_bytes(data)
        return dest

    async def _write_response(
        self,
        writer: asyncio.StreamWriter,
        code: int,
        reason: str,
        body: str,
        content_type: str = "application/json",
    ) -> None:
        raw = body.encode("utf-8")
        resp = (
            f"HTTP/1.1 {code} {reason}\r\n"
            f"Content-Type: {content_type}; charset=utf-8\r\n"
            f"Content-Length: {len(raw)}\r\n"
            "Access-Control-Allow-Origin: *\r\n"
            "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
            "Access-Control-Allow-Headers: Content-Type, X-Openskill-Token\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: close\r\n\r\n"
        ).encode("utf-8") + raw
        writer.write(resp)
        await writer.drain()

    async def _deny_remote_approval(self, _tool: str, _args: dict[str, Any], _verdict: PolicyVerdict) -> ApprovalDecision:
        return ApprovalDecision.DENY

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            header_bytes = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=10.0)
            lines = header_bytes.decode("utf-8", errors="replace").split("\r\n")
            if not lines or len(lines[0].split(" ")) < 2:
                await self._write_response(writer, 400, "Bad Request", '{"ok":false}')
                return
            method, target = lines[0].split(" ")[:2]
            headers: dict[str, str] = {}
            for hline in lines[1:]:
                if ":" in hline:
                    k, v = hline.split(":", 1)
                    headers[k.strip().lower()] = v.strip()

            parsed = urllib.parse.urlsplit(target)
            query = urllib.parse.parse_qs(parsed.query)

            # CORS preflight for Capacitor Android app
            if method.upper() == "OPTIONS":
                await self._write_response(writer, 204, "No Content", "")
                return

            # Public PWA static assets (no token required so Android Chrome installs cleanly)
            if method.upper() == "GET" and parsed.path == "/manifest.json":
                await self._write_response(writer, 200, "OK", _MANIFEST_JSON, "application/manifest+json")
                return
            if method.upper() == "GET" and parsed.path == "/icon.svg":
                await self._write_response(writer, 200, "OK", _ICON_SVG, "image/svg+xml")
                return
            if method.upper() == "GET" and parsed.path == "/sw.js":
                await self._write_response(writer, 200, "OK", _SW_JS, "application/javascript")
                return

            if not self._is_authorized(headers, query):
                await self._write_response(
                    writer,
                    403,
                    "Forbidden",
                    '{"ok":false,"error":"Invalid or missing token. Scan the QR code on your laptop."}',
                )
                return

            if method.upper() == "GET" and parsed.path in ("/", "/index.html"):
                await self._write_response(writer, 200, "OK", _MOBILE_HTML, "text/html")
                return

            if method.upper() == "GET" and parsed.path == "/api/meta":
                payload = {
                    "ok": True,
                    "version": "1.0.2",
                    "agents": [{"id": a["id"], "name": a["name"]} for a in self.factory.list_agents()],
                    "briefing": self.scheduler.generate_briefing(),
                    "drafts": self.scheduler.list_drafts("pending"),
                }
                await self._write_response(writer, 200, "OK", json.dumps(payload, ensure_ascii=False))
                return

            if method.upper() == "POST":
                content_len = int(headers.get("content-length") or "0")
                if content_len > 16 * 1024 * 1024:
                    await self._write_response(writer, 413, "Payload Too Large", '{"ok":false}')
                    return
                raw_body = await asyncio.wait_for(reader.readexactly(content_len), timeout=15.0) if content_len > 0 else b"{}"
                data = json.loads(raw_body.decode("utf-8", errors="replace"))

                if parsed.path == "/api/chat":
                    text = str(data.get("text") or "").strip()
                    agent_id = str(data.get("agent_id") or "default").strip() or "default"
                    if not text:
                        await self._write_response(writer, 400, "Bad Request", '{"ok":false,"error":"Empty message"}')
                        return
                    reply = await self.run_turn_fn("web_remote", "phone", agent_id, text, self._deny_remote_approval)
                    await self._write_response(
                        writer,
                        200,
                        "OK",
                        json.dumps({"ok": True, "reply": reply, "agent_id": agent_id}, ensure_ascii=False),
                    )
                    return

                if parsed.path == "/api/voice":
                    if self.transcribe_fn is None:
                        await self._write_response(writer, 200, "OK", '{"ok":false,"error":"Voice transcription not configured."}')
                        return
                    audio_b64 = str(data.get("audio_b64") or "")
                    mime_type = str(data.get("mime_type") or "audio/webm")
                    res = await self.transcribe_fn(audio_b64, mime_type)
                    await self._write_response(writer, 200, "OK", json.dumps(res, ensure_ascii=False))
                    return

                if parsed.path == "/api/upload":
                    raw_name = str(data.get("name") or "mobile_upload.bin")
                    data_b64 = str(data.get("data_b64") or "")
                    try:
                        decoded = base64.b64decode(data_b64)
                    except Exception:  # noqa: BLE001
                        await self._write_response(writer, 400, "Bad Request", '{"ok":false,"error":"Invalid base64 data"}')
                        return
                    if len(decoded) > _MAX_UPLOAD_BYTES:
                        await self._write_response(writer, 413, "Payload Too Large", '{"ok":false,"error":"File exceeds 10 MB limit"}')
                        return
                    saved = self._save_upload(raw_name, decoded)
                    await self._write_response(
                        writer,
                        200,
                        "OK",
                        json.dumps({"ok": True, "name": saved.name, "path": str(saved)}),
                    )
                    return

                if parsed.path == "/api/draft/resolve":
                    did = str(data.get("draft_id") or "").strip()
                    decision = str(data.get("decision") or "discarded").strip().lower()
                    if decision == "approved" and self.draft_approve_fn is not None:
                        note = await self.draft_approve_fn(did)
                    else:
                        self.scheduler.resolve_draft(did, "discarded" if decision != "approved" else "approved", result_note="From Phone Remote")
                        note = ""
                    await self._write_response(writer, 200, "OK", json.dumps({"ok": True, "note": note}))
                    return

                if parsed.path == "/api/stop":
                    self.cancel_fn()
                    await self._write_response(writer, 200, "OK", '{"ok":true}')
                    return

            await self._write_response(writer, 404, "Not Found", '{"ok":false,"error":"Not found"}')
        except Exception as exc:  # noqa: BLE001
            try:
                await self._write_response(writer, 500, "Internal Server Error", json.dumps({"ok": False, "error": str(exc)}))
            except Exception:  # noqa: BLE001
                pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:  # noqa: BLE001
                pass
