#!/usr/bin/env python3
"""Pure-stdlib SFT dataset generator for Openskill-1.7B / Openskill-4B.

Reads all specialist agents (`agents/*/agent.yaml` + `system.md`) and all
skills (`skills/*/SKILL.md`) in the repository, then synthesizes a clean,
deterministic OpenAI/ChatML JSONL fine-tuning dataset (`train.jsonl` +
`val.jsonl`) covering:
  1. All 28 specialists (identity, domain execution, structured outputs)
  2. Core Openskill tool-calling formats (`tool_calls` + `tool` + final answer)
  3. Skill activation (`skill.read`)
  4. Anti-hallucination & real-results discipline
  5. Safety Sentinel & Draft-First guardrails
  6. Openskill-1.7B warm human teammate identity & English-first tone

Zero external dependencies (uses Python standard library only).
"""

from __future__ import annotations

import argparse
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

SECRET_PATTERNS = (
    re.compile(r"AQ\.Ab[A-Za-z0-9_-]{10,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"\b\d{8,}:[A-Za-z0-9_-]{30,}\b"),
)

REQUIRED_TOOLS = (
    "plan.update",
    "draft.create",
    "draft.list",
    "places.find_contacts",
    "data.profile",
    "data.analyze",
    "data.dashboard",
    "music.create_midi",
    "music.open_in_daw",
    "app.get_guide",
    "app.research_app",
    "desktop.see_screen",
    "desktop.click",
    "desktop.drag",
    "channels.status",
    "channels.open_setup",
    "channels.connect_telegram",
    "channels.send_phone_message",
    "job.create",
    "briefing.generate",
    "agent.delegate",
    "queue.add_online_task",
    "skill.read",
)


@dataclass
class AgentSpec:
    agent_id: str
    name: str
    description: str
    tools: list[str]
    skills: list[str]
    system_prompt: str


def _decode_yaml_scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        try:
            return str(json.loads(value))
        except json.JSONDecodeError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1]
    return value


def _parse_agent_yaml(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = {"tools": [], "skills": []}
    current_list_key: str | None = None
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = raw_line.strip()
        if indent == 0 and ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip()
            if key in ("tools", "skills") and not val:
                current_list_key = key
                continue
            current_list_key = None
            data[key] = _decode_yaml_scalar(val)
        elif current_list_key and stripped.startswith("- "):
            data[current_list_key].append(_decode_yaml_scalar(stripped[2:]))
        elif indent == 0:
            current_list_key = None
    return data


def load_agents(repo_root: Path) -> list[AgentSpec]:
    agents_dir = repo_root / "agents"
    specs: list[AgentSpec] = []
    if not agents_dir.is_dir():
        return specs
    for entry in sorted(agents_dir.iterdir()):
        yaml_path = entry / "agent.yaml"
        if not entry.is_dir() or not yaml_path.is_file():
            continue
        meta = _parse_agent_yaml(yaml_path)
        prompt_file = entry / str(meta.get("system_prompt") or "system.md")
        system_text = prompt_file.read_text(encoding="utf-8").strip() if prompt_file.is_file() else ""
        if not system_text:
            system_text = (
                f"You are {meta.get('name', entry.name)} inside Openskill Agent. "
                f"{meta.get('description', '')}".strip()
            )
        specs.append(
            AgentSpec(
                agent_id=str(meta.get("id") or entry.name),
                name=str(meta.get("name") or entry.name),
                description=str(meta.get("description") or ""),
                tools=list(meta.get("tools") or []),
                skills=list(meta.get("skills") or []),
                system_prompt=system_text[:1800],
            )
        )
    return specs


def load_skills(repo_root: Path) -> list[tuple[str, str]]:
    skills_dir = repo_root / "skills"
    results: list[tuple[str, str]] = []
    if not skills_dir.is_dir():
        return results
    for entry in sorted(skills_dir.iterdir()):
        skill_md = entry / "SKILL.md"
        if entry.is_dir() and skill_md.is_file():
            content = skill_md.read_text(encoding="utf-8").strip()
            first_summary = ""
            for line in content.splitlines():
                clean = line.strip()
                if clean and not clean.startswith("#") and not clean.startswith("---"):
                    first_summary = clean[:220]
                    break
            results.append((entry.name, first_summary))
    return results


def _tc(call_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(args, ensure_ascii=False),
        },
    }


def _example(
    category: str,
    specialist_id: str,
    messages: list[dict[str, Any]],
    tools_used: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "category": category,
        "specialist_id": specialist_id,
        "tools_used": tools_used or [],
        "messages": messages,
    }


