"""Hand-drawn 2D stick man: wobbly ink outlines, face expressions, arm poses, bouncy motion."""
import math

import numpy as np
from PIL import Image, ImageDraw

SS = 2  # draw at double size, then shrink for smooth lines
INK = (16, 16, 24, 255)
PAPER = (252, 252, 255, 255)
MOODS = {  # mood -> (face, arm pose)
    "happy": ("smile", "wave"), "excited": ("laugh", "cheer"), "shocked": ("shock", "cheeks"),
    "worried": ("worry", "chin"), "angry": ("angry", "hips"), "thinking": ("think", "chin"),
    "sad": ("frown", "down"), "neutral": ("flat", "explain"), "shrug": ("frown", "shrug"),
}
DOWN = (18, 62, 14, 128)
POSES = {  # (left arm, right arm): elbow x/y and hand x/y from the shoulder, x positive = away from the body
    "down": (DOWN, DOWN), "wave": (DOWN, (60, -25, 90, -105)), "cheer": ((62, -45, 95, -135),) * 2,
    "hips": ((75, 42, 28, 98),) * 2, "shrug": ((62, 48, 118, 12),) * 2, "cheeks": ((60, -10, 42, -88),) * 2,
    "chin": (DOWN, (30, 45, -34, -22)), "explain": ((72, 30, 122, -25),) * 2,
    "point": (DOWN, (70, 12, 160, -12)),
}
FACES = {  # eyes, brows, mouth
    "smile": ("dot", None, "smile"), "laugh": ("arc", None, "laugh"), "shock": ("wide", "high", "O"),
    "worry": ("dash", "worry", "wavy"), "angry": ("dot", "angry", "frown"), "flat": ("dash", None, "line"),
    "think": ("dash", "one", "line"), "frown": ("dash", "worry", "frown"),
}


def _mood(name):
    return MOODS.get(name, MOODS["neutral"])


