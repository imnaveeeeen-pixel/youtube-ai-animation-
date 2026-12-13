"""A vocabulary of drawn things. Each icon is drawn at (x, y) with size s (about its width); p in 0..1 is how far it has 'happened' (bars growing, line drawing, lock closing)
so scenes can animate them. The director composes these into scenes; nothing here is a scene."""
import math

INK = (24, 24, 32)
BL, RD, GR, YL, OR, PU, GY = (36, 112, 235), (225, 55, 60), (40, 170, 90), (250, 190, 30), (245, 130, 40), (140, 90, 200), (120, 130, 145)


def _tx(c, x, y, s, label, size=34, col=INK):
    if label:
        c.text(x, y, label[:22], size, col)


def server(c, x, y, s, p=1, col=BL, label=None):
    for i in range(3):
        yy = y - s * 0.45 + i * s * 0.34
        c.rect(x - s * 0.4, yy, x + s * 0.4, yy + s * 0.28, fill=(60, 66, 84), outline=INK, w=4, r=8)
        c.circle(x - s * 0.28, yy + s * 0.14, s * 0.04, fill=GR if i != 1 or p < 1 else RD)
        c.line([(x - s * 0.1, yy + s * 0.14), (x + s * 0.3, yy + s * 0.14)], (150, 160, 180), 4)


def chip(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.3, y - s * 0.3, x + s * 0.3, y + s * 0.3, fill=(50, 56, 72), outline=INK, w=5, r=10)
    c.rect(x - s * 0.16, y - s * 0.16, x + s * 0.16, y + s * 0.16, fill=col)
    for i in range(-2, 3):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ox, oy = (dx * s * 0.3, i * s * 0.12) if dx else (i * s * 0.12, dy * s * 0.3)
            c.line([(x + ox, y + oy), (x + ox + dx * s * 0.12, y + oy + dy * s * 0.12)], INK, 5)


def globe(c, x, y, s, p=1, col=BL, label=None):
    c.circle(x, y, s * 0.45, fill=(120, 190, 250), outline=INK, w=5)
    c.ellipse(x, y, s * 0.2, s * 0.45, outline=INK, w=3)
    c.line([(x - s * 0.45, y), (x + s * 0.45, y)], INK, 3)
    c.ellipse(x - s * 0.12, y - s * 0.12, s * 0.14, s * 0.1, fill=(90, 180, 100))
    c.ellipse(x + s * 0.17, y + s * 0.14, s * 0.12, s * 0.09, fill=(90, 180, 100))


def document(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.3, y - s * 0.4, x + s * 0.3, y + s * 0.4, fill=(255, 255, 255), outline=INK, w=5, r=6)
    for i in range(5):
        c.line([(x - s * 0.2, y - s * 0.26 + i * s * 0.15), (x + s * (0.2 if i < 4 else 0.05), y - s * 0.26 + i * s * 0.15)], (150, 155, 170), 5)


def bars(c, x, y, s, p=1, col=GR, label=None, up=True):
    vals = [0.25, 0.4, 0.55, 0.75, 0.95] if up else [0.95, 0.75, 0.55, 0.38, 0.2]
    c.rect(x - s * 0.5, y - s * 0.45, x + s * 0.5, y + s * 0.45, fill=(255, 255, 255), outline=INK, w=5, r=12)
    for i, v in enumerate(vals):
        h = s * 0.7 * v * min(1, max(0, p * 1.4 - i * 0.12))
        c.rect(x - s * 0.4 + i * s * 0.17, y + s * 0.35 - h, x - s * 0.4 + i * s * 0.17 + s * 0.11, y + s * 0.35, fill=col if up else RD)


def bars_down(c, x, y, s, p=1, col=RD, label=None):
    bars(c, x, y, s, p, RD, label, up=False)


def line_chart(c, x, y, s, p=1, col=GR, label=None, up=True):
    c.rect(x - s * 0.5, y - s * 0.45, x + s * 0.5, y + s * 0.45, fill=(255, 255, 255), outline=INK, w=5, r=12)
    ys = [0.3, 0.1, 0.18, -0.05, -0.2, -0.32] if up else [-0.3, -0.12, -0.18, 0.02, 0.2, 0.32]
    pts = [(x - s * 0.38 + i * s * 0.152, y + yy * s) for i, yy in enumerate(ys)]
    n = max(2, int(2 + p * (len(pts) - 2)))
    c.line(pts[:n], col if up else RD, 9)
    if p > 0.95:
        c.arrow(pts[-2], (pts[-1][0] + 10, pts[-1][1] + (-8 if up else 8)), col if up else RD, 9, 28)


