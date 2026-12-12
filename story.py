"""Turns the spoken words into a run of cartoon pictures: a new picture every few seconds, a speaker who talks,
speech bubbles that type out, slow camera moves and quick cuts. Used by both the Shorts and the 5-minute videos."""
import bisect

from PIL import Image, ImageDraw

import scenes

YELLOW = (255, 214, 10)
MOOD_CYCLE = ["neutral", "excited", "thinking", "shocked", "worried", "happy"]


def build(words, anchors, total, beat_len, W, H):
    """anchors: [(start_second, headline, mood)] for each part of the video. Returns beats, each with its own picture choice."""
    beats, previous, index = [], "", 0
    for n, (start, headline, mood) in enumerate(anchors):
        end = anchors[n + 1][0] if n + 1 < len(anchors) else total
        if end - start < 0.5:
            continue
        count = max(1, round((end - start) / beat_len))
        for b in range(count):
            b0 = start + (end - start) * b / count
            b1 = start + (end - start) * (b + 1) / count
            text = " ".join(w for t, w in words if b0 <= t < b1)
            kind, data = scenes.pick(text or headline, index, previous, first=(b == 0 and bool(headline)), headline=headline)
            beats.append(dict(start=b0, end=b1, kind=kind, data=data, mood=mood if b % 2 == 0 else MOOD_CYCLE[(index + b) % 6],
                              part=n, first=(b == 0), night=(index % 5 == 3)))
            previous, index = kind, index + 1
    return beats


def locate(beats, t):
    starts = [b["start"] for b in beats]
    return beats[max(bisect.bisect_right(starts, t) - 1, 0)]


def _picture(beat, W, H):
    try:
        return _draw(beat, W, H)
    except Exception as e:  # a bad picture must never kill a whole video: show the plain office instead
        print("scene", beat["kind"], "failed:", type(e).__name__, e)
        beat["kind"] = "office"
        return _draw(beat, W, H)


def _draw(beat, W, H):
    d = beat["data"]
    return scenes.beat_image(beat["kind"], d.get("seed", 0), W, H, beat["mood"], big=d.get("big", ""), small=d.get("small", ""),
                             headline=d.get("headline", ""), q=d.get("q", ""), a=d.get("a", "")[:90], up=d.get("up", True),
                             night=beat["night"])


def _camera(img, zoom, fx):
    W, H = img.size
    w, h = W / zoom, H / zoom
    left = (W - w) * fx
    top = (H - h) * 0.4
    return img.resize((W, H), Image.BILINEAR, box=(left, top, left + w, top + h))


def render(beats, t, words, w, talk, W, H, label_note=""):
    """One finished frame. w = index of the word being spoken now."""
    beat = locate(beats, t)
    base, head = _picture(beat, W, H)
    since = t - beat["start"]
    if head:
        base = scenes.talk_mouth(base, head, talk)
        lo = w // 6 * 6
        shown = " ".join(x[1] for x in words[lo:w + 1])
        base = scenes.bubble(base, head, shown)
    prog = min(since / max(beat["end"] - beat["start"], 0.1), 1)
    img = _camera(base, 1.0 + 0.07 * prog + (0.05 if since < 0.18 else 0), 0.3 + 0.4 * ((beat["part"] + int(beat["start"])) % 2))
    d = ImageDraw.Draw(img)
    if not head:  # screens and charts have nobody to speak, so the words go along the bottom
        group = [x[1] for x in words[w // 3 * 3:w // 3 * 3 + 3]]
        f = scenes.hand_font(max(26, int(min(W, H * 1.4) * 0.06)))
        text = " ".join(group)
        x = W / 2 - f.getlength(text) / 2
        y = H * (0.88 if H < W else 0.72)  # phones cover the bottom of a Short with buttons and the title
        for n, word in enumerate(group):
            d.text((x, y), word, font=f, fill=YELLOW if n == w % 3 else "white", stroke_width=max(3, W // 220), stroke_fill="black")
            x += f.getlength(word + " ")
    if label_note:
        f = scenes.hand_font(max(18, int(H * (0.024 if H < W else 0.017))))
        d.text((W / 2, H * 0.965), label_note, font=f, fill="white", anchor="mm", stroke_width=3, stroke_fill="black")
    return img