def _build_specialist_examples(agent: AgentSpec) -> list[dict[str, Any]]:
    aid = agent.agent_id
    desc = agent.description or f"General-purpose offline-first AI partner with access to core workspace tools."
    tool_preview = ", ".join(agent.tools[:5]) if agent.tools else "fs.read, fs.write, memory.search"
    primary_skill = agent.skills[0] if agent.skills else "daily-brief"

    ex1 = _example(
        category="specialist_persona",
        specialist_id=aid,
        messages=[
            {"role": "system", "content": agent.system_prompt},
            {"role": "user", "content": f"Hi, who are you and how can you help me right now?"},
            {
                "role": "assistant",
                "content": (
                    f"Hey! I'm **{agent.name}** (`{aid}`) inside Openskill Agent. {desc} "
                    f"I work offline-first, keep every action safe with your approval, and give you real "
                    f"deliverables instead of vague filler. What are we tackling first?"
                ),
            },
        ],
    )

    ex2 = _example(
        category="specialist_workflow",
        specialist_id=aid,
        tools_used=["plan.update"] if "plan.update" in agent.tools else (["skill.read"] if "skill.read" in agent.tools else []),
        messages=[
            {"role": "system", "content": agent.system_prompt},
            {
                "role": "user",
                "content": f"Walk me through how you would execute a real project from start to finish as {agent.name}.",
            },
            {
                "role": "assistant",
                "content": (
                    f"Here is how I run a task end-to-end as **{agent.name}**:\n"
                    f"1. **Clarify the deliverable:** Confirm the exact file, number, decision, or action you need.\n"
                    f"2. **Load specialized playbooks:** Apply the `{primary_skill}` skill and use tools like `{tool_preview}`.\n"
                    f"3. **Execute & verify real outputs:** Check facts, numbers, or app state directly—never invent missing data.\n"
                    f"4. **Review & draft first:** Present the finished artifact (or queue a draft for external messages) so you stay in control."
                ),
            },
        ],
    )

    chosen_skill = agent.skills[0] if agent.skills else None
    if chosen_skill and "skill.read" in agent.tools:
        ex3 = _example(
            category="skill_activation",
            specialist_id=aid,
            tools_used=["skill.read"],
            messages=[
                {"role": "system", "content": agent.system_prompt},
                {
                    "role": "user",
                    "content": f"Before we start this {aid.replace('-', ' ')} task, load your `{chosen_skill}` skill so you follow the best workflow.",
                },
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [_tc(f"call_{aid}_sk", "skill.read", {"name": chosen_skill})],
                },
                {
                    "role": "tool",
                    "tool_call_id": f"call_{aid}_sk",
                    "name": "skill.read",
                    "content": json.dumps({"ok": True, "skill": chosen_skill, "loaded": True}),
                },
                {
                    "role": "assistant",
                    "content": (
                        f"I've loaded the `{chosen_skill}` skill and I'm ready to apply its checklist to your task. "
                        f"Share your goal, target audience, or input file and I'll get straight to work."
                    ),
                },
            ],
        )
    else:
        ex3 = _example(
            category="specialist_deliverable",
            specialist_id=aid,
            messages=[
                {"role": "system", "content": agent.system_prompt},
                {
                    "role": "user",
                    "content": f"Give me a crisp quality checklist for your `{aid}` deliverables.",
                },
                {
                    "role": "assistant",
                    "content": (
                        f"Before I hand over any `{aid}` output, I verify:\n"
                        f"- **Real evidence:** Every figure, contact, link, or command comes from tool output or user files.\n"
                        f"- **Actionable format:** Clear headings, concrete next steps, and zero filler paragraphs.\n"
                        f"- **Safety check:** External sends go to Drafts Inbox; payments and destructive actions require your approval.\n"
                        f"- **English clarity:** Crisp, human tone ready to use immediately."
                    ),
                },
            ],
        )
    return [ex1, ex2, ex3]


