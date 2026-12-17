"""Video look: 3D stick-man presenter, overlays, scene transitions and whoosh sounds."""
import math, re
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import doodle
W, H, FPS = 1080, 1920, 30
YELLOW = (255, 214, 10)
THEMES = [  # label, top colour, bottom colour, accent
    ("BREAKING IN AI", (24, 10, 52), (92, 24, 110), (255, 214, 10)),
    ("WHAT HAPPENED", (4, 30, 52), (8, 92, 112), (84, 230, 255)),
    ("WHY IT MATTERS", (48, 14, 26), (140, 52, 40), (255, 170, 70)),
    ("YOUR TURN", (8, 40, 32), (22, 108, 78), (120, 255, 170)),
]
NICHE_THEMES = {  # each channel gets its own colours so they do not look like copies
    "india": [("MONEY UPDATE", (10, 16, 48), (30, 48, 120), (255, 153, 51)),
              ("WHAT HAPPENED", (6, 30, 20), (14, 90, 52), (255, 255, 255)),
              ("WHY IT MATTERS", (40, 20, 8), (130, 70, 20), (19, 200, 100)),
              ("YOUR TURN", (10, 16, 48), (60, 40, 110), (255, 200, 80))],
    "space": [("SPACE UPDATE", (6, 8, 38), (28, 24, 96), (120, 200, 255)),
              ("WHAT HAPPENED", (4, 16, 44), (10, 60, 120), (255, 214, 10)),
              ("WHY IT MATTERS", (28, 8, 48), (88, 30, 118), (255, 140, 200)),
              ("YOUR TURN", (4, 30, 40), (10, 84, 96), (110, 255, 220))],
    "history": [("ON THIS DAY", (44, 26, 10), (110, 70, 28), (255, 200, 90)),
                ("WHAT HAPPENED", (36, 22, 12), (96, 56, 30), (240, 160, 80)),
                ("WHAT IF", (24, 24, 36), (64, 60, 96), (200, 190, 255)),
                ("YOUR TURN", (30, 34, 18), (78, 90, 40), (200, 240, 120))],
    "crime": [("CASE FILE", (18, 18, 22), (56, 20, 26), (255, 70, 70)),
              ("WHAT HAPPENED", (14, 16, 24), (36, 44, 66), (240, 240, 240)),
              ("THE MYSTERY", (22, 14, 14), (80, 34, 30), (255, 160, 90)),
              ("YOUR TURN", (14, 20, 24), (30, 56, 66), (120, 220, 255))],
}


def use_theme(track):
    if track in NICHE_THEMES:
        THEMES[:] = NICHE_THEMES[track]  # in place, so longform sees it too
TRANSITION = 0.4


FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"  # the pipeline swaps in a Telugu font for Telugu channels


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default(size)


def wrap(text, f, width):
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if f.getlength(trial) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def fit(text, size, width, max_lines):
    while True:
        f = font(size)
        lines = wrap(text, f, width)
        if (len(lines) <= max_lines and all(f.getlength(x) <= width for x in lines)) or size <= 36:
            return f, lines
        size -= 4


# ---------- 3D stick man ----------
@lru_cache(maxsize=512)
def ball(radius, tint=(205, 212, 232)):
    """A lit sphere sprite; chains of these make the 3D limbs."""
    n = radius * 2 + 1
    y, x = (np.mgrid[0:n, 0:n] - radius) / radius
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    light = np.clip(-0.45 * x - 0.6 * y + 0.66 * z, 0, 1)
    rgb = np.array(tint) * (0.35 + 0.65 * light[..., None]) + 255 * (light ** 24)[..., None] * 0.5
    alpha = np.clip((1 - np.sqrt(x * x + y * y)) * radius, 0, 1) * 255
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA")


