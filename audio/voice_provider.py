"""Provider adapters. A failing provider raises: the pipeline never quietly switches to another voice."""
import asyncio
import os

from .voice_identity import VoiceError


class Provider:
    name = ""

    def synthesize(self, text, voice, out_path):
        """Write a wav/mp3 to out_path and return a list of (word, start, end) when the provider supplies timing, else None."""
        raise NotImplementedError


class EdgeProvider(Provider):
    name = "edge_tts"

    def synthesize(self, text, voice, out_path):
        import edge_tts
        words = []

        async def run():
            com = edge_tts.Communicate(text, voice["voice_id"], rate=voice["settings"].get("rate", "+0%"), pitch=voice["settings"].get("pitch", "+0Hz"))
            with open(out_path, "wb") as f:
                async for ch in com.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
                    elif ch["type"] == "WordBoundary":
                        words.append((ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
        last = None
        for attempt in range(3):  # the service sometimes drops a connection; retry the SAME voice, never another one
            try:
                words.clear()
                asyncio.run(run())
                last = None
                break
            except Exception as e:
                last = e
                import time
                time.sleep(2 * (attempt + 1))
        if last:
            raise VoiceError(f"edge_tts failed for voice {voice['voice_id']} after 3 tries: {last}") from last
        return words or None


class ElevenLabsProvider(Provider):
    name = "elevenlabs"

    def synthesize(self, text, voice, out_path):
        import base64
        import requests
        key = os.getenv("ELEVENLABS_API_KEY")
        if not key:
            raise VoiceError("ELEVENLABS_API_KEY is not set")
        s = voice["settings"]
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice['voice_id']}/with-timestamps", headers={"xi-api-key": key}, timeout=180,
                          json={"text": text, "model_id": s.get("model_id", "eleven_multilingual_v2"),
                                "voice_settings": {"stability": s.get("stability", 0.5), "similarity_boost": s.get("similarity", 0.8), "speed": s.get("speed", 1.0)}})
        if r.status_code != 200:
            raise VoiceError(f"ElevenLabs returned {r.status_code}: {r.text[:200]}")
        data = r.json()
        open(out_path, "wb").write(base64.b64decode(data["audio_base64"]))
        al = data.get("alignment") or {}
        chars, st, en = al.get("characters", []), al.get("character_start_times_seconds", []), al.get("character_end_times_seconds", [])
        words, cur, ws = [], "", None
        for c, a, b in zip(chars, st, en):
            if c.isspace():
                if cur:
                    words.append((cur, ws, pb))
                cur, ws = "", None
            else:
                ws = a if ws is None else ws
                cur += c
            pb = b
        if cur:
            words.append((cur, ws, pb))
        return words or None


class KokoroProvider(Provider):
    """Local offline voice (Kokoro). No word timing: callers get None and estimate. Used only when the identity file says provider=kokoro."""
    name = "kokoro"
    _engine = None

    def synthesize(self, text, voice, out_path):
        import soundfile as sf
        from kokoro_onnx import Kokoro
        from pathlib import Path
        m = Path(__file__).resolve().parent.parent / "models"
        if not (m / "kokoro-v1.0.onnx").exists():
            raise VoiceError("Kokoro model files are missing from models/")
        if KokoroProvider._engine is None:
            KokoroProvider._engine = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
        samples, rate = KokoroProvider._engine.create(text, voice=voice["voice_id"], speed=voice["settings"].get("speed", 1.0), lang="en-us")
        sf.write(str(out_path), samples, rate)
        return None


PROVIDERS = {"kokoro": KokoroProvider, "edge_tts": EdgeProvider, "elevenlabs": ElevenLabsProvider}


def get_provider(voice):
    if voice["provider"] not in PROVIDERS:
        raise VoiceError(f"unknown voice provider {voice['provider']!r}")
    return PROVIDERS[voice["provider"]]()
