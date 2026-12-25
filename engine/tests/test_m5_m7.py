"""Offline tests for M5 (Voice + Creative Studio skills) and M7 (Scheduler + Briefings)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine.memory import MemoryStore
from engine.scheduler import JobScheduler
from engine.skills import SkillRegistry
from engine.voice import LocalVoiceEngine, detect_voice_capabilities


class TestM5AndM7(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "memory").mkdir()
        self.memory = MemoryStore(self.root / "test.db", self.root / "memory")
        self.scheduler = JobScheduler(self.root / "test.db", self.memory)

    def tearDown(self) -> None:
        self.scheduler.close()
        self.memory.close()
        self.tmp.cleanup()

    def test_m5_voice_capabilities_and_barge_in(self) -> None:
        caps = detect_voice_capabilities()
        self.assertIsInstance(caps.stt_backend, str)
        self.assertIsInstance(caps.tts_backend, str)
        engine = LocalVoiceEngine()
        self.assertFalse(engine.stop_speaking())

    def test_m5_bundled_creative_studio_skills_load(self) -> None:
        repo_skills = Path(__file__).resolve().parents[2] / "skills"
        registry = SkillRegistry(repo_skills)
        names = {s.name for s in registry.list_index()}
        self.assertTrue({"daily-brief", "video-producer", "design-studio", "offline-curator"}.issubset(names))

    def test_m7_scheduler_and_daily_briefing(self) -> None:
        self.memory.enqueue_online_task("Generate Scene 4", "Run Google Flow Account #2 at 7 PM")
        jid = self.scheduler.create_job("Evening Catch-Up", "0 19 * * *", "Review pending online queue")
        jobs = self.scheduler.list_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], jid)

        brief = self.scheduler.generate_briefing()
        self.assertIn("Openskill Agent — Daily Briefing", brief)
        self.assertIn("Generate Scene 4", brief)
        self.assertIn("Evening Catch-Up", brief)

        self.assertTrue(self.scheduler.cancel_job(jid))
        self.assertEqual(len(self.scheduler.list_jobs()), 0)


if __name__ == "__main__":
    unittest.main()
