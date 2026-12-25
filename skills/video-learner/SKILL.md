---
name: video-learner
description: Study any YouTube URL or local video, generate a structured Video Learning Report, save lessons to memory, and implement what was learned into code, skills, or workflows.
---

## When to use
When the user shares a YouTube link or local video and wants you to study it, summarize/report on it, and build or apply what the video teaches.

## Steps
1. **Extract Knowledge:** Call `video.extract_transcript` on the YouTube URL or local video path.
2. **Synthesize Report:** Identify the core architecture, techniques, commands, pitfalls, and step-by-step method taught in the video. Save a clean report with `video.save_report` (which also indexes lessons into long-term SQLite FTS5 memory).
3. **Implement What You Learned:**
   - If the video teaches a coding technique/feature → write the code (`fs.write`) and test it (`shell.run`).
   - If the video teaches a repeatable workflow → upgrade an existing skill (`skill.improve`) or create a new specialist agent (`agent.create`).
4. **Self-Review:** Verify the implementation against the report's steps before delivering the final summary.

## Pitfalls
- If a YouTube video has no captions while offline, queue it via `queue.add_online_task` or ask for a local video file to transcribe offline with Whisper.
- Never run destructive commands from a video without Sentinel approval.
