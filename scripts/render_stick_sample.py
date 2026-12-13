"""Script -> understanding -> directed 2D storyboard -> narration -> frames piped into ffmpeg -> MP4.
python scripts/render_stick_sample.py [--format short|long] [--scale 0.5] [--out DIR]"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import soundfile as sf

from agents import narrative_understanding_agent as nua
from agents import stick_director as sd
from animation.stick import scene2d
from animation.stick.draw import Canvas
from audio import lip_sync, subtitles, voice_identity as vi
from audio.pronunciation_dictionary import prepare
from audio.voice_generator import estimate_words
from audio.voice_provider import get_provider

SCRIPT = ("You think AI labs only race to go faster? Think again. This week OpenAI admitted it paused training its most capable models back in September, for safety and security work. "
          "Then Anthropic said it is delaying its next model by at least six weeks. Its CEO, Dario Amodei, even proposed a waiting period before a new model can help build its successor. "
          "So are the labs finally slowing down, or just buying time? Tell me in the comments.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", default="short")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--ss", type=int, default=2)
    ap.add_argument("--out", default=str(ROOT / "out" / "stick_sample"))
    ap.add_argument("--script", default="")
    ap.add_argument("--max-scenes", type=int, default=0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    script = Path(a.script).read_text() if a.script else SCRIPT
    fmt = a.format
    u = nua.understand(script, "heuristic", target_words=12)
    sb = sd.direct(u, fmt, seed=script[:40])
    if a.max_scenes:
        sb["scenes"] = sb["scenes"][:a.max_scenes]
    voice = vi.load() | {"provider": "kokoro", "voice_id": "am_michael", "settings": {"speed": 1.0}}
    prov = get_provider(voice)
    chunks, t, plan = [], 0.0, []
    for sc in sb["scenes"]:
        p = out / f"{sc['scene_id']}.wav"
        prov.synthesize(prepare(sc["narration"]), voice, p)
        data, rate = sf.read(p, dtype="float32")
        dur = len(data) / rate
        words = estimate_words(sc["narration"], dur)
        gap = 0.18
        sd.bind_timing(sc, words)
        plan.append({"spec": sc, "start": t, "dur": dur + gap, "words": words, "visemes": lip_sync.from_words(words)})
        chunks.append(np.concatenate([data, np.zeros(int(rate * gap), dtype="float32")]))
        t += dur + gap
    sf.write(out / "narration.wav", np.concatenate(chunks), rate)
    allwords = [{"word": w, "start": p["start"] + s, "end": p["start"] + e} for p in plan for w, s, e in p["words"]]
    (out / "captions.srt").write_text(subtitles.srt(allwords, max_words=4))
    json.dump(sb, open(out / "storyboard.json", "w"), indent=1, default=str)
    DW, DH = scene2d.DIMS[fmt]
    W, H = int(DW * a.scale), int(DH * a.scale)
    style = "FontName=Comic Neue,Bold=1,FontSize=%d,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Alignment=2,MarginV=%d" % ((28, 300) if fmt == "short" else (24, 60))
    mp4 = out / f"stick_sample_{fmt}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-i", str(out / "narration.wav"),
           "-vf", f"subtitles={out / 'captions.srt'}:force_style='{style}',format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-shortest", str(mp4)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    c = Canvas(W, H, DW, DH, a.ss)
    t0, nf = time.time(), 0
    for pl in plan:
        spec, dur = pl["spec"], pl["dur"]
        frames = int(round(dur * a.fps))
        for i in range(frames):
            tt = i / a.fps
            vis = lip_sync.viseme_at(pl["visemes"], tt)
            scene2d.render_frame(c, spec, tt, dur, fmt, mouth=vis)
            ff.stdin.write(c.result().tobytes())
            nf += 1
        print(spec["scene_id"], spec["kind"], round(dur, 1), "s", flush=True)
    ff.stdin.close()
    ff.wait()
    print("frames", nf, "seconds per frame", round((time.time() - t0) / max(nf, 1), 3), "->", mp4)


if __name__ == "__main__":
    main()