# joint positions (x right, y down, z toward viewer), relative to the hips
POSES = {
    "wave":    {"le": (-130, -150, 0), "lh": (-170, -20, 20), "re": (150, -260, 20), "rh": (200, -420, 40)},
    "explain": {"le": (-160, -140, 40), "lh": (-250, -230, 120), "re": (160, -140, 40), "rh": (250, -230, 120)},
    "think":   {"le": (-110, -110, 50), "lh": (60, -130, 110), "re": (120, -130, 90), "rh": (45, -285, 130)},
    "point":   {"le": (-140, -140, 20), "lh": (-70, -10, 50), "re": (130, -120, 90), "rh": (150, 60, 200)},
}
SCENE_POSE = ["wave", "explain", "think", "point"]


def skeleton(scene, t, since, talk):
    pose = {k: np.array(v, float) for k, v in POSES[SCENE_POSE[scene]].items()}
    prev = POSES[SCENE_POSE[max(scene - 1, 0)]]
    k = min(since / 0.45, 1)
    k = k * k * (3 - 2 * k)
    for name in pose:
        pose[name] = np.array(prev[name], float) * (1 - k) + pose[name] * k
    swing = math.sin(t * 7)
    if scene == 0:
        pose["rh"] += (55 * swing, 12 * abs(swing), 0)
    else:  # hands move with the voice
        pose["lh"] += (0, -45 * talk, 20 * talk)
        pose["rh"] += (0, -45 * talk * (scene != 2), 20 * talk)
    bob = math.sin(t * 3.4) * 10 - 14 * talk
    j = {"hip": np.array((0, 0, 0.0)), "neck": np.array((0, -240 + bob, 0.0)),
         "head": np.array((math.sin(t * 1.9) * 14, -345 + bob, 10.0)),
         "lk": np.array((-85, 160, 20.0)), "lf": np.array((-115, 320, 0.0)),
         "rk": np.array((85, 160, 20.0)), "rf": np.array((115, 320, 0.0))}
    j["ls"] = j["rs"] = j["neck"] + (0, 20, 0)
    for name in pose:
        j[name] = pose[name] + (0, bob, 0)
    return j


def stick_man(img, scene, t, since, talk, cx, cy, accent, tint, run=0.0):
    j = skeleton(scene, t, since, talk)
    if run > 0:  # running legs and pumping arms while entering a scene
        for side, a in (("l", 0), ("r", math.pi)):
            swing = math.sin(t * 17 + a) * run
            j[side + "k"] = j[side + "k"] + (swing * 70, -abs(swing) * 40, swing * 60)
            j[side + "f"] = j[side + "f"] + (swing * 150, -abs(swing) * 110, swing * 90)
    yaw = math.sin(t * 1.3) * 0.45
    c, s = math.cos(yaw), math.sin(yaw)

    def project(p):
        x, y, z = p
        x, z = x * c + z * s, -x * s + z * c
        k = 1100 / (1100 - z)
        return cx + x * k, cy + y * k, z, k

    d = ImageDraw.Draw(img)
    for r in range(5):  # floor shadow and stage ring
        d.ellipse((cx - 250 + r * 34, cy + 300 + r * 8, cx + 250 - r * 34, cy + 370 - r * 8),
                  outline=accent if r == 0 else None, width=6, fill=None if r == 0 else (0, 0, 0))
    bones = [("hip", "neck"), ("ls", "le"), ("le", "lh"), ("rs", "re"), ("re", "rh"),
             ("hip", "lk"), ("lk", "lf"), ("hip", "rk"), ("rk", "rf")]
    dots = []
    for a, b in bones:
        for i in range(25):
            dots.append((j[a] + (j[b] - j[a]) * i / 24, 24))
    dots += [(j["lh"], 34), (j["rh"], 34), (j["head"], 105)]
    for p, radius in sorted(dots, key=lambda q: project(q[0])[2]):
        x, y, _, k = project(p)
        sprite = ball(int(radius * k), tint)
        img.paste(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)), sprite)
    # face sits on the front of the head and turns with it
    head = j["head"]

    def on_head(dx, dy):
        return project(head + (dx, dy, math.sqrt(max(105 ** 2 - dx * dx - dy * dy, 0))))[:2]

    d = ImageDraw.Draw(img)
    blink = (t % 3.1) < 0.12
    for side in (-1, 1):
        x, y = on_head(side * 34, -16)
        d.ellipse((x - 11, y - (3 if blink else 17), x + 11, y + (3 if blink else 17)), fill=(18, 20, 40))
        bx, by = on_head(side * 36, -52 - (10 if scene in (0, 2) and side == 1 else 0))
        d.line((bx - 17, by, bx + 17, by - 3), fill=(18, 20, 40), width=7)
    mx, my = on_head(0, 38)
    open_by = 5 + 30 * talk
    if talk > 0.12:
        d.ellipse((mx - 24, my - open_by / 2, mx + 24, my + open_by / 2), fill=(90, 20, 40))
    else:
        d.arc((mx - 30, my - 28, mx + 30, my + 8), 25, 155, fill=(18, 20, 40), width=8)


