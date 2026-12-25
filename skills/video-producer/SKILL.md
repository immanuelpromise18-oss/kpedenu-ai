---
name: video-producer
description: Script, pace, and assemble realistic HD videos using ffmpeg and AI video studios (e.g., Google Flow) with zero speech cutoffs.
---

## When to use
When the user wants to plan, script, generate, stitch, normalize audio, or publish a video.

## Steps
1. **Strict Pacing Rule:** Keep 8-second AI video clips to 10–13 words max, and 15-second clips to 20–22 words max, leaving 2+ seconds of natural pause/smile at the end.
2. **Master Consistency:** Always reuse the exact same studio + character reference assets and realistic broadcast prompt style across scenes.
3. **Local Assembly (`ffmpeg`, 100% offline):**
   - Probe clip dimensions/fps before concatenation.
   - Normalize audio loudness to `-14 LUFS` for YouTube/broadcast.
   - Export clean 720p/1080p MP4 with H.264 + AAC.
4. **Offline Queue:** If cloud video generation or YouTube upload is needed while offline (6 AM – 7 PM), save the scripts and queue the upload via `queue.add_online_task`.

## Pitfalls
- Never mix 360p clips with 720p/1080p master scenes.
- Never publish or delete remote videos without explicit user approval.
