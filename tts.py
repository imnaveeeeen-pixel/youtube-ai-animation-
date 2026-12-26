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


def _align_original_words(orig_text, boundary_words, total_dur):
    """Map edge_tts WordBoundary timings back onto original (un-respelled) caption tokens."""
    orig_tokens = orig_text.split()
    if not orig_tokens:
        return []
    if not boundary_words:
        # Proportional fallback only if the service emitted zero WordBoundary events
        weights = [len(w) + 2 for w in orig_tokens]
        denom = float(sum(weights)) or 1.0
        done, out = 0, []
        for w, wt in zip(orig_tokens, weights):
            out.append((total_dur * done / denom, w))
            done += wt
        return out
    if len(boundary_words) == len(orig_tokens):
        return [(float(t), w) for (t, _), w in zip(boundary_words, orig_tokens)]
    # Smooth index interpolation when pronunciation respelling changed token count
    out = []
    n_b = len(boundary_words)
    n_o = len(orig_tokens)
    for i, w in enumerate(orig_tokens):
        bi = min(int(round(i * (n_b - 1) / max(n_o - 1, 1))), n_b - 1)
        out.append((float(boundary_words[bi][0]), w))
    return out


async def _stream_edge(spoken, voice, rate, pitch, out_mp3):
    """Stream MP3 audio bytes + real WordBoundary timestamps from edge_tts."""
    import edge_tts
    try:
        comm = edge_tts.Communicate(spoken, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:
        comm = edge_tts.Communicate(spoken, voice, rate=rate, pitch=pitch)
    word_events = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                offset_sec = float(chunk.get("offset", 0)) / 10_000_000.0
                word_events.append((offset_sec, str(chunk.get("text", ""))))
    return word_events


def synth(text, voice=None, rate_override=None, return_words=False):
    """One sentence -> (float32 mono samples, sample rate[, word_timings]).

    Words are respelled for pronunciation first while captions keep original spelling.
    When return_words=True, returns REAL edge_tts WordBoundary millisecond timings.
    """
    voice = voice or voice_for()
    rate, pitch = settings()
    if rate_override:
        rate = rate_override
    spoken = prepare(text)
    last = None
    for attempt in range(8):
        path = tempfile.mktemp(suffix=".mp3")
        try:
            bwords = asyncio.run(_stream_edge(spoken, voice, rate, pitch, path))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                                 capture_output=True, check=True).stdout
            samples = np.frombuffer(raw, dtype=np.float32)
            dur = len(samples) / float(RATE)
            if len(samples) > RATE * 0.3 and float(np.sqrt(np.mean(samples ** 2))) > 0.003:
                if return_words:
                    return samples, RATE, _align_original_words(text, bwords, dur)
                return samples, RATE
            last = RuntimeError("silent or empty audio")
        except Exception as e:
            last = e
        finally:
            os.path.exists(path) and os.remove(path)
        time.sleep(min(3 + attempt * 4, 24))
    raise RuntimeError(f"locked voice {voice} failed 8 times: {last}")
