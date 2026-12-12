"""python -m animation.blender.blender_runner storyboard.json out_dir [--format short|long] [--profile preview|production] [--frames N] [--scenes 1,3]
Runs in its own process so Blender's memory is returned to the system when it exits."""
import argparse
import json
import sys
from pathlib import Path


def _fresh_or_resume(folder, spec, fmt, profile, frames):
    """Frames on disk are reused only when they were rendered from exactly this spec, format, profile and length; otherwise they are discarded."""
    import hashlib
    h = hashlib.sha256(json.dumps([spec, fmt, profile, frames], sort_keys=True).encode()).hexdigest()
    folder.mkdir(parents=True, exist_ok=True)
    mark = folder / "spec.hash"
    if not mark.exists() or mark.read_text() != h:
        for f in folder.glob("frame_*.png"):
            f.unlink()
        mark.write_text(h)


def render_storyboard(storyboard, out_dir, fmt="short", profile="preview", frames=12, only=None):
    from . import render_controller, scene_builder
    results = []
    for spec in storyboard["scenes"]:
        if only and spec["scene_id"] not in only:
            continue
        _fresh_or_resume(Path(out_dir) / spec["scene_id"], spec, fmt, profile, frames)
        scene_builder.build_scene(spec, fmt, frames)
        render_controller.configure(fmt, profile)
        files = render_controller.render_frames(Path(out_dir) / spec["scene_id"], frames)
        render_controller.release()
        results.append({"scene_id": spec["scene_id"], "frames": [str(f) for f in files]})
    return results


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("out_dir")
    ap.add_argument("--format", default="short")
    ap.add_argument("--profile", default="preview")
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--scenes", default="")
    a = ap.parse_args(argv)
    sb = json.loads(Path(a.storyboard).read_text())
    res = render_storyboard(sb, a.out_dir, a.format, a.profile, a.frames, set(f"scene_{int(i):03d}" for i in a.scenes.split(",") if i))
    print(json.dumps(res)[:300])


if __name__ == "__main__":
    main()
