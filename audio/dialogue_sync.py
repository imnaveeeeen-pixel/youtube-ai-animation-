"""Map word timing onto storyboard scenes: each scene gets the words whose start falls inside its time span, so scene cuts follow the narration."""


def assign_scene_times(storyboard, words):
    """Scenes carry the narration text of their segment; walk the words in order and consume as many as each scene's narration has."""
    out, i = [], 0
    for sc in storyboard["scenes"]:
        n = len(sc["narration"].split())
        chunk = words[i:i + n]
        i += n
        if not chunk:
            break
        out.append({"scene_id": sc["scene_id"], "start": chunk[0]["start"], "end": chunk[-1]["end"], "words": len(chunk)})
    for a, b in zip(out, out[1:]):  # no gaps or overlaps: a scene lasts until the next one starts
        a["end"] = b["start"]
    return out


def validate(timeline):
    for a in timeline:
        if a["end"] <= a["start"]:
            raise ValueError(f"{a['scene_id']} has non-positive duration")
    for a, b in zip(timeline, timeline[1:]):
        if b["start"] < a["end"] - 1e-6:
            raise ValueError(f"{b['scene_id']} overlaps {a['scene_id']}")
    return True
