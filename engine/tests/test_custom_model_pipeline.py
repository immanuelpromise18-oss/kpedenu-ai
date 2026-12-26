"""Tests for Openskill custom model pipeline, updater-aware embedded brain, and website."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "training"))

from engine.providers.embedded import EmbeddedBrainManager  # noqa: E402
from generate_dataset import REQUIRED_TOOLS, generate_openskill_dataset  # noqa: E402
from install_gguf import install_gguf  # noqa: E402


class TestCustomModelPipelineAndWebsite(unittest.TestCase):
    def test_generate_dataset_covers_all_28_specialists_and_core_tools(self) -> None:
        expected_agents = sorted(
            d.name for d in (REPO_ROOT / "agents").iterdir() if d.is_dir() and (d / "agent.yaml").is_file()
        )
        self.assertGreaterEqual(len(expected_agents), 28)

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            stats = generate_openskill_dataset(REPO_ROOT, out_dir, val_ratio=0.1, seed=42)
            self.assertGreaterEqual(stats["total_examples"], 150)
            self.assertEqual(stats["validation_errors"], 0)
            self.assertEqual(stats["missing_required_tools"], [])

            train_path = out_dir / "train.jsonl"
            val_path = out_dir / "val.jsonl"
            full_path = out_dir / "openskill_sft.jsonl"
            self.assertTrue(train_path.is_file())
            self.assertTrue(val_path.is_file())

            records = [json.loads(line) for line in full_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            seen_agents = {r.get("specialist_id") for r in records}
            for agent_id in expected_agents:
                self.assertIn(agent_id, seen_agents, f"Missing specialist in dataset: {agent_id}")

            seen_tools = {t for r in records for t in r.get("tools_used", [])}
            for tool in REQUIRED_TOOLS:
                self.assertIn(tool, seen_tools, f"Missing tool in dataset: {tool}")

    def test_colab_notebook_is_valid_nbformat_v4(self) -> None:
        nb_path = REPO_ROOT / "training" / "Openskill_1_7B_Colab_FineTune.ipynb"
        self.assertTrue(nb_path.is_file())
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        self.assertEqual(nb.get("nbformat"), 4)
        cells = nb.get("cells", [])
        self.assertGreaterEqual(len(cells), 6)
        combined = "\n".join("".join(c.get("source", [])) for c in cells)
        self.assertIn("Qwen3-1.7B", combined)
        self.assertIn("SFTTrainer", combined)
        self.assertIn("save_pretrained_gguf", combined)

    def test_embedded_brain_prioritizes_openskill_gguf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            models_dir = root / "resources" / "models"
            models_dir.mkdir(parents=True)
            (models_dir / "a-generic-1.5b.gguf").write_bytes(b"GGUFgeneric")
            custom = models_dir / "openskill-1.7b-q4_k_m.gguf"
            custom.write_bytes(b"GGUFopenskill")

            mgr = EmbeddedBrainManager(root, port=11435)
            found = mgr.find_model_file()
            self.assertEqual(found, custom)

    def test_install_gguf_validates_magic_and_copies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_file = root / "bad.gguf"
            bad_file.write_bytes(b"NOT_GGUF_DATA")
            target_dir = root / "installed"
            with self.assertRaises(ValueError):
                install_gguf(bad_file, models_dir=target_dir)

            good_file = root / "openskill-1.7b-q4_k_m.gguf"
            good_file.write_bytes(b"GGUF\x03\x00\x00\x00mock")
            installed = install_gguf(good_file, models_dir=target_dir)
            self.assertTrue(installed.is_file())
            self.assertEqual(installed.read_bytes(), b"GGUF\x03\x00\x00\x00mock")

            # Also respects OPENSKILL_MODELS_DIR env var
            env_dir = root / "env_models"
            old_env = os.environ.get("OPENSKILL_MODELS_DIR")
            os.environ["OPENSKILL_MODELS_DIR"] = str(env_dir)
            try:
                installed_env = install_gguf(good_file)
                self.assertEqual(installed_env.parent, env_dir.resolve())
                self.assertTrue(installed_env.is_file())
            finally:
                if old_env is None:
                    os.environ.pop("OPENSKILL_MODELS_DIR", None)
                else:
                    os.environ["OPENSKILL_MODELS_DIR"] = old_env

    def test_website_files_and_all_28_specialists_present(self) -> None:
        expected_files = [
            REPO_ROOT / "website" / "index.html",
            REPO_ROOT / "website" / "styles.css",
            REPO_ROOT / "website" / "app.js",
            REPO_ROOT / "website" / "assets" / "logo.svg",
            REPO_ROOT / "website" / "README.md",
            REPO_ROOT / ".github" / "workflows" / "pages.yml",
        ]
        for path in expected_files:
            self.assertTrue(path.is_file(), f"Missing website artifact: {path}")

        html = (REPO_ROOT / "website" / "index.html").read_text(encoding="utf-8")
        self.assertIn("styles.css", html)
        self.assertIn("app.js", html)
        self.assertIn("assets/logo.svg", html)
        self.assertNotIn("/releases/tag/v1.0.2", html)
        self.assertIn('id="downloadModal"', html)

        js = (REPO_ROOT / "website" / "app.js").read_text(encoding="utf-8")
        expected_agents = sorted(
            d.name for d in (REPO_ROOT / "agents").iterdir() if d.is_dir() and (d / "agent.yaml").is_file()
        )
        for agent_id in expected_agents:
            self.assertIn(f'"{agent_id}"', js, f"Website missing specialist: {agent_id}")


if __name__ == "__main__":
    unittest.main()
