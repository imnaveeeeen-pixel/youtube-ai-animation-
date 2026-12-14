"""Cartoon story scenes in the style of explainer animations: rooms, several characters, robots, screens, charts.
Every picture is drawn by code (no image service), chosen from what is being said, and drawn at double size for clean lines.
Layout is in 'design units' (720 tall for widescreen, 960 tall for phone) so one scene works in both shapes."""
import math
import re
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

INK = (22, 22, 30)
SKINS = [(247, 214, 178), (226, 178, 132), (176, 124, 88), (240, 200, 160)]
FONT_CANDIDATES = ["/usr/share/fonts/truetype/google-fonts/ofl/comicrelief/ComicRelief-Bold.ttf",
                   "/usr/share/fonts/truetype/comic-neue/ComicNeue-Bold.ttf",
                   "/usr/share/fonts/truetype/comic-neue/ComicNeue-Bold.otf",
                   "/usr/share/fonts/opentype/comic-neue/ComicNeue-Bold.otf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


@lru_cache(maxsize=32)
def hand_font(size):
    import glob
    found = glob.glob("/usr/share/fonts/**/ComicNeue*Bold*.[ot]tf", recursive=True) + glob.glob("/usr/share/fonts/**/ComicRelief-Bold.ttf", recursive=True)
    for path in found + FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, int(size))
        except OSError:
            continue
    return ImageFont.load_default()


# recurring cast, so the same people show up again and again like in a real episode
CAST = {
    "host": dict(hair="curly", hair_c=(92, 66, 40), skin=0, glasses=True, outfit=(52, 74, 120), tie=(150, 40, 48), suit=True),
    "boss": dict(hair="bald", hair_c=(120, 100, 80), skin=1, glasses=False, outfit=(44, 44, 56), tie=(180, 60, 50), suit=True),
    "dev": dict(hair="spiky", hair_c=(30, 30, 36), skin=3, glasses=True, outfit=(96, 110, 120), tie=None, suit=False),
    "lead": dict(hair="bob", hair_c=(24, 24, 30), skin=0, glasses=False, outfit=(70, 110, 90), tie=None, suit=False),
    "exec": dict(hair="short", hair_c=(60, 44, 36), skin=2, glasses=True, outfit=(34, 40, 70), tie=(90, 130, 180), suit=True),
    "doc": dict(hair="gray", hair_c=(190, 190, 195), skin=0, glasses=True, outfit=(235, 238, 240), tie=None, suit=False),
}
PALETTES = [((24, 32, 88), (60, 80, 170), (74, 96, 170)), ((110, 20, 30), (200, 50, 60), (190, 70, 80)), ((50, 24, 100), (120, 60, 190), (140, 90, 200)),
            ((14, 70, 60), (30, 150, 110), (50, 170, 130)), ((120, 60, 10), (220, 130, 30), (230, 160, 70))]
ORDER = ["host", "boss", "dev", "lead", "exec", "doc"]


class Pen:
    def __init__(self, W, H, DH, ss=2):
        self.W, self.H, self.ss = W, H, ss
        self.k = H * ss / DH
        self.DW = W * ss / self.k
        self.DH = DH
        self.img = Image.new("RGB", (W * ss, H * ss), (255, 255, 255))
        self.d = ImageDraw.Draw(self.img)

    def p(self, v):
        return v * self.k

    def ellipse(self, cx, cy, rx, ry, fill, w=3, outline=INK):
        k = self.k
        self.d.ellipse((self.p(cx - rx), self.p(cy - ry), self.p(cx + rx), self.p(cy + ry)), fill=fill,
                       outline=outline if w else None, width=max(1, int(w * k)))

    def rect(self, x0, y0, x1, y1, fill, r=0, w=3, outline=INK):
        k = self.k
        box = (self.p(x0), self.p(y0), self.p(x1), self.p(y1))
        if r:
            self.d.rounded_rectangle(box, self.p(r), fill=fill, outline=outline if w else None, width=max(1, int(w * k)))
        else:
            self.d.rectangle(box, fill=fill, outline=outline if w else None, width=max(1, int(w * k)))

    def poly(self, pts, fill, w=3, outline=INK):
        pts = [(self.p(x), self.p(y)) for x, y in pts]
        self.d.polygon(pts, fill=fill)
        if w:
            self.d.line(pts + [pts[0]], fill=outline, width=max(1, int(w * self.k)), joint="curve")

    def line(self, pts, color=INK, w=3):
        self.d.line([(self.p(x), self.p(y)) for x, y in pts], fill=color, width=max(1, int(w * self.k)), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, w=3, color=INK):
        self.d.arc((self.p(cx - rx), self.p(cy - ry), self.p(cx + rx), self.p(cy + ry)), a0, a1, fill=color,
                   width=max(1, int(w * self.k)))

    def text(self, x, y, s, size, fill=INK, anchor="mm", stroke=0, stroke_fill=(0, 0, 0)):
        self.d.text((self.p(x), self.p(y)), s, font=hand_font(self.p(size)), fill=fill, anchor=anchor,
                    stroke_width=int(self.p(stroke)), stroke_fill=stroke_fill)

    def gradient(self, top, bottom, y0=0, y1=None):
        y1 = self.DH if y1 is None else y1
        for i in range(int(self.p(y0)), int(self.p(y1))):
            f = (i - self.p(y0)) / max(1, self.p(y1) - self.p(y0))
            self.d.line((0, i, self.img.width, i), fill=tuple(int(a + (b - a) * f) for a, b in zip(top, bottom)))


