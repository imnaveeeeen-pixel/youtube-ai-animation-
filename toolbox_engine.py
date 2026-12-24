"""Data-driven drawing toolbox. A prop is a list of primitives in a unit box (-1..1, y down), scaled by radius r and tinted by a palette.
ops: ("r",x0,y0,x1,y1,fill[,round[,w]])  ("e",cx,cy,rx,ry,fill[,w])  ("p",[(x,y)..],fill[,w])  ("l",[(x,y)..],w[,color])  ("a",cx,cy,rx,ry,a0,a1,w[,color])  ("t",x,y,text,size[,color])
Colours: an (r,g,b) tuple or a letter from COL. 'A' is the prop's main colour (the director may override it)."""
import math

INK = (24, 28, 40)
COL = {"k": INK, "w": (255, 255, 255), "g": (190, 196, 206), "G": (120, 128, 142), "d": (52, 58, 76), "y": (250, 205, 60), "r": (225, 70, 70), "R": (160, 40, 50),
       "n": (150, 100, 62), "N": (96, 66, 44), "o": (240, 150, 50), "b": (80, 150, 225), "B": (40, 90, 170), "c": (90, 205, 225), "m": (70, 190, 120), "M": (36, 130, 80),
       "p": (240, 140, 175), "u": (140, 100, 210), "s": (240, 200, 160), "t": (232, 220, 190), "l": (220, 238, 250), "h": (250, 244, 222), "z": (110, 200, 255)}


def colour(c, A):
    if isinstance(c, str):
        return A if c == "A" else COL[c]
    return tuple(c)


def draw(pen, spec, cx, cy, r, A=(80, 150, 225), flip=False):
    f = -1 if flip else 1
    X = lambda x: cx + f * x * r
    Y = lambda y: cy + y * r
    for op in spec:
        k = op[0]
        if k == "r":
            _, x0, y0, x1, y1, fill, *rest = op
            rad = rest[0] if rest else 0
            w = rest[1] if len(rest) > 1 else 3
            xs = sorted((X(x0), X(x1)))
            pen.rect(xs[0], Y(y0), xs[1], Y(y1), colour(fill, A), r=rad * r, w=w)
        elif k == "e":
            _, ex, ey, rx, ry, fill, *rest = op
            pen.ellipse(X(ex), Y(ey), rx * r, ry * r, colour(fill, A), w=rest[0] if rest else 3)
        elif k == "p":
            _, pts, fill, *rest = op
            pen.poly([(X(x), Y(y)) for x, y in pts], colour(fill, A), w=rest[0] if rest else 3)
        elif k == "l":
            _, pts, w, *rest = op
            pen.line([(X(x), Y(y)) for x, y in pts], colour(rest[0], A) if rest else INK, max(2, w * r / 40))
        elif k == "a":
            _, ex, ey, rx, ry, a0, a1, w, *rest = op
            pen.arc(X(ex), Y(ey), rx * r, ry * r, a0, a1, w=max(2, w * r / 40), color=colour(rest[0], A) if rest else INK)
        elif k == "t":
            _, tx, ty, s, size, *rest = op
            pen.text(X(tx), Y(ty), s, size * r, colour(rest[0], A) if rest else INK)


# --- tiny builders so thousands of lines are not needed ---
def box(x0, y0, x1, y1, fill, rad=0.06, w=3):
    return ("r", x0, y0, x1, y1, fill, rad, w)


def circ(x, y, rr, fill, w=3):
    return ("e", x, y, rr, rr, fill, w)


def windows(x0, y0, x1, y1, cols, rows, fill="y", gap=0.35):
    out = []
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols):
        for j in range(rows):
            out.append(("r", x0 + i * cw + cw * gap / 2, y0 + j * ch + ch * gap / 2, x0 + (i + 1) * cw - cw * gap / 2, y0 + (j + 1) * ch - ch * gap / 2, fill, 0, 2))
    return out


def wheel(x, y, rr=0.18):
    return [("e", x, y, rr, rr, "d"), ("e", x, y, rr * 0.45, rr * 0.45, "g", 2)]


PROPS = {}   # name -> (category, spec, default colour)
WORDS_OF = {}  # prop name -> its search words, shown to the AI director
KEYWORDS = {}  # extra search words -> prop name


def add(cat, name, spec, A=(80, 150, 225), words=""):
    PROPS[name] = (cat, spec, A)
    WORDS_OF[name] = words.split()
    for w in words.split():
        KEYWORDS.setdefault(w.lower(), name)


def prop(pen, name, cx, cy, r, color=None, flip=False):
    name = resolve(name)
    cat, spec, A = PROPS[name]
    draw(pen, spec, cx, cy, r, tuple(color) if color else A, flip)


def resolve(name):
    """Exact name, else a close or keyword match, else a generic 'spark': the director can never crash the render with a wrong word."""
    n = str(name or "").lower().strip().replace(" ", "_").replace("-", "_")
    if n in PROPS:
        return n
    for suffix in ("s", "es"):
        if n.endswith(suffix) and n[:-len(suffix)] in PROPS:
            return n[:-len(suffix)]
    for w in n.split("_"):
        if w in PROPS:
            return w
        if w in KEYWORDS:
            return KEYWORDS[w]
    best = [p for p in PROPS if n and (n in p or p in n)]
    if best:
        return sorted(best, key=len)[0]
    import difflib
    close = difflib.get_close_matches(n, list(PROPS) + list(KEYWORDS), 1, 0.7)
    if close:
        return close[0] if close[0] in PROPS else KEYWORDS[close[0]]
    return "spark"