def line_down(c, x, y, s, p=1, col=RD, label=None):
    line_chart(c, x, y, s, p, RD, label, up=False)


def door(c, x, y, s, p=1, col=OR, label=None):
    c.rect(x - s * 0.3, y - s * 0.5, x + s * 0.3, y + s * 0.5, fill=(150, 100, 60), outline=INK, w=5, r=8)
    c.circle(x + s * 0.18, y + s * 0.05, s * 0.04, fill=YL)
    c.rect(x - s * 0.2, y - s * 0.4, x + s * 0.2, y - s * 0.05, outline=(110, 70, 40), w=4)


def scale_balance(c, x, y, s, p=1, col=INK, label=None):
    c.line([(x, y - s * 0.4), (x, y + s * 0.4)], INK, 7)
    c.line([(x - s * 0.1, y + s * 0.4), (x + s * 0.1, y + s * 0.4)], INK, 9)
    tilt = math.sin(p * 3) * 0.08 * s
    c.line([(x - s * 0.42, y - s * 0.3 + tilt), (x + s * 0.42, y - s * 0.3 - tilt)], INK, 7)
    for sx, t in ((-1, tilt), (1, -tilt)):
        c.line([(x + sx * s * 0.42, y - s * 0.3 + t), (x + sx * s * 0.42, y - s * 0.05 + t)], INK, 4)
        c.ellipse(x + sx * s * 0.42, y - s * 0.03 + t, s * 0.14, s * 0.05, fill=YL, outline=INK, w=4)


def phone(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.22, y - s * 0.42, x + s * 0.22, y + s * 0.42, fill=(40, 44, 56), outline=INK, w=5, r=18)
    c.rect(x - s * 0.18, y - s * 0.34, x + s * 0.18, y + s * 0.3, fill=(230, 244, 255), r=8)
    c.rect(x - s * 0.13, y - s * 0.25, x + s * 0.1, y - s * 0.15, fill=col, r=6)
    c.rect(x - s * 0.1, y - s * 0.08, x + s * 0.13, y + s * 0.02, fill=(190, 200, 215), r=6)


def laptop(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.4, y - s * 0.3, x + s * 0.4, y + s * 0.18, fill=(40, 44, 56), outline=INK, w=5, r=10)
    c.rect(x - s * 0.34, y - s * 0.24, x + s * 0.34, y + s * 0.12, fill=(220, 240, 255), r=6)
    c.poly([(x - s * 0.5, y + s * 0.18), (x + s * 0.5, y + s * 0.18), (x + s * 0.42, y + s * 0.28), (x - s * 0.42, y + s * 0.28)], fill=(150, 156, 170), outline=INK, w=4)


def shield(c, x, y, s, p=1, col=BL, label=None):
    c.poly([(x - s * 0.35, y - s * 0.4), (x + s * 0.35, y - s * 0.4), (x + s * 0.35, y + s * 0.05), (x, y + s * 0.45), (x - s * 0.35, y + s * 0.05)], fill=col, outline=INK, w=5)
    c.line([(x - s * 0.14, y), (x - s * 0.03, y + s * 0.12), (x + s * 0.17, y - s * 0.12)], (255, 255, 255), 10)


def lock(c, x, y, s, p=1, col=YL, label=None):
    c.arc(x, y - s * 0.15, s * 0.2, 180 if p > 0.5 else 200, 360 if p > 0.5 else 340, INK, 9)
    c.rect(x - s * 0.3, y - s * 0.12, x + s * 0.3, y + s * 0.38, fill=col, outline=INK, w=5, r=10)
    c.circle(x, y + s * 0.1, s * 0.06, fill=INK)


def warning(c, x, y, s, p=1, col=YL, label=None):
    c.poly([(x, y - s * 0.42), (x + s * 0.42, y + s * 0.34), (x - s * 0.42, y + s * 0.34)], fill=col, outline=INK, w=6)
    c.line([(x, y - s * 0.15), (x, y + s * 0.1)], INK, 11)
    c.circle(x, y + s * 0.23, s * 0.035, fill=INK)


