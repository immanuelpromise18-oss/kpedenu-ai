"""Tests for the Built-In Embedded Brain (zero-Ollama, zero-API-key default)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from engine.config import EngineConfig
from engine.providers.embedded import EmbeddedBrainManager


class TestEmbeddedBrain(unittest.TestCase):
    def test_embedded_brain_is_first_when_no_api_key(self) -> None:
        old_key = os.environ.pop("OMNIROUTE_API_KEY", None)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                cfg = EngineConfig.default(repo_root=Path(tmp))
                self.assertEqual(cfg.providers[0].name, "embedded-brain")
                self.assertEqual(cfg.providers[0].base_url, "http://127.0.0.1:11435/v1")
        finally:
            if old_key is not None:
                os.environ["OMNIROUTE_API_KEY"] = old_key

    def test_cloud_is_first_when_api_key_present(self) -> None:
        old_key = os.environ.get("OMNIROUTE_API_KEY")
        os.environ["OMNIROUTE_API_KEY"] = "test-key-123"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                cfg = EngineConfig.default(repo_root=Path(tmp))
                self.assertEqual(cfg.providers[0].name, "omniroute")
                self.assertEqual(cfg.providers[1].name, "embedded-brain")
        finally:
            if old_key is None:
                os.environ.pop("OMNIROUTE_API_KEY", None)
            else:
                os.environ["OMNIROUTE_API_KEY"] = old_key

    def test_embedded_manager_detects_bundled_gguf_and_builds_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "resources" / "models").mkdir(parents=True)
            (root / "resources" / "bin").mkdir(parents=True)
            gguf = root / "resources" / "models" / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
            srv = root / "resources" / "bin" / "llama-server"
            gguf.write_bytes(b"GGUF")
            srv.write_bytes(b"ELF")

            mgr = EmbeddedBrainManager(root, port=11435)
            st = mgr.status()
            self.assertTrue(st.ready)
            cmd = mgr.build_command(srv, gguf, ctx_size=4096)
            self.assertIn("--ctx-size", cmd)
            self.assertIn("4096", cmd)
            self.assertIn("11435", cmd)


if __name__ == "__main__":
    unittest.main()
