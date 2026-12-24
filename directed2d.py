"""Draws a scene from a DRAWING PLAN written for that script (by a director, human or AI), not from a template.

A plan scene = a backdrop + a list of elements placed anywhere (people, robots, screens, signs, icons, arrows, crowds, text cards) + a camera move.
The toolbox is fixed (like a box of crayons); what is drawn, where, and in what order comes from the plan, so every script gets its own pictures.
Positions are fractions of the frame (x: 0 left to 1 right, y: 0 top to 1 bottom; for people and objects y is where they stand/rest).
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw

import scenes as S
import toolbox as TB
from scenes import INK, Pen, hand_font

BASIC_BACKDROPS = ("room", "outdoor", "city", "tech", "stage", "plain", "black")
BACKDROPS = BASIC_BACKDROPS + tuple(TB.ROOMS)
ICONS = ("warning", "lock", "shield", "gear", "globe", "document", "door", "clock", "phone", "building", "chip", "brain", "question", "check", "cross", "magnifier",
         "megaphone", "bolt", "cloud", "lightbulb", "flag", "bell", "hourglass", "pause", "calendar", "comment", "heart", "dollar", "fire", "eye", "money_bag", "scale", "rocket", "star", "arrow_up", "arrow_down")
TYPES = ("person", "robot", "screen", "sign", "text_card", "icon", "label", "arrow", "crowd", "desk", "rack", "coins", "quote", "bar_race", "progress", "skyline", "link", "photo", "prop", "sketch", "pile")
SCREEN_KINDS = ("browser", "chat", "chart", "number", "code", "text")
MOVES = ("push", "pull", "pan_left", "pan_right", "still")


def ease(x):
    """Smoothstep: starts and ends gently."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


ENTER = 0.24  # seconds a new element takes to fade and settle in


class PlanError(ValueError):
    pass


def rgb(c, default):
    """A colour as the director may write it: [r,g,b], "#rrggbb" or "#rgb". Anything else gives the default."""
    if not c:
        return default
    try:
        if isinstance(c, str):
            h = c.strip().lstrip("#")
            if len(h) == 3:
                h = "".join(ch * 2 for ch in h)
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) == 6 else default
        return tuple(max(0, min(255, int(v))) for v in c)
    except (TypeError, ValueError):
        return default


def validate_scene(sc):
    """Reject plans the renderer cannot draw or that would look broken. Returns the scene."""
    if not isinstance(sc.get("elements"), list) or not sc["elements"]:
        raise PlanError(f"{sc.get('scene_id')}: no elements")
    if sc.get("backdrop", {}).get("kind", "room") not in BACKDROPS:
        raise PlanError(f"{sc.get('scene_id')}: unknown backdrop {sc['backdrop']['kind']!r}")
    if len(sc["elements"]) > 9:
        raise PlanError(f"{sc.get('scene_id')}: too many elements ({len(sc['elements'])}); keep the picture readable")
    speakers = 0
    for e in sc["elements"]:
        if e.get("type") not in TYPES:
            raise PlanError(f"{sc['scene_id']}: unknown element type {e.get('type')!r}")
        if e["type"] in ("prop", "pile") and not e.get("name"):
            raise PlanError(f"{sc['scene_id']}: {e['type']} needs a name")
        if e["type"] == "sketch" and not TB.clean_sketch(e.get("shapes")):
            raise PlanError(f"{sc['scene_id']}: sketch has no valid shapes")
        if e["type"] == "icon" and e.get("name") not in ICONS:
            raise PlanError(f"{sc['scene_id']}: unknown icon {e.get('name')!r}")
        if e["type"] == "screen" and e.get("kind", "browser") not in SCREEN_KINDS:
            raise PlanError(f"{sc['scene_id']}: unknown screen kind {e.get('kind')!r}")
        if e["type"] == "person" and e.get("who", "host") not in S.CAST:
            raise PlanError(f"{sc['scene_id']}: unknown person {e.get('who')!r}")
        for k in ("x", "y"):
            if k in e and not -0.1 <= float(e[k]) <= 1.1:
                raise PlanError(f"{sc['scene_id']}: {e['type']} {k}={e[k]} is off screen")
        speakers += bool(e.get("speaker"))
    if speakers > 1:
        raise PlanError(f"{sc['scene_id']}: only one speaker per scene")
    if sc.get("camera", {}).get("move", "still") not in MOVES:
        raise PlanError(f"{sc['scene_id']}: unknown camera move")
    return sc


# ---------------- text ----------------
def wrap(pen, text, size, maxw):
    f = hand_font(pen.p(size))
    lines, cur = [], ""
    for w in str(text).split():
        t = (cur + " " + w).strip()
        if f.getlength(t) > pen.p(maxw) and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def block(pen, x, y, text, size, fill=INK, maxw=300, lead=1.18, anchor="mm"):
    lines = wrap(pen, text, size, maxw)
    y0 = y - (len(lines) - 1) * size * lead / 2
    for i, l in enumerate(lines):
        pen.text(x, y0 + i * size * lead, l, size, fill, anchor=anchor)
    return len(lines) * size * lead