def question(c, x, y, s, p=1, col=PU, label=None):
    c.text(x, y, "?", s * 1.1, col, stroke=3, stroke_col=INK)


def bulb(c, x, y, s, p=1, col=YL, label=None):
    c.circle(x, y - s * 0.1, s * 0.3, fill=col, outline=INK, w=5)
    c.rect(x - s * 0.12, y + s * 0.18, x + s * 0.12, y + s * 0.38, fill=(170, 175, 190), outline=INK, w=4, r=4)
    for a in (-60, -20, 20, 60, 100, 140):
        r = math.radians(a - 90)
        c.line([(x + math.cos(r) * s * 0.4, y - s * 0.1 + math.sin(r) * s * 0.4), (x + math.cos(r) * s * 0.52, y - s * 0.1 + math.sin(r) * s * 0.52)], INK, 5)


def coin(c, x, y, s, p=1, col=YL, label=None):
    for i in range(3):
        c.ellipse(x, y + s * 0.2 - i * s * 0.13, s * 0.32, s * 0.11, fill=col, outline=INK, w=4)
    c.text(x, y - s * 0.3, "$", s * 0.4, INK)


def building(c, x, y, s, p=1, col=GY, label=None):
    c.rect(x - s * 0.3, y - s * 0.5, x + s * 0.3, y + s * 0.5, fill=col, outline=INK, w=5)
    for i in range(3):
        for j in range(4):
            c.rect(x - s * 0.2 + i * s * 0.15, y - s * 0.4 + j * s * 0.2, x - s * 0.1 + i * s * 0.15, y - s * 0.3 + j * s * 0.2, fill=(255, 230, 140))


def brain_net(c, x, y, s, p=1, col=BL, label=None):
    pts = [(-0.3, -0.25), (-0.3, 0.0), (-0.3, 0.25), (0, -0.35), (0, -0.1), (0, 0.12), (0, 0.35), (0.3, -0.15), (0.3, 0.15)]
    layers = [[0, 1, 2], [3, 4, 5, 6], [7, 8]]
    for a, b in zip(layers, layers[1:]):
        for i in a:
            for j in b:
                c.line([(x + pts[i][0] * s, y + pts[i][1] * s), (x + pts[j][0] * s, y + pts[j][1] * s)], (150, 160, 185), 3)
    for px, py in pts:
        c.circle(x + px * s, y + py * s, s * 0.06, fill=col, outline=INK, w=3)


def robot(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.3, y - s * 0.3, x + s * 0.3, y + s * 0.3, fill=(190, 200, 215), outline=INK, w=5, r=14)
    for sx in (-1, 1):
        c.circle(x + sx * s * 0.13, y - s * 0.06, s * 0.07, fill=col, outline=INK, w=3)
    c.rect(x - s * 0.14, y + s * 0.1, x + s * 0.14, y + s * 0.18, fill=INK, r=4)
    c.line([(x, y - s * 0.3), (x, y - s * 0.45)], INK, 5)
    c.circle(x, y - s * 0.47, s * 0.05, fill=RD)


def clock(c, x, y, s, p=1, col=BL, label=None):
    c.circle(x, y, s * 0.4, fill=(255, 255, 255), outline=INK, w=6)
    a = p * 6.28
    c.line([(x, y), (x + math.sin(a) * s * 0.3, y - math.cos(a) * s * 0.3)], INK, 7)
    c.line([(x, y), (x, y - s * 0.2)], INK, 7)


def megaphone(c, x, y, s, p=1, col=RD, label=None):
    c.poly([(x - s * 0.35, y - s * 0.12), (x + s * 0.25, y - s * 0.4), (x + s * 0.25, y + s * 0.4), (x - s * 0.35, y + s * 0.12)], fill=col, outline=INK, w=5)
    c.rect(x - s * 0.45, y - s * 0.12, x - s * 0.35, y + s * 0.12, fill=INK)
    for k in (1, 2):
        c.arc(x + s * 0.25, y, s * 0.12 * k + s * 0.1, -50, 50, INK, 5)


