"""Turn narrative understanding into a storyboard of scene specifications.

The director decides per segment whether the protagonist is on screen, whether to cut away to an object, diagram, map or metaphor, which shot to use and
how the camera moves. Decisions depend on the segment content and on what was just shown (so shots do not repeat, and the protagonist is not forced into every shot).
"""
from animation.identity import identity

CUTAWAYS = {"decline": "diagram", "growth": "diagram", "money": "object_focus", "geography": "map", "ai_model": "diagram", "hardware": "object_focus",
            "health": "object_focus", "conflict": "metaphor", "risk": "metaphor", "law": "object_focus", "question": "metaphor", "comparison": "diagram", "people": "wide", "cause": "diagram"}
EXPRESSION = {"serious": "serious", "worried": "worried", "excited": "excited", "curious": "curious", "neutral": "neutral"}
POSE = {"points_at_decline": "point", "gestures_upward": "explain", "reacts_with_concern": "think", "warns_viewer": "point", "asks_viewer": "think", "explains": "explain"}
SHOTS_PROTAG = ["medium", "close_up", "over_the_shoulder", "medium_wide"]
SHOTS_CUT = {"diagram": ["object_focus", "wide"], "object_focus": ["object_focus", "close_up"], "map": ["wide", "establishing"], "metaphor": ["wide", "object_focus"], "wide": ["establishing", "wide"]}


def direct(understanding, fmt="short", seconds_per_segment=None):
    pr = identity.verify_lock()
    scenes, since_protag, last_shot, last_env = [], 99, None, None
    segs = understanding["segments"]
    for i, seg in enumerate(segs):
        cs = seg.get("concepts") or []
        cut = next((CUTAWAYS[c] for c in cs if c in CUTAWAYS), None)
        role = seg.get("role")
        has_protag = bool(seg.get("characters"))
        # protagonist anchors the hook and ending, introduces ideas after two cutaways, and sits out a segment when an object explains it better
        show_protag = has_protag and (role in ("hook", "ending") or since_protag >= 2 or cut is None)
        if show_protag and cut and role not in ("hook", "ending") and since_protag < 2:
            show_protag = False
        kind = "protagonist" if show_protag else (cut or "object_focus")
        pool = SHOTS_PROTAG if show_protag else SHOTS_CUT.get(kind, ["wide"])
        shot = next((s for s in pool if s != last_shot), pool[0])
        env = seg["environment"]
        spec = {
            "scene_id": f"scene_{i + 1:03d}", "segment_id": seg["segment_id"], "narration": seg["narration"], "kind": kind,
            "semantic_description": seg["visual_concept"], "narrative_purpose": seg["transition_reason"], "visual_metaphor": kind == "metaphor",
            "environment": {"type": env, "description": seg["visual_concept"]},
            "objects": [{"type": o, "animation": "highlight" if j == 0 else "appear"} for j, o in enumerate(seg["objects"])],
            "camera": {"shot": shot, "movement": seg.get("camera_direction", "static"), "format": fmt},
            "lighting": {"mood": {"serious": "dramatic", "worried": "dramatic", "excited": "bright"}.get(seg["emotional_tone"], "professional"), "key_light": "soft"},
            "continues_previous": env == last_env and i > 0,
            "transition": "cut" if i == 0 else "continue" if env == last_env else "dissolve",
            "protagonist": None, "numbers": seg.get("numbers") or [],
        }
        if show_protag:
            spec["protagonist"] = {"character_id": pr["character_id"], "action": seg["character_action"], "pose": POSE.get(seg["character_action"], "explain"),
                                   "expression": EXPRESSION.get(seg["emotional_tone"], "neutral"), "position": [0, 0, 0]}
            identity.validate_scene_character(spec["protagonist"], pr)
        since_protag = 0 if show_protag else since_protag + 1
        last_shot, last_env = shot, env
        scenes.append(spec)
    return {"engine": understanding.get("engine"), "format": fmt, "topic": understanding.get("main_topic"), "scenes": scenes}