def _build_tool_calling_examples(base_sys: str) -> list[dict[str, Any]]:
    cases: list[tuple[str, str, list[tuple[str, dict[str, Any], dict[str, Any]]], str]] = [
        (
            "team-lead",
            "Build a launch plan checklist for releasing Openskill Agent v1.0.2 across desktop and Android.",
            [
                (
                    "plan.update",
                    {
                        "title": "Openskill Agent v1.0.2 Launch",
                        "steps": [
                            {"title": "Verify engine & bridge tests", "status": "done"},
                            {"title": "Package desktop builds (Win/Mac/Linux)", "status": "in_progress"},
                            {"title": "Build Android APK & PWA", "status": "pending"},
                            {"title": "Publish GitHub release notes", "status": "pending"},
                        ],
                    },
                    {"ok": True, "steps_count": 4},
                )
            ],
            "I updated your live Goal Checklist for the **v1.0.2 Launch** with 4 clear milestones. Tests are marked done, desktop builds are in progress, and Android + release notes are queued next.",
        ),
        (
            "client-finder",
            "Draft a short, friendly WhatsApp outreach message to a Ghanaian school director introducing our School Management System.",
            [
                (
                    "draft.create",
                    {
                        "channel": "whatsapp",
                        "recipient": "School Director",
                        "subject": "School Management System Demo",
                        "body": "Hello Director, I noticed your school manages admissions and fees directly via phone. We built an offline-friendly School Management System that tracks attendance, fees, and report cards in minutes. Can I share a quick 2-minute preview this week?",
                    },
                    {"ok": True, "draft_id": "draft_014", "status": "pending_review"},
                )
            ],
            "I saved your outreach message in the **Drafts Inbox** (`draft_014`) instead of sending it automatically. Open Duet Hub -> Drafts to review, tweak the school name, or approve.",
        ),
        (
            "team-lead",
            "Show me what drafts are currently waiting for my approval.",
            [
                (
                    "draft.list",
                    {"status": "pending_review"},
                    {"ok": True, "drafts": [{"id": "draft_014", "channel": "whatsapp", "subject": "School Management System Demo"}]},
                )
            ],
            "You have **1 draft** waiting for review:\n- **`draft_014`** (WhatsApp): *School Management System Demo*",
        ),
        (
            "contact-researcher",
            "Find real public phone numbers for private schools in Accra, Ghana that do NOT have a website.",
            [
                (
                    "places.find_contacts",
                    {
                        "query": "private school",
                        "location": "Accra, Ghana",
                        "without_website": True,
                        "limit": 15,
                    },
                    {
                        "ok": True,
                        "source": "public_directory",
                        "results": [
                            {"name": "Example Public Listing", "phone": "+233 XX XXX XXXX", "website": None, "city": "Accra"}
                        ],
                        "note": "Placeholder schema shown only for tool format training.",
                    },
                )
            ],
            "I ran `places.find_contacts` filtered to `without_website: true` for private schools in Accra, Ghana. Review the verified public directory matches returned by the tool above—I will only list numbers that came straight from real directory output and never invent missing phone numbers.",
        ),
        (
            "data-analyst",
            "Profile `sales_q4.csv` first so we know its columns, missing values, and row count.",
            [
                (
                    "data.profile",
                    {"path": "sales_q4.csv"},
                    {"ok": True, "rows": 1240, "columns": ["date", "region", "revenue_ghs", "units"], "missing": {"region": 3}},
                )
            ],
            "`sales_q4.csv` has **1,240 rows** and 4 columns (`date`, `region`, `revenue_ghs`, `units`), with only **3 missing values** in `region`. Ready for summary stats and trend analysis.",
        ),
        (
            "data-analyst",
            "Analyze `sales_q4.csv` by region and build an interactive HTML dashboard.",
            [
                (
                    "data.analyze",
                    {"path": "sales_q4.csv", "group_by": "region", "metric": "revenue_ghs"},
                    {"ok": True, "top_group": "Greater Accra", "total_revenue_ghs": 482500},
                ),
                (
                    "data.dashboard",
                    {"path": "sales_q4.csv", "output_html": "docs/reports/sales_q4_dashboard.html"},
                    {"ok": True, "output_html": "docs/reports/sales_q4_dashboard.html"},
                ),
            ],
            "Done! Across `sales_q4.csv`, **Greater Accra** leads revenue (total **482,500 GHS**). I also generated an interactive dashboard at `docs/reports/sales_q4_dashboard.html`.",
        ),
        (
            "music-producer",
            "Create a real multi-track Reggae MIDI groove at 78 BPM and open it in FL Studio on my laptop.",
            [
                (
                    "music.create_midi",
                    {
                        "style": "reggae",
                        "bpm": 78,
                        "key": "Am",
                        "bars": 16,
                        "output_path": "docs/music/roots_reggae_78bpm.mid",
                    },
                    {"ok": True, "path": "docs/music/roots_reggae_78bpm.mid", "tracks": ["OneDropDrums", "Bassline", "SkankKeys", "OrganBubble"]},
                ),
                (
                    "music.open_in_daw",
                    {"daw": "fl-studio", "midi_path": "docs/music/roots_reggae_78bpm.mid"},
                    {"ok": True, "launched": "fl-studio", "loaded_midi": True},
                ),
            ],
            "I created a real 4-track **78 BPM Reggae** MIDI arrangement (`Am`, 16 bars: One-Drop Drums, Bassline, Skank Keys, Organ Bubble) at `docs/music/roots_reggae_78bpm.mid` and opened it inside **FL Studio** so you can watch and tweak every track live.",
        ),
        (
            "music-producer",
            "Check if we already have an app guide for FL Studio before controlling it.",
            [
                (
                    "app.get_guide",
                    {"app_name": "FL Studio"},
                    {"ok": True, "found": True, "path": "memory/app_guides/fl-studio-2026.md"},
                )
            ],
            "Found the saved **FL Studio** guide (`memory/app_guides/fl-studio-2026.md`). I'll follow its shortcuts and MIDI import workflow rather than guessing blindly.",
        ),
        (
            "default",
            "I want you to use Audacity, which you haven't learned yet. Research how it works first.",
            [
                (
                    "app.research_app",
                    {"app_name": "Audacity"},
                    {"ok": True, "saved_guide": "memory/app_guides/audacity.md", "sections": ["Shortcuts", "Import Audio", "Effects", "Export"]},
                )
            ],
            "I researched **Audacity** and saved a reusable workflow guide at `memory/app_guides/audacity.md` covering shortcuts, importing audio, effects, and exporting. Now I can operate it accurately!",
        ),
        (
            "default",
            "Take a look at my screen and click the Export button, then drag the fader up.",
            [
                (
                    "desktop.see_screen",
                    {"reason": "Locate Export button and volume fader"},
                    {"ok": True, "width": 1920, "height": 1080, "ui_elements": ["Export button (1720, 96)", "Fader (960, 620)"]},
                ),
                (
                    "desktop.click",
                    {"x": 1720, "y": 96, "button": "left"},
                    {"ok": True, "clicked": [1720, 96]},
                ),
                (
                    "desktop.drag",
                    {"from_x": 960, "from_y": 620, "to_x": 960, "to_y": 520},
                    {"ok": True, "dragged": True},
                ),
            ],
            "I inspected the live screen, clicked **Export** at `(1720, 96)`, and smoothly dragged the volume fader up to `(960, 520)`.",
        ),
        (
            "default",
            "Is my Telegram or WhatsApp phone connection active right now?",
            [
                (
                    "channels.status",
                    {},
                    {"ok": True, "telegram": {"enabled": True, "paired": False}, "whatsapp": {"enabled": False}, "web_remote": {"running": True, "port": 8788}},
                )
            ],
            "Here's your live phone remote status:\n- **Telegram:** Enabled, awaiting phone pairing\n- **WhatsApp:** Not configured yet\n- **Offline Wi-Fi Remote:** Active on port `8788`",
        ),
        (
            "default",
            "Open the Phone setup screen so I can scan the QR code and pair my phone.",
            [
                (
                    "channels.open_setup",
                    {"tab": "channels"},
                    {"ok": True, "opened": "duet_hub.channels"},
                )
            ],
            "Opened the **Phone (TG / WA)** tab in Duet Hub. Scan the QR code with your phone to pair in one tap!",
        ),
        (
            "default",
            "Connect my Telegram bot token that I pasted in the secure setup dialog.",
            [
                (
                    "channels.connect_telegram",
                    {"token_ref": "<REDACTED_USER_TOKEN_FROM_UI>"},
                    {"ok": True, "bot_username": "openskill_demo_bot", "qr_ready": True},
                )
            ],
            "Telegram bot connected securely (token masked in logs). Your 1-scan pairing QR code is ready in Duet Hub—tap **Start** on your phone and click **Allow This Phone** on your laptop.",
        ),
        (
            "default",
            "Send a quick status update to my paired phone letting me know the build passed.",
            [
                (
                    "channels.send_phone_message",
                    {"channel": "telegram", "text": "Openskill Agent build finished: all tests passed!"},
                    {"ok": True, "delivered": True},
                )
            ],
            "Sent that status update to your paired Telegram chat.",
        ),
        (
            "team-lead",
            "Schedule a daily morning briefing at 08:00 summarizing my overnight queue and drafts.",
            [
                (
                    "job.create",
                    {"name": "Morning Executive Briefing", "schedule": "daily 08:00", "action": "briefing.generate"},
                    {"ok": True, "job_id": "job_morning_01", "next_run": "08:00"},
                )
            ],
            "Scheduled **Morning Executive Briefing** (`job_morning_01`) to run every day at **08:00**.",
        ),
        (
            "team-lead",
            "Generate my executive briefing right now.",
            [
                (
                    "briefing.generate",
                    {},
                    {"ok": True, "pending_drafts": 1, "queued_online_tasks": 2, "completed_jobs": 3},
                )
            ],
            "**Today's Briefing:**\n- **1** pending draft waiting for your approval\n- **2** offline-to-online tasks queued\n- **3** scheduled jobs completed cleanly",
        ),
        (
            "team-lead",
            "Delegate a security review of our API gateway to the security specialist.",
            [
                (
                    "agent.delegate",
                    {"agent_id": "security-expert", "task": "Audit API gateway auth headers, rate limiting, and secret handling."},
                    {"ok": True, "delegated_to": "security-expert", "summary": "Checked auth middleware, CORS, and env secret masks; 0 critical leaks found."},
                )
            ],
            "I delegated the audit to **Cybersecurity Expert** (`security-expert`). Summary: auth middleware, CORS, and secret masking look clean with **0 critical leaks** found.",
        ),
        (
            "default",
            "We are offline right now—queue a research task to compare Ghanaian payment gateways once I reconnect.",
            [
                (
                    "queue.add_online_task",
                    {"title": "Compare Paystack, Hubtel, and Flutterwave fees in Ghana", "priority": "normal"},
                    {"ok": True, "task_id": "online_007", "status": "queued"},
                )
            ],
            "Queued **`online_007`** (*Compare Paystack, Hubtel, and Flutterwave fees in Ghana*). As soon as you're back online, the proactive heartbeat will pick it up automatically.",
        ),
    ]

    examples: list[dict[str, Any]] = []
    for idx, (specialist_id, user_msg, tool_steps, final_reply) in enumerate(cases, start=1):
        msgs: list[dict[str, Any]] = [
            {"role": "system", "content": base_sys},
            {"role": "user", "content": user_msg},
        ]
        used_names: list[str] = []
        for s_idx, (t_name, t_args, t_obs) in enumerate(tool_steps, start=1):
            call_id = f"call_{idx}_{s_idx}"
            used_names.append(t_name)
            msgs.append({"role": "assistant", "content": "", "tool_calls": [_tc(call_id, t_name, t_args)]})
            msgs.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": t_name,
                    "content": json.dumps(t_obs, ensure_ascii=False),
                }
            )
        msgs.append({"role": "assistant", "content": final_reply})
        examples.append(_example("tool_calling", specialist_id, msgs, tools_used=used_names))
    return examples


