"""Stick figures. ONE main character ("Max") drawn from a locked identity; extra figures (CEO, engineer, crowd member...) exist only when a scene needs them and are visibly
different (colour, accessory, name tag) so they are never mistaken for Max. Angles: 0 = straight down, +90 = toward +x, 180 = straight up (degrees, screen space)."""
import math

INK = (24, 24, 32)
IDENTITY = {"main_character": {"name": "Max", "ink": INK, "accent": (36, 112, 235), "accessory": "cap_glasses", "locked": True}}
EXTRA_STYLE = {  # role -> (ink, accent, accessory)
    "ceo": ((60, 20, 30), (200, 40, 50), "tie"), "engineer": ((20, 60, 50), (240, 180, 20), "hardhat"), "scientist": ((40, 40, 90), (90, 200, 220), "coat"),
    "doctor": ((30, 70, 90), (240, 240, 240), "coat"), "regulator": ((50, 50, 60), (120, 90, 50), "suit"), "investor": ((40, 60, 30), (60, 170, 80), "tie"),
    "crowd": ((90, 90, 100), (150, 150, 165), "none"), "worker": ((70, 50, 30), (230, 130, 40), "hardhat"), "person": ((50, 70, 100), (140, 90, 200), "none"),
}

L_TORSO, L_UA, L_FA, L_TH, L_SH, HEAD_R = 150, 78, 74, 100, 96, 44

POSES = {  # (l_sh, l_el, r_sh, r_el, l_hip, l_kn, r_hip, r_kn, lean, tilt)
    "stand": (-12, -8, 12, 8, -6, -4, 6, 4, 0, 0),
    "explain": (-10, -5, 70, 120, -6, -4, 6, 4, 0, 0), "present": (-60, -100, 60, 100, -8, -6, 8, 6, 0, 0),
    "think": (-12, -8, 40, 175, -6, -4, 6, 4, 4, 8), "shock": (-150, -165, 150, 165, -10, -8, 10, 8, -6, -6),
    "shrug": (-55, -90, 55, 90, -6, -4, 6, 4, 0, 6), "cheer": (-165, -175, 165, 175, -12, -6, 12, 6, -3, 0),
    "worry": (-30, 20, 30, -20, -6, -4, 6, 4, 6, -6), "arms_crossed": (35, 100, -35, -100, -6, -4, 6, 4, 0, 0),
    "walk_a": (-35, -50, 35, 50, 24, 10, -24, -40, 0, 0), "walk_b": (35, 50, -35, -50, -24, -40, 24, 10, 0, 0),
    "point": None,
}
EXPRESSIONS = {  # brow tilt (l, r) deg, brow lift px, eye openness, default mouth
    "neutral": (0, 0, 0, 1.0, "closed"), "serious": (-14, 14, 4, 0.8, "closed"), "worried": (16, -16, -4, 1.0, "closed"), "excited": (8, -8, -8, 1.15, "wide"),
    "curious": (0, 14, -6, 1.05, "closed"), "surprised": (10, -10, -16, 1.5, "open"), "angry": (-22, 22, 8, 0.7, "closed"), "happy": (6, -6, -6, 0.9, "wide"),
}
MOUTHS = {"closed": (22, 2), "neutral": (20, 5), "open": (14, 20), "wide": (28, 12), "rounded": (11, 15), "teeth": (24, 9)}


def lerp_pose(a, b, f):
    f = f * f * (3 - 2 * f)
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def point_pose(base, shoulder_xy, target, side="r"):
    """Straight arm toward a target point, other limbs from base."""
    ang = math.degrees(math.atan2(target[0] - shoulder_xy[0], target[1] - shoulder_xy[1]))
    p = list(base)
    if side == "r":
        p[2], p[3] = ang, ang
    else:
        p[0], p[1] = ang, ang
    return tuple(p)


def _end(x, y, ang, ln):
    a = math.radians(ang)
    return x + ln * math.sin(a), y + ln * math.cos(a)


