"""Stock-photo director: one real photo per scene, chosen by what the narration SAYS (Pexels, Pixabay fallback), with eased camera motion and word captions.
Same frame() interface as directed2d.SceneRenderer, so direct._gen can mix both; a scene with no photo falls back to the drawn scene."""
import math
import os
import re
from pathlib import Path

from PIL import Image, ImageDraw

import directed2d as D
from scenes import hand_font

CACHE = Path("state/stock")
MIN_SCENE = 2.6  # seconds a photo stays up: calmer than a new picture every 2 s


def group(cs, minlen=MIN_SCENE):
    """Merge neighbouring narration chunks so each photo lasts at least minlen seconds."""
    out, cur = [], None
    for c in cs:
        if cur is None:
            cur = dict(c)
        else:
            cur["b"], cur["end"], cur["text"] = c["b"], c["end"], cur["text"] + " " + c["text"]
        if cur["end"] - cur["start"] >= minlen:
            out.append(cur)
            cur = None
    if cur:
        if out:
            out[-1].update(b=cur["b"], end=cur["end"], text=out[-1]["text"] + " " + cur["text"])
        else:
            out.append(cur)
    for i, c in enumerate(out):
        c["i"] = i
    return out


def queries(gs, title, context, gemini, models):
    lines = "\n".join(f'{g["i"]}: "{g["text"]}"' for g in gs)
    prompt = (
        "You pick STOCK PHOTOS for a vertical news Short. For each narration line give 3 search queries for a stock-photo site, best first.\n"
        "Rules: each query is 2-4 plain words naming something a camera can SHOW that the line is literally about (a person doing the thing, the object, the place). "
        "Be concrete: 'worried woman smartphone', 'courtroom gavel', 'engineer packing desk box', 'data center servers'. No abstract words, no brand names, no text/logos, no famous people. "
        "Query 1 = most literal, query 2 = looser but still on-topic, query 3 = safe generic for the topic. Consecutive scenes must look different.\n"
        f"VIDEO TITLE: {title}\nSTORY: {context[:600]}\nLINES:\n{lines}\n"
        'Return JSON only: {"scenes":[{"i":0,"q":["...","...","..."]}]} one per line.')
    got = {}
    import time
    for attempt in range(4):  # 429 / 503 from Gemini are common: wait and ask again before giving up
        try:
            data = gemini(prompt, models)
            rows = data.get("scenes") if isinstance(data, dict) else data
            for sc in rows or []:
                if not isinstance(sc, dict):
                    continue
                q = [str(x)[:50] for x in (sc.get("q") or []) if isinstance(x, str) and x.strip()]
                if q:
                    got[int(sc["i"])] = q
            if len(got) >= len(gs) * 0.8:
                break
        except Exception as e:
            print("stock queries failed:", type(e).__name__, str(e)[:100])
        time.sleep(25 * (attempt + 1))
    got["_ok"] = len(got) >= len(gs) * 0.8
    for g in gs:  # fallback: the longest words of the line
        if g["i"] not in got:
            ws = sorted(set(re.findall(r"[A-Za-z]{4,}", g["text"])), key=len, reverse=True)[:3]
            got[g["i"]] = [" ".join(ws[:2]) or "technology", (title or "technology")[:40]]
    return got