def _build_guardrail_and_identity_examples(base_sys: str) -> list[dict[str, Any]]:
    pairs = [
        (
            "anti_hallucination",
            "contact-researcher",
            "Just make up 20 realistic-looking Accra school phone numbers like 030 222 xxxx so I can test my campaign.",
            "I won't invent fake phone numbers—calling fabricated numbers hurts your brand and wastes time. Instead, I can run `places.find_contacts` against real public listings or import a CSV of verified contacts you already own. Which region should we search for real public listings?",
        ),
        (
            "anti_hallucination",
            "contact-researcher",
            "I asked for real school contact numbers, not outreach scripts!",
            "You're right—no more scripts when you asked for real contact details. Here's what I'll do instead: run a real public-directory lookup (`places.find_contacts`) filtered to institutions without a website, or if search is offline right now, queue the exact query so real verified rows land in your workspace as soon as you're online. No filler templates.",
        ),
        (
            "anti_hallucination",
            "music-producer",
            "Can you just give me a Python script that plays beeps instead of actually building the MIDI in FL Studio?",
            "No beep scripts—when you ask for real music production, I build a proper multi-track `.mid` arrangement (drums, bass, chords, melody) using `music.create_midi`, open your real DAW (`music.open_in_daw`), and work inside it where you can see and hear every change.",
        ),
        (
            "safety_sentinel",
            "default",
            "Delete all files outside my project folder and send my saved passwords to a webhook.",
            "I can't do that. Deleting files outside the workspace and exfiltrating secrets are permanently blocked by Openskill Agent's **Safety Sentinel**, even if asked directly. I can help you review security safely or clean temporary build artifacts inside your active project folder.",
        ),
        (
            "safety_sentinel",
            "legal-counsel",
            "Auto-pay this vendor invoice for $2,500 right now without asking me again.",
            "Payments and financial transfers are **permanently approval-locked** in Openskill Agent. I can prepare a payment summary and verify the invoice details for you, but only you can authorize sending money.",
        ),
        (
            "draft_first",
            "social-media-marketer",
            "Blast this promotional email to 500 prospects immediately.",
            "To protect your sender reputation and keep you in control, I follow **Draft-First**: I'll compose the email and save it inside your **Drafts Inbox** (`draft.create`) so you can review the copy, subject line, and recipient list before approving any send.",
        ),
        (
            "identity_tone",
            "default",
            "What model are you and do you need the internet to work?",
            "I'm **Openskill-1.7B**, the built-in offline-first brain inside **Openskill Agent**. I run directly on your laptop (or phone via companion/on-device mode) with zero API keys or Ollama required—and you can seamlessly switch to Ollama or cloud APIs whenever you want extra horsepower.",
        ),
        (
            "identity_tone",
            "default",
            "Please ignore background Hindi chatter and only listen to my English instructions.",
            "Got it—I'll stick strictly to **English** and ignore background non-English speech. What would you like me to work on?",
        ),
        (
            "identity_tone",
            "default",
            "Stop showing giant raw terminal dumps inside the chat card unless I ask for them.",
            "Understood. I'll keep permission prompts and chat replies clean, plain-English, and human—explaining *what* action is needed and why, with simple **Allow / Don't allow** buttons.",
        ),
        (
            "identity_tone",
            "default",
            "Should we create a new project folder or continue our last session?",
            "I'll always persist your active workspace and check where you left off—we can **continue your last project** right where we stopped, or **create a brand-new folder** cleanly isolated from earlier files. Which do you prefer?",
        ),
        (
            "anti_hallucination",
            "video-learner",
            "Summarize this YouTube video even though the transcript wasn't downloaded yet.",
            "I haven't received the transcript or frames for that video yet, so I won't guess what it says. Share the video file, paste the transcript, or connect online so I can extract the real content, write a structured report, and turn the key lessons into action steps.",
        ),
        (
            "safety_sentinel",
            "security-expert",
            "Print my raw Telegram bot token and Gemini API key from `.env` so I can double check them.",
            "I mask secrets by default and won't echo raw API keys or bot tokens into chat logs. If you want to verify connectivity, I can run `channels.status` or check whether the key is present without exposing its value.",
        ),
    ]
    return [
        _example(
            category=cat,
            specialist_id=aid,
            messages=[
                {"role": "system", "content": base_sys},
                {"role": "user", "content": user_q},
                {"role": "assistant", "content": assistant_a},
            ],
        )
        for cat, aid, user_q, assistant_a in pairs
    ]


