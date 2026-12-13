"""Draws one frame of a directed scene from its specification. The specification (not this file) decides what is in the scene and when it appears."""
import math
import random

from . import icons
from .figure import Figure, POSES, lerp_pose, point_pose

DIMS = {"short": (1080, 1920), "long": (1920, 1080)}
GROUND = {"short": 1360, "long": 800}
PALETTES = {  # mood -> (sky top, sky bottom, ground, accent)
    "calm": ((205, 228, 250), (245, 246, 250), (205, 212, 225), (36, 112, 235)), "alarm": ((60, 28, 40), (150, 60, 70), (50, 30, 38), (255, 210, 60)),
    "growth": ((200, 240, 225), (245, 252, 240), (180, 215, 195), (30, 160, 90)), "tech": ((26, 30, 66), (60, 56, 130), (30, 32, 70), (80, 220, 255)),
    "legal": ((235, 222, 200), (250, 245, 232), (200, 180, 150), (150, 40, 50)), "warm": ((255, 226, 190), (255, 246, 232), (230, 200, 165), (230, 100, 40)),
    "night": ((18, 20, 44), (40, 36, 90), (20, 22, 46), (255, 190, 70)),
}


def ease(f):
    f = min(1, max(0, f))
    return f * f * (3 - 2 * f)


def pop(t, start, dur=0.38):
    """0 before start, overshoots to 1.12 then settles at 1."""
    f = (t - start) / dur
    if f <= 0:
        return 0.0
    if f >= 1:
        return 1.0
    return ease(f / 0.6) * 1.12 if f < 0.6 else 1.12 - 0.12 * ((f - 0.6) / 0.4)


def backdrop(c, env, pal, seed, fmt, t, ground_on=True):
    top, bot, ground, accent = PALETTES[pal]
    c.gradient(top, bot)
    DW, DH = c.DW, c.DH
    g = GROUND[fmt]
    rnd = random.Random(seed)
    dark = pal in ("tech", "night", "alarm")
    ink = (235, 238, 250, 90) if dark else (60, 70, 100, 70)
    if env in ("city_skyline", "world_stage", "trading_floor"):
        x = -40
        while x < DW + 40:
            w = rnd.randint(110, 220)
            h = rnd.randint(260, 760 if fmt == "short" else 480)
            c.rect(x, g - h, x + w, g, fill=(*[int(v * 0.8) for v in ground], 255))
            for wy in range(int(g - h + 30), int(g - 30), 60):
                for wx in range(int(x + 20), int(x + w - 30), 44):
                    if rnd.random() < 0.45:
                        c.rect(wx, wy, wx + 18, wy + 26, fill=(255, 226, 140, 200))
            x += w + rnd.randint(-20, 14)
    elif env in ("server_room", "data_space"):
        for i in range(0, DW, 150):
            h = rnd.randint(500, 900) if env == "server_room" else rnd.randint(120, 300)
            if env == "server_room":
                c.rect(i + 16, g - h, i + 130, g, fill=(34, 38, 60), outline=(90, 100, 140), w=3)
                for ly in range(int(g - h + 30), int(g - 20), 44):
                    c.circle(i + 40, ly, 5, fill=(60, 220, 120) if rnd.random() < 0.8 else (230, 70, 70))
                    c.line([(i + 60, ly), (i + 112, ly)], (110, 120, 160), 3)
            else:
                for k in range(0, DH, 120):
                    c.line([(0, k), (DW, k)], (120, 130, 210, 40), 2)
                c.line([(i, 0), (i, g)], (120, 130, 210, 40), 2)
    elif env in ("corporate_office", "open_office", "research_lab"):
        for k in range(3):
            wx = 120 + k * (DW - 200) / 3 if fmt == "short" else 200 + k * 560
            c.rect(wx, g - 760 if fmt == "short" else g - 520, wx + 220, g - 420 if fmt == "short" else g - 250, fill=(190, 225, 250, 220) if env != "research_lab" else (225, 245, 240), outline=ink, w=4)
        c.line([(0, g - 120), (DW, g - 120)], ink, 3)
    elif env == "courtroom_hall":
        for i in range(0, DW, 260):
            c.rect(i + 60, g - 680, i + 130, g, fill=(250, 240, 220, 200), outline=ink, w=3)
    elif env == "split_stage":
        c.rect(0, 0, DW / 2, g, fill=(*accent, 28))
        c.rect(DW / 2, 0, DW, g, fill=(255, 255, 255, 40))
        c.line([(DW / 2, 0), (DW / 2, g)], ink, 4)
    if ground_on:
        c.rect(0, g, DW, DH, fill=ground)
        c.line([(0, g), (DW, g)], (*([30, 30, 40]), 160), 4)
    else:  # cutaways have no floor: slow drifting shapes give depth instead
        for k in range(14):
            px = (rnd.random() * DW + t * (14 + k * 3)) % DW
            py = (rnd.random() * DH + math.sin(t * 0.8 + k) * 20) % DH
            c.circle(px, py, 8 + rnd.random() * 26, fill=(*accent, 26))


