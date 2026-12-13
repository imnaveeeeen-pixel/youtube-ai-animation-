"""End-to-end sample: script -> understanding -> storyboard -> narration -> Blender frames (mouth driven by timing) -> subtitles -> MP4 -> quality report.
python scripts/render_sample.py [--fps 15] [--profile sample]"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import soundfile as sf

from agents import narrative_understanding_agent as nua, visual_director_agent as vda
from animation import scene_uniqueness as uq
from animation.blender.blender_runner import render_storyboard
from audio import lip_sync, subtitles, voice_identity as vi
from audio.pronunciation_dictionary import prepare
from audio.voice_generator import estimate_words
from audio.voice_provider import get_provider
from quality import quality_report

SCRIPT = ("You think AI labs only race to go faster? Think again. This week OpenAI admitted it paused training its most capable models back in September, for safety and security work. "
          "Then Anthropic said it is delaying its next model by at least six weeks. Its CEO, Dario Amodei, even proposed a waiting period before a new model can help build its successor. "
          "So are the labs finally slowing down, or just buying time? Tell me in the comments.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--profile", default="sample")
    ap.add_argument("--out", default=str(ROOT / "out" / "sample_ai_news"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    u = nua.understand(SCRIPT, "heuristic")
    sb = vda.direct(u, "short")
    voice = vi.load() | {"provider": "kokoro", "voice_id": "am_michael", "settings": {"speed": 1.0}, "status": "approved_interim"}  # explicit: edge_tts is unreachable from this machine
    prov = get_provider(voice)
    wavs, t, words, timeline = [], 0.0, [], []
    for sc in sb["scenes"]:  # one call per segment keeps the same voice and gives exact segment timing
        p = out / f"{sc['scene_id']}.wav"
        prov.synthesize(prepare(sc["narration"]), voice, p)
        data, rate = sf.read(p, dtype="float32")
        dur = len(data) / rate
        ws = estimate_words(sc["narration"], dur)
        words += [{"word": w, "start": t + s, "end": t + e} for w, s, e in ws]
        timeline.append({"scene_id": sc["scene_id"], "start": t, "end": t + dur + 0.25, "viseme": lip_sync.from_words(ws)})
        wavs.append((data, rate))
        t += dur + 0.25
    import numpy as np
    audio = np.concatenate([np.concatenate([d, np.zeros(int(r * 0.25), dtype="float32")]) for d, r in wavs])
    sf.write(out / "narration.wav", audio, wavs[0][1])
    total = t
    frames = {x["scene_id"]: max(2, round((x["end"] - x["start"]) * a.fps)) for x in timeline}
    mouth = {x["scene_id"]: x["viseme"] for x in timeline}
    print("scenes:", frames, "total seconds", round(total, 1), flush=True)
    render_storyboard(sb, out / "frames", "short", a.profile, frames, None, mouth, a.fps)
    # one continuous numbered sequence across scenes
    seq = out / "seq"
    seq.mkdir(exist_ok=True)
    for f in seq.glob("*.png"):
        f.unlink()
    n = 0
    for x in timeline:
        for i in range(1, frames[x["scene_id"]] + 1):
            n += 1
            (seq / f"frame_{n:05d}.png").symlink_to(out / "frames" / x["scene_id"] / f"frame_{i:05d}.png")
    (out / "captions.srt").write_text(subtitles.srt(words, max_words=4))
    (out / "captions.vtt").write_text(subtitles.vtt(words, max_words=4))
    style = "FontName=DejaVu Sans,Bold=1,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Alignment=2,MarginV=190"
    vf = f"scale=1080:1920:flags=lanczos,subtitles={out / 'captions.srt'}:force_style='{style}',fps=30,format=yuv420p"
    mp4 = out / "ai_news_sample_short.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", str(seq / "frame_%05d.png"), "-i", str(out / "narration.wav"), "-vf", vf,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest", str(mp4)], check=True)
    rep = quality_report.build_report(mp4, "short", out / "narration.wav")
    quality_report.write_report(rep, out / "quality_report.json")
    first = sb["scenes"][0]
    json.dump(sb, open(out / "storyboard.json", "w"), indent=1)
    print(rep["status"], [(c["name"], c["status"], c["detail"]) for c in rep["checks"] if c["status"] != "PASS"])
    print(mp4)


if __name__ == "__main__":
    main()