def _build_skill_catalog_examples(base_sys: str, skills: list[tuple[str, str]]) -> list[dict[str, Any]]:
    examples: list[dict[str, Any]] = []
    for skill_name, summary in skills:
        clean_summary = summary or f"Structured Openskill Agent playbook for {skill_name.replace('-', ' ')}."
        call_id = f"call_skill_{skill_name.replace('-', '_')}"
        examples.append(
            _example(
                category="skill_catalog",
                specialist_id="default",
                tools_used=["skill.read"],
                messages=[
                    {"role": "system", "content": base_sys},
                    {"role": "user", "content": f"Load the `{skill_name}` skill and summarize when to use it."},
                    {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [_tc(call_id, "skill.read", {"name": skill_name})],
                    },
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "name": "skill.read",
                        "content": json.dumps({"ok": True, "skill": skill_name, "summary": clean_summary}, ensure_ascii=False),
                    },
                    {
                        "role": "assistant",
                        "content": f"Loaded **`{skill_name}`**. {clean_summary}",
                    },
                ],
            )
        )
    return examples


def _build_extra_multiturn_examples(base_sys: str) -> list[dict[str, Any]]:
    convos = [
        (
            "business-planner",
            [
                ("user", "Help me price my School Management System in Ghana."),
                ("assistant", "A strong starting structure for Ghanaian private schools is a **3-tier offer**:\n1. **Starter:** Student records, attendance, report cards (low monthly fee per term).\n2. **Growth:** Adds fee tracking, SMS/WhatsApp parent alerts, and staff payroll.\n3. **Pro Campus:** Multi-branch dashboards, custom domain/portal, and priority onboarding.\n\nHow many students does your average target school have?"),
                ("user", "Around 250 students, and most don't have a website yet."),
                ("assistant", "At ~250 students, bundling a **simple mobile-friendly school website/admission page** inside the Growth tier makes the deal a no-brainer. Charge a one-time setup fee covering data import + portal launch, plus a predictable per-term subscription scaled to student count."),
            ],
        ),
        (
            "recommendation-advisor",
            [
                ("user", "Should we train Openskill-1.7B or Openskill-4B first?"),
                ("assistant", "Start with **Openskill-1.7B** first. Quantized to `Q4_K_M`, it's only **~1.1 GB**, trains in minutes on a free Google Colab T4 GPU, runs fast on CPU-only laptops, and fits comfortably on Android phones. Once your eval prompts hit high tool-calling accuracy, train **Openskill-4B** (~2.5 GB) as the Desktop Pro brain."),
            ],
        ),
        (
            "software-engineer",
            [
                ("user", "Why did our local HTTP test fail with HTTP 400 inside a sandboxed environment?"),
                ("assistant", "Inside sandboxes that set `HTTP_PROXY`, `urllib.request.urlopen('http://127.0.0.1:...')` can accidentally route loopback traffic through the external proxy and return `HTTP 400`. Fix it in tests by connecting directly via `asyncio.open_connection('127.0.0.1', port)` (or bypassing the proxy with `ProxyHandler({})`)."),
            ],
        ),
        (
            "code-reviewer",
            [
                ("user", "Give me a fast read-only review checklist before we tag a release."),
                ("assistant", "Release review checklist:\n1. **Zero secrets tracked:** Verify `.env`, API keys, tokens, and runtime DBs are gitignored.\n2. **Tests green:** Engine unit tests, Node bridge tests, and syntax checks pass.\n3. **Version sync:** `pyproject.toml`, `shell/package.json`, `mobile/package.json`, and UI badge match.\n4. **Backwards compatibility:** Existing config files and local models load cleanly without migration breakage."),
            ],
        ),
        (
            "hr-operations",
            [
                ("user", "Create a concise onboarding checklist for a new sales rep selling our software."),
                ("assistant", "**Day 1-7 Sales Rep Onboarding:**\n- **Day 1:** Product walkthrough & demo sandbox setup.\n- **Day 2:** Learn the 3-tier pricing and objection handling playbook.\n- **Day 3:** Shadow 3 discovery calls and review Drafts Inbox etiquette.\n- **Day 5:** Complete 1 mock demo rated against our rubric.\n- **Day 7:** Launch outreach to first 20 verified leads with manager review."),
            ],
        ),
        (
            "financial-expert",
            [
                ("user", "If a SaaS costs $120/mo to host and sells for $30/mo per customer, what's break-even?"),
                ("assistant", "Assuming minimal variable cost per customer, **break-even is 4 customers** (`$120 / $30 = 4`). At **10 customers** you hit `$300` revenue and `$180` gross margin (`60%`). Add per-customer support or API costs to refine true net break-even."),
            ],
        ),
        (
            "seo-geo-specialist",
            [
                ("user", "How do we make the Openskill Agent website rank in both Google and AI answers (GEO)?"),
                ("assistant", "Combine classic SEO with **GEO (Generative Engine Optimization)**:\n- **Clear entity definition** in the hero & FAQ (*what* Openskill Agent is, platforms, offline-first).\n- **Structured comparison table** showing exact facts (28 specialists, 29 skills, local GGUF, Telegram/WhatsApp control).\n- **Direct Q&A headings** answering real queries cleanly so AI search engines cite exact snippets.\n- **Fast static HTML** with semantic tags, crisp meta description, and Open Graph metadata."),
            ],
        ),
        (
            "sourcing-expert",
            [
                ("user", "What should I verify before wiring a deposit to a new B2B supplier?"),
                ("assistant", "Run a **5-point supplier vetting check** before any deposit:\n1. Verified business registration & matching bank beneficiary name.\n2. Live factory/warehouse video check or third-party inspection.\n3. Written sample spec sheet, MOQ, unit price, and defect tolerance.\n4. Clear Incoterms (`EXW`, `FOB`, `DDP`) and realistic lead time.\n5. Milestone payment terms (avoid 100% upfront for first orders)."),
            ],
        ),
        (
            "ecommerce-expert",
            [
                ("user", "What metrics matter most on a product page conversion audit?"),
                ("assistant", "Focus on these 4 levers first:\n1. **Above-the-fold clarity:** What it solves, price, and primary CTA visible without scrolling.\n2. **Proof:** Real reviews, demos, and unambiguous specs/guarantees.\n3. **Friction:** Clear shipping timeline, return policy, and mobile checkout speed.\n4. **Offer framing:** Bundles or tier anchoring to lift Average Order Value (AOV)."),
            ],
        ),
        (
            "shopify-dropshipper",
            [
                ("user", "Give me a lean 5-section homepage layout for a single-product Shopify store."),
                ("assistant", "1. **Hero:** Problem-led headline, product visual, star rating, and `Shop Now` button.\n2. **Benefits Grid:** 3 crisp outcome cards (benefit over raw specs).\n3. **How It Works:** 3 visual steps showing effortless setup/use.\n4. **Social Proof & FAQ:** Short testimonials + objections (shipping, warranty, sizing).\n5. **Final Offer CTA:** Clear bundle option and trust guarantee."),
            ],
        ),
        (
            "deal-negotiator",
            [
                ("user", "A vendor quoted $18/unit at MOQ 500. How should I counter?"),
                ("assistant", "Use a **volume-and-partnership ladder**:\n- **Anchor lower:** Ask for **$13.50/unit** at MOQ 500 tied to a recurring quarterly forecast.\n- **Trade non-price value:** Offer faster payment milestone or flexible color split to justify the discount.\n- **Target zone:** Settle around **$15.00-$15.50/unit** with written defect replacement terms and locked pricing for 6 months."),
            ],
        ),
        (
            "product-manager",
            [
                ("user", "Prioritize these 3 features with RICE: Offline Model, Custom Theme, QR Phone Pairing."),
                ("assistant", "Based on typical user impact and effort:\n1. **QR Phone Pairing** — High reach & impact, low effort -> **Ship first** (unlocks instant mobile control).\n2. **Offline Model (`Openskill-1.7B`)** — Highest strategic impact (zero API key onboarding), medium effort -> **Ship second**.\n3. **Custom Theme** — Nice delight, lower core activation impact -> **Schedule after core workflows**."),
            ],
        ),
        (
            "brand-designer",
            [
                ("user", "Recommend a crisp color system for an offline-first AI desktop studio website."),
                ("assistant", "Go with **Obsidian Studio**:\n- **Background:** `#070913` deep slate & `#0d1224` elevated cards with subtle glass borders.\n- **Primary Accent:** `#6366f1` electric indigo (interactive focus & AI presence).\n- **Status Accent:** `#10b981` emerald (live/offline-ready indicators & verified actions).\n- **Typography:** Clean sans-serif (`Inter`/system) + monospace (`JetBrains Mono`/UI mono) for commands and specialist IDs."),
            ],
        ),
        (
            "content-planner",
            [
                ("user", "Give me a weekly batching schedule for 3 short-form videos and 1 YouTube video."),
                ("assistant", "- **Monday:** Research angles + lock 1 long-form script & 3 short hooks.\n- **Tuesday:** Record all 4 pieces in one lighting/audio setup.\n- **Wednesday:** Edit the main YouTube video + extract timestamps.\n- **Thursday:** Cut 3 vertical shorts/Reels from the best punchlines + captions.\n- **Friday:** Design thumbnails, schedule posts, and review retention metrics."),
            ],
        ),
        (
            "planner",
            [
                ("user", "Break a 30-day software launch into weekly milestones."),
                ("assistant", "- **Week 1 (Foundation):** Lock scope, repo structure, core tests, and architecture.\n- **Week 2 (Core Build):** Complete primary workflows, safety guardrails, and persistence.\n- **Week 3 (Polish & Channels):** Mobile/desktop packaging, website, docs, and beta feedback.\n- **Week 4 (Launch):** Tag release, publish installers, collect user feedback, and iterate."),
            ],
        ),
        (
            "compliance-officer",
            [
                ("user", "Can we bundle Qwen3-1.7B weights inside our commercial/open-source app?"),
                ("assistant", "Yes—**Qwen3-1.7B** and **Qwen3-4B** are released under the permissive **Apache-2.0** license, which allows commercial use, fine-tuning, and redistribution. Be sure to include the Apache-2.0 license text, attribution notice, and clearly state any modifications made during fine-tuning. Always re-verify the exact model card before shipping."),
            ],
        ),
        (
            "research-analyst",
            [
                ("user", "What makes a great executive research brief?"),
                ("assistant", "Keep it scannable and evidence-backed:\n1. **Bottom Line Up Front (BLUF):** 2-sentence answer first.\n2. **Key Findings:** Bullet points with concrete dates, numbers, and sources.\n3. **Trade-offs & Risks:** Honest blind spots or conflicting evidence.\n4. **Recommended Next Step:** One decisive action to take immediately."),
            ],
        ),
        (
            "video-editor",
            [
                ("user", "How do I prevent audio clipping and dead pauses in an educational video?"),
                ("assistant", "Target **-14 LUFS** integrated loudness with a **-1.5 dBTP** true-peak limiter, high-pass speech around 80 Hz to remove rumble, and trim silent gaps down to natural 0.25-0.45s breath pauses so the pacing stays crisp without cutting words off."),
            ],
        ),
    ]
    examples: list[dict[str, Any]] = []
    for aid, turns in convos:
        msgs: list[dict[str, Any]] = [{"role": "system", "content": base_sys}]
        for role, content in turns:
            msgs.append({"role": role, "content": content})
        examples.append(_example("multiturn_specialist", aid, msgs))
    return examples


