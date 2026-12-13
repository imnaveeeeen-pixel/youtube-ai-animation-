"""Widescreen roundup video (about 5 minutes): same stick-man presenter, one scene per story."""
import math, subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import doodle
import story
import visuals
from visuals import THEMES, YELLOW, cube, ease_out, fit, font, stick_man

W, H, FPS = 1280, 720, 24
TITLE = ""  # set by the pipeline
TRANSITION = 0.5
LABEL = "AI NEWS"  # set per channel by the pipeline
POSE = [0, 1, 2, 3]  # stick-man poses cycle: wave, explain, think, point


def segments(script, items):
    """Intro, one segment per story, outro. Each has the exact text the voice will read."""
    segs = [{"kind": "intro", "title": script["title"], "text": script["intro"], "outlet": "", "mood": "excited"}]
    for n, s in enumerate(script["stories"], 1):
        segs.append({"kind": "story", "n": n, "mood": s.get("mood", "neutral"), "title": s["headline"], "text": s["narration"],
                     "outlet": items[s["source_id"]].get("outlet", "")})
    segs.append({"kind": "outro", "title": "See you next time", "text": script["outro"], "outlet": "", "mood": "happy"})
    return segs


def starts(segs, words):
    marks, count = [], 0
    for s in segs:
        marks.append(words[min(count, len(words) - 1)][0])
        count += len(s["text"].split())
    return marks


@lru_cache(maxsize=4)
def background(i):
    top, bottom = np.array(THEMES[i][1]), np.array(THEMES[i][2])
    k = np.linspace(0, 1, H)[:, None]
    column = (top * (1 - k) + bottom * k).astype(np.uint8)
    return Image.fromarray(np.repeat(column[:, None, :], W, axis=1), "RGB")


@lru_cache(maxsize=8)
def photo_base(path, i):
    """Fill the widescreen frame with room to drift, tinted toward the scene colour so text stays readable."""
    from PIL import ImageOps
    size = (int(W * 1.12), int(H * 1.12))
    with Image.open(path) as source:
        img = ImageOps.fit(source.convert("RGB"), size, Image.LANCZOS)
    return Image.blend(img, Image.new("RGB", size, THEMES[i][1]), 0.55)


def photo_frame(path, i, since):
    base = photo_base(path, i)
    k = min(since / 8, 1)
    w = base.width * (0.98 - 0.08 * k)
    h = w * H / W
    left = (base.width - w) * (k if i % 2 else 1 - k)
    return base.resize((W, H), Image.BILINEAR, box=(left, (base.height - h) / 2, left + w, (base.height - h) / 2 + h))