# ---------- scenes ----------
@lru_cache(maxsize=8)
def background(i):
    top, bottom = np.array(THEMES[i][1]), np.array(THEMES[i][2])
    k = np.linspace(0, 1, H)[:, None]
    column = (top * (1 - k) + bottom * k).astype(np.uint8)
    return Image.fromarray(np.repeat(column[:, None, :], W, axis=1), "RGB")


def cube(d, x, y, size, angle, colour):
    pts = []
    for px in (-1, 1):
        for py in (-1, 1):
            for pz in (-1, 1):
                a, b = px * math.cos(angle) + pz * math.sin(angle), -px * math.sin(angle) + pz * math.cos(angle)
                u, v = py * math.cos(angle * 0.7) - b * math.sin(angle * 0.7), py * math.sin(angle * 0.7) + b * math.cos(angle * 0.7)
                k = 4 / (4 - v)
                pts.append((x + a * size * k, y + u * size * k))
    for i in range(8):
        for bit in (1, 2, 4):
            if i < i ^ bit:
                d.line((pts[i], pts[i ^ bit]), fill=colour, width=4)


def coin(d, x, y, r, angle):
    w = max(abs(math.cos(angle)) * r, 6)
    d.ellipse((x - w + 8, y - r, x + w + 8, y + r), fill=(150, 105, 10))
    d.ellipse((x - w, y - r, x + w, y + r), fill=(255, 200, 40), outline=(255, 235, 150), width=5)
    if w > r * 0.55:
        d.text((x, y), "$", font=font(int(r)), fill=(130, 90, 0), anchor="mm")


def chip(d, x, y, r, angle, colour):
    w = max(abs(math.cos(angle)) * r, 8)
    for n in (-0.55, 0, 0.55):
        d.line((x - w - 20, y + n * r, x + w + 20, y + n * r), fill=colour, width=7)
        d.line((x + n * w, y - r - 20, x + n * w, y + r + 20), fill=colour, width=7)
    d.rounded_rectangle((x - w, y - r, x + w, y + r), 14, fill=(20, 24, 48), outline=colour, width=7)
    if w > r * 0.7:
        d.text((x, y), "AI", font=font(int(r * 0.8)), fill="white", anchor="mm")


def ease_out(k):
    k = min(max(k, 0), 1)
    return 1 - (1 - k) ** 3


def camera(img, zoom, dx, dy):
    w, h = W / zoom, H / zoom
    left = min(max((W - w) / 2 + dx, 0), W - w)
    top = min(max((H - h) * 0.45 + dy, 0), H - h)
    return img.resize((W, H), Image.BILINEAR, box=(left, top, left + w, top + h))


@lru_cache(maxsize=8)
def photo_base(path, i):
    """Crop to a vertical frame with room to move, and tint toward the scene colour."""
    size = (int(W * 1.15), int(H * 1.15))
    with Image.open(path) as source:
        img = ImageOps.fit(source.convert("RGB"), size, Image.LANCZOS)
    img = Image.blend(img, Image.new("RGB", size, THEMES[i][1]), 0.38)
    shade = np.ones((size[1], 1, 1))
    shade[:int(size[1] * 0.34), 0, 0] = np.linspace(0.45, 1, int(size[1] * 0.34))  # keep titles readable
    return Image.fromarray((np.asarray(img) * shade).astype(np.uint8))


