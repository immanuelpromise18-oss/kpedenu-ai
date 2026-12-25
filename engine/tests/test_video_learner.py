"""Tests for the YouTube & Local Video Learning Engine."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from engine.memory import MemoryStore
from engine.tools import ToolRegistry
from engine.tools.video_learner import parse_youtube_id, register_video_learner_tools


class TestVideoLearner(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "memory").mkdir()
        self.memory = MemoryStore(self.root / "test.db", self.root / "memory")
        self.tools = ToolRegistry()
        register_video_learner_tools(self.tools, self.root, self.memory)

    def tearDown(self) -> None:
        self.memory.close()
        self.tmp.cleanup()

    def test_youtube_id_parsing(self) -> None:
        self.assertEqual(parse_youtube_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(parse_youtube_id("https://youtu.be/dQw4w9WgXcQ?t=10"), "dQw4w9WgXcQ")
        self.assertEqual(parse_youtube_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertIsNone(parse_youtube_id("https://example.com/not-youtube"))

    def test_video_save_report_writes_markdown_and_memory(self) -> None:
        spec = self.tools.get("video.save_report")
        assert spec is not None
        raw = asyncio.run(
            spec.handler(
                {
                    "title": "Build Fast AI Agents",
                    "source": "https://youtu.be/dQw4w9WgXcQ",
                    "summary": "Teaches tool-calling loops and memory compaction.",
                    "key_lessons": ["Use FTS5 for fast recall", "Validate tool schemas"],
                    "implementation_steps": ["Add memory search", "Add unit tests"],
                }
            )
        )
        data = json.loads(raw)
        self.assertTrue(data["ok"])
        report_path = Path(data["report_path"])
        self.assertTrue(report_path.is_file())
        content = report_path.read_text(encoding="utf-8")
        self.assertIn("Build Fast AI Agents", content)
        self.assertIn("Use FTS5 for fast recall", content)

        # Verify lessons were indexed into long-term FTS5 memory
        hits = self.memory.search_memories("compaction")
        self.assertEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