class Figure:
    def __init__(self, cid="main_character", role=None, label=None, scale=1.0, facing=1):
        self.cid, self.role, self.scale, self.facing = cid, role, scale, facing
        if cid == "main_character":
            st = IDENTITY[cid]
            self.ink, self.accent, self.acc, self.label = st["ink"], st["accent"], st["accessory"], None
        else:
            ink, accent, acc = EXTRA_STYLE.get(role or "person", EXTRA_STYLE["person"])
            self.ink, self.accent, self.acc, self.label = ink, accent, acc, label

    def height(self):
        return (L_TORSO + L_TH + L_SH + 2 * HEAD_R + 10) * self.scale

    def joints(self, x, ground_y, pose, bob=0.0):
        s, f = self.scale, self.facing
        l_sh, l_el, r_sh, r_el, l_hip, l_kn, r_hip, r_kn, lean, tilt = pose
        hip = (x, ground_y - (L_TH + L_SH) * s + bob)
        top = (hip[0] + math.sin(math.radians(lean * f)) * L_TORSO * s, hip[1] - math.cos(math.radians(lean)) * L_TORSO * s)
        sh = top
        head = (top[0] + math.sin(math.radians(tilt * f)) * 22 * s, top[1] - (HEAD_R + 16) * s)
        J = {"hip": hip, "sh": sh, "head": head}
        for side, (a1, a2, h1, k1) in (("l", (l_sh, l_el, l_hip, l_kn)), ("r", (r_sh, r_el, r_hip, r_kn))):
            e = _end(*sh, a1 * f, L_UA * s)
            h = _end(*e, a2 * f, L_FA * s)
            k = _end(*hip, h1 * f, L_TH * s)
            fo = _end(*k, k1 * f, L_SH * s)
            J.update({f"{side}_e": e, f"{side}_h": h, f"{side}_k": k, f"{side}_f": fo})
        return J

    def draw(self, c, x, ground_y, pose="stand", expression="neutral", mouth=None, t=0.0, bob=True, point=None, alpha=255):
        base = POSES[pose] if isinstance(pose, str) and POSES.get(pose) else POSES["stand"]
        if isinstance(pose, tuple):
            base = pose
        b = math.sin(t * 2.6) * 4 * self.scale if bob else 0.0
        J = self.joints(x, ground_y, base, b)
        ink = (*self.ink, alpha)
        w = 11 * self.scale
        c.line([J["hip"], J["sh"]], ink, w)
        for s in "lr":
            c.line([J["sh"], J[f"{s}_e"], J[f"{s}_h"]], ink, w)
            c.line([J["hip"], J[f"{s}_k"], J[f"{s}_f"]], ink, w)
            fx = J[f"{s}_f"]
            c.line([fx, (fx[0] + 22 * self.scale * self.facing, fx[1])], ink, w)  # foot
            c.circle(*J[f"{s}_h"], 7 * self.scale, fill=ink)  # hand
        if self.acc in ("tie", "suit"):
            c.poly([(J["sh"][0] - 9 * self.scale, J["sh"][1] + 6 * self.scale), (J["sh"][0] + 9 * self.scale, J["sh"][1] + 6 * self.scale), (J["sh"][0], J["sh"][1] + 68 * self.scale)], fill=(*self.accent, alpha))
        elif self.acc == "coat":
            c.line([J["hip"], J["sh"]], (*self.accent, 200), w * 2.6)
            c.line([J["hip"], J["sh"]], ink, w * 0.5)
        elif self.cid == "main_character":
            c.line([J["hip"], J["sh"]], (*self.accent, alpha), w * 2.2)  # Max's blue hoodie
            c.line([J["hip"], J["sh"]], ink, w * 0.45)
        self._head(c, J["head"], expression, mouth, t)
        if self.label:
            c.rect(x - 120 * self.scale, ground_y + 14, x + 120 * self.scale, ground_y + 14 + 48 * self.scale, fill=(255, 255, 255, 235), outline=ink, w=3, r=10)
            c.text(x, ground_y + 14 + 22 * self.scale, self.label[:18], 30 * self.scale, ink)
        return J

    def _head(self, c, hc, expression, mouth, t):
        s, f = self.scale, self.facing
        x, y = hc
        ink = self.ink
        r = HEAD_R * s
        c.circle(x, y, r, fill=(255, 255, 255), outline=ink, w=9 * s)
        bl, br, lift, eye_o, dm = EXPRESSIONS.get(expression, EXPRESSIONS["neutral"])
        blink = 0.12 if (t * 1.0) % 3.4 < 0.12 else 1.0
        ey = y - 6 * s
        for sx, tilt in ((-1, bl), (1, br)):
            ex = x + sx * 17 * s + 4 * s * f
            c.ellipse(ex, ey, 5.5 * s, 7.5 * s * eye_o * blink, fill=ink)
            a = math.radians(tilt * sx)
            bx0, bx1 = ex - 11 * s, ex + 11 * s
            c.line([(bx0, ey - 17 * s + lift * s - math.sin(a) * 11 * s * -1), (bx1, ey - 17 * s + lift * s + math.sin(a) * 11 * s * -1)], ink, 5 * s)
        mw, mh = MOUTHS.get(mouth or dm, MOUTHS["closed"])
        my = y + 20 * s
        mx = x + 4 * s * f
        if mh <= 5:
            c.line([(mx - mw * s / 2, my), (mx + mw * s / 2, my + (mh - 2) * s * (1 if expression in ("worried", "angry") else -0.5))], ink, 5 * s)
        else:
            c.ellipse(mx, my, mw * s / 2, mh * s / 2, fill=(120, 30, 40), outline=ink, w=3.5 * s)
        if self.acc == "cap_glasses":
            for sx in (-1, 1):
                c.circle(x + sx * 17 * s + 4 * s * f, ey, 14 * s, outline=ink, w=3.5 * s)
            c.line([(x - 3 * s + 4 * s * f, ey), (x + 3 * s + 4 * s * f, ey)], ink, 3.5 * s)
            c.rect(x - r * 0.95, y - r * 1.02, x + r * 0.95, y - r * 0.5, fill=self.accent)  # blue cap
            c.rect(x + (r * 0.2 if f > 0 else -r * 1.45), y - r * 0.6, x + (r * 1.45 if f > 0 else -r * 0.2), y - r * 0.42, fill=self.accent)
        elif self.acc == "hardhat":
            c.ellipse(x, y - r * 0.55, r * 1.05, r * 0.6, fill=self.accent, outline=ink, w=4 * s)
            c.rect(x - r * 1.2, y - r * 0.55, x + r * 1.2, y - r * 0.4, fill=self.accent, outline=ink, w=3 * s)
