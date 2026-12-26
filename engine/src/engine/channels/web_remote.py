"""Zero-setup local Wi-Fi Phone Remote (scan QR in Chrome/Safari — works 100% offline)."""

from __future__ import annotations

import asyncio
import hmac
import json
import socket
import urllib.parse
from typing import Any, Callable

from engine.channels.qr_helper import make_qr_data_url
from engine.channels.router import DraftApproveFn, RunTurnFn
from engine.factory import AgentFactory
from engine.safety import ApprovalDecision, PolicyVerdict
from engine.scheduler import JobScheduler

_MOBILE_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
  <title>Openskill Phone Remote</title>
  <style>
    :root { --bg:#070b14; --card:#101828; --accent:#5b8cff; --text:#f1f5f9; --muted:#94a3b8; --border:rgba(148,163,184,0.2); }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); display:flex; flex-direction:column; height:100dvh; }
    header { padding:12px 14px; background:var(--card); border-bottom:1px solid var(--border); display:flex; flex-direction:column; gap:8px; }
    .top-row { display:flex; align-items:center; justify-content:space-between; gap:8px; }
    h1 { margin:0; font-size:15px; }
    .badge { font-size:11px; padding:2px 8px; border-radius:999px; background:rgba(34,197,94,0.2); color:#86efac; font-weight:700; }
    .controls { display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
    select, button, textarea { font:inherit; }
    select { flex:1; min-width:150px; background:#04070f; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 10px; font-size:13px; }
    .btn { background:rgba(91,140,255,0.18); color:#bfdbfe; border:1px solid rgba(91,140,255,0.4); border-radius:8px; padding:7px 11px; font-size:12.5px; font-weight:600; cursor:pointer; }
    .btn.primary { background:var(--accent); color:#fff; border-color:transparent; }
    .btn.danger { background:rgba(239,68,68,0.22); color:#fca5a5; border-color:rgba(239,68,68,0.4); }
    #chat { flex:1; overflow-y:auto; padding:12px; display:flex; flex-direction:column; gap:10px; }
    .msg { max-width:90%; padding:10px 12px; border-radius:12px; font-size:14px; line-height:1.45; white-space:pre-wrap; word-break:break-word; }
    .msg.user { align-self:flex-end; background:var(--accent); color:#fff; }
    .msg.assistant { align-self:flex-start; background:var(--card); border:1px solid var(--border); }
    .msg.system { align-self:center; font-size:12px; color:var(--muted); background:rgba(148,163,184,0.08); }
    .draft-card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:10px; display:flex; flex-direction:column; gap:6px; font-size:13px; }
    footer { padding:10px; background:var(--card); border-top:1px solid var(--border); display:flex; gap:8px; align-items:flex-end; }
    textarea { flex:1; background:#04070f; color:var(--text); border:1px solid var(--border); border-radius:10px; padding:10px; font-size:14px; resize:none; max-height:120px; }
  </style>
</head>
<body>
  <header>
    <div class="top-row">
      <h1>Openskill Agent · Phone</h1>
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
    <div class="msg system">Connected directly to your laptop over Wi-Fi. No Telegram or WhatsApp needed!</div>
  </main>
  <footer>
    <textarea id="input" rows="1" placeholder="Ask any specialist..."></textarea>
    <button type="button" class="btn primary" id="sendBtn">Send</button>
  </footer>
  <script>
    const TOKEN = new URLSearchParams(location.search).get("token") || "";
    const chat = document.getElementById("chat");
    const agentSelect = document.getElementById("agentSelect");
    const input = document.getElementById("input");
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
    async function sendChat() {
      const text = input.value.trim();
      if (!text) return;
      input.value = "";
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
    document.getElementById("sendBtn").onclick = sendChat;
    input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); } });
    document.getElementById("briefBtn").onclick = async () => {
      const data = await api("/api/meta");
      addMsg("assistant", data.briefing || "No briefing yet.");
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
    ) -> None:
        self.factory = factory
        self.scheduler = scheduler
        self.run_turn_fn = run_turn_fn
        self.cancel_fn = cancel_fn
        self.draft_approve_fn = draft_approve_fn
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
                await self._write_response(writer, 400, "Bad Request", '{"ok":false}', "application/json")
                return
            method, target = lines[0].split(" ")[:2]
            headers: dict[str, str] = {}
            for hline in lines[1:]:
                if ":" in hline:
                    k, v = hline.split(":", 1)
                    headers[k.strip().lower()] = v.strip()

            parsed = urllib.parse.urlsplit(target)
            query = urllib.parse.parse_qs(parsed.query)
            if not self._is_authorized(headers, query):
                await self._write_response(
                    writer,
                    403,
                    "Forbidden",
                    '{"ok":false,"error":"Invalid or missing token. Scan the QR code on your laptop."}',
                    "application/json",
                )
                return

            if method.upper() == "GET" and parsed.path in ("/", "/index.html"):
                await self._write_response(writer, 200, "OK", _MOBILE_HTML, "text/html")
                return

            if method.upper() == "GET" and parsed.path == "/api/meta":
                payload = {
                    "ok": True,
                    "agents": [{"id": a["id"], "name": a["name"]} for a in self.factory.list_agents()],
                    "briefing": self.scheduler.generate_briefing(),
                    "drafts": self.scheduler.list_drafts("pending"),
                }
                await self._write_response(writer, 200, "OK", json.dumps(payload, ensure_ascii=False))
                return

            if method.upper() == "POST":
                content_len = int(headers.get("content-length") or "0")
                if content_len > 1024 * 1024:
                    await self._write_response(writer, 413, "Payload Too Large", '{"ok":false}')
                    return
                raw_body = await asyncio.wait_for(reader.readexactly(content_len), timeout=10.0) if content_len > 0 else b"{}"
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
