"""Offline-safe unit tests for Gemini multi-model failover and native Ollama /api/chat."""

from __future__ import annotations

import asyncio
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from engine.config import EngineConfig, ProviderEndpoint
from engine.providers.router import ModelRouter


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, *_: object) -> None:
        return None


class TestRouterFailover(unittest.TestCase):
    def test_gemini_fallback_models_configured_preserving_order(self) -> None:
        old_key = os.environ.get("OMNIROUTE_API_KEY")
        old_url = os.environ.get("OMNIROUTE_BASE_URL")
        old_model = os.environ.get("OMNIROUTE_MODEL")
        old_fb = os.environ.pop("OMNIROUTE_FALLBACK_MODELS", None)
        os.environ["OMNIROUTE_API_KEY"] = "AQ.test-key"
        os.environ["OMNIROUTE_BASE_URL"] = "https://generativelanguage.googleapis.com/v1beta/openai"
        os.environ["OMNIROUTE_MODEL"] = "models/gemini-3.5-flash-lite"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                cfg = EngineConfig.default(repo_root=Path(tmp))
                self.assertEqual(cfg.providers[0].name, "omniroute")
                self.assertEqual(cfg.providers[1].name, "embedded-brain")
                self.assertIn("models/gemini-3.1-flash-lite", cfg.providers[0].fallback_models)
                self.assertNotIn("models/gemini-3.5-flash-lite", cfg.providers[0].fallback_models)
        finally:
            for k, v in (
                ("OMNIROUTE_API_KEY", old_key),
                ("OMNIROUTE_BASE_URL", old_url),
                ("OMNIROUTE_MODEL", old_model),
                ("OMNIROUTE_FALLBACK_MODELS", old_fb),
            ):
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_http_429_fails_over_to_fallback_model(self) -> None:
        ep = ProviderEndpoint(
            name="omniroute",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            model="models/gemini-3.5-flash-lite",
            api_key_env="OMNIROUTE_API_KEY",
            is_local=False,
            timeout_s=10.0,
            fallback_models=["models/gemini-3.1-flash-lite"],
        )
        router = ModelRouter([ep])
        tried_models: list[str] = []

        def fake_urlopen(req, timeout=10.0):  # noqa: ANN001
            body = json.loads(req.data.decode("utf-8"))
            tried_models.append(body["model"])
            if body["model"] == "models/gemini-3.5-flash-lite":
                raise urllib.error.HTTPError(
                    req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"quota exceeded")
                )
            return _FakeHTTPResponse(
                {
                    "model": body["model"],
                    "choices": [{"message": {"role": "assistant", "content": "Hello from fallback!"}}],
                }
            )

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            resp = asyncio.run(router.complete([{"role": "user", "content": "hi"}]))

        self.assertEqual(tried_models, ["models/gemini-3.5-flash-lite", "models/gemini-3.1-flash-lite"])
        self.assertEqual(resp.content, "Hello from fallback!")
        self.assertEqual(resp.model, "models/gemini-3.1-flash-lite")

    def test_ollama_uses_native_api_chat_with_num_ctx_and_no_think(self) -> None:
        ep = ProviderEndpoint(
            name="ollama-fast",
            base_url="http://127.0.0.1:11434/v1",
            model="qwen3:1.7b",
            is_local=True,
            timeout_s=60.0,
        )
        router = ModelRouter([ep])
        captured: dict = {}

        def fake_urlopen(req, timeout=60.0):  # noqa: ANN001
            captured["url"] = req.full_url
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeHTTPResponse(
                {
                    "model": "qwen3:1.7b",
                    "message": {"role": "assistant", "content": "OK local"},
                }
            )

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            resp = asyncio.run(router.complete([{"role": "user", "content": "hi"}], prefer_local=True))

        self.assertEqual(captured["url"], "http://127.0.0.1:11434/api/chat")
        self.assertEqual(captured["body"]["options"]["num_ctx"], 4096)
        self.assertIs(captured["body"]["think"], False)
        self.assertEqual(resp.content, "OK local")


if __name__ == "__main__":
    unittest.main()
