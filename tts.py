"""Natural English voice through Microsoft's free neural voices (edge-tts, no key). Callers fall back to Kokoro if it fails."""
import asyncio
import os
import subprocess
import tempfile

import numpy as np

RATE = 24000
VOICES = {  # pipeline voice name -> Microsoft neural voice
    "am_michael": "en-US-AndrewMultilingualNeural",
    "am_adam": "en-US-BrianMultilingualNeural",
    "am_fenrir": "en-US-ChristopherNeural",
    "am_onyx": "en-US-GuyNeural",
    "bm_george": "en-IN-PrabhatNeural",
}


def voice_for(name):
    return os.getenv("EDGE_VOICE") or VOICES.get(name)


def synth(text, voice):
    """One sentence -> (float32 mono samples, sample rate). Raises if the voice fails twice."""
    import edge_tts
    last = None
    for _ in range(2):
        path = tempfile.mktemp(suffix=".mp3")
        try:
            asyncio.run(edge_tts.Communicate(text, voice, rate="+4%").save(path))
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
    raise last
