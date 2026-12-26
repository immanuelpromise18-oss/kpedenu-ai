"""OpenAI-compatible provider router with automatic OmniRoute -> Ollama failover."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from engine.config import ProviderEndpoint


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatResponse:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw_tool_calls: list[dict[str, Any]] = field(default_factory=list)
    provider_name: str = ""
    model: str = ""


class ModelRouter:
    """Calls OpenAI-compatible endpoints in priority order with automatic offline failover."""

    def __init__(self, endpoints: list[ProviderEndpoint]) -> None:
        self.endpoints = list(endpoints)
        self.last_provider: str = ""

    async def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        prefer_local: bool = False,
    ) -> ChatResponse:
        ordered = (
            sorted(self.endpoints, key=lambda ep: not ep.is_local)
            if prefer_local
            else list(self.endpoints)
        )
        errors: list[str] = []

        for ep in ordered:
            try:
                resp = await asyncio.to_thread(self._call_endpoint, ep, messages, tools)
                self.last_provider = f"{ep.name} ({ep.model})"
                return resp
            except Exception as exc:  # noqa: BLE001 - intentional provider failover
                errors.append(f"{ep.name} [{ep.base_url}]: {exc}")

        raise RuntimeError("All model providers failed:\n- " + "\n- ".join(errors))

    def _call_endpoint(
        self,
        ep: ProviderEndpoint,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
    ) -> ChatResponse:
        url = ep.base_url.rstrip("/") + "/chat/completions"
        body: dict[str, Any] = {
            "model": ep.model,
            "messages": messages,
            "stream": False,
        }
        if ep.is_local:
            # Keep local CPU RAM lean (4K context instead of 32K) and avoid slow hidden think loops
            body["options"] = {"num_ctx": 4096}
            body["think"] = False
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"

        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {ep.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=ep.timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Empty choices in model response")

        msg = choices[0].get("message") or {}
        content = msg.get("content") or ""
        parsed_calls: list[ToolCall] = []

        raw_tool_calls = list(msg.get("tool_calls") or [])
        for idx, raw_call in enumerate(raw_tool_calls):
            fn = raw_call.get("function") or {}
            raw_args = fn.get("arguments") or "{}"
            if isinstance(raw_args, str):
                try:
                    args = json.loads(raw_args)
                except json.JSONDecodeError:
                    args = {"_raw": raw_args}
            else:
                args = dict(raw_args)
            parsed_calls.append(
                ToolCall(
                    id=str(raw_call.get("id") or f"call_{idx}"),
                    name=str(fn.get("name") or ""),
                    arguments=args,
                )
            )

        return ChatResponse(
            content=content,
            tool_calls=parsed_calls,
            raw_tool_calls=raw_tool_calls,
            provider_name=ep.name,
            model=str(data.get("model") or ep.model),
        )