def draw(img, mood, prev_mood, t, since, talk, cx, ground, accent, scale=1.0, run=0.0, lift=0.0):
    """Paste the presenter onto img. cx/ground = pixel position of the point between the feet."""
    face, pose = _mood(mood)
    pface, ppose = _mood(prev_mood)
    k = min(max(since / 0.4, 0), 1)
    k = k * k * (3 - 2 * k)
    arms = []
    for side in (0, 1):
        a, b = np.array(POSES[ppose][side], float), np.array(POSES[pose][side], float)
        arms.append(a + (b - a) * k)
    if pose == "wave":
        arms[1][2] += math.sin(t * 9) * 26 * k
        arms[1][0] += math.sin(t * 9) * 8 * k
    if pose in ("explain", "shrug", "cheer", "wave", "down", "point"):
        for a in arms:
            a[1] -= 22 * talk
            a[3] -= 30 * talk
    for n, a in enumerate(arms):
        a[3] += math.sin(t * 2.2 + n * 2) * 5

    s = scale * SS
    LW, LH = int(720 * s), int(660 * s)
    layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(int(t * 8))  # redraw wobble 8 times a second: the hand-drawn "boil"

    def P(x, y):
        return (LW / 2 + x * s, (y + 570) * s)

    def wob(pts, amount=0.0):  # clean vector lines (set above 0 for a hand-drawn wobble)
        return [(x + rng.normal(0, amount), y + rng.normal(0, amount)) for x, y in pts]

    def line(pts, w=7, wobble=True):
        pts = wob(pts) if wobble else pts
        px = [P(x, y) for x, y in pts]
        d.line(px, fill=INK, width=int(w * s), joint="curve")
        for x, y in (px[0], px[-1]):
            d.ellipse((x - w * s / 2, y - w * s / 2, x + w * s / 2, y + w * s / 2), fill=INK)

    def blob(points, fill):
        px = [P(x, y) for x, y in points]
        d.polygon(px, fill=fill)
        d.line(px + [px[0]], fill=INK, width=int(7 * s), joint="curve")

    def ellipse_pts(x, y, rx, ry, n=72):
        return [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

    lift = lift + 0.0
    bob = math.sin(t * 4.2) * 5 - 9 * talk
    top = -335 + bob - lift          # top of the torso
    bottom = -150 - lift
    shirt = tuple(int(c * 0.55 + 255 * 0.45) for c in accent) + (255,)

    # floor shadow
    sh = P(0, 0)
    d.ellipse((sh[0] - 190 * s * 0.6, sh[1] - 12 * s, sh[0] + 190 * s * 0.6, sh[1] + 16 * s), fill=(0, 0, 0, 90))

    # legs and feet (walking while entering)
    for side, phase in ((-1, 0.0), (1, math.pi)):
        swing = math.sin(t * 15 + phase) * run
        fx, fy = side * 38 + swing * 62, -12 - abs(swing) * 40 - lift * 0.15
        line([(side * 30, bottom), (side * 34 + swing * 20, (bottom + fy) / 2 + 8), (fx, fy - 10)], 7)
        blob(ellipse_pts(fx + side * 6, fy, 22, 11), PAPER)

    # torso (a shirt shape)
    blob([(-50, top), (50, top), (66, bottom), (-66, bottom)], shirt)

    # arms
    for side, a in ((-1, arms[0]), (1, arms[1])):
        sx, sy = side * 48, top + 24
        ex, ey = sx + side * a[0], sy + a[1]
        hx, hy = sx + side * a[2], sy + a[3]
        pts = [((1 - u) ** 2 * sx + 2 * (1 - u) * u * ex + u * u * hx,
                (1 - u) ** 2 * sy + 2 * (1 - u) * u * ey + u * u * hy) for u in np.linspace(0, 1, 12)]
        line(pts, 7)
        ang = math.atan2(hy - ey, hx - ex)
        for off in (-0.65, 0, 0.65):  # little fan of fingers, like the drawings
            line([(hx, hy), (hx + 24 * math.cos(ang + off), hy + 24 * math.sin(ang + off))], 6, wobble=False)

    # head
    hx, hy = math.sin(t * 1.7) * 8, top - 72 + math.sin(t * 2.6) * 3 - 5 * talk
    blob(ellipse_pts(hx, hy, 84, 78, 96), PAPER)

    # face
    eyes, brows, mouth = FACES[face]
    blink = (t % 3.3) < 0.12
    for side in (-1, 1):
        ex, ey = hx + side * 30, hy - 8
        if eyes == "dot":
            r = 8 if not blink else 3
            d.ellipse((P(ex, ey)[0] - r * s, P(ex, ey)[1] - r * s * (1 if not blink else 0.35),
                       P(ex, ey)[0] + r * s, P(ex, ey)[1] + r * s * (1 if not blink else 0.35)), fill=INK)
        elif eyes == "dash":
            line([(ex, ey - (14 if not blink else 1)), (ex, ey + (12 if not blink else 1))], 7)
        elif eyes == "arc":  # closed happy eyes
            line([(ex - 14, ey + 6), (ex - 7, ey - 6), (ex, ey - 9), (ex + 7, ey - 6), (ex + 14, ey + 6)], 6)
        else:  # wide
            cxp, cyp = P(ex, ey)
            d.ellipse((cxp - 17 * s, cyp - 20 * s, cxp + 17 * s, cyp + 20 * s), fill=PAPER, outline=INK, width=int(5 * s))
            d.ellipse((cxp - 5 * s, cyp - 5 * s, cxp + 5 * s, cyp + 5 * s), fill=INK)
        if brows == "angry":
            line([(hx + side * 52, ey - 38), (hx + side * 12, ey - 20)], 8)
        elif brows == "worry":
            line([(hx + side * 52, ey - 24), (hx + side * 12, ey - 42)], 6)
        elif brows == "high":
            line([(hx + side * 46, ey - 44), (hx + side * 30, ey - 52), (hx + side * 14, ey - 44)], 6)
        elif brows == "one" and side == 1:
            line([(hx + 14, ey - 46), (hx + 46, ey - 36)], 6)
    my = hy + 38
    if talk > 0.08 and mouth not in ("laugh", "O"):
        open_by = 5 + 26 * talk
        c = P(hx, my)
        d.ellipse((c[0] - 22 * s, c[1] - open_by * s / 2, c[0] + 22 * s, c[1] + open_by * s / 2), fill=(90, 20, 40, 255), outline=INK, width=int(5 * s))
    elif mouth == "smile":
        c = P(hx, my - 10)
        d.arc((c[0] - 30 * s, c[1] - 14 * s, c[0] + 30 * s, c[1] + 26 * s), 20, 160, fill=INK, width=int(7 * s))
    elif mouth == "laugh":
        c = P(hx, my - 8)
        open_by = 40 + 14 * talk
        d.pieslice((c[0] - 36 * s, c[1] - open_by * s / 2, c[0] + 36 * s, c[1] + open_by * s / 2), 0, 180,
                   fill=(90, 20, 40, 255), outline=INK, width=int(6 * s))
        d.line((c[0] - 36 * s, c[1], c[0] + 36 * s, c[1]), fill=INK, width=int(6 * s))
    elif mouth == "O":
        c = P(hx, my + 4)
        h = 16 + 14 * talk
        d.ellipse((c[0] - 15 * s, c[1] - h * s, c[0] + 15 * s, c[1] + h * s), fill=(90, 20, 40, 255), outline=INK, width=int(6 * s))
    elif mouth == "frown":
        c = P(hx, my + 22)
        d.arc((c[0] - 28 * s, c[1] - 16 * s, c[0] + 28 * s, c[1] + 16 * s), 200, 340, fill=INK, width=int(7 * s))
    elif mouth == "wavy":
        line([(hx - 26 + i * 6.5, my + 4 + math.sin(i * 1.6) * 5) for i in range(9)], 6)
    else:
        line([(hx - 20, my + 4), (hx + 20, my + 4)], 7)

    small = layer.resize((LW // SS, LH // SS), Image.LANCZOS)
    img.paste(small, (int(cx - small.width / 2), int(ground - 570 * scale)), small)