def photo_frame(path, i, since):
    """Slow zoom and pan across the photo; direction alternates by scene."""
    base = photo_base(path, i)
    k = min(since / 7, 1)
    w = base.width * (0.97 - 0.1 * k)
    h = w * H / W
    left = (base.width - w) * (k if i % 2 else 1 - k)
    top = (base.height - h) / 2
    return base.resize((W, H), Image.BILINEAR, box=(left, top, left + w, top + h))


def scene_frame(i, script, group, active, t, since, talk):
    label, _, _, accent = THEMES[i]
    markets = script.get("track") in ("markets", "india")
    if markets and i == 0:
        label = "INDIA MARKETS" if script.get("track") == "india" else "US MARKETS"
    photo = (script.get("photos") or [None] * 4)[i]
    if photo:
        img = photo_frame(photo, i, since)
        d = ImageDraw.Draw(img)
    else:
        img = background(i).copy()
        d = ImageDraw.Draw(img)
        for n in range(18):  # rotating light burst behind the presenter
            a = n * math.pi / 9 + t * 0.35
            d.polygon([(W / 2, 880), (W / 2 + 1500 * math.cos(a), 880 + 1500 * math.sin(a)),
                       (W / 2 + 1500 * math.cos(a + 0.12), 880 + 1500 * math.sin(a + 0.12))], fill=THEMES[i][2])
        horizon = 1230
        d.rectangle((0, horizon, W, H), fill=THEMES[i][1])
        for n in range(-8, 9):
            d.line((W / 2 + n * 40, horizon, W / 2 + n * 260, H), fill=accent, width=3)
        for n in range(7):
            y = horizon + ((n + (t * 1.6) % 1) ** 2) * 14
            d.line((0, y, W, y), fill=accent, width=3)
    for n in range(3 if photo else 7):  # flying props: coins for markets, chips for AI
        x = [110, 950, 190, 890, 70, 1000, 840][n]
        y = (n * 263 + t * (150 + n * 22)) % 1150 + 330
        size = 40 + (n % 3) * 14
        if markets:
            coin(d, x, y, size, t * 3 + n)
        else:
            chip(d, x, y, size, t * 2 + n, accent)
    enter = ease_out(since / 0.7)
    side = -1 if i % 2 == 0 else 1
    cx = W / 2 + side * (1 - enter) * 650 + math.sin(t * 0.9) * 45
    jump = math.sin(min(max(since - 0.7, 0) / 0.45, 1) * math.pi) * 90
    tint = (255, 205, 90) if markets else (190, 225, 255)
    moods = script.get("moods") or ["excited", "neutral", "thinking", "happy"]
    doodle.draw(img, moods[i], moods[max(i - 1, 0)], t, since, talk, cx, 1270, accent, scale=1.45, run=1 - enter, lift=jump)
    # camera: slow push-in, alternate scenes punch closer, shake on each cut
    zoom = 1.02 + 0.045 * min(since / 5, 1) + (0.07 if i == 2 else 0)
    shake = max(0, 1 - since / 0.3) * 22
    img = camera(img, zoom + shake / 600, math.sin(t * 90) * shake, math.cos(t * 77) * shake)
    d = ImageDraw.Draw(img)
    pop = min(since / 0.3, 1)
    pill = fit(label, 48, 760, 1)[0]
    half = (pill.getlength(label) / 2 + 40) * pop
    d.rounded_rectangle((W / 2 - half, 120, W / 2 + half, 206), 43, fill=accent)
    if pop == 1:
        d.text((W / 2, 163), label, font=pill, fill="black", anchor="mm")
    if markets:
        d.text((W / 2, 233), "Education only. Not financial advice." if script.get("track") == "markets" else "Education only. Not investment advice.", font=font(32), fill="white",
               anchor="mm", stroke_width=4, stroke_fill="black")
    headline = script["hook"] if i == 0 else script["title"]
    f, lines = fit(headline, 82 if i == 0 else 64, 920, 2)
    y, n = 260, 0
    for line in lines:  # words drop in one after another
        x = W / 2 - f.getlength(line) / 2
        for word in line.split():
            k = ease_out((since - n * 0.07) / 0.22) if i == 0 else pop
            if k > 0:
                d.text((x, y - (1 - k) * 24), word, font=f, fill=accent if n % 4 == 3 else "white",
                       stroke_width=6, stroke_fill="black")
            x += f.getlength(word + " ")
            n += 1
        y += int(f.size * 1.22)
    f, lines = fit(" ".join(group), 84, 820, 2)
    d.rounded_rectangle((60, 1325, 960, 1345 + len(lines) * f.size * 1.3), 36, fill=(10, 10, 20),
                        outline=accent, width=5)
    y, n = 1345, 0
    for line in lines:
        x = 510 - f.getlength(line) / 2
        for word in line.split():
            lift = 10 if n == active else 0
            d.text((x, y - lift), word, font=f, fill=YELLOW if n == active else "white")
            x += f.getlength(word + " ")
            n += 1
        y += int(f.size * 1.3)
    return img


