"""The channel's ONE narrator: Microsoft en-US-AndrewNeural (about 124 Hz), locked in audio/voice_identity.json.
Nothing may switch voices: a failure is retried on the same voice and then stops the run loudly (a different voice would break the channel's identity)."""
import asyncio
import os
import subprocess
import tempfile
import time

import numpy as np

from audio import voice_identity
from audio.pronunciation_dictionary import prepare

RATE = 24000


def voice_for(name=None):
    """The locked voice id. The `name` argument is ignored on purpose: every video uses the same narrator."""
    return voice_identity.load()["voice_id"]


def settings():
    s = voice_identity.load().get("settings", {})
    return s.get("rate", "-3%"), s.get("pitch", "+0Hz")


def synth(text, voice=None):
    """One sentence -> (float32 mono samples, sample rate). Words are respelled for pronunciation first (captions keep the real spelling)."""
    import edge_tts
    voice = voice or voice_for()
    rate, pitch = settings()
    spoken = prepare(text)
    last = None
    for attempt in range(5):
        path = tempfile.mktemp(suffix=".mp3")
        try:
            asyncio.run(edge_tts.Communicate(spoken, voice, rate=rate, pitch=pitch).save(path))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                                 capture_output=True, check=True).stdout
            samples = np.frombuffer(raw, dtype=np.float32)
            if len(samples) > RATE * 0.3 and float(np.sqrt(np.mean(samples ** 2))) > 0.003:
                return samples, RATE
            last = RuntimeError("silent or empty audio")
        except Exception as e:
            last = e
        finally:
            os.path.exists(path) and os.remove(path)
        time.sleep(2 + attempt * 3)
    raise RuntimeError(f"locked voice {voice} failed 5 times: {last}")