# ---------- people and robots ----------
def person(pen, x, gy, who, pose="stand", face="flat", sit_desk=None, scale=1.0, look=0, hide_mouth=False):
    """Draw one character standing on y=gy (or sitting behind a desk edge at y=sit_desk). Returns head (x, y, radius)."""
    c = CAST[who] if isinstance(who, str) else who
    s = scale
    skin = SKINS[c["skin"]]
    hy = gy - 255 * s  # head centre
    r = 44 * s
    out_c = c["outfit"]
    pants = (46, 48, 62)
    if sit_desk is None:  # legs
        for sx in (-15, 15):
            pen.line([(x + sx * s, gy - 100 * s), (x + (sx + 2) * s, gy - 10 * s)], pants, 11 * s)
            pen.ellipse(x + (sx + 7) * s, gy - 5 * s, 15 * s, 6 * s, INK, w=0)
    ty0, ty1 = hy + r + 6 * s, gy - 95 * s if sit_desk is None else hy + r + 200 * s
    # arms behind/over body depending on the pose
    sh = [(x - 36 * s, ty0 + 14 * s), (x + 36 * s, ty0 + 14 * s)]
    arms = {"stand": [(-52, 72), (52, 72)], "explain": [(-70, 40), (80, -6)], "point": [(-50, 70), (118, -22)],
            "cheer": [(-66, -60), (66, -60)], "cheeks": [(-34, -52), (34, -52)], "chin": [(-50, 70), (14, -8)],
            "hips": [(-62, 42), (62, 42)], "type": [(-46, 78), (46, 78)], "give": [(-30, 40), (70, 30)],
            "shrug": [(-76, 22), (76, 22)]}.get(pose, [(-52, 72), (52, 72)])
    if look < 0:
        arms = [(-a, b) for a, b in reversed(arms)]
    for n in (0, 1):
        pass
    # torso
    pen.poly([(x - 34 * s, ty0), (x + 34 * s, ty0), (x + 30 * s, ty1), (x - 30 * s, ty1)], out_c)
    if c["suit"]:
        pen.poly([(x - 12 * s, ty0), (x + 12 * s, ty0), (x, ty0 + 30 * s)], (240, 240, 244), w=2)
        if c["tie"]:
            pen.poly([(x - 5 * s, ty0 + 22 * s), (x + 5 * s, ty0 + 22 * s), (x + 8 * s, ty0 + 90 * s), (x, ty0 + 104 * s),
                      (x - 8 * s, ty0 + 90 * s)], c["tie"], w=2)
    for n, (dx, dy) in enumerate(arms):
        ex, ey = sh[n][0] + dx * s * 0.55, sh[n][1] + dy * s * 0.55 + (14 * s if dy > 0 else 0)
        hx, hy2 = sh[n][0] + dx * s, sh[n][1] + dy * s
        if sit_desk is not None and pose in ("stand", "type"):
            hx, hy2 = sh[n][0] + dx * 0.4 * s, sit_desk - 6 * s
            ex, ey = sh[n][0] + dx * 0.25 * s, sit_desk - 70 * s
        pen.line([sh[n], (ex, ey), (hx, hy2)], INK, 15 * s)
        pen.line([sh[n], (ex, ey), (hx, hy2)], out_c, 9.5 * s)
        pen.ellipse(hx, hy2, 8 * s, 8 * s, skin, w=2)
    # head
    pen.ellipse(x, hy, r, r * 1.04, skin)
    hair, hc = c["hair"], c["hair_c"]
    if hair == "curly":
        for i in range(9):
            a = math.pi * (1.02 + i * 0.12)
            pen.ellipse(x + math.cos(a) * r * 0.95, hy + math.sin(a) * r * 0.92, 15 * s, 15 * s, hc, w=2)
        pen.ellipse(x, hy - r * 0.78, r * 0.85, 15 * s, hc, w=0)
    elif hair == "short":
        pen.poly([(x - r * 0.98, hy - 4 * s), (x - r * 0.8, hy - r * 1.05), (x, hy - r * 1.18), (x + r * 0.8, hy - r * 1.05),
                  (x + r * 0.98, hy - 4 * s), (x + r * 0.6, hy - r * 0.62), (x - r * 0.6, hy - r * 0.62)], hc, w=2)
    elif hair == "spiky":
        pts = [(x - r, hy - 6 * s)]
        for i in range(7):
            ang = math.pi + i * math.pi / 6
            pts += [(x + math.cos(ang) * r * 1.05, hy + math.sin(ang) * r * 1.0),
                    (x + math.cos(ang + math.pi / 12) * r * 1.38, hy + math.sin(ang + math.pi / 12) * r * 1.32)]
        pts.append((x + r, hy - 6 * s))
        pen.poly(pts, hc, w=2)
    elif hair == "bob":
        pen.poly([(x - r * 1.05, hy + r * 0.7), (x - r * 1.08, hy - r * 0.5), (x - r * 0.5, hy - r * 1.15), (x + r * 0.5, hy - r * 1.15),
                  (x + r * 1.08, hy - r * 0.5), (x + r * 1.05, hy + r * 0.7), (x + r * 0.8, hy + r * 0.7), (x + r * 0.8, hy - r * 0.35),
                  (x - r * 0.8, hy - r * 0.35), (x - r * 0.8, hy + r * 0.7)], hc, w=2)
    elif hair == "gray":
        pen.poly([(x - r * 1.0, hy + 4 * s), (x - r * 0.9, hy - r * 0.8), (x - r * 0.4, hy - r * 1.1), (x + r * 0.4, hy - r * 1.1),
                  (x + r * 0.9, hy - r * 0.8), (x + r, hy + 4 * s), (x + r * 0.78, hy - r * 0.2), (x - r * 0.78, hy - r * 0.2)], hc, w=2)
    # ears
    pen.ellipse(x - r, hy + 4 * s, 7 * s, 10 * s, skin, w=2)
    pen.ellipse(x + r, hy + 4 * s, 7 * s, 10 * s, skin, w=2)
    ex = 17 * s
    shift = look * 5 * s
    for sx in (-1, 1):
        pen.ellipse(x + sx * ex + shift, hy + 1 * s, 3.4 * s, 3.8 * s if face != "dash" else 1.6 * s, INK, w=0)
    if c["glasses"]:
        for sx in (-1, 1):
            pen.ellipse(x + sx * ex + shift, hy + 1 * s, 13 * s, 13 * s, None, w=2.4)
        pen.line([(x - ex + 13 * s, hy), (x + ex - 13 * s, hy)], INK, 2.4 * s)
    brow = {"angry": [(-1, -3), (1, -3)], "worry": [(-1, 4), (1, 4)], "high": [(-1, -9), (-1, -9)]}
    if face in ("angry", "worry", "shock"):
        for sx in (-1, 1):
            tilt = (-5 if face == "angry" else 5 if face == "worry" else -2) * sx * (1 if face != "shock" else 0)
            pen.line([(x + sx * ex - 8 * s, hy - 19 * s + tilt * s * 0.8), (x + sx * ex + 8 * s, hy - 19 * s - tilt * s * 0.8)], INK, 3 * s)
    my = hy + 24 * s
    if not hide_mouth:
        if face in ("smile", "laugh"):
            pen.arc(x, my - 7 * s, 15 * s, 11 * s, 20, 160, 3 * s)
        elif face in ("frown", "worry", "angry"):
            pen.arc(x, my + 7 * s, 13 * s, 8 * s, 200, 340, 3 * s)
        elif face == "shock":
            pen.ellipse(x, my, 7 * s, 10 * s, (110, 30, 40), w=2)
        else:
            pen.line([(x - 10 * s, my), (x + 10 * s, my)], INK, 3 * s)
    return (x, hy, r, my)