def main_scene(segs, k, t, since, group, active, talk):
    seg = segs[k]
    _, top, bottom, accent = THEMES[k % 4]
    photo = seg.get("photo")
    img = photo_frame(photo, k % 4, since if k else t) if photo else background(k % 4).copy()
    d = ImageDraw.Draw(img)
    for n in range(0 if photo else 14):  # rotating light burst behind the presenter
        a = n * math.pi / 7 + t * 0.3
        d.polygon([(250, 430), (250 + 1100 * math.cos(a), 430 + 1100 * math.sin(a)),
                   (250 + 1100 * math.cos(a + 0.1), 430 + 1100 * math.sin(a + 0.1))], fill=bottom)
    if not photo:
        d.rectangle((0, 600, W, H), fill=top)
        for n in range(-6, 7):
            d.line((250 + n * 30, 600, 250 + n * 170, H), fill=accent, width=2)
    for n in range(6):  # drifting cubes
        cube(d, 520 + (n * 137) % 700, 600 - ((n * 97 + t * (40 + n * 9)) % 560), 14 + n % 3 * 4, t * 1.5 + n, accent)

    enter = ease_out(since / 0.7)
    jump = math.sin(min(max(since - 0.7, 0) / 0.45, 1) * math.pi) * 40
    doodle.draw(img, seg["mood"], segs[max(k - 1, 0)]["mood"], t, since, talk,
                235 - (1 - enter) * 420 + math.sin(t * 0.9) * 10, 585, accent, scale=0.8, run=1 - enter, lift=jump)

    d = ImageDraw.Draw(img)
    if photo:  # see-through panel so the picture shows
        glass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glass).rounded_rectangle((480, 36, 1240, 560), 30, fill=(8, 8, 20, 150))
        img = Image.alpha_composite(img.convert("RGBA"), glass).convert("RGB")
        d = ImageDraw.Draw(img)
    d.rounded_rectangle((480, 36, 1240, 560), 30, fill=None if photo else (10, 10, 24), outline=accent, width=4)
    pop = min(since / 0.3, 1)
    label = (f"{LABEL} ROUNDUP" if seg["kind"] == "intro" else "THANKS FOR WATCHING" if seg["kind"] == "outro"
             else f"STORY {seg['n']} OF {len(segs) - 2}")
    pill = font(30)
    half = (pill.getlength(label) / 2 + 26) * pop
    d.rounded_rectangle((860 - half, 62, 860 + half, 112), 25, fill=accent)
    if pop == 1:
        d.text((860, 87), label, font=pill, fill="black", anchor="mm")
    f, lines = fit(seg["title"], 70 if seg["kind"] == "story" else 62, 690, 3 if seg["kind"] == "story" else 4)
    y, n = (140 if seg["kind"] == "story" else 140 + (380 - len(lines) * int(f.size * 1.2)) // 2), 0
    for line in lines:  # words drop in one after another
        x = 860 - f.getlength(line) / 2
        for word in line.split():
            e = ease_out((since - 0.25 - n * 0.06) / 0.22)
            if e > 0:
                d.text((x, y - (1 - e) * 20), word, font=f, fill=accent if n % 5 == 4 else "white",
                       stroke_width=3, stroke_fill="black")
            x += f.getlength(word + " ")
            n += 1
        y += int(f.size * 1.2)
    if seg["outlet"] and since > 0.8:
        oy = y + 24
        tag = font(30)
        text = "via " + seg["outlet"]
        wd = tag.getlength(text) / 2 + 24
        d.rounded_rectangle((860 - wd, oy, 860 + wd, oy + 50), 25, outline=accent, width=3)
        d.text((860, oy + 25), text, font=tag, fill=accent, anchor="mm")
    stories = len(segs) - 2
    for s in range(stories):  # progress dots
        on = seg["kind"] == "story" and seg["n"] == s + 1
        d.ellipse((860 - stories * 14 + s * 28 - 8, 548 - 8, 860 - stories * 14 + s * 28 + 8, 548 + 8),
                  fill=accent if on else (70, 70, 90))
    if LABEL == "MONEY":
        d.text((860, 574), "Education only. Not investment advice.", font=font(24), fill="white", anchor="mm",
               stroke_width=3, stroke_fill="black")
    f, lines = fit(" ".join(group), 60, 1120, 1)
    d.rounded_rectangle((60, 594, 1220, 690), 30, fill=(10, 10, 20), outline=accent, width=4)
    x = 640 - f.getlength(lines[0]) / 2
    for n, word in enumerate(lines[0].split()):
        d.text((x, 612 - (8 if n == active else 0)), word, font=f, fill=YELLOW if n == active else "white")
        x += f.getlength(word + " ")
    return img


BEAT = 3.4  # seconds before the picture changes again, so something new appears about every 3 to 4 seconds
BEAT_MOODS = ["neutral", "thinking", "shocked", "excited", "worried", "happy"]


def card_scene(phrase, shown, t):
    """Black card with the line being said, typed out as the voice reads it (like the reference's dramatic lines)."""
    img = Image.new("RGB", (W, H), (6, 6, 8))
    d = ImageDraw.Draw(img)
    text = " ".join(phrase[:shown]) or " "
    f, lines = fit(" ".join(phrase), 74, 1000, 3)
    full = " ".join(phrase)
    y = H // 2 - len(lines) * int(f.size * 1.25) // 2
    done = 0
    for line in lines:
        x = W / 2 - f.getlength(line) / 2
        for word in line.split():
            if done < shown:
                d.text((x, y), word, font=f, fill="white")
            x += f.getlength(word + " ")
            done += 1
        y += int(f.size * 1.25)
    return img


def closeup_scene(segs, k, t, since, group, active, talk, beat):
    seg = segs[k]
    _, top, bottom, accent = THEMES[(k + beat) % 4]
    photo = seg.get("photo")
    img = photo_frame(photo, (k + beat) % 4, since) if photo else background((k + beat) % 4).copy()
    d = ImageDraw.Draw(img)
    d.rectangle((0, 560, W, H), fill=top)
    mood = BEAT_MOODS[(k + beat) % len(BEAT_MOODS)]
    zoom = 1.05 + 0.08 * min((since % BEAT) / BEAT, 1)  # slow push-in
    doodle.draw(img, mood, mood, t, 9.0, talk, 640 + (-150 if beat % 2 else 150), 650, accent, scale=zoom, run=0, lift=0)
    d = ImageDraw.Draw(img)
    f, lines = fit(" ".join(group), 60, 1120, 1)
    d.rounded_rectangle((60, 594, 1220, 690), 30, fill=(10, 10, 20), outline=accent, width=4)
    x = 640 - f.getlength(lines[0]) / 2
    for n, word in enumerate(lines[0].split()):
        d.text((x, 612 - (8 if n == active else 0)), word, font=f, fill=YELLOW if n == active else "white")
        x += f.getlength(word + " ")
    return img


def scene(segs, k, t, since, group, active, talk, phrase=(), shown=0):
    beat = int(since / BEAT) if k else 0
    if beat == 0 or segs[k]["kind"] == "intro" and beat == 0:
        return main_scene(segs, k, t, since, group, active, talk)
    kind = beat % 3
    if kind == 1:
        return closeup_scene(segs, k, t, since, group, active, talk, beat)
    if kind == 2 and phrase:
        return card_scene(phrase, shown, t)
    return main_scene(segs, k, t, since - 0.0, group, active, talk)


def punch(old, new, k):
    """Quick zoom cut between the changing pictures inside one story."""
    z = 1 + 0.12 * (1 - k)
    big = new.resize((int(W * z), int(H * z)), Image.BILINEAR)
    left, top = (big.width - W) // 2, (big.height - H) // 2
    return Image.blend(old, big.crop((left, top, left + W, top + H)), min(1, k * 2.5))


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
        edge = -300 + (W + 600) * k
        ImageDraw.Draw(mask).polygon([(0, 0), (edge + 150, 0), (edge - 150, H), (0, H)], fill=255)
        img = Image.composite(new, old, mask)
        ImageDraw.Draw(img).line((edge + 150, 0, edge - 150, H), fill=YELLOW, width=14)
    return img


def loudness(samples, rate, total):
    step = rate // FPS
    levels = np.array([np.sqrt(np.mean(samples[i * step:(i + 1) * step] ** 2))
                       if i * step < len(samples) else 0 for i in range(int(total * FPS) + 1)])
    return np.clip(levels / (np.percentile(levels, 95) + 1e-9), 0, 1)


def frames(segs, words, levels, total):
    """Every long video is drawn from a plan written for its own script (direct.py). The old fixed scenes are only a last resort and are logged."""
    try:
        import direct
        gen, _ = direct.frames(words, levels, total, W, H, FPS, title=TITLE, context=" | ".join(s.get("title", "") for s in segs if s.get("title")), long=True)
    except Exception as e:
        gen = None
        print("!!! CUSTOM SCENE DIRECTOR FAILED, using the old scenes:", type(e).__name__, str(e)[:300])
    if gen is not None:
        yield from gen
        return
    yield from old_frames(segs, words, levels, total)


def old_frames(segs, words, levels, total):
    marks = starts(segs, words)
    w = k = 0
    last, talk = None, 0.0
    try:
        beats = story.build(words, [(m, s["title"] if s["kind"] != "outro" else "", s["mood"]) for m, s in zip(marks, segs)], total, 3.2, W, H)
        story._picture(beats[0], W, H)
    except Exception as e:  # never lose a video over the new scene engine: fall back to the old look
        print("new scenes failed, using the old look:", type(e).__name__, str(e)[:200])
        beats = None
    note = "Education only. Not investment advice." if LABEL == "MONEY" else ""
    for n in range(int(total * FPS)):
        t = n / FPS
        while w + 1 < len(words) and words[w + 1][0] <= t:
            w += 1
        while k + 1 < len(marks) and marks[k + 1] <= t:
            k += 1
        talk = talk * 0.35 + float(levels[n]) * 0.65
        since = t - marks[k]
        group = [x[1] for x in words[w // 3 * 3:w // 3 * 3 + 3]]
        lo = w // 8 * 8
        phrase = [x[1] for x in words[lo:lo + 8]]
        if beats:
            img = story.render(beats, t, words, w, talk, W, H, note)
        else:
            img = scene(segs, k, t, since if k else t, group, w % 3, talk, phrase, w - lo + 1)
        if k and since < TRANSITION and last is not None:
            img = transition(last, img, k - 1, since / TRANSITION)
        else:
            last = img
        ImageDraw.Draw(img := img.copy()).rectangle((0, 0, int(W * t / total), 8), fill=YELLOW)
        yield img


def render(segs, audio, words, out):
    import soundfile as sf
    samples, rate = sf.read(str(audio), dtype="float32")
    total = len(samples) / rate
    mixed = out / "mixed.wav"
    sf.write(str(mixed), visuals.add_whooshes(samples, rate, starts(segs, words)[1:]), rate)
    final = out / "final.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(mixed), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
         "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k",
         "-ar", "48000", "-movflags", "+faststart", "-shortest", str(final)],
        stdin=subprocess.PIPE)
    for img in frames(segs, words, loudness(samples, rate, total), total):
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0 or not final.exists() or final.stat().st_size < 200_000:
        raise RuntimeError("video render failed")
    return final


def thumbnail(title, out):
    """Click-friendly cover: presenter, bold words, bright colours. Best effort, never blocks the upload."""
    _, top, bottom, accent = THEMES[0]
    img = background(0).copy()
    d = ImageDraw.Draw(img)
    for n in range(16):
        a = n * math.pi / 8
        d.polygon([(260, 420), (260 + 1200 * math.cos(a), 420 + 1200 * math.sin(a)),
                   (260 + 1200 * math.cos(a + 0.11), 420 + 1200 * math.sin(a + 0.11))], fill=bottom)
    doodle.draw(img, "shocked", "shocked", 1.0, 2.0, 0.6, 260, 700, accent, scale=1.0)
    d = ImageDraw.Draw(img)
    words = " ".join(title.replace("|", " ").split()[:7])
    f, lines = fit(words.upper(), 96, 700, 4)
    y = 360 - len(lines) * f.size * 0.6
    for n, line in enumerate(lines):
        d.text((540, y), line, font=f, fill=accent if n == 0 else "white", stroke_width=8, stroke_fill="black")
        y += int(f.size * 1.18)
    d.rounded_rectangle((540, 40, 1000, 110), 30, fill=accent)
    d.text((770, 75), f"{LABEL} THIS WEEK", font=font(34), fill="black", anchor="mm")
    path = Path(out) / "thumb.jpg"
    img.save(path, quality=88)
    return path
