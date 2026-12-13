"""Plan JSON -> narration -> 2D frames -> MP4.   python scripts/render_directed2d.py samples/plan_ai_news.json [--out DIR]"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import directed2d as D
import visuals
from audio import subtitles, voice_identity as vi
from audio.pronunciation_dictionary import prepare
from audio.voice_generator import estimate_words
from audio.voice_provider import get_provider
from quality import quality_report

PAUSE = 0.22


def _load(p):
    """wav directly; mp3 through ffmpeg (24 kHz mono)."""
    if str(p).endswith(".wav"):
        return sf.read(p, dtype="float32")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", "24000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy(), 24000
FPS = 30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out", default=str(ROOT / "out" / "directed2d_sample"))
    ap.add_argument("--voice", default=None, help="default: the locked voice in audio/voice_identity.json")
    ap.add_argument("--provider", default=None, help="kokoro (offline) or edge_tts (Microsoft, needs internet)")
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    fmt = plan.get("format", "short")
    W, H = (1080, 1920) if fmt == "short" else (1280, 720)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for sc in plan["scenes"]:
        D.validate_scene(sc)
    voice = vi.load()  # the locked narrator; flags override it only for tests
    if a.provider or a.voice:
        voice = voice | {"provider": a.provider or voice["provider"], "voice_id": a.voice or voice["voice_id"], "settings": {"speed": 0.97, "rate": "-3%"}, "status": "approved_interim"}
    a.provider = voice["provider"]
    prov = get_provider(voice)
    chunks, starts, words_by_scene, t = [], [], [], 0.0
    for sc in plan["scenes"]:  # the same voice for every scene; one call per scene gives exact scene timing
        p = out / f"{sc['scene_id']}.{'wav' if a.provider == 'kokoro' else 'mp3'}"
        w = prov.synthesize(prepare(sc["narration"]), voice, p)
        data, rate = _load(p)
        dur = len(data) / rate
        starts.append((t, t + dur + PAUSE))
        words_by_scene.append([(w, t + s, t + e) for w, s, e in estimate_words(sc["narration"], dur)])
        chunks.append(np.concatenate([data, np.zeros(int(rate * PAUSE), dtype="float32")]))
        t += dur + PAUSE
    audio = np.concatenate(chunks)
    total = t
    mixed = visuals.add_whooshes(audio, rate, [s for s, _ in starts[1:]])
    mixed = (mixed / max(1.0, float(np.abs(mixed).max())) * 0.9).astype("float32")  # no clipping
    sf.write(out / "audio.wav", mixed, rate)
    levels = visuals.loudness(audio, rate, total)
    rend = [D.SceneRenderer(sc, W, H) for sc in plan["scenes"]]
    allw = [{"word": w, "start": s, "end": e} for ws in words_by_scene for w, s, e in ws]
    (out / "captions.srt").write_text(subtitles.srt(allw, max_words=4))
    mp4 = out / "directed2d_sample.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(out / "audio.wav"),
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(mp4)], stdin=subprocess.PIPE)
    n = int(total * FPS)
    si = 0
    for f in range(n):
        t = f / FPS
        while si < len(starts) - 1 and t >= starts[si][1]:
            si += 1
        s0, s1 = starts[si]
        ws = words_by_scene[si]
        widx = max(0, sum(1 for _, ws_, _ in ws if ws_ <= t) - 1)
        img = rend[si].frame(t - s0, s1 - s0, float(levels[min(f, len(levels) - 1)]), "", [w for w, _, _ in ws], widx, bubble=False)
        ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    rep = quality_report.build_report(mp4, fmt, out / "audio.wav")
    quality_report.write_report(rep, out / "quality_report.json")
    print(rep["status"], [(c["name"], c["status"], c["detail"]) for c in rep["checks"] if c["status"] != "PASS"], round(total, 1), "s")


if __name__ == "__main__":
    main()
