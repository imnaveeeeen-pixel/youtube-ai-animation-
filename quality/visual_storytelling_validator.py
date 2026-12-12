"""Does the video actually tell the story? Checks the storyboard semantics and real rendered frames; a playable MP4 is not enough."""
import colorsys
from pathlib import Path

import numpy as np
from PIL import Image

from animation.identity import identity

PASS, WARNING, FAIL = "PASS", "WARNING", "FAIL"
CONCEPT_OBJECT_HINTS = {"decline": ("declining", "report"), "growth": ("rising",), "money": ("coin", "ticker", "number"), "health": ("scan", "clipboard"), "hardware": ("server", "chip"),
                        "ai_model": ("model", "neural"), "geography": ("globe", "route"), "conflict": ("resignation", "door"), "risk": ("warning", "shield"), "law": ("gavel", "document"),
                        "question": ("question",), "comparison": ("panels",), "cause": ("arrow",)}


def srgb(c):
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in c)


def hue_mask(img, rgb_linear, hue_tol=0.04, min_sat=0.3):
    """Pixels whose hue matches the target colour regardless of brightness (lighting changes brightness, not hue)."""
    h0 = colorsys.rgb_to_hsv(*srgb(rgb_linear))[0]
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    d = mx - mn
    sat = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(d == 0, 0, np.where(mx == r, ((g - b) / np.maximum(d, 1e-6)) % 6, np.where(mx == g, (b - r) / np.maximum(d, 1e-6) + 2, (r - g) / np.maximum(d, 1e-6) + 4))) / 6
    dh = np.minimum(abs(h - h0), 1 - abs(h - h0))
    return (dh < hue_tol) & (sat > min_sat) & (mx > 0.15)


def hue_share(img, rgb_linear, **kw):
    return float(hue_mask(img, rgb_linear, **kw).mean())


def _thick_rows(mask, min_width):
    return np.where(mask.sum(1) >= min_width)[0]


def protagonist_present(frame_path):
    """The locked hoodie colour must form a body-sized block (not a thin glowing line or a sky) with skin colour directly above it, where the head is."""
    from scipy import ndimage
    idn = identity.load()["identity"]
    img = Image.open(frame_path)
    hood = hue_mask(img, idn["clothing"]["top_color"])
    skin = hue_mask(img, idn["face"]["skin_tone"], hue_tol=0.07, min_sat=0.05)
    share = float(hood.mean())
    lab, n = ndimage.label(ndimage.binary_opening(hood, iterations=2))
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        if len(ys) < img.width * img.height * 0.004 or not (0.4 < w / h < 3.0) or w < img.width * 0.05:
            continue  # too small, or a line / wide band rather than a torso
        top, x0, x1 = ys.min(), xs.min(), xs.max()
        head = skin[max(0, top - int(w * 1.1)):top + 2, x0:x1 + 1]
        if head.size and head.mean() > 0.12:
            return True, share
    return False, share


def scene_relevance(scene, concepts):
    names = " ".join(o["type"] for o in scene["objects"]).lower()
    hits = [c for c in concepts if any(h in names for h in CONCEPT_OBJECT_HINTS.get(c, ()))]
    return bool(hits) or not concepts, hits


def validate(storyboard, understanding, frames=None):
    """frames: {scene_id: png path}. Returns (overall, checks)."""
    checks, scenes = [], storyboard["scenes"]
    segs = {s["segment_id"]: s for s in understanding["segments"]}
    off = [sc["scene_id"] for sc in scenes if not scene_relevance(sc, segs[sc["segment_id"]].get("concepts", []))[0]]
    checks.append(("scene_relevance", FAIL if len(off) > len(scenes) / 3 else WARNING if off else PASS, f"scenes without relevant objects: {off}"))
    combos = [(s["environment"]["type"], s["camera"]["shot"], s["kind"]) for s in scenes]
    rep = sum(1 for a, b in zip(combos, combos[1:]) if a == b)
    checks.append(("scene_diversity", FAIL if rep >= 2 else WARNING if rep else PASS, f"{len(set(combos))} distinct compositions, {rep} back-to-back repeats"))
    bad_t = [s["scene_id"] for s in scenes[1:] if s["transition"] == "continue" and not s["continues_previous"]]
    checks.append(("transitions", FAIL if bad_t else PASS, f"illogical: {bad_t}"))
    prot = [s for s in scenes if s.get("protagonist")]
    checks.append(("protagonist_not_forced", WARNING if len(prot) == len(scenes) and len(scenes) > 3 else PASS, f"protagonist in {len(prot)} of {len(scenes)} scenes"))
    run = 0
    for s in scenes:
        run = run + 1 if s["camera"]["movement"] == "static" else 0
        if run >= 4:
            checks.append(("camera_movement", WARNING, "four static scenes in a row"))
            break
    else:
        checks.append(("camera_movement", PASS, "camera varies"))
    if frames:
        missing = []
        for sc in prot:
            p = frames.get(sc["scene_id"])
            if not p or not protagonist_present(p)[0]:
                missing.append(sc["scene_id"])
        checks.append(("character_consistency", FAIL if missing else PASS, f"locked hoodie colour not found in: {missing}" if missing else "locked identity colours present in every protagonist frame"))
        flat = [k for k, p in frames.items() if np.asarray(Image.open(p).convert("L")).std() < 6]
        checks.append(("composition_readable", FAIL if flat else PASS, f"blank frames: {flat}"))
    s = {c[1] for c in checks}
    return ("FAIL" if FAIL in s else "WARNING" if WARNING in s else "PASS"), [{"name": n, "status": st, "detail": d} for n, st, d in checks]
