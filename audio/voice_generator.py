"""Generate the whole narration once with the locked voice, then write an audio manifest with word timing."""
import json
import wave
from pathlib import Path

from . import voice_identity as vi
from .pronunciation_dictionary import prepare
from .voice_provider import get_provider


def estimate_words(text, duration):
    """Only when a provider gives no timing: spread words by letter count. The manifest marks this as estimated."""
    ws = text.split()
    total = sum(len(w) + 1 for w in ws)
    t, out = 0.0, []
    for w in ws:
        d = duration * (len(w) + 1) / total
        out.append((w, t, t + d))
        t += d
    return out


def generate(script, video_id, out_dir, provider=None, identity=None, duration_of=None):
    v = identity or vi.load()
    prov = provider or get_provider(v)
    if prov.name != v["provider"]:
        raise vi.VoiceError(f"provider {prov.name} does not match the locked provider {v['provider']}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    text = prepare(script)
    path = out / (f"{video_id}.wav" if v["provider"] == "kokoro" else f"{video_id}.mp3")
    words = prov.synthesize(text, v, path)
    from quality.video_validator import probe
    dur = float(probe(path)["format"]["duration"]) if duration_of is None else duration_of(path)
    timing = "provider" if words else "estimated"
    words = words or estimate_words(text, dur)
    manifest = {"video_id": video_id, "voice_id": v["voice_id"], "provider": v["provider"], "language": v["language"], "voice_fingerprint": vi.fingerprint(v),
                "audio_path": str(path), "duration": dur, "timing_source": timing, "word_timestamps": [{"word": w, "start": s, "end": e} for w, s, e in words]}
    (out / f"{video_id}.audio.json").write_text(json.dumps(manifest, indent=1))
    return manifest