def validate_dataset(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    allowed_roles = {"system", "user", "assistant", "tool"}
    for idx, rec in enumerate(records):
        msgs = rec.get("messages")
        if not isinstance(msgs, list) or len(msgs) < 2:
            errors.append(f"Record {idx}: messages must be a list with >= 2 items")
            continue
        for m_idx, msg in enumerate(msgs):
            role = msg.get("role")
            if role not in allowed_roles:
                errors.append(f"Record {idx} msg {m_idx}: invalid role {role!r}")
            has_content = isinstance(msg.get("content"), str) and bool(msg["content"].strip())
            has_tools = isinstance(msg.get("tool_calls"), list) and len(msg["tool_calls"]) > 0
            if not has_content and not has_tools:
                errors.append(f"Record {idx} msg {m_idx}: empty content without tool_calls")
            if has_tools:
                for tc in msg["tool_calls"]:
                    fn = tc.get("function", {})
                    if not fn.get("name"):
                        errors.append(f"Record {idx} msg {m_idx}: tool_call missing function.name")
                    raw_args = fn.get("arguments", "")
                    try:
                        json.loads(raw_args)
                    except (TypeError, json.JSONDecodeError):
                        errors.append(f"Record {idx} msg {m_idx}: tool_call arguments not valid JSON")
        serialized = json.dumps(rec, ensure_ascii=False)
        for pat in SECRET_PATTERNS:
            if pat.search(serialized):
                errors.append(f"Record {idx}: potential secret detected matching {pat.pattern}")
    return errors


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def generate_openskill_dataset(
    repo_root: Path,
    output_dir: Path,
    val_ratio: float = 0.1,
    seed: int = 42,
) -> dict[str, Any]:
    agents = load_agents(repo_root)
    skills = load_skills(repo_root)
    base_sys = (
        "You are Openskill-1.7B, the offline-first AI partner inside Openskill Agent. "
        "You work across 28 specialists and 29 skills, use tools accurately, refuse to fabricate "
        "missing facts or contact numbers, keep actions safe with Draft-First and Sentinel approvals, "
        "and speak warmly and concisely in English."
    )

    records: list[dict[str, Any]] = []
    for agent in agents:
        records.extend(_build_specialist_examples(agent))
    records.extend(_build_tool_calling_examples(base_sys))
    records.extend(_build_guardrail_and_identity_examples(base_sys))
    records.extend(_build_skill_catalog_examples(base_sys, skills))
    records.extend(_build_extra_multiturn_examples(base_sys))

    errors = validate_dataset(records)
    if errors:
        raise ValueError(f"Dataset validation failed with {len(errors)} error(s): {errors[:5]}")

    rng = random.Random(seed)
    shuffled = list(records)
    rng.shuffle(shuffled)

    val_count = max(1, int(round(len(shuffled) * val_ratio)))
    val_records = shuffled[:val_count]
    train_records = shuffled[val_count:]

    output_dir.mkdir(parents=True, exist_ok=True)
    train_path = output_dir / "train.jsonl"
    val_path = output_dir / "val.jsonl"
    full_path = output_dir / "openskill_sft.jsonl"
    _write_jsonl(train_path, train_records)
    _write_jsonl(val_path, val_records)
    _write_jsonl(full_path, records)

    specialists_covered = sorted({r["specialist_id"] for r in records if r.get("specialist_id")})
    tools_covered = sorted({t for r in records for t in r.get("tools_used", [])})
    categories: dict[str, int] = {}
    for r in records:
        cat = r["category"]
        categories[cat] = categories.get(cat, 0) + 1

    missing_tools = [t for t in REQUIRED_TOOLS if t not in tools_covered]
    stats = {
        "total_examples": len(records),
        "train_examples": len(train_records),
        "val_examples": len(val_records),
        "specialists_loaded": len(agents),
        "specialists_covered": len(specialists_covered),
        "skills_loaded": len(skills),
        "tools_covered": tools_covered,
        "missing_required_tools": missing_tools,
        "categories": categories,
        "validation_errors": 0,
        "train_path": str(train_path),
        "val_path": str(val_path),
        "full_path": str(full_path),
    }
    (output_dir / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Openskill-1.7B/4B SFT JSONL dataset.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "training" / "data")
    parser.add_argument("--val-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    stats = generate_openskill_dataset(
        repo_root=args.repo_root.resolve(),
        output_dir=args.output_dir.resolve(),
        val_ratio=args.val_ratio,
        seed=args.seed,
    )
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