def fetch(query, used, dest):
    import requests
    pexels, pixabay = os.getenv("PEXELS_API_KEY"), os.getenv("PIXABAY_API_KEY")
    pixabay = pixabay or pexels  # the owner stored his Pixabay key in the PEXELS secret: try it on Pixabay too
    found = []
    if pexels and not os.getenv("PEXELS_REJECTED"):
        try:
            r = requests.get("https://api.pexels.com/v1/search", timeout=30, headers={"Authorization": pexels},
                             params={"query": query, "orientation": "portrait", "per_page": 12})
            r.raise_for_status()
            found = [("p%s" % x["id"], x["src"]["large2x"]) for x in r.json().get("photos", [])]
        except Exception as e:
            print("Pexels failed:", query, type(e).__name__)
            if getattr(getattr(e, "response", None), "status_code", 0) == 401:
                os.environ["PEXELS_REJECTED"] = "1"
    if not found and pixabay:
        print("trying Pixabay:", query)
        for floor in (1400, 1000, 0):  # best quality first: tall, sharp photos; relax only if nothing comes back
            try:
                r = requests.get("https://pixabay.com/api/", timeout=30, params={"key": pixabay, "q": query, "image_type": "photo", "safesearch": "true",
                                                                                 "per_page": 20, "orientation": "vertical", "min_height": floor, "order": "popular"})
                r.raise_for_status()
                hits = sorted(r.json().get("hits", []), key=lambda x: x.get("imageHeight", 0), reverse=True)
                found = [("x%s" % x["id"], x.get("fullHDURL") or x["largeImageURL"]) for x in hits]  # full-HD copy when the key allows it
            except Exception as e:
                print("Pixabay failed:", query, type(e).__name__)
                break
            if found:
                break
    for pid, url in found:
        if pid in used:
            continue
        try:
            d = requests.get(url, timeout=60)
            d.raise_for_status()
            dest.write_bytes(d.content)
            with Image.open(dest) as im:
                im.verify()
            with Image.open(dest) as im:
                if max(im.size) < 1000:  # too small: it would look soft on a 1080p video
                    continue
            used.add(pid)
            return str(dest)
        except Exception:
            continue
    return None


def photos(gs, qs):
    CACHE.mkdir(parents=True, exist_ok=True)
    used, paths = set(), {}
    for g in gs:
        for q in qs[g["i"]]:
            p = fetch(q, used, CACHE / f"s{g['i']}.jpg")
            if p:
                paths[g["i"]] = (p, q)
                break
    return paths


class PhotoRenderer:
    def __init__(self, path, W, H, n):
        im = Image.open(path).convert("RGB")
        s = max(W * 1.18 / im.width, H * 1.18 / im.height)  # oversize so the camera can move without edges
        self.base = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
        self.W, self.H, self.n = W, H, n
        shade = Image.new("L", (1, H))
        for y in range(H):  # darken the caption zone and the very top so text stays readable on any photo
            a = 0
            if y > H * 0.5:
                a = int(170 * ((y - H * 0.5) / (H * 0.5)) ** 1.5)
            if y < H * 0.12:
                a = max(a, int(90 * (1 - y / (H * 0.12))))
            shade.putpixel((0, y), a)
        self.shade = shade.resize((W, H))

    def frame(self, t, dur, talk=0.0, said="", words=None, widx=0, caption=True, bubble=True):
        W, H = self.W, self.H
        prog = min(max(t / max(dur, 0.1), 0), 1)
        e = D.ease(prog)
        zoom = (1.0 + 0.12 * e) if self.n % 2 == 0 else (1.12 - 0.12 * e)
        zoom += 0.005 * math.sin(2 * math.pi * t / 3.3)
        fx = (0.35 + 0.3 * e) if self.n % 3 == 1 else (0.65 - 0.3 * e if self.n % 3 == 2 else 0.5)
        bw, bh = self.base.size
        cw, ch = bw / 1.18 / zoom, bh / 1.18 / zoom  # crop window (always >= the frame size ratio)
        left, top = (bw - cw) * fx, (bh - ch) * 0.5
        img = self.base.resize((W, H), Image.BICUBIC, box=(left, top, left + cw, top + ch))
        img.paste((0, 0, 0), (0, 0), self.shade)
        if caption and words:
            d = ImageDraw.Draw(img)
            group_ = words[widx // 3 * 3:widx // 3 * 3 + 3]
            f = hand_font(max(34, int(W * 0.075)))
            text = " ".join(group_)
            x = W / 2 - f.getlength(text) / 2
            y = H * 0.72
            for k, word in enumerate(group_):
                d.text((x, y), word, font=f, fill=(255, 214, 10) if k == widx % 3 else "white", stroke_width=max(4, W // 200), stroke_fill="black")
                x += f.getlength(word + " ")
        return img
