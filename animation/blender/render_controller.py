"""CPU rendering: Cycles with few samples (Eevee needs a GPU context that headless cloud machines lack). Sequential, resumable, memory released after each scene."""
import subprocess
from pathlib import Path

import bpy

PROFILES = {  # name: {format: (w, h)}, samples
    "preview": {"short": (360, 640), "long": (640, 360), "samples": 6},
    "sample": {"short": (540, 960), "long": (960, 540), "samples": 8},
    "production": {"short": (1080, 1920), "long": (1280, 720), "samples": 24},
}
FPS = {"short": 30, "long": 24}


def configure(fmt, profile="preview"):
    p = PROFILES[profile]
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.view_settings.view_transform = "Standard"
    s.cycles.device = "CPU"
    s.cycles.samples = p["samples"]
    s.cycles.use_denoising = False
    s.render.resolution_x, s.render.resolution_y = p[fmt]
    s.render.resolution_percentage = 100
    s.render.fps = FPS[fmt]
    s.render.image_settings.file_format = "PNG"
    return s


def render_frames(out_dir, frames, step=1, before=None):
    """Render frames 1..frames; frames already on disk are skipped so an interrupted job resumes."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = bpy.context.scene
    done = []
    for f in range(1, frames + 1, step):
        path = out / f"frame_{f:05d}.png"
        if not path.exists():
            s.frame_set(f)
            if before:
                before(f)
            s.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
        done.append(path)
    return done


def release():
    bpy.ops.outliner.orphans_purge(do_recursive=True)


def encode(frames_dir, out_mp4, fps):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(Path(frames_dir) / "frame_%05d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_mp4)], check=True)