def chat(c, x, y, s, p=1, col=BL, label=None):
    c.rect(x - s * 0.45, y - s * 0.35, x + s * 0.2, y + s * 0.05, fill=col, outline=INK, w=5, r=16)
    c.rect(x - s * 0.2, y + s * 0.1, x + s * 0.45, y + s * 0.42, fill=(235, 238, 245), outline=INK, w=5, r=16)
    for i in range(3):
        c.circle(x - s * 0.1 + i * s * 0.12, y - s * 0.15, s * 0.03, fill=(255, 255, 255))


def video(c, x, y, s, p=1, col=RD, label=None):
    c.rect(x - s * 0.42, y - s * 0.28, x + s * 0.42, y + s * 0.28, fill=(40, 44, 56), outline=INK, w=5, r=14)
    c.poly([(x - s * 0.1, y - s * 0.14), (x + s * 0.16, y), (x - s * 0.1, y + s * 0.14)], fill=(255, 255, 255))


def magnifier(c, x, y, s, p=1, col=BL, label=None):
    c.circle(x - s * 0.08, y - s * 0.08, s * 0.28, fill=(225, 242, 255), outline=INK, w=7)
    c.line([(x + s * 0.12, y + s * 0.12), (x + s * 0.4, y + s * 0.4)], INK, 12)


def bolt(c, x, y, s, p=1, col=YL, label=None):
    c.poly([(x + s * 0.1, y - s * 0.45), (x - s * 0.22, y + s * 0.05), (x - s * 0.02, y + s * 0.05), (x - s * 0.12, y + s * 0.45), (x + s * 0.24, y - s * 0.08), (x + s * 0.03, y - s * 0.08)], fill=col, outline=INK, w=5)


def trophy(c, x, y, s, p=1, col=YL, label=None):
    c.poly([(x - s * 0.28, y - s * 0.35), (x + s * 0.28, y - s * 0.35), (x + s * 0.2, y + s * 0.05), (x - s * 0.2, y + s * 0.05)], fill=col, outline=INK, w=5)
    c.line([(x, y + s * 0.05), (x, y + s * 0.28)], INK, 8)
    c.rect(x - s * 0.18, y + s * 0.28, x + s * 0.18, y + s * 0.38, fill=INK)


def cloud(c, x, y, s, p=1, col=(200, 220, 245), label=None):
    for dx, dy, r in ((-0.2, 0.05, 0.2), (0, -0.08, 0.26), (0.22, 0.05, 0.2)):
        c.circle(x + dx * s, y + dy * s, r * s, fill=col, outline=INK, w=4)
    c.rect(x - s * 0.34, y + s * 0.02, x + s * 0.4, y + s * 0.24, fill=col)


def crowd(c, x, y, s, p=1, col=GY, label=None):
    for i, dx in enumerate((-0.28, 0, 0.28)):
        c.circle(x + dx * s, y - s * 0.2 + (i % 2) * s * 0.06, s * 0.1, fill=(255, 255, 255), outline=col, w=5)
        c.line([(x + dx * s, y - s * 0.1 + (i % 2) * s * 0.06), (x + dx * s, y + s * 0.25)], col, 7)
        c.line([(x + dx * s - s * 0.1, y + s * 0.02), (x + dx * s + s * 0.1, y + s * 0.02)], col, 6)


def sign(c, x, y, s, p=1, col=(255, 255, 255), label=None):
    w = max(s * 0.9, c.text_width(label or "", 40) + 40)
    c.line([(x, y + 10), (x, y + s * 0.5)], INK, 8)
    c.rect(x - w / 2, y - 36, x + w / 2, y + 36, fill=col, outline=INK, w=5, r=12)
    c.text(x, y, label or "", 40, INK)


def banner(c, x, y, s, p=1, col=INK, label=None):
    w = c.text_width(label or "", 64) + 90
    c.rect(x - w / 2, y - 52, x + w / 2, y + 52, fill=(24, 24, 32), outline=(255, 255, 255), w=4, r=26)
    c.text(x, y, label or "", 64, (255, 255, 255))


ICONS = {f.__name__: f for f in (banner, server, chip, globe, document, bars, bars_down, line_chart, line_down, door, scale_balance, phone, laptop, shield, lock, warning, question, bulb, coin, building,
                                  brain_net, robot, clock, megaphone, chat, video, magnifier, bolt, trophy, cloud, crowd, sign)}
ICON_DEFAULT_SIZE = 260
