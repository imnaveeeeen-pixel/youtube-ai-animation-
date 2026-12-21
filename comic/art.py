"""Per-scene AI comic illustration fetcher with clean watermark trim & graceful fallback.

Provider order (stops trying a provider immediately if unavailable / quota-exhausted):
  1. Gemini image generation (uses GEMINI_API_KEY only if image models are available & billed)
  2. HuggingFace FLUX.1-schnell (uses optional HF_TOKEN if set in secrets)
  3. Free Pollinations FLUX (no key required; automatically trims bottom 8% watermark strip)
On any failure/timeout/low-quality output, returns None so renderer uses crisp SVG comic art.
"""
import base64
import hashlib
import io
import os
import time
import urllib.parse
from pathlib import Path

STYLE_PREFIX = (
    "modern 2D editorial comic book spot illustration, crisp uniform medium-thick black ink outlines, "
    "flat vibrant cel-shaded colors (mint teal, golden yellow, coral red, warm cream), clean white background, "
    "no text, no words, no letters, no numbers, no logos, no watermark, no signature, no 3D render, no anime. Scene: "
)

_DISABLED = set()
_GEMINI_IMG_MODELS = None


def _clean_and_save(raw_bytes, dest, trim_bottom=0.0):
    """Validate image bytes, optionally trim watermark footer strip, verify non-blank, save JPEG."""
    from PIL import Image
    import numpy as np

    with Image.open(io.BytesIO(raw_bytes)) as im:
        im = im.convert("RGB")
        w, h = im.size
        if w < 256 or h < 256:
            return None
        if trim_bottom > 0:
            crop_h = int(h * (1.0 - trim_bottom))
            im = im.crop((0, 0, w, max(crop_h, 256)))
        # Reject solid/blank images
        arr = np.asarray(im.resize((64, 64)), dtype=np.float32)
        if float(arr.std()) < 10.0:
            return None
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=92)
    return str(dest)


def _discover_gemini_image_models(key):
    global _GEMINI_IMG_MODELS
    if _GEMINI_IMG_MODELS is not None:
        return _GEMINI_IMG_MODELS
    import requests
    models = []
    try:
        r = requests.get(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
            headers={"x-goog-api-key": key},
            timeout=25,
        )
        if r.ok:
            names = [m["name"].split("/")[-1] for m in r.json().get("models", [])]
            models = [n for n in names if "gemini" in n and "image" in n][:2]
            models += [n for n in names if "imagen" in n][:2]
    except Exception as e:
        print("comic art: gemini model discovery skipped:", type(e).__name__)
    _GEMINI_IMG_MODELS = models
    return models


def _try_gemini(prompt, aspect, dest):
    import requests
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or "gemini" in _DISABLED:
        return None
    models = _discover_gemini_image_models(key)
    if not models:
        _DISABLED.add("gemini")
        return None
    for model in models:
        try:
            if "imagen" in model:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict",
                    headers={"x-goog-api-key": key},
                    json={"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": aspect}},
                    timeout=90,
                )
                if r.status_code in (400, 403, 404, 429):
                    print(f"comic art: {model} unavailable ({r.status_code}), skipping gemini images for run")
                    _DISABLED.add("gemini")
                    return None
                r.raise_for_status()
                b64 = r.json()["predictions"][0]["bytesBase64Encoded"]
                return _clean_and_save(base64.b64decode(b64), dest)
            else:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
                    },
                    timeout=90,
                )
                if r.status_code in (400, 403, 404, 429):
                    print(f"comic art: {model} unavailable ({r.status_code}), skipping gemini images for run")
                    _DISABLED.add("gemini")
                    return None
                r.raise_for_status()
                for c in r.json().get("candidates", []):
                    for p in c.get("content", {}).get("parts", []):
                        d = p.get("inlineData") or p.get("inline_data")
                        if d and d.get("data"):
                            return _clean_and_save(base64.b64decode(d["data"]), dest)
        except Exception as e:
            print(f"comic art: gemini {model} failed:", type(e).__name__)
    _DISABLED.add("gemini")
    return None


def _try_huggingface(prompt, dest):
    import requests
    token = os.getenv("HF_TOKEN", "").strip()
    if not token or "hf" in _DISABLED:
        return None
    for url in (
        "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
        "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell",
    ):
        try:
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"inputs": prompt},
                timeout=90,
            )
            if r.status_code in (401, 403, 429):
                print(f"comic art: HuggingFace returned {r.status_code}, disabling for run")
                _DISABLED.add("hf")
                return None
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                return _clean_and_save(r.content, dest)
        except Exception as e:
            print("comic art: HF failed:", type(e).__name__)
    return None


def _try_pollinations(prompt, width, height, seed, dest):
    import requests
    if "pollinations" in _DISABLED:
        return None
    # Request extra height so trimming bottom 8% watermark strip keeps clean aspect ratio
    req_h = int(round(height / 0.91))
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt[:420])
        + f"?width={width}&height={req_h}&model=flux&nologo=true&seed={seed}"
    )
    for attempt in range(2):
        try:
            r = requests.get(url, timeout=75, headers={"User-Agent": "UrDailyAi/1.0"})
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                saved = _clean_and_save(r.content, dest, trim_bottom=0.09)
                if saved:
                    return saved
            print(f"comic art: pollinations status={r.status_code} attempt={attempt + 1}")
        except Exception as e:
            print(f"comic art: pollinations error={type(e).__name__} attempt={attempt + 1}")
        time.sleep(2.5)
    return None


def generate_scene_art(scene_prompt, cache_dir, seed=7, portrait=True):
    """Return local JPEG path for a comic spot illustration, or None on fallback."""
    if not scene_prompt or os.getenv("COMIC_AI_ART", "1") == "0":
        return None
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(f"{scene_prompt}|{portrait}|{seed}".encode("utf-8")).hexdigest()[:12]
    dest = cache_dir / f"art_{digest}.jpg"
    if dest.is_file() and dest.stat().st_size > 2000:
        return str(dest)

    full_prompt = STYLE_PREFIX + scene_prompt.strip()
    aspect = "4:3" if not portrait else "4:3"
    width, height = (960, 720) if not portrait else (800, 600)

    for fn in (
        lambda: _try_gemini(full_prompt, aspect, dest),
        lambda: _try_huggingface(full_prompt, dest),
        lambda: _try_pollinations(full_prompt, width, height, seed, dest),
    ):
        got = fn()
        if got:
            print(f"comic art: OK -> {dest.name}")
            return got
    print(f"comic art: fallback SVG for {scene_prompt[:48]!r}")
    return None


def populate_art(scenes, cache_dir, max_images=6, portrait=True):
    """Attach art_path to scenes marked use_ai_art, obeying max_images cap."""
    used = 0
    for idx, sc in enumerate(scenes):
        if not sc.get("use_ai_art") or not sc.get("art_prompt"):
            continue
        if used >= max_images:
            sc["use_ai_art"] = False
            continue
        path = generate_scene_art(sc["art_prompt"], cache_dir, seed=10 + idx * 7, portrait=portrait)
        if path:
            sc["art_path"] = path
            used += 1
        else:
            sc["art_path"] = None
    print(f"comic art: generated {used} AI illustrations (cap {max_images})")
    return scenes
