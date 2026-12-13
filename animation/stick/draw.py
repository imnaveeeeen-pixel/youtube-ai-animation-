"""Supersampled 2D canvas in fixed design units (1080 x 1920 portrait, 1920 x 1080 landscape) with a camera (focus point + zoom)."""
import math

from PIL import Image, ImageDraw, ImageFont

import scenes


class Canvas:
    def __init__(self, W, H, DW, DH, ss=2):
        self.W, self.H, self.DW, self.DH, self.ss = W, H, DW, DH, ss
        self.k = W * ss / DW
        self.img = Image.new("RGB", (W * ss, H * ss), (255, 255, 255))
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.cam = (DW / 2, DH / 2, 1.0)
        self._fonts = {}

    # ---- coordinates
    def P(self, x, y):
        fx, fy, z = self.cam
        return ((x - fx) * z + self.DW / 2) * self.k, ((y - fy) * z + self.DH / 2) * self.k

    def S(self, v):
        return v * self.cam[2] * self.k

    def font(self, size):
        key = int(size)
        if key not in self._fonts:
            self._fonts[key] = scenes.hand_font(max(8, int(self.S(size))))
        return self._fonts[key]

    # ---- primitives
    def line(self, pts, col, w, cap=True):
        q = [self.P(*p) for p in pts]
        w = max(1, self.S(w))
        self.d.line(q, fill=col, width=int(w), joint="curve")
        if cap:
            r = w / 2
            for x, y in (q[0], q[-1]):
                self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def circle(self, x, y, r, fill=None, outline=None, w=0):
        cx, cy = self.P(x, y)
        R = self.S(r)
        self.d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=fill, outline=outline, width=int(self.S(w)) if w else 0)

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, w=0):
        cx, cy = self.P(x, y)
        self.d.ellipse((cx - self.S(rx), cy - self.S(ry), cx + self.S(rx), cy + self.S(ry)), fill=fill, outline=outline, width=int(self.S(w)) if w else 0)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, w=0, r=0):
        a, b = self.P(x0, y0), self.P(x1, y1)
        if r:
            self.d.rounded_rectangle((a[0], a[1], b[0], b[1]), radius=self.S(r), fill=fill, outline=outline, width=int(self.S(w)) if w else 0)
        else:
            self.d.rectangle((a[0], a[1], b[0], b[1]), fill=fill, outline=outline, width=int(self.S(w)) if w else 0)

    def poly(self, pts, fill=None, outline=None, w=0):
        q = [self.P(*p) for p in pts]
        self.d.polygon(q, fill=fill, outline=outline)
        if outline and w:
            self.line(pts + [pts[0]], outline, w)

    def arc(self, x, y, r, a0, a1, col, w):
        cx, cy = self.P(x, y)
        R = self.S(r)
        self.d.arc((cx - R, cy - R, cx + R, cy + R), a0, a1, fill=col, width=max(1, int(self.S(w))))

    def text(self, x, y, s, size, col=(20, 20, 20), anchor="mm", stroke=0, stroke_col=(0, 0, 0)):
        cx, cy = self.P(x, y)
        self.d.text((cx, cy), s, font=self.font(size), fill=col, anchor=anchor, stroke_width=int(self.S(stroke)), stroke_fill=stroke_col)

    def text_width(self, s, size):
        return self.d.textlength(s, font=self.font(size)) / self.k / self.cam[2]

    def wrap(self, s, size, max_w):
        words, lines, cur = s.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if cur and self.text_width(t, size) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        return lines + [cur] if cur else lines

    def arrow(self, a, b, col, w=10, head=34):
        self.line([a, b], col, w)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        p1 = (b[0] - head * math.cos(ang - 0.45), b[1] - head * math.sin(ang - 0.45))
        p2 = (b[0] - head * math.cos(ang + 0.45), b[1] - head * math.sin(ang + 0.45))
        self.poly([b, p1, p2], fill=col)

    def gradient(self, top, bottom):
        h = self.img.height
        strip = Image.new("RGB", (1, h))
        for y in range(h):
            f = y / (h - 1)
            strip.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * f) for i in range(3)))
        self.img.paste(strip.resize(self.img.size), (0, 0))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def result(self):
        return self.img.resize((self.W, self.H), Image.LANCZOS) if self.ss != 1 else self.img