def draw_elements(c, spec, t, fmt):
    DW, DH = c.DW, c.DH
    for e in spec["elements"]:
        st = e["at"]
        f = pop(t, st)
        if f <= 0:
            continue
        x, y = e["x"] * DW, e["y"] * DH
        s = e.get("size", 1) * f
        y += (1 - min(1, (t - st) / 0.3)) * 26
        p = min(1, (t - st) / e.get("grow", 1.3))
        if e["type"] == "text":
            c.text(x, y, e["label"], e.get("size", 60) * f, tuple(e.get("color", (24, 24, 32))), stroke=e.get("stroke", 0))
        elif e["type"] == "arrow":
            tx, ty = e["to"][0] * DW, e["to"][1] * DH
            a = (x, y)
            b = (x + (tx - x) * ease(p * 2), y + (ty - y) * ease(p * 2))
            c.arrow(a, b, tuple(e.get("color", (24, 24, 32))), 11, 36)
        else:
            fn = icons.ICONS[e["type"]]
            fn(c, x, y, s, p, label=e.get("label"))
            if e.get("caption"):
                c.text(x, y + s * 0.62, e["caption"][:22], 46 * min(1, f), (255, 255, 255) if spec["palette"] in ("tech", "night", "alarm") else (24, 24, 32), stroke=0)


def draw_figures(c, spec, t, fmt, words_now, mouth):
    g = GROUND[fmt]
    DW = c.DW
    drawn = []
    for fg in spec["figures"]:
        fig = Figure(fg["id"], fg.get("role"), fg.get("label"), fg.get("scale", 1.0), fg.get("facing", 1))
        x = fg["x"] * DW
        enter = fg.get("enter")
        if enter and t < enter["dur"]:  # walks in from off-screen, then settles
            f = ease(t / enter["dur"])
            x = enter["from"] * DW + (x - enter["from"] * DW) * f
            pose = "walk_a" if int(t * 4) % 2 == 0 else "walk_b"
            fig.draw(c, x, g, pose, fg.get("expression", "neutral"), None, t)
            continue
        pose = fg.get("pose", "stand")
        if fg.get("pose_to") and t > fg.get("pose_at", 0.0):
            a = POSES[pose]
            if fg.get("point_xy"):
                sx, sy = fig.joints(x, g, a)["sh"]
                b = point_pose(a, (sx, sy), (fg["point_xy"][0] * DW, fg["point_xy"][1] * c.DH), fg.get("point_side", "r"))
            else:
                b = POSES[fg["pose_to"]]
            f = (t - fg.get("pose_at", 0.0)) / 0.35
            pose = lerp_pose(a, b, min(1, f))
        fig.draw(c, x, g, pose, fg.get("expression", "neutral"), mouth if fg.get("speaks") else None, t)
        drawn.append((fig, x))
    return drawn