def transition(old, new, kind, k):
    k = k * k * (3 - 2 * k)
    if kind % 3 == 0:  # whip slide
        img = Image.new("RGB", (W, H))
        img.paste(old, (int(-W * k), 0))
        img.paste(new, (int(W * (1 - k)), 0))
    elif kind % 3 == 1:  # zoom punch
        z = 1 + 0.35 * (1 - k)
        big = new.resize((int(W * z), int(H * z)), Image.BILINEAR)
        left, top = (big.width - W) // 2, (big.height - H) // 2
        img = Image.blend(old, big.crop((left, top, left + W, top + H)), k)
    else:  # diagonal wipe with a bright edge
        mask = Image.new("L", (W, H), 0)
        edge = -500 + (W + 1000) * k
        ImageDraw.Draw(mask).polygon([(0, 0), (edge + 250, 0), (edge - 250, H), (0, H)], fill=255)
        img = Image.composite(new, old, mask)
        ImageDraw.Draw(img).line((edge + 250, 0, edge - 250, H), fill=YELLOW, width=24)
    return img


def scene_starts(script, words):
    """Scene start times: hook, first half of body, second half of body, closer."""
    sentences = [x for x in re.split(r"(?<=[.!?])\s+", script["body"].strip()) if x]
    first = sum(len(x.split()) for x in sentences[:max(len(sentences) // 2, 1)])
    hook, body = len(script["hook"].split()), len(script["body"].split())
    marks = [0, hook, hook + first, hook + body]
    return [words[min(m, len(words) - 1)][0] for m in marks]


def loudness(samples, rate, total):
    """Mouth opening for every video frame, from the voice volume."""
    step = rate // FPS
    levels = np.array([np.sqrt(np.mean(samples[i * step:(i + 1) * step] ** 2))
                       if i * step < len(samples) else 0 for i in range(int(total * FPS) + 1)])
    return np.clip(levels / (np.percentile(levels, 95) + 1e-9), 0, 1)


def add_whooshes(samples, rate, times):
    out = samples.copy()
    n = int(rate * TRANSITION)
    noise = np.random.default_rng(1).standard_normal(n)
    noise = np.convolve(noise, np.ones(12) / 12, mode="same")
    whoosh = noise * np.sin(np.linspace(0, math.pi, n)) ** 2 * 0.22
    for t in times:
        a = max(int((t - TRANSITION / 2) * rate), 0)
        end = min(a + n, len(out))
        out[a:end] += whoosh[:end - a]
    return np.clip(out + music_bed(len(out), rate) + pulse(len(out), rate), -1, 1)


def pulse(n, rate, bpm=104):
    """A very soft low beat under the voice plus an opening hit, generated here (no copyright). Keeps energy up without hiding words."""
    out = np.zeros(n, dtype=np.float32)
    step = int(rate * 60 / bpm)
    k = int(rate * 0.22)
    x = np.arange(k) / rate
    thump = (np.sin(2 * math.pi * (70 - 35 * x / 0.22) * x) * np.exp(-x * 16)).astype(np.float32) * 0.07
    for i, a in enumerate(range(0, n, step)):
        b = min(a + k, n)
        out[a:b] += thump[:b - a] * (1.0 if i % 4 == 0 else 0.6)
    hit = int(rate * 0.5)
    h = (np.random.default_rng(2).standard_normal(hit) * np.exp(-np.arange(hit) / rate * 7)).astype(np.float32) * 0.12
    out[:min(hit, n)] += h[:min(hit, n)]
    return out


def music_bed(n, rate):
    """Quiet generated pad (soft chords that slowly change) so the video is not just a voice on silence. No copyright issues."""
    t = np.arange(n) / rate
    chords = [(110, 130.8, 164.8), (87.3, 130.8, 174.6), (98, 123.5, 147), (82.4, 123.5, 164.8)]
    bed = np.zeros(n)
    seg = 12.0
    for i, chord in enumerate(chords * (int(n / rate / (seg * 4)) + 2)):
        a, b = int(i * seg * rate), int(min((i + 1) * seg * rate + rate, n))
        if a >= n:
            break
        x = t[a:b] - i * seg
        env = np.clip(np.minimum(x / 2.5, (seg + 1 - x) / 2.5), 0, 1)
        bed[a:b] += env * sum(np.sin(2 * math.pi * f * x) + 0.4 * np.sin(2 * math.pi * 2 * f * x + 1) for f in chord)
    bed *= 0.6 + 0.4 * np.sin(2 * math.pi * 0.11 * t)
    return (bed / (np.abs(bed).max() + 1e-9) * 0.07).astype(np.float32)


def frames(script, words, levels, total):
    """Every Short is drawn from a plan written for its own script (direct.py). The old fixed scenes are only a last resort and are logged."""
    try:
        import direct
        gen, _ = direct.frames(words, levels, total, W, H, FPS, title=script.get("title", ""),
                               context=" ".join(script.get(k, "") for k in ("hook", "body", "closer")), long=False)
    except Exception as e:  # never fall back to the fixed templates: the channel only posts custom drawn scenes
        raise RuntimeError(f"custom scene director failed, no template video will be posted: {type(e).__name__}: {str(e)[:300]}")
    yield from gen


def old_frames(script, words, levels, total):
    starts = scene_starts(script, words)
    w = scene = 0
    last = None
    talk = 0.0
    try:
        import story
        moods = script.get("moods") or ["excited", "neutral", "thinking", "happy"]
        beats = story.build(words, [(starts[i], script["hook"] if i == 0 else "", moods[i % len(moods)]) for i in range(len(starts))],
                            total, 2.6, W, H)
        story._picture(beats[0], W, H)
    except Exception as e:  # keep the old look if the new scene engine ever fails
        print("new scenes failed, using the old look:", type(e).__name__, str(e)[:200])
        beats = None
    note = ("Education only. Not financial advice." if script.get("track") == "markets" else "Education only. Not investment advice.") \
        if script.get("track") in ("markets", "india") else ""
    for n in range(int(total * FPS)):
        t = n / FPS
        while w + 1 < len(words) and words[w + 1][0] <= t:
            w += 1
        while scene + 1 < len(starts) and starts[scene + 1] <= t:
            scene += 1
        talk = talk * 0.35 + float(levels[n]) * 0.65
        group = [x[1] for x in words[w // 3 * 3:w // 3 * 3 + 3]]
        since = t - starts[scene]
        img = story.render(beats, t, words, w, talk, W, H, note) if beats else scene_frame(scene, script, group, w % 3, t, since if scene else t, talk)
        if scene and since < TRANSITION and last is not None:
            img = transition(last, img, scene - 1, since / TRANSITION)
        else:
            last = img
        ImageDraw.Draw(img := img.copy()).rectangle((0, 0, int(W * t / total), 14), fill=YELLOW)
        yield img
