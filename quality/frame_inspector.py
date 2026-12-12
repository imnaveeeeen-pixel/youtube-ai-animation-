"""Extract real frames (start, middle, end and random points) and look at the pixels, not just the ffmpeg exit code."""
import random
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from .video_validator import FAIL, PASS, WARNING, probe


def sample_times(duration, seed=0, extra=4):
    rnd = random.Random(seed)
    ts = [0.2, duration / 2, max(duration - 0.3, 0.0)] + [rnd.uniform(0.5, max(duration - 0.5, 0.6)) for _ in range(extra)]
    return sorted(min(max(t, 0), max(duration - 0.05, 0)) for t in ts)


def inspect_frame(img):
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    return {"mean": float(a.mean()), "std": float(a.std()), "size": img.size, "mode": img.mode}


def validate_frames(path, seed=0):
    try:
        dur = float(probe(path)["format"]["duration"])
    except Exception as e:
        return [("frames_readable", FAIL, str(e)[:200])]
    stats, bad = [], []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(sample_times(dur, seed)):
            out = Path(d) / f"f{i}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", str(out)], timeout=60)
            if not out.exists():
                bad.append(f"no frame at {t:.1f}s")
                continue
            s = inspect_frame(Image.open(out))
            stats.append(s)
            if s["std"] < 3:
                bad.append(f"blank frame at {t:.1f}s")
            elif s["mean"] < 6:
                bad.append(f"black frame at {t:.1f}s")
    if not stats:
        return [("frames_readable", FAIL, "no frame could be extracted")]
    sizes = {s["size"] for s in stats}
    return [("frame_sizes", PASS if len(sizes) == 1 else FAIL, f"{sorted(sizes)}"),
            ("frame_content", FAIL if bad else PASS, "; ".join(bad) or f"{len(stats)} sampled frames have content")]
