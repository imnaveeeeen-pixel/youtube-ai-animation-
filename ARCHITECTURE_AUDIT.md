# Architecture audit (branch feature/claude-youtube-manager)

Audit of `main` at the start of this branch. Main keeps running the live channel; this branch never touches it.

## Existing modules
| Module | Responsibility |
|---|---|
| pipeline.py (~1100 lines) | News fetch, breakout ranking, script prompts, Gemini calls, TTS, render, YouTube upload, history, breaking/evergreen modes |
| scenes.py / story.py | Procedural cartoon scene engine, beat planner and frame renderer |
| visuals.py / longform.py | Shorts and long-form frame and audio assembly, ffmpeg encode (old looks kept as fallback) |
| tts.py | edge-tts voices with Kokoro fallback |
| set_thumbnail.py, channel_status.py | Thumbnail upload, public status check |
| .github/workflows | ai-shorts, ai-long, ai-evergreen, ai-breaking (live); other niches disabled |

## Data flow today
News RSS + Hacker News -> rank (buzz) -> Gemini script -> TTS -> story beats -> frames -> ffmpeg -> resumable upload (private + publishAt) -> thumbnail -> state/history_ai.json (committed by the workflow).

## Working
Sample render (`python pipeline.py --sample`, 1080x1920, 30 s) passes. Live uploads, thumbnails, breaking/evergreen modes run on main.

## Gaps against the spec
- No unit tests existed before this branch.
- Storage is a JSON history file, not a database (this branch adds SQLite beside it).
- Upload happens automatically (private + publishAt): there is no approval gate on main. Spec default is PUBLISH_ENABLED=false / approval required, implemented here as a gate in `Manager.can_publish`, not yet wired into main's uploader.
- Scene failures in `story._picture` fall back to a plain office without being recorded. The spec wants fallbacks reported.
- No storyboard JSON, no SRT/VTT, no analytics API, no dashboard or HTTP API yet.

## Risks
- GitHub cron is unreliable (scheduled runs skipped); an external trigger is needed.
- edge-tts is an unofficial service; Kokoro is the safe fallback.
- Changing the uploader on main could break the live channel, so integration happens only after tests pass on this branch and the owner agrees.

## Migration plan
New packages (config, youtube_manager, animation, quality) are added next to the existing modules. Old modules are imported, not rewritten. See IMPLEMENTATION_REPORT.md for status.