def robot(pen, x, gy, scale=1.0, glow=(80, 230, 255), pose="stand"):
    s = scale
    body = (122, 130, 142)
    for sx in (-1, 1):  # legs
        pen.line([(x + sx * 18 * s, gy - 70 * s), (x + sx * 18 * s, gy - 8 * s)], INK, 13 * s)
        pen.line([(x + sx * 18 * s, gy - 70 * s), (x + sx * 18 * s, gy - 8 * s)], (90, 96, 108), 8 * s)
    pen.rect(x - 52 * s, gy - 205 * s, x + 52 * s, gy - 62 * s, body, r=24 * s)
    pen.ellipse(x, gy - 140 * s, 14 * s, 14 * s, (210, 70, 50), w=2)
    arms = {"stand": [(-72, 60), (72, 60)], "give": [(-60, 54), (92, -8)], "point": [(-60, 54), (104, -40)]}.get(pose, [(-72, 60), (72, 60)])
    for sx, (dx, dy) in zip((-1, 1), arms):
        a = (x + sx * 50 * s, gy - 170 * s)
        pen.line([a, (x + dx * s, gy - 170 * s + dy * s)], INK, 14 * s)
        pen.line([a, (x + dx * s, gy - 170 * s + dy * s)], body, 9 * s)
        pen.ellipse(x + dx * s, gy - 170 * s + dy * s, 8 * s, 8 * s, (90, 96, 108), w=2)
    pen.rect(x - 46 * s, gy - 295 * s, x + 46 * s, gy - 210 * s, (144, 152, 164), r=26 * s)
    pen.rect(x - 34 * s, gy - 278 * s, x + 34 * s, gy - 232 * s, (28, 32, 44), r=16 * s, w=2)
    for sx in (-1, 1):
        pen.ellipse(x + sx * 15 * s, gy - 255 * s, 8 * s, 10 * s, glow, w=0)
    pen.line([(x, gy - 295 * s), (x, gy - 318 * s)], INK, 4 * s)
    pen.ellipse(x, gy - 322 * s, 6 * s, 6 * s, glow, w=2)
    return (x, gy - 255 * s, 40 * s, gy - 232 * s)


# ---------- rooms and furniture ----------
def monitor(pen, x, y, w, h, flip=False, glow=(70, 190, 220), code=True, seed=0):
    pen.rect(x - w / 2, y - h, x + w / 2, y, (36, 40, 52), r=6)
    pen.rect(x - w / 2 + 7, y - h + 7, x + w / 2 - 7, y - 7, (18, 36, 52), r=3, w=0)
    if code:
        rows = int((h - 24) / 11)
        for i in range(rows):
            xx = x - w / 2 + 14
            for j in range(3):
                ln = 18 + ((seed * 7 + i * 13 + j * 29) % 46)
                col = [(90, 220, 180), (240, 190, 90), (120, 170, 250), (230, 120, 150)][(i + j + seed) % 4]
                pen.line([(xx, y - h + 18 + i * 11), (xx + ln, y - h + 18 + i * 11)], col, 3)
                xx += ln + 6
                if xx > x + w / 2 - 20:
                    break
    pen.rect(x - 8, y, x + 8, y + 16, (36, 40, 52), w=2)
    pen.rect(x - 28, y + 14, x + 28, y + 22, (36, 40, 52), r=4, w=2)


def desk(pen, x0, x1, y, top=(150, 100, 64), front=(122, 80, 50), dh=130):
    pen.rect(x0, y, x1, y + 16, top, r=3)
    pen.rect(x0 + 12, y + 16, x1 - 12, y + dh, front, w=3)


def window(pen, x0, y0, x1, y1, night=False):
    pen.rect(x0, y0, x1, y1, (24, 30, 58) if night else (150, 205, 235), w=4)
    if night:
        for i in range(14):
            bx = x0 + 10 + (i * 41) % max(20, (x1 - x0 - 30))
            bh = 30 + (i * 37) % 70
            pen.rect(bx, y1 - bh, bx + 30, y1, (36, 44, 78), w=0)
            for j in range(3):
                if (i + j) % 2:
                    pen.rect(bx + 6, y1 - bh + 8 + j * 18, bx + 14, y1 - bh + 16 + j * 18, (250, 220, 120), w=0)
        pen.ellipse(x1 - 36, y0 + 34, 14, 14, (250, 246, 220), w=0)
    else:
        pen.ellipse(x0 + 60, y0 + 50, 22, 22, (255, 240, 170), w=0)
    pen.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], INK, 4)
    pen.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], INK, 4)


def room(pen, wall, floor, night=False, with_window=True):
    DW, DH = pen.DW, pen.DH
    pen.rect(0, 0, DW, DH, wall, w=0)
    pen.rect(0, DH * 0.74, DW, DH, floor, w=0)
    pen.line([(0, DH * 0.74), (DW, DH * 0.74)], INK, 4)
    if with_window:
        window(pen, DW * 0.62, DH * 0.12, DW * 0.92, DH * 0.5, night)


def clock(pen, x, y):
    pen.ellipse(x, y, 24, 24, (250, 250, 245), w=3)
    pen.line([(x, y), (x, y - 15)], INK, 3)
    pen.line([(x, y), (x + 10, y + 4)], INK, 3)


def rack(pen, x0, y0, x1, y1, seed=0):
    pen.rect(x0, y0, x1, y1, (46, 52, 66))
    n = int((y1 - y0) / 22)
    for i in range(n):
        yy = y0 + 8 + i * 22
        pen.rect(x0 + 6, yy, x1 - 6, yy + 16, (30, 34, 46), w=1)
        for j in range(3):
            on = (i * 3 + j + seed) % 3 == 0
            pen.ellipse(x0 + 14 + j * 11, yy + 8, 3, 3, (80, 240, 130) if on else (240, 170, 60) if (i + j) % 5 == 0 else (60, 70, 90), w=0)


def bubble_tail(pen, x, y, tx, ty):
    pen.poly([(x - 12, y), (x + 12, y), (tx, ty)], (255, 255, 255), w=3)


# ---------- screens ----------
def browser(pen, headline, accent=(60, 150, 220)):
    DW, DH = pen.DW, pen.DH
    pen.rect(0, 0, DW, DH, (232, 232, 236), w=0)
    pen.rect(20, 20, DW - 20, 74, (214, 70, 70), r=14)
    pen.rect(36, 30, DW - 36, 64, (250, 250, 252), r=12, w=2)
    pen.text(52, 47, "HTTP://NEWSDAILY.COM/", 20, INK, anchor="lm")
    for i in range(0, int(DW), 14):  # halftone texture
        pen.line([(i, 80), (i, DH)], (224, 224, 228), 1)
    words = headline.upper().split()
    lines, cur = [], ""
    for w_ in words:
        t_ = (cur + " " + w_).strip()
        if len(t_) * 0.62 * (DH * 0.07) > DW - 80 and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = t_
    lines.append(cur)
    size = DH * 0.07 if DW > DH else DW * 0.085
    y = 120
    for line in lines[:3]:
        pen.text(40, y, line, size, INK, anchor="lm")
        y += size * 1.25
    top = y + 6
    pen.rect(40, top, DW - 40, DH - 50, (92, 138, 168), w=3)
    bx, by = DW / 2, DH - 50
    pen.ellipse(bx, (top + by) / 2, min(DW * 0.33, (by - top) * 0.45), min(DW * 0.33, (by - top) * 0.45), (250, 226, 110), w=0)
    sc = max(0.5, (by - top) / 360)
    person(pen, bx, by - 6, "host", pose="cheeks", face="shock", scale=sc)
    pen.text(bx + 150 * sc, top + 60 * sc, "!", 120 * sc, (214, 40, 52))


