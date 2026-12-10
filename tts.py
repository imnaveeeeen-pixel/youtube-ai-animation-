"""Telugu voice. Tries Microsoft's neural Telugu voice first (free, no key), then Gemini speech (same Gemini key)."""
import asyncio
import base64
import os
import subprocess
import tempfile

import numpy as np
import requests

RATE = 24000
EDGE_VOICE = os.getenv("TELUGU_VOICE") or "te-IN-MohanNeural"  # male; the female one is te-IN-ShrutiNeural
GEMINI_VOICE = os.getenv("GEMINI_VOICE") or "Charon"
ENGINES = (os.getenv("TTS_ENGINE") or "edge,gemini").split(",")
_dead = set()  # engines that failed in this run: do not keep retrying them for every sentence


def _decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def _edge(text):
    import edge_tts
    path = tempfile.mktemp(suffix=".mp3")
    asyncio.run(edge_tts.Communicate(text, EDGE_VOICE, rate="+6%").save(path))
    try:
        return _decode(path)
    finally:
        os.path.exists(path) and os.remove(path)


def _gemini(text):
    key = os.environ["GEMINI_API_KEY"]
    head = {"x-goog-api-key": key}
    listing = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers=head, timeout=30)
    listing.raise_for_status()
    names = [m["name"].split("/")[-1] for m in listing.json().get("models", [])
             if "tts" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    if not names:
        raise RuntimeError("no Gemini speech model on this key")
    model = sorted(names, key=lambda n: ("flash" not in n, "lite" in n, n))[0]
    body = {"contents": [{"parts": [{"text": "Say in a warm, energetic Telugu news-presenter voice: " + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {
                "prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}}}
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      headers=head, json=body, timeout=120)
    r.raise_for_status()
    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm = np.frombuffer(base64.b64decode(part["data"]), dtype="<i2").astype(np.float32) / 32768
    mime_rate = [int(x.split("=")[1]) for x in part.get("mimeType", "").split(";") if x.strip().startswith("rate=")]
    if mime_rate and mime_rate[0] != RATE:
        path = tempfile.mktemp(suffix=".raw")
        pcm.tofile(path)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(mime_rate[0]), "-ac", "1", "-i", path,
                              "-f", "f32le", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
        os.remove(path)
        pcm = np.frombuffer(raw, dtype=np.float32)
    return pcm


def synth(text):
    """One sentence -> (float32 mono samples, sample rate). Raises only if every engine fails."""
    errors = []
    for engine in ENGINES:
        if engine in _dead:
            continue
        for attempt in range(2):
            try:
                samples = {"edge": _edge, "gemini": _gemini}[engine](text)
                if len(samples) > RATE * 0.3 and float(np.sqrt(np.mean(samples ** 2))) > 0.003:
                    return samples, RATE
                raise RuntimeError("silent or empty audio")
            except Exception as e:
                errors.append(f"{engine}: {type(e).__name__} {str(e)[:120]}")
        _dead.add(engine)
        print("voice engine gave up:", errors[-1])
    raise RuntimeError("no Telugu voice worked: " + " | ".join(errors))