# ---------------- backdrops ----------------
def backdrop(pen, b):
    kind = b.get("kind", "room")
    DW, DH = pen.DW, pen.DH
    if kind in TB.ROOMS:
        TB.rooms.draw(pen, kind, b)
        return
    wall, floor = rgb(b.get("wall"), (214, 226, 238)), rgb(b.get("floor"), (168, 140, 112))
    if kind == "room":
        S.room(pen, wall, floor, night=b.get("night", False), with_window=b.get("window", True))
    elif kind == "outdoor":
        pen.gradient(rgb(b.get("top"), (120, 190, 250)), rgb(b.get("bottom"), (210, 235, 255)), 0, DH * 0.78)
        pen.rect(0, DH * 0.78, DW, DH, rgb(b.get("floor"), (110, 180, 110)), w=0)
        pen.line([(0, DH * 0.78), (DW, DH * 0.78)], INK, 4)
        pen.ellipse(DW * 0.84, DH * 0.12, 38, 38, (255, 220, 90), w=3)
        for cx, cy in ((0.2, 0.15), (0.55, 0.09)):
            for dx, rr in ((-30, 24), (0, 34), (34, 24)):
                pen.ellipse(DW * cx + dx, DH * cy, rr * 1.3, rr, (255, 255, 255), w=0)
    elif kind == "city":
        night = b.get("night", True)
        pen.gradient((20, 24, 52) if night else (150, 200, 245), (70, 70, 120) if night else (225, 238, 252), 0, DH * 0.8)
        for i in range(9):
            bw = DW / 8.5
            bh = DH * (0.2 + 0.28 * (((i * 5 + 3) % 7) / 7))
            x0 = i * bw * 0.98
            pen.rect(x0, DH * 0.78 - bh, x0 + bw, DH * 0.78, (44, 50, 80) if night else (120, 135, 165))
            for r in range(int(bh // 34)):
                for c in range(int(bw // 26)):
                    if (i + r * 3 + c) % 3:
                        pen.rect(x0 + 8 + c * 24, DH * 0.78 - bh + 10 + r * 32, x0 + 22 + c * 24, DH * 0.78 - bh + 30 + r * 32, (250, 224, 130) if night else (200, 225, 250), w=0)
        pen.rect(0, DH * 0.78, DW, DH, (50, 54, 66), w=0)
        pen.line([(0, DH * 0.78), (DW, DH * 0.78)], INK, 4)
    elif kind == "tech":
        pen.gradient(rgb(b.get("top"), (14, 22, 52)), rgb(b.get("bottom"), (34, 56, 110)), 0, DH)
        for i in range(int(DW // 40) + 1):
            for j in range(int(DH // 40) + 1):
                pen.ellipse(i * 40 + 20, j * 40 + 20, 2.2, 2.2, (110, 170, 240), w=0)
        pen.rect(0, DH * 0.8, DW, DH, (22, 34, 70), w=0)
        pen.line([(0, DH * 0.8), (DW, DH * 0.8)], (110, 170, 240), 3)
    elif kind == "stage":
        pen.rect(0, 0, DW, DH, wall, w=0)
        pen.rect(0, DH * 0.78, DW, DH, floor, w=0)
        for cx in (0.25, 0.75):
            pen.poly([(DW * cx - 8, 0), (DW * cx + 8, 0), (DW * cx + 110, DH * 0.78), (DW * cx - 110, DH * 0.78)], tuple(min(255, c + 24) for c in wall), w=0)
        pen.line([(0, DH * 0.78), (DW, DH * 0.78)], INK, 4)
    elif kind == "plain":
        pen.rect(0, 0, DW, DH, wall, w=0)
    else:
        pen.rect(0, 0, DW, DH, (8, 8, 12), w=0)


# ---------------- icons ----------------
def icon(pen, name, cx, cy, r, col=None):
    c = rgb(col, None)
    if name == "warning":
        pen.poly([(cx, cy - r), (cx + r * 1.1, cy + r * 0.85), (cx - r * 1.1, cy + r * 0.85)], c or (250, 200, 40))
        pen.text(cx, cy + r * 0.25, "!", r * 1.2, INK)
    elif name == "lock":
        pen.arc(cx, cy - r * 0.2, r * 0.55, r * 0.7, 180, 360, w=max(3, r * 0.18))
        pen.rect(cx - r * 0.8, cy - r * 0.15, cx + r * 0.8, cy + r * 0.9, c or (240, 190, 60), r=8)
        pen.ellipse(cx, cy + r * 0.3, r * 0.12, r * 0.12, INK, w=0)
    elif name == "shield":
        pen.poly([(cx - r * 0.85, cy - r * 0.8), (cx + r * 0.85, cy - r * 0.8), (cx + r * 0.8, cy + r * 0.1), (cx, cy + r), (cx - r * 0.8, cy + r * 0.1)], c or (70, 140, 230))
        pen.line([(cx - r * 0.35, cy), (cx - r * 0.05, cy + r * 0.3), (cx + r * 0.45, cy - r * 0.3)], (255, 255, 255), max(4, r * 0.18))
    elif name == "gear":
        pts = []
        for i in range(16):
            a = i * math.pi / 8
            rr = r if i % 2 == 0 else r * 0.78
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        pen.poly(pts, c or (150, 160, 175))
        pen.ellipse(cx, cy, r * 0.35, r * 0.35, (240, 240, 244))
    elif name == "globe":
        pen.ellipse(cx, cy, r, r, c or (70, 150, 220))
        pen.ellipse(cx, cy, r * 0.45, r, (70, 150, 220), w=2)
        pen.line([(cx - r, cy), (cx + r, cy)], INK, 2)
        pen.ellipse(cx - r * 0.35, cy - r * 0.2, r * 0.28, r * 0.35, (110, 200, 120), w=0)
        pen.ellipse(cx + r * 0.4, cy + r * 0.3, r * 0.22, r * 0.3, (110, 200, 120), w=0)
    elif name == "document":
        pen.poly([(cx - r * 0.7, cy - r), (cx + r * 0.3, cy - r), (cx + r * 0.7, cy - r * 0.6), (cx + r * 0.7, cy + r), (cx - r * 0.7, cy + r)], c or (250, 248, 238))
        for i in range(4):
            pen.line([(cx - r * 0.45, cy - r * 0.3 + i * r * 0.32), (cx + r * 0.45, cy - r * 0.3 + i * r * 0.32)], (140, 140, 150), 3)
    elif name == "door":
        pen.rect(cx - r * 0.6, cy - r, cx + r * 0.6, cy + r, c or (140, 90, 56), r=6)
        pen.ellipse(cx + r * 0.35, cy + r * 0.1, r * 0.09, r * 0.09, (250, 210, 90), w=2)
    elif name == "clock":
        pen.ellipse(cx, cy, r, r, (250, 250, 245))
        pen.line([(cx, cy), (cx, cy - r * 0.65)], INK, max(3, r * 0.1))
        pen.line([(cx, cy), (cx + r * 0.45, cy + r * 0.2)], INK, max(3, r * 0.1))
    elif name == "phone":
        pen.rect(cx - r * 0.5, cy - r, cx + r * 0.5, cy + r, (50, 54, 66), r=12)
        pen.rect(cx - r * 0.4, cy - r * 0.8, cx + r * 0.4, cy + r * 0.75, c or (90, 190, 230), r=4, w=0)
    elif name == "building":
        pen.rect(cx - r * 0.7, cy - r, cx + r * 0.7, cy + r, c or (120, 140, 175))
        for i in range(3):
            for j in range(4):
                pen.rect(cx - r * 0.5 + i * r * 0.4, cy - r * 0.8 + j * r * 0.42, cx - r * 0.32 + i * r * 0.4, cy - r * 0.55 + j * r * 0.42, (250, 230, 140), w=0)
    elif name == "chip":
        for i in range(4):
            for sx in (-1, 1):
                pen.line([(cx + sx * r * 0.6, cy - r * 0.45 + i * r * 0.3), (cx + sx * r * 0.95, cy - r * 0.45 + i * r * 0.3)], INK, 4)
        pen.rect(cx - r * 0.65, cy - r * 0.65, cx + r * 0.65, cy + r * 0.65, c or (50, 60, 80), r=6)
        pen.rect(cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3, (230, 190, 70), r=3, w=2)
    elif name == "brain":
        for dx in (-0.35, 0.35):
            pen.ellipse(cx + r * dx, cy, r * 0.62, r * 0.8, c or (240, 150, 170))
        pen.line([(cx, cy - r * 0.7), (cx, cy + r * 0.7)], INK, 3)
        pen.arc(cx - r * 0.35, cy - r * 0.1, r * 0.3, r * 0.3, 200, 340, w=3)
        pen.arc(cx + r * 0.35, cy + r * 0.2, r * 0.3, r * 0.3, 20, 160, w=3)
    elif name == "question":
        pen.ellipse(cx, cy, r, r, c or (250, 200, 50))
        pen.text(cx, cy + r * 0.05, "?", r * 1.5, INK)
    elif name in ("check", "cross"):
        pen.ellipse(cx, cy, r, r, c or ((70, 190, 110) if name == "check" else (225, 70, 70)))
        if name == "check":
            pen.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], (255, 255, 255), max(4, r * 0.2))
        else:
            pen.line([(cx - r * 0.4, cy - r * 0.4), (cx + r * 0.4, cy + r * 0.4)], (255, 255, 255), max(4, r * 0.2))
            pen.line([(cx + r * 0.4, cy - r * 0.4), (cx - r * 0.4, cy + r * 0.4)], (255, 255, 255), max(4, r * 0.2))
    elif name == "magnifier":
        pen.ellipse(cx - r * 0.15, cy - r * 0.15, r * 0.65, r * 0.65, (200, 235, 250), w=max(4, r * 0.12))
        pen.line([(cx + r * 0.3, cy + r * 0.3), (cx + r * 0.9, cy + r * 0.9)], INK, max(5, r * 0.2))
    elif name == "megaphone":
        pen.poly([(cx - r * 0.7, cy - r * 0.25), (cx + r * 0.2, cy - r * 0.25), (cx + r * 0.9, cy - r * 0.8), (cx + r * 0.9, cy + r * 0.8), (cx + r * 0.2, cy + r * 0.25), (cx - r * 0.7, cy + r * 0.25)], c or (230, 80, 70))
    elif name == "bolt":
        pen.poly([(cx + r * 0.2, cy - r), (cx - r * 0.55, cy + r * 0.1), (cx - r * 0.05, cy + r * 0.1), (cx - r * 0.25, cy + r), (cx + r * 0.6, cy - r * 0.2), (cx + r * 0.05, cy - r * 0.2)], c or (255, 214, 10))
    elif name == "cloud":
        for dx, dy, rr in ((-0.5, 0.1, 0.5), (0, -0.2, 0.65), (0.55, 0.1, 0.5)):
            pen.ellipse(cx + r * dx, cy + r * dy, r * rr, r * rr, c or (235, 240, 248))
        pen.rect(cx - r * 0.5, cy, cx + r * 0.6, cy + r * 0.6, c or (235, 240, 248), w=0)
    elif name == "lightbulb":
        pen.ellipse(cx, cy - r * 0.2, r * 0.7, r * 0.7, c or (255, 232, 110))
        pen.rect(cx - r * 0.3, cy + r * 0.45, cx + r * 0.3, cy + r * 0.85, (150, 155, 165), r=4)
    elif name == "flag":
        pen.line([(cx - r * 0.6, cy - r), (cx - r * 0.6, cy + r)], INK, max(4, r * 0.12))
        pen.poly([(cx - r * 0.6, cy - r), (cx + r * 0.8, cy - r * 0.5), (cx - r * 0.6, cy)], c or (225, 60, 60))
    elif name == "bell":
        pen.poly([(cx - r * 0.7, cy + r * 0.5), (cx - r * 0.5, cy - r * 0.3), (cx, cy - r * 0.8), (cx + r * 0.5, cy - r * 0.3), (cx + r * 0.7, cy + r * 0.5)], c or (250, 200, 60))
        pen.ellipse(cx, cy + r * 0.7, r * 0.2, r * 0.2, INK, w=0)
    elif name == "hourglass":
        pen.poly([(cx - r * 0.6, cy - r), (cx + r * 0.6, cy - r), (cx, cy)], c or (250, 220, 130))
        pen.poly([(cx - r * 0.6, cy + r), (cx + r * 0.6, cy + r), (cx, cy)], c or (250, 220, 130))
        pen.line([(cx - r * 0.7, cy - r), (cx + r * 0.7, cy - r)], INK, 5)
        pen.line([(cx - r * 0.7, cy + r), (cx + r * 0.7, cy + r)], INK, 5)
    elif name == "pause":
        pen.ellipse(cx, cy, r, r, c or (70, 140, 230))
        for sx in (-0.28, 0.28):
            pen.rect(cx + r * sx - r * 0.12, cy - r * 0.42, cx + r * sx + r * 0.12, cy + r * 0.42, (255, 255, 255), w=0)
    elif name == "calendar":
        pen.rect(cx - r * 0.85, cy - r * 0.8, cx + r * 0.85, cy + r * 0.9, (252, 252, 248), r=8)
        pen.rect(cx - r * 0.85, cy - r * 0.8, cx + r * 0.85, cy - r * 0.2, c or (225, 70, 70), r=8)
    elif name == "comment":
        pen.rect(cx - r * 0.9, cy - r * 0.7, cx + r * 0.9, cy + r * 0.45, c or (250, 250, 252), r=r * 0.3)
        pen.poly([(cx - r * 0.4, cy + r * 0.4), (cx - r * 0.7, cy + r * 0.95), (cx, cy + r * 0.4)], c or (250, 250, 252), w=2)
        for dx in (-0.4, 0, 0.4):
            pen.ellipse(cx + r * dx, cy - r * 0.12, r * 0.08, r * 0.08, INK, w=0)
    elif name == "heart":
        pen.ellipse(cx - r * 0.35, cy - r * 0.25, r * 0.5, r * 0.5, c or (230, 60, 90))
        pen.ellipse(cx + r * 0.35, cy - r * 0.25, r * 0.5, r * 0.5, c or (230, 60, 90))
        pen.poly([(cx - r * 0.82, cy - r * 0.05), (cx + r * 0.82, cy - r * 0.05), (cx, cy + r * 0.95)], c or (230, 60, 90))
    elif name == "dollar":
        pen.ellipse(cx, cy, r, r, c or (240, 196, 80))
        pen.text(cx, cy, "$", r * 1.3, (140, 96, 30))
    elif name == "fire":
        pen.poly([(cx, cy - r), (cx + r * 0.6, cy), (cx + r * 0.45, cy + r * 0.8), (cx - r * 0.45, cy + r * 0.8), (cx - r * 0.6, cy), (cx - r * 0.15, cy - r * 0.3)], c or (245, 120, 40))
        pen.poly([(cx, cy), (cx + r * 0.3, cy + r * 0.5), (cx - r * 0.3, cy + r * 0.5)], (255, 220, 90), w=0)
    elif name == "eye":
        pen.ellipse(cx, cy, r, r * 0.55, (252, 252, 252))
        pen.ellipse(cx, cy, r * 0.32, r * 0.32, c or (70, 120, 200))
        pen.ellipse(cx, cy, r * 0.14, r * 0.14, INK, w=0)
    elif name == "money_bag":
        pen.ellipse(cx, cy + r * 0.25, r * 0.8, r * 0.75, c or (130, 175, 100))
        pen.poly([(cx - r * 0.3, cy - r * 0.45), (cx + r * 0.3, cy - r * 0.45), (cx + r * 0.15, cy - r * 0.1), (cx - r * 0.15, cy - r * 0.1)], c or (130, 175, 100))
        pen.text(cx, cy + r * 0.3, "$", r, (250, 250, 240))
    elif name == "scale":
        pen.line([(cx, cy - r), (cx, cy + r * 0.8)], INK, 5)
        pen.line([(cx - r * 0.9, cy - r * 0.5), (cx + r * 0.9, cy - r * 0.5)], INK, 5)
        for sx in (-0.9, 0.9):
            pen.poly([(cx + r * sx, cy - r * 0.5), (cx + r * sx - r * 0.35, cy + r * 0.1), (cx + r * sx + r * 0.35, cy + r * 0.1)], (240, 200, 90))
    elif name == "rocket":
        pen.poly([(cx, cy - r), (cx + r * 0.35, cy + r * 0.3), (cx - r * 0.35, cy + r * 0.3)], c or (240, 240, 246))
        pen.poly([(cx - r * 0.35, cy + r * 0.1), (cx - r * 0.7, cy + r * 0.6), (cx - r * 0.3, cy + r * 0.4)], (225, 70, 70))
        pen.poly([(cx + r * 0.35, cy + r * 0.1), (cx + r * 0.7, cy + r * 0.6), (cx + r * 0.3, cy + r * 0.4)], (225, 70, 70))
        pen.poly([(cx - r * 0.2, cy + r * 0.3), (cx + r * 0.2, cy + r * 0.3), (cx, cy + r)], (255, 170, 40))
    elif name == "star":
        pts = [(cx + math.cos(-math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r * 0.45), cy + math.sin(-math.pi / 2 + i * math.pi / 5) * (r if i % 2 == 0 else r * 0.45)) for i in range(10)]
        pen.poly(pts, c or (255, 214, 10))
    elif name in ("arrow_up", "arrow_down"):
        d = -1 if name == "arrow_up" else 1
        col = c or ((70, 190, 110) if d < 0 else (225, 70, 70))
        pen.poly([(cx, cy + d * r), (cx + r * 0.8, cy - d * r * 0.1), (cx + r * 0.3, cy - d * r * 0.1), (cx + r * 0.3, cy - d * r), (cx - r * 0.3, cy - d * r), (cx - r * 0.3, cy - d * r * 0.1), (cx - r * 0.8, cy - d * r * 0.1)], col)


# ---------------- elements ----------------
def sub_panel(pen, x, y, w, h, draw, design_h=360):
    """Draw a full-frame screen (chat, browser, chart...) into a framed panel placed inside the scene."""
    W, H = max(8, int(pen.p(w))), max(8, int(pen.p(h)))
    sub = Pen(W, H, design_h, ss=1)
    draw(sub)
    pen.img.paste(sub.img, (int(pen.p(x)), int(pen.p(y))))
    pen.d.rounded_rectangle([pen.p(x), pen.p(y), pen.p(x + w), pen.p(y + h)], 6, outline=INK, width=max(2, int(pen.p(4))))


def draw_element(pen, e, heads):
    DW, DH = pen.DW, pen.DH
    x, y, s = e.get("x", 0.5) * DW, e.get("y", 0.8) * DH, e.get("scale", 1.0)
    t = e["type"]
    col = e.get("color")
    if t == "person":
        h = S.person(pen, x, y, e.get("who", "host"), pose=e.get("pose", "stand"), face=e.get("face", "flat"), scale=s * (DH / 720 if DH < 900 else 1.0) * 1.0,
                     look=-1 if e.get("look") == "left" else 1 if e.get("look") == "right" else 0, hide_mouth=bool(e.get("speaker")))
        if e.get("speaker"):
            heads["speaker"] = h
    elif t == "robot":
        S.robot(pen, x, y, scale=s, glow=rgb(col, (80, 230, 255)), pose=e.get("pose", "stand"))
    elif t == "screen":
        w, hh = e.get("w", 260) * s, e.get("h", 170) * s
        k = e.get("kind", "browser")
        x0, y0 = x - w / 2, y - hh
        draw = {"browser": lambda p: S.browser(p, e.get("text", "BREAKING NEWS")),
                "chat": lambda p: S.chat_ui(p, e.get("text", "Question?"), e.get("text2", "Answer")),
                "chart": lambda p: S.chart(p, e.get("text", ""), (70, 170, 220), up=e.get("up", True)),
                "number": lambda p: (p.rect(0, 0, p.DW, p.DH, (246, 244, 238), w=0), p.text(p.DW / 2, p.DH * 0.38, e.get("text", "1"), p.DH * 0.46, INK), p.rect(p.DW * 0.2, p.DH * 0.66, p.DW * 0.8, p.DH * 0.68, (240, 160, 60), w=0), p.text(p.DW / 2, p.DH * 0.82, e.get("text2", "")[:28], p.DH * 0.13, (90, 90, 100))),
                "code": lambda p: S.monitor(p, p.DW / 2, p.DH * 0.9, p.DW * 0.95, p.DH * 0.85, seed=int(e.get("seed", 1))),
                "text": lambda p: (p.rect(0, 0, p.DW, p.DH, (16, 30, 52), w=0), block(p, p.DW / 2, p.DH / 2, e.get("text", ""), 44, (150, 235, 200), p.DW * 0.9))}[k]
        sub_panel(pen, x0, y0, w, hh, draw, 360 if k in ("browser", "chat", "code") else 200)
        pen.rect(x - 10 * s, y, x + 10 * s, y + 14 * s, (36, 40, 52), w=2)
        pen.rect(x - 34 * s, y + 12 * s, x + 34 * s, y + 20 * s, (36, 40, 52), r=4, w=2)
    elif t == "sign":
        w = e.get("w", 190) * s
        size = e.get("size", 26) * s
        n = len(wrap(pen, e.get("text", ""), size, w - 24))
        hh = n * size * 1.25 + 26
        pen.rect(x - 6 * s, y - 80 * s, x + 6 * s, y, (110, 80, 56), w=2)
        pen.rect(x - w / 2, y - hh - 70 * s, x + w / 2, y - 70 * s, rgb(col, (250, 244, 222)), r=10)
        block(pen, x, y - hh / 2 - 70 * s, e.get("text", ""), size, INK, w - 24)
    elif t == "text_card":
        w = e.get("w", DW * 0.84)
        size = e.get("size", 56)
        n = len(wrap(pen, e.get("text", ""), size, w - 50))
        hh = n * size * 1.2 + 56
        pen.rect(x - w / 2, y - hh / 2, x + w / 2, y + hh / 2, rgb(col, (12, 12, 16)), r=18, outline=(250, 250, 250) if not col else INK)
        block(pen, x, y, e.get("text", ""), size, rgb(e.get("text_color"), (255, 255, 255)), w - 50, lead=1.2)
    elif t == "prop":
        r = e.get("r", 70) * s * (DH / 960 if DH < 900 else 1.0) * 1.0
        TB.prop(pen, e["name"], x, y - r * 0.9, r, col, bool(e.get("flip")))
        if e.get("text"):
            pen.text(x, y + r * 0.15, str(e["text"])[:18], max(18, r * 0.28), INK)
    elif t == "sketch":
        r = e.get("r", 80) * s
        TB.sketch(pen, e.get("shapes"), x, y - r * 0.9, r, col)
    elif t == "pile":
        r = e.get("r", 50) * s
        TB.pile(pen, e["name"], e.get("n", 4), x, y - r * 0.9, r, col)
    elif t == "icon":
        r = e.get("r", 46) * s
        icon(pen, e["name"], x, y, r, col)
        if e["name"] == "calendar" and e.get("text"):
            pen.text(x, y + r * 0.3, e["text"], r * 0.7, INK)
            pen.text(x, y - r * 0.5, e.get("text2", ""), r * 0.4, (255, 255, 255))
    elif t == "label":
        block(pen, x, y, e.get("text", ""), e.get("size", 30) * s, rgb(col, (255, 255, 255) if getattr(pen, 'dark', False) else INK), e.get("w", 300))
    elif t == "arrow":
        tx, ty = e.get("tx", 0.8) * DW, e.get("ty", 0.5) * DH
        c = rgb(col, (240, 80, 60))
        w = e.get("w", 9)
        pen.line([(x, y), (tx, ty)], c, w)
        a = math.atan2(ty - y, tx - x)
        pen.poly([(tx, ty), (tx - 30 * math.cos(a - 0.45), ty - 30 * math.sin(a - 0.45)), (tx - 30 * math.cos(a + 0.45), ty - 30 * math.sin(a + 0.45))], c, w=2)
    elif t == "crowd":
        n = int(e.get("count", 8))
        order = list(S.CAST)
        per = max(3, int(math.ceil(n / 2)))
        for i in range(n):
            row, col_i = divmod(i, per)
            S.person(pen, x + (col_i - (per - 1) / 2) * 62 * s, y - row * 26 * s, order[(i + 2) % len(order)], pose="stand", face=e.get("face", "flat"), scale=0.28 * s)
    elif t == "desk":
        S.desk(pen, x - e.get("w", 320) / 2 * s, x + e.get("w", 320) / 2 * s, y, dh=e.get("h", 120) * s)
    elif t == "rack":
        S.rack(pen, x - 50 * s, y - 220 * s, x + 50 * s, y, seed=int(e.get("seed", 1)))
    elif t == "coins":
        S.coins(pen, x, y, s)
    elif t == "quote":
        size = e.get("size", 28) * s
        w = e.get("w", 260) * s
        lines = wrap(pen, e.get("text", ""), size, w - 30)
        hh = len(lines) * size * 1.2 + 30
        bx0, by0 = x - w / 2, y - hh
        pen.rect(bx0, by0, bx0 + w, y, (255, 255, 255), r=20)
        tx, ty = e.get("tx", 0.5) * DW, e.get("ty", 0.7) * DH
        pen.poly([(x - 16, y - 2), (x + 16, y - 2), (tx, ty)], (255, 255, 255), w=3)
        pen.line([(x - 14, y), (x + 14, y)], (255, 255, 255), 6)
        block(pen, x, by0 + hh / 2, e.get("text", ""), size, INK, w - 30)
    elif t == "bar_race":
        items = e.get("items", [["A", 0.9], ["B", 0.6], ["C", 0.4]])
        for i, (name, v) in enumerate(items):
            yy = y + i * 46 * s
            pen.rect(x - 150 * s, yy, x - 150 * s + 300 * s * float(v), yy + 32 * s, rgb(col, (70, 170, 220)) if i == 0 else (170, 180, 195), r=8)
            pen.text(x - 156 * s, yy + 16 * s, str(name)[:12], 20 * s, INK, anchor="rm")
    elif t == "progress":
        w = e.get("w", 260) * s
        pen.rect(x - w / 2, y - 18 * s, x + w / 2, y + 18 * s, (230, 232, 238), r=18)
        f = float(e.get("value", 0.5))
        pen.rect(x - w / 2, y - 18 * s, x - w / 2 + w * f, y + 18 * s, rgb(col, (70, 190, 120)), r=18)
        if e.get("text"):
            pen.text(x, y + 44 * s, e["text"], 24 * s, INK)
    elif t == "skyline":
        for i in range(6):
            bh = (90 + (i * 53 % 120)) * s
            pen.rect(x + (i - 3) * 58 * s, y - bh, x + (i - 3) * 58 * s + 52 * s, y, rgb(col, (96, 112, 150)))
    elif t == "photo":  # a real photo pinned into the drawn scene as a taped print; x,y = centre, w,h in design units
        path = e.get("path")
        if path:
            w, hh = e.get("w", 250) * s, e.get("h", 330) * s
            im = _photo(path, int(w * pen.k), int(hh * pen.k))
            tilt = float(e.get("tilt", -3))
            fr = Image.new("RGBA", (int((w + 22) * pen.k), int((hh + 22) * pen.k)), (255, 255, 255, 255))
            fr.paste(im, (int(11 * pen.k), int(11 * pen.k)))
            ImageDraw.Draw(fr).rectangle((0, 0, fr.width - 1, fr.height - 1), outline=INK, width=max(2, int(3 * pen.k)))
            sh = Image.new("RGBA", fr.size, (0, 0, 0, 90))
            fr, sh = fr.rotate(tilt, expand=True, resample=Image.BICUBIC), sh.rotate(tilt, expand=True, resample=Image.BICUBIC)
            cx, cy = int(x * pen.k), int(y * pen.k)
            pen.img.paste(sh, (cx - sh.width // 2 + int(8 * pen.k), cy - sh.height // 2 + int(10 * pen.k)), sh)
            pen.img.paste(fr, (cx - fr.width // 2, cy - fr.height // 2), fr)
            tape = Image.new("RGBA", (int(80 * pen.k), int(24 * pen.k)), (250, 225, 120, 200)).rotate(tilt + 4, expand=True)
            pen.img.paste(tape, (cx - tape.width // 2, cy - fr.height // 2 - tape.height // 3), tape)
    elif t == "link":
        tx, ty = e.get("tx", 0.8) * DW, e.get("ty", 0.5) * DH
        pen.line([(x, y), (tx, ty)], rgb(col, (240, 200, 60)), e.get("w", 6))


@lru_cache(maxsize=64)
def _photo(path, w, h):
    im = Image.open(path).convert("RGB")
    sc = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * sc) + 1), max(h, int(im.height * sc) + 1)), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))


def draw_scene(plan_scene, W, H, visible):
    DH = 960 if H > W else 720
    pen = Pen(W, H, DH)
    backdrop(pen, plan_scene.get("backdrop", {}))
    pen.dark = plan_scene.get("backdrop", {}).get("kind") in ("tech", "stage", "black", "city", "server_room", "data_center_hall", "hacker_den", "newsroom", "tv_studio", "press_conference", "trading_floor", "gym", "space", "moon_surface", "underwater", "stage_conference", "concert", "movie_set", "street_night")
    heads = {}
    for i, e in enumerate(plan_scene["elements"]):
        if i in visible:
            draw_element(pen, e, heads)
    img = pen.img.resize((W, H), Image.LANCZOS)
    head = None
    if "speaker" in heads:
        k = pen.k / pen.ss
        head = tuple(v * k for v in heads["speaker"])
    return img, head


class SceneRenderer:
    """Caches one picture per 'stage' (which elements are on screen), so a 30 fps video only redraws the cheap parts per frame."""

    def __init__(self, plan_scene, W, H):
        self.sc, self.W, self.H, self.cache = validate_scene(plan_scene), W, H, {}

    def stage(self, progress):
        vis = tuple(i for i, e in enumerate(self.sc["elements"]) if e.get("at", 0.0) <= progress + 1e-6)
        if vis not in self.cache:
            self.cache[vis] = draw_scene(self.sc, self.W, self.H, set(vis))
        return self.cache[vis]

    def reveal_times(self):
        return sorted({e.get("at", 0.0) for e in self.sc["elements"] if e.get("at", 0.0) > 0})

    def frame(self, t, dur, talk=0.0, said="", words=None, widx=0, caption=True, bubble=True):
        prog = min(max(t / max(dur, 0.1), 0), 1)
        base, head = self.stage(prog)
        # a new element fades in over ENTER seconds instead of popping: blend the previous picture into the current one
        times = [a for a in self.reveal_times() if a * dur <= t]
        if times:
            at = times[-1]
            dt = t - at * dur
            if 0 <= dt < ENTER:
                prev, _ = self.stage(max(at - 1e-3, 0.0))
                if prev.size == base.size:
                    base = Image.blend(prev, base, ease_out(dt / ENTER))
        if head:
            base = S.talk_mouth(base, head, talk)
            if bubble:
                base = S.bubble(base, head, said)
        cam = self.sc.get("camera", {})
        move = cam.get("move", "still")
        e = ease(prog)
        zoom = {"push": 1.0 + 0.10 * e, "pull": 1.10 - 0.10 * e, "pan_left": 1.06, "pan_right": 1.06}.get(move, 1.0)
        zoom += 0.006 * math.sin(2 * math.pi * t / 3.1)  # nothing is ever frozen: a very slow breathing drift
        for at in self.reveal_times():  # a small punch each time something new appears, easing back
            dt = t - at * dur
            if 0 <= dt < 0.22:
                zoom += 0.028 * (1 - dt / 0.22) ** 2
        zoom = max(zoom, 1.0)
        fx = {"pan_left": 0.5 - 0.5 * e, "pan_right": 0.5 * e}.get(move, cam.get("fx", 0.5)) + 0.01 * math.sin(2 * math.pi * t / 4.3)
        fx = min(max(fx, 0.0), 1.0)
        W, H = base.size
        w, h = W / zoom, H / zoom
        fy = cam.get("fy", 0.5)
        left, top = (W - w) * fx, (H - h) * fy
        img = base.resize((W, H), Image.BICUBIC, box=(left, top, left + w, top + h))
        if caption and words and not (head and bubble):
            d = ImageDraw.Draw(img)
            group = [x for x in words[widx // 3 * 3:widx // 3 * 3 + 3]]
            f = hand_font(max(26, int(min(W, H * 1.4) * 0.06)))
            text = " ".join(group)
            x = W / 2 - f.getlength(text) / 2
            y = H * 0.84 if W > H else H * 0.61
            for n, word in enumerate(group):
                d.text((x, y), word, font=f, fill=(255, 214, 10) if n == widx % 3 else "white", stroke_width=max(3, W // 220), stroke_fill="black")
                x += f.getlength(word + " ")
        return img