def chat_ui(pen, question, answer):
    DW, DH = pen.DW, pen.DH
    pen.rect(0, 0, DW, DH, (64, 66, 74), w=0)
    pen.rect(0, 0, DW, 64, (54, 56, 64), w=0)
    pen.text(DW / 2, 32, "AI CHAT", 26, (235, 235, 240))
    pen.rect(DW * 0.28, 110, DW - 30, 190, (116, 118, 128), r=36, w=0)
    pen.text(DW * 0.28 + 24, 150, question[:38], 24, (245, 245, 248), anchor="lm")
    pen.ellipse(DW - 56, 150, 22, 22, (240, 200, 150), w=2)
    pen.ellipse(54, 300, 24, 24, (40, 160, 130), w=2, outline=(230, 250, 240))
    pen.rect(96, 250, DW * 0.82, 380, (84, 86, 96), r=36, w=0)
    words, lines, cur = answer.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + 1 > 30 and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    lines = (lines + [cur])[:3]
    for i, l in enumerate(lines):
        pen.text(120, 285 + i * 34, l, 23, (245, 245, 248), anchor="lm")
    pen.rect(30, DH - 120, DW - 150, DH - 60, (96, 98, 108), r=24, w=0)
    pen.rect(DW - 130, DH - 120, DW - 30, DH - 60, (245, 245, 250), r=12, w=2)
    pen.text(DW - 80, DH - 90, "SEND", 22, INK)


def number_card(pen, big, small, accent):
    DW, DH = pen.DW, pen.DH
    pen.rect(0, 0, DW, DH, (246, 244, 238), w=0)
    for i in range(0, int(DW), 12):
        pen.line([(i, 0), (i, DH)], (238, 236, 230), 1)
    size = min(DH * 0.16, DW * 0.95 / max(4, len(big)) * 1.7)
    pen.text(DW / 2, DH * 0.42, big, size, INK)
    pen.rect(DW * 0.22, DH * 0.42 + size * 0.7, DW * 0.78, DH * 0.42 + size * 0.7 + 12, accent, w=0)
    pen.text(DW / 2, DH * 0.42 + size * 1.25, small[:34], size * 0.38, (90, 90, 100))


def chart(pen, labels, accent, up=True):
    DW, DH = pen.DW, pen.DH
    pen.rect(0, 0, DW, DH, (242, 244, 246), w=0)
    base = DH * 0.82
    vals = [0.25, 0.4, 0.55, 0.75, 1.0] if up else [1.0, 0.8, 0.6, 0.45, 0.3]
    bw = DW * 0.12
    for i, v in enumerate(vals):
        x0 = DW * 0.12 + i * (DW * 0.16)
        col = accent if i == len(vals) - 1 else (170, 180, 195)
        pen.rect(x0, base - v * DH * 0.58, x0 + bw, base, col, r=4)
    pen.line([(DW * 0.1, base), (DW * 0.92, base)], INK, 4)
    pen.line([(DW * 0.1, base), (DW * 0.1, DH * 0.15)], INK, 4)
    pts = [(DW * 0.12 + i * DW * 0.16 + bw / 2, base - v * DH * 0.58 - 26) for i, v in enumerate(vals)]
    pen.line(pts, (60, 190, 110) if up else (220, 70, 70), 8)
    pen.text(DW / 2, DH * 0.09, labels[:30], DH * 0.058, INK)


def coins(pen, x, y, s=1.0):
    for i, (dx, dy) in enumerate([(-50, 8), (0, 0), (52, 10), (-20, -26), (26, -28)]):
        pen.ellipse(x + dx * s, y + dy * s, 38 * s, 17 * s, (220, 170, 70))
        pen.ellipse(x + dx * s, y + dy * s - 7 * s, 38 * s, 17 * s, (240, 196, 98))
        pen.text(x + dx * s, y + dy * s - 7 * s, "$", 18 * s, (140, 96, 30))


