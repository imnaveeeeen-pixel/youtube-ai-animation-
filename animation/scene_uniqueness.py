"""Compare scene specifications semantically and keep a history, so unrelated videos do not repeat the same visual story."""
import json
import re
from pathlib import Path

HISTORY = Path(__file__).resolve().parent.parent / "state" / "history" / "scene_history.json"


def tokens(scene):
    toks = {f"env:{scene['environment']['type']}", f"shot:{scene['camera']['shot']}", f"kind:{scene['kind']}"}
    toks |= {f"obj:{o['type']}" for o in scene["objects"]}
    if scene.get("protagonist"):
        toks.add(f"act:{scene['protagonist']['action']}")
    toks |= {f"w:{w}" for w in re.findall(r"[a-z]{4,}", scene["semantic_description"].lower())}
    return toks


def scene_similarity(a, b):
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / len(ta | tb) if ta | tb else 1.0


def compare_storyboards(a, b):
    """Mean best-match similarity of A's scenes against B, plus how many positions share an identical environment+shot+kind in order."""
    sa, sb = a["scenes"], b["scenes"]
    best = [max(scene_similarity(x, y) for y in sb) for x in sa]
    same_pos = sum(1 for x, y in zip(sa, sb) if (x["environment"]["type"], x["camera"]["shot"], x["kind"]) == (y["environment"]["type"], y["camera"]["shot"], y["kind"]))
    n = min(len(sa), len(sb)) or 1
    return {"mean_similarity": sum(best) / len(best), "identical_in_order": same_pos / n}


def is_repetitive(report, similarity=0.55, order=0.6):
    return report["mean_similarity"] >= similarity or report["identical_in_order"] >= order


def load_history(path=HISTORY):
    return json.loads(Path(path).read_text()) if Path(path).exists() else {"videos": []}


def check_against_history(storyboard, history, video_topic=None):
    out = []
    for h in history["videos"]:
        r = compare_storyboards(storyboard, {"scenes": h["scenes"]})
        out.append({"video_id": h["video_id"], "topic": h["topic"], **r, "repetitive": is_repetitive(r)})
    return out


def record(storyboard, video_id, topic, path=HISTORY):
    h = load_history(path)
    h["videos"] = [v for v in h["videos"] if v["video_id"] != video_id][-49:] + [{
        "video_id": video_id, "topic": topic,
        "scenes": [{k: s[k] for k in ("scene_id", "kind", "semantic_description", "environment", "objects", "camera", "protagonist", "narrative_purpose")} for s in storyboard["scenes"]]}]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(path).with_suffix(".tmp")
    tmp.write_text(json.dumps(h, indent=1))
    tmp.replace(path)
