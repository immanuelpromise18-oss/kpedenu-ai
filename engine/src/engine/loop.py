"""Core Plan -> Execute -> Reflect agent loop with Sentinel approval gating."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable

from engine.config import EngineConfig
from engine.memory import MemoryStore
from engine.protocol import Event
from engine.providers import ModelRouter
from engine.safety import ApprovalDecision, PolicyVerdict, RiskLevel, SentinelPolicy
from engine.skills import SkillRegistry
from engine.tools import ToolRegistry

EventSink = Callable[[Event], Awaitable[None]]
ApprovalCallback = Callable[[str, dict[str, Any], PolicyVerdict], Awaitable[ApprovalDecision]]


class AgentLoop:
    def __init__(
        self,
        config: EngineConfig,
        router: ModelRouter,
        memory: MemoryStore,
        skills: SkillRegistry,
        tools: ToolRegistry,
        sentinel: SentinelPolicy,
        desktop_status_fn: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        self.config = config
        self.router = router
        self.memory = memory
        self.skills = skills
        self.tools = tools
        self.sentinel = sentinel
        self._desktop_status_fn = desktop_status_fn
        self._cancel_flag = False

    def cancel(self) -> None:
        self._cancel_flag = True

    def _resolve_agent_prompt(self, agent_id: str) -> tuple[str, str]:
        safe_id = str(agent_id or "default").strip() or "default"
        agents_root = self.config.agents_dir.resolve()
        candidate_dir = (agents_root / safe_id).resolve()
        if candidate_dir != agents_root and agents_root in candidate_dir.parents:
            prompt_file = candidate_dir / "system.md"
            if prompt_file.is_file():
                return safe_id, prompt_file.read_text(encoding="utf-8").strip()
        default_prompt = agents_root / "default" / "system.md"
        if default_prompt.is_file():
            return "default", default_prompt.read_text(encoding="utf-8").strip()
        return "default", ""

    def _build_system_prompt(self, agent_id: str = "default") -> str:
        parts: list[str] = []
        resolved_id, prompt_text = self._resolve_agent_prompt(agent_id)
        if prompt_text:
            parts.append(prompt_text)
        if resolved_id != "default":
            parts.append(f"## Active Agent\nYou are operating as specialist agent: {resolved_id}")
        parts.append(
            f"## Active Project Workspace\n"
            f"Working folder: {self.config.workspace_dir}\n"
            "Save project files inside this folder unless the user specifies another path."
        )
        desktop_state = "NOT CONNECTED YET (calling desktop.see_screen will prompt GNOME 'Allow Remote Interaction' + Share)"
        if self._desktop_status_fn is not None:
            try:
                ds = self._desktop_status_fn() or {}
                if ds.get("connected"):
                    mon = ds.get("monitor") or {}
                    desktop_state = f"CONNECTED ({mon.get('width', '?')}x{mon.get('height', '?')} live Wayland screen & input ready)"
            except Exception:  # noqa: BLE001
                pass
        parts.append(
            "## Real Laptop Control vs Agent Computer (TOP PRIORITY)\n"
            f"- **Live Laptop Desktop status:** {desktop_state}\n"
            "- When the user asks to **open a real app on their laptop** (FL Studio 2026, SoundCraft, ArtCraft, OBS, Chrome, etc.), "
            "**make sounds/MIDIs/mixing like a real person**, or **watch you work live**:\n"
            "  1) **Understand the app like a human first:** Before operating ANY laptop app (FL Studio, SoundCraft, OBS, Blender, GIMP, LibreOffice, Chrome, or ANY unfamiliar program), ALWAYS call `app.get_guide(app_name)` first — and `app.research_app(app_name, task)` if no saved guide exists yet! Once you learn how a new app works on this laptop, call `app.save_guide(...)` so you remember it permanently offline.\n"
            "  2) **NEVER build fake HTML pages or raw `math.sin` / `aplay` beep-boop WAV scripts!**\n"
            "  3) For music/MIDI work in a DAW, ALWAYS call `music.create_midi` to generate a real multi-track `.mid` file, "
            "then call `music.open_in_daw(midi_path=..., daw='flstudio' | 'soundcraft')` to open it straight inside the user's real DAW (FL Studio 2026 via Wine `Z:\\` path or SoundCraft Flatpak), "
            "then call `desktop.see_screen(question=..., app_name=...)` (and `desktop.wait` while loading) and visibly operate the DAW live with "
            "`desktop.click`, `desktop.drag` (faders, knobs, Piano Roll notes), `desktop.type`, `desktop.press_keys` (`F6`/`F7`/`F9`/`Space`/`Ctrl+Shift+M`), and `desktop.scroll`!\n"
            "  4) Always pass `app_name` to `desktop.see_screen` so vision uses the app's UI guide + labeled coordinate grid for pinpoint `(x, y)` clicks/drags. If GNOME screen-sharing is declined/timed out, tell the user clearly to click **Live Desktop** (top right), enable **Allow Remote Interaction**, and click **Share**."
        )
        parts.append(
            "## Human Voice & Agent Computer\n"
            "- Talk warmly, naturally, and concisely like a real human teammate. Avoid robotic filler like "
            "'As an AI language model'. Write smooth, natural sentences that sound great when spoken aloud.\n"
            "- When researching websites, checking contacts, reviewing online pages, or running tasks, use your "
            "dedicated **Agent Computer** (`computer.open_url`, `computer.click_text`, `computer.type`, "
            "`computer.scroll`, `computer.screenshot`, `computer.run_terminal`) so the user can watch you work "
            "live without interfering with their own mouse or keyboard.\n\n"
            "## Real Data & Contact Research Rules\n"
            "- **NEVER fabricate, guess, or mask contact info** (never output fake numbers like `030 222 xxxx` or `0244xxxxxx`).\n"
            "- **NEVER substitute outreach scripts, strategy playbooks, or templates** when the user asks for real contacts or real facts. Only write outreach scripts if explicitly asked.\n"
            "- **For real business/school/church/hospital/clinic/agency contact lookup:** ALWAYS call `places.find_contacts` first (pass `without_website=true` when the user wants organizations without a website, and `require_contact=true` so every result has a real phone or email). Return the real verified results directly in chat as a clean table with Name, Category, Phone, Email, Address/Location, and Source link.\n"
            "- **Do NOT open `google.com/search` in `computer.open_url`** (Google shows bot CAPTCHAs to headless browsers); use `places.find_contacts`, `web.fetch`, `web.search_wiki`, or direct official/directory URLs instead.\n"
            "- **To show CSV/Excel tables, HTML files, or reports live on the Agent Computer:** ALWAYS call `computer.preview_file` (or `computer.open_url` with a `file://` URL). NEVER start a background `http.server` with `&` and NEVER run `pkill -f python3` (that kills your own engine).\n"
            "- **CRITICAL — NEVER FAKE IN-APP WORK:** Never claim you created a project, song, or edit inside a desktop app (ArtCraft, SoundCraft, FL Studio, Chrome, etc.) just by calling `desktop.open_app` or saving a local `.json`/`.html`/`.md` file! "
            "Whenever the user asks you to open a laptop app and do something inside it, you MUST execute the **See → Act → Verify** loop:\n"
            "  1) Call `desktop.list_apps` if unsure of the exact name, then `desktop.open_app(app_name=...)` to launch the **real installed app**.\n"
            "  2) Call `desktop.see_screen(question='Describe the app window and exact (x, y) coordinates of the controls I need')` to inspect the live screen. If the app is still loading, call `desktop.wait(seconds=3)` and then `desktop.see_screen` again.\n"
            "  3) Actually operate the real UI using `desktop.click(x, y, caption=...)`, `desktop.type(text, submit=...)`, `desktop.press_keys(keys)`, and `desktop.scroll(steps)`, calling `desktop.see_screen` after each major step until the task is genuinely completed inside the real app.\n"
            "  4) If `desktop.see_screen` reports GNOME screen-sharing permission was declined or timed out, stop honestly and ask the user to enable **Allow Remote Interaction** and click **Share** in the GNOME dialog.\n"
            "- **Only queue an offline task (`queue.add_online_task`) if a tool actually fails due to no internet connection** — never claim you are offline when online tools work.\n\n"
            "## Proactive Partner & Draft-First Rules (Claude Duet Mode)\n"
            "- **Live Goal Checklist:** For multi-step tasks (3+ steps), call `plan.update(title, steps)` at the start and update step statuses (`pending` → `in_progress` → `done`) as you progress so the user watches live progress.\n"
            "- **Draft-First Inbox:** Whenever preparing an email, client outreach message, WhatsApp/SMS reply, calendar invite, or social media post, call `draft.create(channel, recipient, subject, body, priority)` so the user can review, edit, and approve it inside **Duet Hub → Drafts Inbox**. NEVER claim a draft was sent.\n"
            "- **Scheduled Briefings:** When asked for recurring daily/hourly checks or briefings, call `job.create(name, schedule, prompt)` using `daily HH:MM` (e.g. `daily 07:30`) or `every Nh` / `every Nm`.\n\n"
            "## Phone Remote Control (Telegram & WhatsApp)\n"
            "- Openskill Agent **HAS built-in Telegram & WhatsApp phone remote control** inside **Duet Hub → Phone (TG / WA)**. **NEVER** claim Telegram or WhatsApp is missing or unsupported!\n"
            "- Whenever the user asks to connect their phone on Telegram or WhatsApp (or check pairing status), ALWAYS call `channels.status` and `channels.open_setup(channel='telegram' | 'whatsapp')` to pop open the setup panel live on screen, give them their exact **6-digit pairing code**, and walk them through the 3 short steps (if they paste a BotFather token directly in chat, call `channels.connect_telegram(bot_token=...)`).\n"
            "- Use `channels.send_phone_message(channel, text)` only to message an already-paired phone."
        )
        md_mem = self.memory.load_markdown_context()
        if md_mem:
            parts.append("## Long-Term Memory Context\n" + md_mem)
        skill_idx = self.skills.format_prompt_index()
        if skill_idx:
            parts.append("## Skills\n" + skill_idx)
        return "\n\n".join(parts)

    async def run_turn(
        self,
        session_id: str,
        user_text: str,
        emit: EventSink,
        request_approval: ApprovalCallback,
        prefer_local: bool = False,
        agent_id: str = "default",
    ) -> str:
        self._cancel_flag = False
        self.memory.append_message(session_id, "user", user_text)

        messages: list[dict[str, Any]] = [{"role": "system", "content": self._build_system_prompt(agent_id)}]
        messages.extend(self.memory.get_recent_messages(session_id, limit=24))
        tool_schemas = self.tools.openai_schemas()

        for step in range(1, self.config.max_steps + 1):
            if self._cancel_flag:
                await emit(Event("done", session_id, {"reason": "cancelled"}))
                return "Cancelled by user."

            resp = await self.router.complete(messages, tools=tool_schemas, prefer_local=prefer_local)
            await emit(Event("status", session_id, {"step": step, "agent_id": agent_id, "provider": resp.provider_name, "model": resp.model}))

            if not resp.tool_calls:
                self.memory.append_message(session_id, "assistant", resp.content)
                await emit(Event("token", session_id, {"delta": resp.content}))
                await emit(Event("done", session_id, {"reason": "completed", "provider": resp.provider_name}))
                return resp.content

            raw_calls = resp.raw_tool_calls or [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                }
                for tc in resp.tool_calls
            ]
            messages.append({"role": "assistant", "content": resp.content or "", "tool_calls": raw_calls})
            self.memory.append_message(session_id, "assistant", resp.content or "", tool_calls=raw_calls)

            for tc in resp.tool_calls:
                if self._cancel_flag:
                    await emit(Event("done", session_id, {"reason": "cancelled"}))
                    return "Cancelled by user."

                await emit(Event("tool.call", session_id, {"call_id": tc.id, "tool": tc.name, "args": tc.arguments}))
                spec = self.tools.get(tc.name)
                if not spec:
                    result_text = f"Error: unknown tool '{tc.name}'"
                    ok = False
                else:
                    verdict = self.sentinel.evaluate(tc.name, tc.arguments)
                    if verdict.risk == RiskLevel.BLOCKED:
                        result_text = f"Blocked by Sentinel policy: {verdict.reason}"
                        ok = False
                    else:
                        approved = True
                        if verdict.requires_approval:
                            try:
                                decision = await asyncio.wait_for(
                                    request_approval(tc.name, tc.arguments, verdict),
                                    timeout=self.config.approval_timeout_s,
                                )
                            except asyncio.TimeoutError:
                                decision = ApprovalDecision.DENY
                            if decision == ApprovalDecision.ALWAYS:
                                self.sentinel.remember_always(tc.name, f"write:{self.sentinel.allowed_root}")
                            approved = decision in (ApprovalDecision.ALLOW, ApprovalDecision.ALWAYS)

                        if not approved:
                            result_text = f"Denied by user (or timed out after {int(self.config.approval_timeout_s)}s): {verdict.target_summary}"
                            ok = False
                        else:
                            try:
                                result_text = await spec.handler(tc.arguments)
                                ok = True
                            except Exception as exc:  # noqa: BLE001
                                result_text = f"Tool error: {exc}"
                                ok = False

                await emit(Event("tool.result", session_id, {"call_id": tc.id, "ok": ok, "summary": result_text[:400]}))
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result_text})

        msg = f"Stopped after reaching step budget ({self.config.max_steps})."
        await emit(Event("done", session_id, {"reason": "step_budget"}))
        return msg