# ---------- scene compositions ----------
def scene(kind, pen, data):
    """Draw a full scene. data: dict(headline, text, mood, accent, seed, who). Returns speaker head (x, y, r, mouth_y) or None."""
    DW, DH = pen.DW, pen.DH
    seed = data.get("seed", 0)
    accent = data.get("accent", (70, 170, 220))
    face = data.get("face", "flat")
    cast = [ORDER[(seed + i) % len(ORDER)] for i in range(6)]
    portrait = DW < DH
    ground = DH * 0.93
    sc = 1.38 if not portrait else 1.5
    if kind == "news":
        browser(pen, data.get("headline", "BREAKING"))
        return None
    if kind == "chat":
        chat_ui(pen, data.get("q", "explain this simply"), data.get("a", data.get("text", "")))
        return None
    if kind == "number":
        number_card(pen, data["big"], data.get("small", ""), accent)
        return None
    if kind == "chart":
        chart(pen, data.get("small", "GROWING FAST"), accent, data.get("up", True))
        return None
    if kind == "server":
        pen.gradient((40, 46, 60), (24, 28, 40))
        for i in range(6 if not portrait else 3):
            x0 = 18 + i * (DW - 36) / (6 if not portrait else 3)
            rack(pen, x0, DH * 0.18, x0 + (DW - 60) / (6 if not portrait else 3), DH * 0.78, seed + i)
        pen.rect(0, DH * 0.78, DW, DH, (82, 86, 96), w=0)
        pen.line([(0, DH * 0.78), (DW, DH * 0.78)], INK, 4)
        return person(pen, DW * 0.5, ground, cast[0], pose="explain", face=face, scale=sc)
    if kind == "city":
        pen.gradient((18, 24, 52), (60, 52, 90))
        pen.ellipse(DW * 0.8, DH * 0.16, 30, 30, (250, 246, 220), w=0)
        for i in range(10):
            bx = (i * 131) % int(DW)
            bh = 120 + (i * 53) % 260
            pen.rect(bx, DH * 0.82 - bh, bx + 90, DH * 0.82, (30, 36, 64), w=2)
            for j in range(int(bh / 34)):
                for q in range(2):
                    if (i + j + q) % 3:
                        pen.rect(bx + 14 + q * 34, DH * 0.82 - bh + 14 + j * 34, bx + 34 + q * 34, DH * 0.82 - bh + 28 + j * 34, (250, 214, 110), w=0)
        pen.rect(0, DH * 0.82, DW, DH, (36, 38, 52), w=0)
        return person(pen, DW * 0.5, ground + 20, cast[0], pose="stand", face=face, scale=sc)
    if kind == "board":
        room(pen, (178, 156, 150), (96, 70, 58), with_window=False)
        pen.rect(DW * 0.06, DH * 0.1, DW * 0.3, DH * 0.42, (240, 240, 236), w=4)
        pen.line([(DW * 0.09, DH * 0.2), (DW * 0.27, DH * 0.2)], (150, 150, 160), 3)
        pen.line([(DW * 0.09, DH * 0.27), (DW * 0.22, DH * 0.27)], (150, 150, 160), 3)
        pen.line([(DW * 0.09, DH * 0.34), (DW * 0.25, DH * 0.34)], (150, 150, 160), 3)
        for fx in (0.76,):
            pen.line([(DW * fx, DH * 0.08), (DW * fx, DH * 0.5)], INK, 5)
            for i in range(6):
                pen.rect(DW * fx, DH * 0.08 + i * 20, DW * fx + 84, DH * 0.08 + i * 20 + 12, (200, 50, 60) if i % 2 == 0 else (250, 250, 250), w=0)
            pen.rect(DW * fx, DH * 0.08, DW * fx + 36, DH * 0.08 + 70, (50, 70, 150), w=0)
        n = 3 if portrait else 4
        head = None
        for i in range(n):
            px = DW * (0.2 + 0.6 * i / (n - 1))
            h = person(pen, px, DH * 0.62 + 110, cast[i], pose="stand", face=face if i == 0 else "flat", sit_desk=DH * 0.62, scale=1.0)
            head = head or h
        desk(pen, DW * 0.04, DW * 0.96, DH * 0.62, dh=DH * 0.3)
        return head
    if kind == "robot":
        room(pen, (170, 190, 196), (110, 120, 128), night=data.get("night", False))
        clock(pen, DW * 0.12, DH * 0.16)
        px, rx = (DW * 0.28, DW * 0.68) if not portrait else (DW * 0.28, DW * 0.74)
        h = person(pen, px, ground, cast[0], pose="explain", face=face, scale=sc * (0.95 if not portrait else 0.8))
        robot(pen, rx, ground, scale=sc * (0.95 if not portrait else 0.8), pose="give")
        return h
    if kind == "code":
        room(pen, (200, 176, 140), (126, 104, 86), night=False, with_window=not portrait)
        clock(pen, DW * 0.1, DH * 0.15)
        monitor(pen, DW * 0.34, DH * 0.62, DW * 0.34 if not portrait else DW * 0.7, DH * 0.3, seed=seed)
        who = cast[2]
        h = person(pen, DW * 0.72 if not portrait else DW * 0.5, DH * 0.64 + 105 * 1.15, who, pose="type", face=face, sit_desk=DH * 0.64, scale=1.15)
        desk(pen, 0, DW, DH * 0.62, dh=DH * 0.4)
        return h
    if kind == "desk":  # close up, thinking at a laptop
        room(pen, (172, 168, 160), (110, 96, 84), with_window=not portrait)
        h = person(pen, DW * 0.5, DH * 0.72 + 120 * 1.5, cast[1], pose="stand", face=face, sit_desk=DH * 0.72, scale=1.5)
        desk(pen, 0, DW, DH * 0.72, dh=DH * 0.4)
        pen.poly([(DW * 0.32, DH * 0.72), (DW * 0.68, DH * 0.72), (DW * 0.64, DH * 0.55), (DW * 0.36, DH * 0.55)], (60, 66, 80))
        pen.ellipse(DW * 0.5, DH * 0.635, 9, 9, (200, 200, 210), w=0)
        return h
    if kind == "lab":
        room(pen, (150, 190, 184), (96, 120, 120), with_window=False)
        pen.rect(DW * 0.55, DH * 0.1, DW * 0.94, DH * 0.44, (244, 246, 244), w=4)
        pen.line([(DW * 0.6, DH * 0.2), (DW * 0.76, DH * 0.32), (DW * 0.88, DH * 0.17)], (60, 150, 220), 5)
        for i, c in enumerate([(220, 90, 90), (90, 190, 130), (90, 140, 230)]):
            fx = DW * (0.1 + i * 0.1)
            pen.poly([(fx - 10, DH * 0.5), (fx + 10, DH * 0.5), (fx + 28, DH * 0.6), (fx - 28, DH * 0.6)], c, w=3)
        h = person(pen, DW * 0.4, ground, cast[5], pose="explain", face=face, scale=sc)
        return h
    if kind == "money":
        pen.gradient((60, 70, 70), (36, 42, 44))
        pen.rect(0, DH * 0.78, DW, DH, (86, 88, 90), w=0)
        coins(pen, DW * 0.5, DH * 0.74, 1.7)
        return person(pen, DW * 0.5, ground - 30, cast[3], pose="cheeks", face="shock", scale=sc * 0.75)
    if kind == "bthumb":  # breaking story cover: dark red drama, a glowing core behind the shocked person
        pen.gradient((18, 8, 14), (120, 14, 24))
        for i in range(18):
            ang = i * math.pi / 9
            pen.poly([(DW * 0.74, DH * 0.5), (DW * 0.74 + 1600 * math.cos(ang), DH * 0.5 + 1600 * math.sin(ang)),
                      (DW * 0.74 + 1600 * math.cos(ang + 0.1), DH * 0.5 + 1600 * math.sin(ang + 0.1))], (150, 24, 34), w=0)
        for r_, col in ((250, (170, 30, 30)), (200, (220, 90, 30)), (150, (250, 170, 40)), (100, (255, 235, 150))):
            pen.ellipse(DW * 0.74, DH * 0.46, r_, r_, col, w=0)
        pen.rect(0, DH * 0.9, DW, DH, (18, 8, 14), w=0)
        return person(pen, DW * 0.74, DH * 0.99, cast[0], pose="cheeks", face="shock", scale=1.75)
    if kind == "thumb":  # covers vary in layout, colours and characters; people stay on the right so big words fit on the left
        style, pal = seed % 4, PALETTES[(seed // 4) % len(PALETTES)]
        pen.gradient(pal[0], pal[1])
        pen.rect(0, DH * 0.86, DW, DH, pal[0], w=0)
        who = cast[0]
        if style == 1:  # big question mark, a puzzled person
            pen.text(DW * 0.76, DH * 0.46, "?", 700, pal[2], stroke=0)
            return person(pen, DW * 0.72, DH * 0.99, who, pose="shrug", face="worry", scale=1.75)
        if style == 2:  # versus: robot against a person
            pen.poly([(DW * 0.58, 0), (DW, 0), (DW, DH), (DW * 0.5, DH)], pal[2], w=0)
            robot(pen, DW * 0.66, DH * 0.99, scale=1.45, pose="stand")
            h = person(pen, DW * 0.9, DH * 0.99, who, pose="cheer", face="shock", scale=1.5)
            pen.ellipse(DW * 0.77, DH * 0.5, 46, 46, (250, 214, 10))
            pen.text(DW * 0.77, DH * 0.5, "VS", 40, INK)
            return h
        if style == 3:  # screen with a chart, a shocked person next to it
            pen.rect(DW * 0.6, DH * 0.2, DW * 0.98, DH * 0.62, (20, 26, 40), r=10, w=4)
            pen.line([(DW * 0.63, DH * 0.55), (DW * 0.7, DH * 0.45), (DW * 0.76, DH * 0.5), (DW * 0.84, DH * 0.34), (DW * 0.93, DH * 0.27)], (60, 220, 120), 10)
            pen.poly([(DW * 0.93, DH * 0.23), (DW * 0.96, DH * 0.3), (DW * 0.89, DH * 0.3)], (60, 220, 120), w=0)
            return person(pen, DW * 0.72, DH * 0.99, who, pose="cheeks", face="shock", scale=1.6)
        for i in range(14):  # rays
            ang = i * math.pi / 7
            pen.poly([(DW * 0.72, DH * 0.55), (DW * 0.72 + 1500 * math.cos(ang), DH * 0.55 + 1500 * math.sin(ang)),
                      (DW * 0.72 + 1500 * math.cos(ang + 0.11), DH * 0.55 + 1500 * math.sin(ang + 0.11))], pal[2], w=0)
        robot(pen, DW * 0.9, DH * 0.98, scale=1.35, pose="point")
        return person(pen, DW * 0.68, DH * 0.99, who, pose="cheeks", face="shock", scale=1.75)
    # office (default): two people talking
    room(pen, (196, 170, 140), (132, 108, 88), night=data.get("night", False), with_window=not portrait)
    clock(pen, DW * 0.12, DH * 0.15)
    pen.rect(DW * 0.03, DH * 0.5, DW * 0.12, DH * 0.74, (120, 80, 50), w=3)
    h = person(pen, DW * 0.34 if not portrait else DW * 0.32, ground, cast[0], pose=data.get("pose", "explain"), face=face, scale=sc * (1.0 if not portrait else 0.95))
    person(pen, DW * 0.7 if not portrait else DW * 0.74, ground, cast[1], pose="stand", face="flat", scale=sc * (1.0 if not portrait else 0.95), look=-1)
    return h


# ---------- picking what to show ----------
BIG = re.compile(r"(\$\s?\d[\d,.]*\s?(?:trillion|billion|million|thousand|[TBMK])?|\d[\d,.]*\s?(?:trillion|billion|million|percent|%|x\b))", re.I)
RULES = [
    ("chat", r"\b(chatgpt|chatbot|chat|prompt|gemini|claude|copilot|assistant|answers?|asked?)\b"),
    ("server", r"\b(chips?|gpus?|nvidia|data ?centers?|servers?|compute|training|cloud|hardware|electricity|power)\b"),
    ("board", r"\b(law|laws|regulat\w*|government|court|senate|congress|ban|banned|policy|lawsuit|sues?|sued|eu|white house|rules?|lawmakers?)\b"),
    ("robot", r"\b(robots?|agents?|autonomous|humanoid|automation|automate|models?)\b"),
    ("chart", r"\b(grew|growth|rise|rose|jump\w*|surge\w*|record|valuation|revenue|funding|raised|ipo|stock|shares|market|sales|profit|users)\b"),
    ("code", r"\b(code|coding|developers?|programmers?|software|open-?source|api|apps?|engineers?)\b"),
    ("lab", r"\b(research\w*|scientists?|study|studies|discover\w*|medical|health|science|lab)\b"),
    ("money", r"\b(money|cash|billions?|millions?|dollars?|paid|price|cost|invest\w*)\b"),
]
ROTATION = ["office", "desk", "city", "robot", "office", "code", "board", "lab"]


def pick(text, index, previous, first=False, headline=""):
    """Choose a scene for the words being said. Returns (kind, data)."""
    low = text.lower()
    data = {"seed": index, "text": text}
    if first and headline:
        data["headline"] = headline
        return "news", data
    m = BIG.search(text)
    if m and previous != "number" and index % 2 == 0:
        big = re.sub(r"\s+", " ", m.group(1)).strip().upper()
        data.update(big=big[:14], small=" ".join(text.split()[:5]).upper())
        return "number", data
    for kind, pat in RULES:
        if re.search(pat, low) and kind != previous:
            if kind == "chart":
                data.update(small=" ".join(text.split()[:4]).upper(), up=not re.search(r"\b(fall|fell|drop\w*|lose|lost|cut|down|decline\w*)\b", low))
            if kind == "chat":
                data.update(q=" ".join(text.split()[:6]), a=text)
            return kind, data
    for off in range(len(ROTATION)):
        kind = ROTATION[(index + off) % len(ROTATION)]
        if kind != previous:
            return kind, data
    return "office", data


FACE_FOR = {"happy": "smile", "excited": "laugh", "shocked": "shock", "worried": "worry", "angry": "angry",
            "thinking": "flat", "sad": "frown", "neutral": "flat", "shrug": "frown"}


@lru_cache(maxsize=48)
def beat_image(kind, seed, W, H, mood, big="", small="", headline="", q="", a="", up=True, night=False):
    """Render one still picture (cached); returns (PIL image at final size, speaker head or None, accent)."""
    DH = 960 if H > W else 720
    pen = Pen(W, H, DH)
    data = dict(seed=seed, face=FACE_FOR.get(mood, "flat"), big=big, small=small, headline=headline, q=q, a=a, up=up, night=night,
                accent=[(70, 170, 220), (240, 160, 60), (110, 200, 130), (230, 100, 120)][seed % 4])
    head = scene(kind, pen, data)
    img = pen.img.resize((W, H), Image.LANCZOS)
    if head:
        k = pen.k / pen.ss
        head = tuple(v * k for v in head)
    return img, head


def talk_mouth(img, head, level):
    """Open/close the speaker's mouth by voice loudness, drawn on top of the cached picture."""
    if not head:
        return img
    x, hy, r, my = head
    s = r / 44.0
    d = ImageDraw.Draw(img := img.copy())
    skin_box = (x - 14 * s, my - 11 * s, x + 14 * s, my + 13 * s)
    d.ellipse(skin_box, fill=(244, 214, 182))
    h = (3 + 11 * min(1, level)) * s
    d.ellipse((x - 9 * s, my - h * 0.35, x + 9 * s, my + h), fill=(110, 30, 40), outline=INK, width=max(1, int(2 * s)))
    return img


def bubble(img, head, text, accent=(70, 170, 220)):
    """Speech bubble with the words said so far, over the speaker."""
    if not head or not text:
        return img
    W, H = img.size
    x, hy, r, my = head
    d = ImageDraw.Draw(img := img.copy())
    size = max(20, int(H * 0.044)) if H < W else max(24, int(W * 0.062))
    f = hand_font(size)
    words, lines, cur = text.split(), [], ""
    maxw = W * (0.42 if W > H else 0.8)
    for w_ in words:
        t_ = (cur + " " + w_).strip()
        if f.getlength(t_) > maxw and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = t_
    lines.append(cur)
    bw = max(f.getlength(l) for l in lines) + 36
    bh = len(lines) * size * 1.25 + 24
    bx = min(max(x - bw / 2, 16), W - bw - 16)
    by = max(hy - r * 3.6 - bh, 14)
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 22, fill="white", outline=INK, width=4)
    tx = min(max(x, bx + 30), bx + bw - 30)
    d.polygon([(tx - 14, by + bh - 2), (tx + 14, by + bh - 2), (x, min(hy - r * 1.35, by + bh + 70))], fill="white", outline=INK)
    d.line([(tx - 14, by + bh), (tx + 14, by + bh)], fill="white", width=6)
    for i, l in enumerate(lines):
        d.text((bx + 18, by + 12 + i * size * 1.25), l, font=f, fill=INK)
    return img


def topic_label(headline):
    small = {"A", "AN", "THE", "TO", "OF", "AS", "IS", "ARE", "AND", "FOR", "IN", "ON", "AT", "BY", "OVER", "WITH", "NOW", "ITS", "HAS", "HAVE"}
    words = [w for w in headline.upper().replace(",", " ").split() if w not in small] or headline.upper().split()
    out = ""
    for w_ in words:
        if len((out + " " + w_).strip()) > 22:
            break
        out = (out + " " + w_).strip()
    return out or words[0][:22]


def thumbnail(text, badge, out, seed=0, kind="robot", topics=None):
    """Click-friendly cover (1280x720): a shocked character in a cartoon scene, big bold words, a coloured badge."""
    from pathlib import Path
    low = text.lower()  # pick the layout that suits the title
    pick_style = 1 if "?" in text else 2 if re.search(r"\bvs\.?\b|versus", low) else 3 if re.search(r"\d|\$|billion|million|record", low) else seed % 4
    seed = seed - seed % 4 + pick_style
    img, _ = beat_image("thumb", seed, 1280, 720, "shocked")
    img = img.copy()
    # soften the left side so the words stand out against any room
    shade = Image.new("RGB", img.size, (0, 0, 0))
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    for x in range(0, 760):
        md.line((x, 0, x, 720), fill=int(150 * (1 - x / 760)))
    img.paste(shade, (0, 0), mask)
    d = ImageDraw.Draw(img)
    if topics:  # a roundup: show every topic so viewers see what is inside, not just the first story
        topics = [topic_label(t) for t in topics if t.strip()][:4]
        big = hand_font(104)
        d.text((46, 124), "AI THIS WEEK", font=big, fill=(255, 214, 10), stroke_width=9, stroke_fill="black")
        colours = [(214, 40, 52), (36, 112, 214), (30, 160, 90), (236, 130, 20)]
        y = 262
        tf = hand_font(46)
        for n, t in enumerate(topics):
            w_ = min(tf.getlength(t) + 56, 700)
            d.rounded_rectangle((46, y, 46 + w_, y + 84), 22, fill=colours[n % 4], outline="white", width=5)
            d.text((46 + 28, y + 42), t, font=tf, fill="white", anchor="lm", stroke_width=2, stroke_fill="black")
            y += 104
        bf = hand_font(40)
        bw = bf.getlength(badge) + 50
        d.rounded_rectangle((40, 36, 40 + bw, 104), 20, fill=(220, 40, 50), outline="white", width=4)
        d.text((40 + bw / 2, 70), badge, font=bf, fill="white", anchor="mm")
        path = Path(out) / "thumb.jpg"
        img.save(path, quality=90)
        return path
    words = " ".join(text.replace("|", " ").split()[:7]).upper()
    size = 132
    while size > 70:
        f = hand_font(size)
        lines, cur = [], ""
        for w_ in words.split():
            t_ = (cur + " " + w_).strip()
            if f.getlength(t_) > 640 and cur:
                lines.append(cur)
                cur = w_
            else:
                cur = t_
        lines.append(cur)
        if len(lines) <= 3:
            break
        size -= 8
    y = 360 - len(lines) * size * 0.62
    for n, line in enumerate(lines):
        d.text((46, y), line, font=f, fill=(255, 214, 10) if n == 0 else "white", stroke_width=10, stroke_fill="black")
        y += int(size * 1.15)
    bf = hand_font(40)
    bw = bf.getlength(badge) + 50
    d.rounded_rectangle((40, 36, 40 + bw, 104), 20, fill=(220, 40, 50), outline="white", width=4)
    d.text((40 + bw / 2, 70), badge, font=bf, fill="white", anchor="mm")
    path = Path(out) / "thumb.jpg"
    img.save(path, quality=90)
    return path


def split_headline(title):
    """Fallback when the script gave no cover words: the subject before the verb, and the rest as a short line."""
    m = re.search(r"\b(launch\w*|unveil\w*|reveal\w*|announc\w*|raise\w*|quit\w*|release\w*|ban\w*|sue\w*|warn\w*|cut\w*|beat\w*|hit\w*|get\w*|now|is|are|as)\b", title, re.I)
    if m and m.start() > 3:
        return title[:m.start()].strip(), " ".join(title[m.start():].split()[:5])
    w = title.split()
    return " ".join(w[:3]), " ".join(w[3:8])


def breaking_thumbnail(main, sub, out, seed=0):
    """Cover for a breaking story: only the one big thing, nothing about 'this week'."""
    from pathlib import Path
    img, _ = beat_image("bthumb", seed, 1280, 720, "shocked")
    img = img.copy()
    d = ImageDraw.Draw(img)
    main = main.upper().strip()
    size = 190
    while size > 80:
        f = hand_font(size)
        words, lines, cur = main.split(), [], ""
        for w_ in words:
            t_ = (cur + " " + w_).strip()
            if f.getlength(t_) > 700 and cur:
                lines.append(cur)
                cur = w_
            else:
                cur = t_
        lines.append(cur)
        if len(lines) <= 2 and max(f.getlength(l) for l in lines) <= 700:
            break
        size -= 10
    y = 150
    for l in lines:
        d.text((44, y), l, font=f, fill=(255, 224, 20), stroke_width=12, stroke_fill="black")
        y += int(size * 1.1)
    if sub:
        sub = sub.upper()
        ssz = 54
        while ssz > 28 and hand_font(ssz).getlength(sub) > 650:
            ssz -= 4
        sf = hand_font(ssz)
        bw = sf.getlength(sub) + 50
        d.rounded_rectangle((40, y + 14, 40 + bw, y + 104), 18, fill="white", outline="black", width=5)
        d.text((40 + bw / 2, y + 59), sub, font=sf, fill=(190, 20, 30), anchor="mm")
    bf = hand_font(54)
    d.rounded_rectangle((36, 30, 36 + bf.getlength("BREAKING") + 56, 118), 18, fill=(215, 20, 35), outline="white", width=6)
    d.text((36 + (bf.getlength("BREAKING") + 56) / 2, 74), "BREAKING", font=bf, fill="white", anchor="mm")
    path = Path(out) / "thumb.jpg"
    img.save(path, quality=90)
    return path


# ---------------- custom cover for Shorts (vertical 1080x1920) ----------------
COVER_PALETTES = [  # (top, bottom, burst, accent)
    ((10, 24, 70), (180, 30, 50), (255, 255, 255), (255, 214, 10)),
    ((8, 8, 30), (70, 30, 140), (255, 90, 120), (255, 224, 40)),
    ((0, 40, 90), (0, 120, 200), (255, 255, 255), (255, 80, 60)),
    ((20, 20, 24), (200, 20, 40), (255, 220, 60), (255, 255, 255)),
    ((0, 60, 70), (20, 160, 120), (255, 255, 255), (255, 214, 10)),
]
COVER_ICONS = [(r"quit|resign|fired|leave|walk", "door"), (r"ban|block|lock|privacy|secret|safe", "lock"), (r"chip|nvidia|gpu|hardware", "chip"),
               (r"sue|lawsuit|court|law|regulat|senate|congress|eu\b", "scale"), (r"\$|billion|million|price|cost|invest|funding|valuation", "dollar"),
               (r"launch|release|new|unveil|debut|rocket", "rocket"), (r"warn|risk|danger|threat|attack|hack|leak", "warning"),
               (r"job|work|hire|layoff", "building"), (r"phone|app|message|whatsapp|iphone|android", "phone"), (r"brain|model|gpt|gemini|claude|llm|ai\b", "brain"),
               (r"video|watch|see|eye", "eye"), (r"pause|delay|stop|halt", "pause")]


def cover_icon(text):
    for pat, name in COVER_ICONS:
        if re.search(pat, text.lower()):
            return name
    return "bolt"


def short_cover(main, sub, out, badge="AI NEWS", seed=0, mood="shocked", breaking=False):
    """A custom vertical cover for a Short: big shocked host, huge words, a topic icon, a badge. Colours change from video to video."""
    from pathlib import Path
    import directed2d as D
    top, bottom, burst, accent = COVER_PALETTES[seed % len(COVER_PALETTES)]
    W, H = 1080, 1920
    pen = Pen(W, H, H)
    pen.gradient(top, bottom, 0, pen.DH)
    cx, cy = W / 2, 1330
    import math
    for i in range(18):  # sunburst rays behind the host
        a0, a1 = i * 2 * math.pi / 18, (i + 0.5) * 2 * math.pi / 18
        pen.poly([(cx, cy), (cx + 1700 * math.cos(a0), cy + 1700 * math.sin(a0)), (cx + 1700 * math.cos(a1), cy + 1700 * math.sin(a1))],
                 tuple(int(c * 0.22 + b * 0.78) for c, b in zip(burst, (top[0] // 2 + 90, top[1] // 2 + 90, top[2] // 2 + 90))))
    pen.ellipse(cx, cy + 20, 380, 380, tuple(min(255, c + 40) for c in bottom), w=0)
    face = {"excited": "laugh", "shocked": "shock", "worried": "worry", "angry": "angry", "happy": "smile", "sad": "frown"}.get(mood, "shock")
    person(pen, cx, 2070, "host", pose="cheeks" if face in ("shock", "worry") else "point", face=face, scale=3.6)
    ic = cover_icon(f"{main} {sub}")
    pen.ellipse(890, 1220, 128, 128, accent, w=0)
    pen.ellipse(890, 1220, 112, 112, (255, 255, 255), w=0)
    D.icon(pen, ic, 890, 1220, 80)
    img = pen.img.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    # badge
    bf = hand_font(64)
    label = "BREAKING" if breaking else badge
    bw = bf.getlength(label) + 80
    col = (215, 20, 35) if breaking else accent
    d.rounded_rectangle((60, 80, 60 + bw, 190), 28, fill=col, outline="white", width=7)
    d.text((60 + bw / 2, 135), label, font=bf, fill="white" if breaking else (20, 20, 40), anchor="mm")
    # headline: as big as fits in 3 lines
    words = main.upper().split()[:6]
    size = 210
    while size > 96:
        f = hand_font(size)
        lines, cur = [], ""
        for w_ in words:
            t_ = (cur + " " + w_).strip()
            if f.getlength(t_) > W - 140 and cur:
                lines.append(cur)
                cur = w_
            else:
                cur = t_
        lines.append(cur)
        if len(lines) <= 3 and max(f.getlength(l) for l in lines) <= W - 140:
            break
        size -= 12
    y = 250
    for n, l in enumerate(lines):
        d.text((W / 2, y), l, font=f, fill=accent if n == 0 else "white", anchor="mt", stroke_width=14, stroke_fill="black")
        y += int(size * 1.08)
    if sub:
        sub = sub.upper()
        ssz = 76
        while ssz > 40 and hand_font(ssz).getlength(sub) > W - 200:
            ssz -= 4
        sf = hand_font(ssz)
        sw = sf.getlength(sub) + 80
        d.rounded_rectangle((W / 2 - sw / 2, y + 20, W / 2 + sw / 2, y + 140), 26, fill="white", outline="black", width=6)
        d.text((W / 2, y + 80), sub, font=sf, fill=(190, 20, 30), anchor="mm")
    d.rounded_rectangle((18, 18, W - 18, H - 18), 40, outline=accent, width=14)
    path = Path(out) / "thumb.jpg"
    img.convert("RGB").save(path, quality=92)
    return path
