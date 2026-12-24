# Custom scene generator

This is the required production behaviour for the new visual path. A scene is authored from the meaning of the narration, not selected from a fixed template library.

## Format contracts

The machine-readable limits live in `video_formats.json`.

- Shorts: 1080x1920, 30 fps, 9:16, strictly below 25 seconds, usually 6–10 shots. Keep narration around 38–52 words; the final timeline validator is authoritative.
- Long-form: 1920x1080, 30 fps, 16:9, target 480 seconds with ±15 seconds tolerance, usually 60–90 shots. Aim for 1,000–1,200 narration words, then adjust to measured voice duration.
- Do not stretch a Short into a long video or simply crop the long-form render. Each format receives its own composition and shot plan.

## Generator stages

1. **Narrative beat extraction** — split the approved script into hook, setup, question, evidence, explanation, turning point, consequence and ending. Preserve exact narration spans.
2. **Shot direction** — for every beat, produce a distinct shot with subject, action, location, era, environment, emotional intention, framing, lens-like perspective, camera movement, lighting, colour palette, foreground/midground/background and transition.
3. **Asset plan** — specify custom illustrated environment plates, character/prop assets, layers, asset prompts, reference images and provenance. Reuse the approved host model sheet; do not regenerate the host identity from text alone.
4. **Artwork generation** — generate original 2D illustration assets per shot or coherent multi-shot environment sets. The prompt must describe the actual event/object/action in the narration. A generic icon or text card is not an acceptable substitute.
5. **Animation direction** — define per-layer movement and timing: character pose, eye gaze, blink, brows, expression, mouth/viseme cues, gestures, object action, particles, lighting and camera move.
6. **Continuity pass** — verify host identity, costume, scene geography, prop continuity, era accuracy, colour/style consistency and no accidental duplicate compositions.
7. **Render and QA** — preview at reduced resolution; reject generic slideshow output, static talking head, repeated shots, face drift, broken anatomy, bad text, timing errors or unsupported factual imagery.

## Shot manifest additions

Each shot should include:
- `narration_start`, `narration_end`, `narration_text`;
- `story_beat`, `dramatic_purpose`, `visual_description`;
- `composition`, `camera`, `lighting`, `colour_palette`;
- `layers[]` with asset IDs, z-order and motion;
- `host` when the presenter appears, including canonical reference, pose, expression, gaze, action and viseme timing;
- `asset_provenance[]` and factual source IDs.

The host is a recurring presenter, not a mandatory character in every shot. Use story-specific people and locations when the narration is about them. Keep the host model consistent whenever shown.

## Timing rules

- Plan shot duration against measured narration timestamps, not a fixed number of seconds per paragraph.
- Shorts use fast but readable cuts; do not exceed 24.9 seconds including intro/outro.
- Long-form uses visual changes roughly every 3–9 seconds, with occasional longer establishing shots only when justified.
- The final output duration must be validated after voice generation and edit assembly.

## Engineering constraints

- Keep the existing pipeline operational while this path is built.
- Treat the current procedural icon/prop renderer as a fallback or debugging tool, not the high-end visual output.
- Use AI-generated illustrated plates plus deterministic 2D compositing and rigged host animation. Generate only the assets needed for a shot; cache approved assets.
- No paid API or model may be assumed available. Provider integrations must be configurable and report missing credentials clearly.
- Never auto-publish publicly. Require a human approval gate.
