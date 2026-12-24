# Recurring-character 2D visual production system

## Product decision

- Visual language: premium 2D animation, not a slideshow of vector icons.
- Character: one recurring host with a locked model sheet and stable proportions, clothing, palette and facial construction.
- Priority: balanced quality and render time.
- Release: every output remains private/unlisted until a human approves it.

## Why the current output misses the target

The existing `directed2d.py` renderer draws a scene from a small procedural drawing vocabulary. `direct.py` asks the director to arrange people, icons, props, labels and backdrops from that vocabulary. This is script-aware, but the visual ceiling is still the vocabulary: scenes tend to look like rearranged vector props, and a host face selected from a small set of static moods is not expressive character animation.

Do not try to solve this by adding hundreds more icons. The rendering primitive must change from "place props on a backdrop" to "compose an illustrated shot from layered artwork and animate the layers."

## Target architecture

### 1. Script-to-shot director

Split narration into story beats, not fixed-duration chunks. Every shot manifest must specify:

- narration span and exact spoken text;
- dramatic purpose (hook, reveal, explanation, contrast, consequence, transition);
- subject and physical action;
- location, era, weather, time of day and visual evidence;
- composition, foreground/midground/background layers;
- camera framing and movement;
- host presence, body pose, gaze, facial expression and gesture;
- entry/exit transition and target duration;
- asset provenance and factual-source IDs where applicable.

A shot must communicate one primary visual idea. Adjacent shots must not repeat the same composition unless repetition is an intentional story device.

### 2. Recurring host identity

The host is a persistent character asset, not a newly generated person in every scene. Create and approve a canonical model sheet before production:

- front, three-quarter, profile and back views;
- neutral, curious, skeptical, surprised, worried, excited, serious and empathetic expressions;
- mouth phoneme/viseme set for dialogue;
- eye direction, blink and brow controls;
- standing, sitting, walking, pointing, explaining and reacting poses;
- consistent clothing, silhouette, skin/hair colours and proportions.

Generate a reference sheet once, then use it as the image reference for every host pose/expression asset. Never ask an image model to redesign the host from a text prompt alone. Reject assets whose face, hair, outfit, body proportions or palette drift.

The host is a presenter/guide. Do not force the host into historical reenactments or every factual scene. Use the host in narration, transitions and reactions; show story-specific people and environments in the main visual.

### 3. Layered 2D artwork

Each shot should be built from separate assets/layers where possible:

- background/environment plate;
- distant atmosphere and parallax layers;
- subject/character layers;
- foreground objects;
- lighting, shadows and effects;
- typography/data overlays.

Prefer custom illustrated environments and subject artwork over generic icons. Reuse approved assets only when they genuinely fit the story. Keep source images and prompts in the shot asset manifest.

### 4. Animation and camera

Animate meaningful actions, not just scale/position of a complete still image:

- host: blink, eye dart, brow movement, mouth/viseme changes, head turns, torso lean, hand gestures and pose changes;
- scene: object movement, environmental motion, particles, light changes, reveals and collisions when story-relevant;
- camera: slow push/pull, pan, tracking, rack-like focus simulation, parallax and motivated reframing.

Use restrained motion. Avoid constant random movement, excessive zooms and the Ken Burns effect as the only animation.

### 5. Render strategy

Use a hybrid pipeline:
- AI-generated or artist-approved layered illustrations for shot artwork;
- reusable rigged host assets for expression and body animation;
- programmatic compositing/timing for deterministic output;
- FFmpeg for audio mix, subtitles and final encoding.

Keep heavy generation separate from final compositing. Render at preview resolution first; render final resolution only after QA. Do not make Blender a required dependency for the default 2D path.

### 6. Quality gates

A render is rejected if any of these fail:
- host identity drift across shots;
- face is static while the host is speaking for a sustained narration span;
- shot is a generic icon/card composition rather than a story-specific illustration;
- repeated shot composition without narrative reason;
- visible asset seams, clipping, unreadable text or broken anatomy;
- narration/viseme timing mismatch;
- audio clipping, silence gaps or subtitle timing errors;
- missing source/licence metadata;
- public publishing attempted before explicit human approval.

## Rollout

1. Build the canonical host model sheet and approve it manually.
2. Produce one 60–90 second proof-of-concept with 8–12 distinct shots.
3. Compare every shot against the narration and the host model sheet.
4. Fix the asset/animation pipeline before increasing video length.
5. Only then enable long-form production.

## Non-goals

- No automatic public publishing.
- No requirement to generate every frame with an AI video model.
- No guarantee that a low-cost setup can match a fully staffed animation studio.
- No replacing the existing production path until the new path passes the proof-of-concept gate.
