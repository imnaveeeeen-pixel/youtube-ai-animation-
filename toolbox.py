"""The big toolbox: every prop and room, plus freeform sketches and piles. Import this, not the parts."""
import math
import props_tech, props_places, props_life, props_world, props_home, props_more1, props_more2, props_more3, props_ai, props_everyday, props_daily  # noqa: F401  (they register their props on import)
import rooms
from toolbox_engine import PROPS, KEYWORDS, WORDS_OF, COL, prop, draw, resolve, INK

ROOMS = rooms.ROOMS
CATS = {}
for _n, (_c, _s, _a) in PROPS.items():
    CATS.setdefault(_c, []).append(_n)


def catalog_text():
    """Compact name lists for the director's prompt."""
    def one(n):
        w = [x for x in WORDS_OF.get(n, []) if x != n][:4]
        return n + ("(" + ",".join(w) + ")" if w else "")
    lines = [f" {c}: " + " ".join(one(n) for n in sorted(v)) for c, v in sorted(CATS.items())]
    return "\n".join(lines)


def counts():
    return {"props": len(PROPS), "rooms": len(ROOMS), "categories": len(CATS)}


_OPS = {"r": (5, 8), "e": (5, 6), "p": (2, 3), "l": (2, 3), "a": (7, 8), "t": (4, 5)}


def clean_sketch(shapes):
    """Make a freeform drawing safe: known ops only, numbers clipped to the unit box, colours valid, at most 24 shapes."""
    out = []
    for op in (shapes if isinstance(shapes, list) else [])[:24]:
        if not isinstance(op, (list, tuple)) or not op or op[0] not in _OPS:
            continue
        k = op[0]
        try:
            if k in ("p", "l"):
                pts = [(max(-1.5, min(1.5, float(x))), max(-1.5, min(1.5, float(y)))) for x, y in op[1]][:16]
                if len(pts) < 2:
                    continue
                rest = [_col(v) if i == 1 and k == "p" else v for i, v in enumerate(op[2:])]
                if k == "p":
                    out.append(("p", pts, _col(op[2] if len(op) > 2 else "A")))
                else:
                    out.append(("l", pts, max(1.0, min(20.0, float(op[2] if len(op) > 2 else 6))), _col(op[3] if len(op) > 3 else "k")))
            elif k == "t":
                out.append(("t", float(op[1]), float(op[2]), str(op[3])[:12], max(.1, min(1.5, float(op[4]))), _col(op[5] if len(op) > 5 else "k")))
            elif k == "r":
                out.append(("r", *[max(-1.5, min(1.5, float(v))) for v in op[1:5]], _col(op[5]), max(0.0, min(.5, float(op[6] if len(op) > 6 else 0.05))), 3))
            elif k == "e":
                out.append(("e", *[max(-1.5, min(1.5, float(v))) for v in op[1:5]], _col(op[5]), 3))
            elif k == "a":
                out.append(("a", *[float(v) for v in op[1:8]], _col(op[8] if len(op) > 8 else "k")))
        except (TypeError, ValueError, IndexError):
            continue
    return out


def _col(c):
    if isinstance(c, str):
        return c if c in COL or c == "A" else "A"
    if isinstance(c, (list, tuple)) and len(c) == 3:
        try:
            return tuple(max(0, min(255, int(v))) for v in c)
        except (TypeError, ValueError):
            return "A"
    return "A"


def sketch(pen, shapes, cx, cy, r, color=None):
    draw(pen, clean_sketch(shapes), cx, cy, r, tuple(color) if color else (80, 150, 225))


def pile(pen, name, n, cx, cy, r, color=None):
    """n copies of one prop, side by side and slightly overlapping, in two rows when there are many (coins, cars, boxes, people-sized icons)."""
    n = max(1, min(12, int(n)))
    rows = 1 if n <= 5 else 2
    per = math.ceil(n / rows)
    step = r * 1.15
    k = 0
    for row in range(rows):
        for i in range(per):
            if k >= n:
                break
            x = cx + (i - (per - 1) / 2) * step * (0.85 if rows == 2 else 1)
            y = cy + (row - (rows - 1) / 2) * r * 0.9
            prop(pen, name, x, y, r * (0.8 if rows == 2 else 0.92), color)
            k += 1
