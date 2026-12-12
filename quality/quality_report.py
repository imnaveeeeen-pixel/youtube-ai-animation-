"""Combine the validators into quality_report.json. Any FAIL blocks publishing."""
import json
from datetime import datetime, timezone
from pathlib import Path

from . import audio_validator, frame_inspector, video_validator


def overall(checks):
    s = {c[1] for c in checks}
    return "FAIL" if "FAIL" in s else "WARNING" if "WARNING" in s else "PASS"


def build_report(video_path, fmt, audio_path=None, fallbacks=None, seed=0):
    checks = video_validator.validate_video(video_path, fmt)
    if not any(c[1] == "FAIL" and c[0] == "file_readable" for c in checks):
        checks += frame_inspector.validate_frames(video_path, seed)
    if audio_path:
        checks += audio_validator.validate_audio(audio_path)
    for f in fallbacks or []:  # a scene that fell back to a plain look is reported, never hidden
        checks.append(("fallback_used", "WARNING", f))
    return {"video": str(video_path), "format": fmt, "created": datetime.now(timezone.utc).isoformat(), "status": overall(checks),
            "checks": [{"name": n, "status": s, "detail": d} for n, s, d in checks]}


def write_report(report, out_path):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")  # atomic write
    tmp.write_text(json.dumps(report, indent=2))
    tmp.replace(out)
    return out