def draw_bubble(c, spec, t, fmt, drawn):
    b = spec.get("bubble")
    if not b or t < b["at"] or not drawn:
        return
    fig, x = drawn[0]
    g = GROUND[fmt]
    head_top = g - 406 * fig.scale - 44 * fig.scale
    text = b["text"]
    n = min(len(text), int((t - b["at"]) * 26))
    size = b.get("size", 54)
    lines = c.wrap(text, size, c.DW * 0.7)
    wmax = max(c.text_width(l, size) for l in lines) + 80
    hh = len(lines) * size * 1.25 + 50
    bx = min(max(x, wmax / 2 + 30), c.DW - wmax / 2 - 30)
    bottom = head_top - 46
    by = bottom - hh / 2
    ink = (24, 24, 32)
    c.rect(bx - wmax / 2, by - hh / 2, bx + wmax / 2, bottom, fill=(255, 255, 255), outline=ink, w=6, r=34)
    tx = min(max(x, bx - wmax / 2 + 70), bx + wmax / 2 - 70)
    c.poly([(tx - 22, bottom - 3), (tx + 22, bottom - 3), (x, head_top - 4)], fill=(255, 255, 255), outline=ink, w=6)
    c.rect(tx - 20, bottom - 9, tx + 20, bottom - 1, fill=(255, 255, 255))
    left = n
    for i, l in enumerate(lines):
        seg = text[sum(len(q) + 1 for q in lines[:i]):][:len(l)]
        seg = seg[:max(0, left)]
        left -= len(l) + 1
        if seg:
            c.text(bx - wmax / 2 + 40, by - hh / 2 + 25 + size * 0.62 + i * size * 1.25, seg, size, ink, anchor="lm")


def draw_card(c, card, t, pal):
    c.rect(0, 0, c.DW, c.DH, fill=(14, 14, 20))
    accent = PALETTES[pal][3]
    words = card["text"].split()
    lines = c.wrap(card["text"], card.get("size", 110), c.DW * 0.82)
    k = int(t / 0.22) + 1
    y0 = c.DH / 2 - (len(lines) - 1) * card.get("size", 110) * 0.65
    shown = 0
    for i, l in enumerate(lines):
        parts = l.split()
        x = c.DW / 2 - c.text_width(l, card.get("size", 110)) / 2
        for w in parts:
            shown += 1
            if shown <= k:
                col = accent if w.strip(".,?!").lower() in card.get("hot", ()) else (255, 255, 255)
                c.text(x, y0 + i * card.get("size", 110) * 1.3, w, card.get("size", 110), col, anchor="lm")
            x += c.text_width(w + " ", card.get("size", 110))


def camera(c, spec, t, dur):
    cam = spec["camera"]
    f = ease(t / max(dur, 0.1))
    z = cam["z0"] + (cam["z1"] - cam["z0"]) * f
    z *= 1 + 0.07 * max(0.0, 1 - t / 0.25)  # a quick settle at every cut keeps cuts from feeling dead
    for e in spec["elements"]:  # tiny push when something important appears
        d = t - e["at"]
        if e.get("punch") and 0 <= d < 0.3:
            z *= 1 + 0.035 * math.sin(d / 0.3 * math.pi)
    fx = cam["fx0"] + (cam["fx1"] - cam["fx0"]) * f
    fy = cam["fy0"] + (cam["fy1"] - cam["fy0"]) * f
    c.cam = (fx * c.DW, fy * c.DH, z)


def render_frame(c, spec, t, dur, fmt, mouth=None):
    c.cam = (c.DW / 2, c.DH / 2, 1.0)
    if spec.get("card"):
        draw_card(c, spec["card"], t, spec["palette"])
        return
    camera(c, spec, t, dur)
    backdrop(c, spec["environment"], spec["palette"], spec["seed"], fmt, t, ground_on=bool(spec["figures"]))
    draw_elements(c, spec, t, fmt)
    drawn = draw_figures(c, spec, t, fmt, None, mouth)
    draw_bubble(c, spec, t, fmt, drawn)
