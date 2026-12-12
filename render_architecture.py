"""Shared architecture for narration-led cartoon rendering.

Both Shorts and long-form renderers use the same scene planner and the same
post-encode quality gate. The module is deliberately dependency-light so it
also runs on GitHub Actions and modest local machines.
"""
from dataclasses import dataclass
import json
import math
import subprocess
from pathlib import Path

import scenes


@dataclass(frozen=True)
class RenderProfile:
    name: str
    width: int
    height: int
    fps: int
    beat_seconds: float
    min_bytes: int


SHORTS = RenderProfile("shorts", 1080, 1920, 30, 2.6, 50_000)
LONGFORM = RenderProfile("longform", 1280, 720, 24, 3.2, 200_000)


def _finite(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number") from None
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number


def normalise_words(words, total):
    """Return stable (timestamp, token) pairs, sorted and clipped to the audio."""
    total = _finite(total, "total duration")
    if total <= 0:
        raise ValueError("total duration must be greater than zero")
    cleaned = []
    for item in words or []:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            continue
        at = _finite(item[0], "word timestamp")
        token = str(item[1]).strip()
        if token:
            cleaned.append((min(max(at, 0.0), total), token))
    return sorted(cleaned, key=lambda item: item[0])


def normalise_anchors(anchors, total):
    """Sort anchors, clamp them to the audio, and collapse duplicate timestamps."""
    total = _finite(total, "total duration")
    cleaned = []
    for item in anchors or []:
        if not isinstance(item, (tuple, list)) or len(item) < 3:
            continue
        at = min(max(_finite(item[0], "anchor timestamp"), 0.0), total)
        cleaned.append((at, str(item[1] or "").strip(), str(item[2] or "neutral")))
    cleaned.sort(key=lambda item: item[0])
    unique = []
    for anchor in cleaned:
        if unique and abs(anchor[0] - unique[-1][0]) < 0.001:
            # Keep the latest useful headline/mood at the same timestamp.
            old = unique[-1]
            unique[-1] = (old[0], anchor[1] or old[1], anchor[2])
        else:
            unique.append(anchor)
    if not unique or unique[0][0] > 0:
        unique.insert(0, (0.0, "", "neutral"))
    return unique


def build_scene_plan(words, anchors, total, beat_len, width, height):
    """Create deterministic, non-overlapping visual beats shared by all formats."""
    total = _finite(total, "total duration")
    beat_len = _finite(beat_len, "beat length")
    if total <= 0 or beat_len <= 0:
        raise ValueError("total duration and beat length must be greater than zero")
    if int(width) <= 0 or int(height) <= 0:
        raise ValueError("render dimensions must be positive")

    words = normalise_words(words, total)
    anchors = normalise_anchors(anchors, total)
    beats, previous, index = [], "", 0
    moods = ("neutral", "excited", "thinking", "shocked", "worried", "happy")

    for part, (start, headline, mood) in enumerate(anchors):
        end = anchors[part + 1][0] if part + 1 < len(anchors) else total
        if end - start < 0.05:
            continue
        count = max(1, math.ceil((end - start) / beat_len))
        for number in range(count):
            b0 = start + (end - start) * number / count
            b1 = start + (end - start) * (number + 1) / count
            spoken = " ".join(token for at, token in words if b0 <= at < b1)
            kind, data = scenes.pick(
                spoken or headline, index, previous,
                first=(number == 0 and bool(headline)), headline=headline,
            )
            beats.append({
                "start": b0,
                "end": b1,
                "kind": kind,
                "data": data,
                "mood": mood if number % 2 == 0 else moods[(index + number) % len(moods)],
                "part": part,
                "first": number == 0,
                "night": index % 5 == 3,
            })
            previous, index = kind, index + 1

    if not beats:
        kind, data = scenes.pick("introduction", 0, "", first=False)
        beats = [{"start": 0.0, "end": total, "kind": kind, "data": data,
                  "mood": "neutral", "part": 0, "first": True, "night": False}]
    return beats


def inspect_frame(frame, expected_size):
    """Fail early on wrong-sized, non-RGB, or effectively blank rendered frames."""
    if frame.size != tuple(expected_size):
        raise ValueError(f"frame size {frame.size} does not match {tuple(expected_size)}")
    if frame.mode != "RGB":
        raise ValueError(f"frame mode must be RGB, got {frame.mode}")
    extrema = frame.convert("L").getextrema()
    if extrema[1] - extrema[0] < 8:
        raise ValueError("rendered frame is nearly blank")
    return {"width": frame.width, "height": frame.height, "mode": frame.mode}


def validate_video(path, profile, minimum_duration=0.5):
    """Validate encoded MP4 streams before the pipeline can publish a video."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size < profile.min_bytes:
        raise RuntimeError(f"{profile.name} output is missing or too small: {path}")
    command = [
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        metadata = json.loads(result.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"could not inspect rendered video: {exc}") from exc

    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise RuntimeError("rendered MP4 must contain both video and audio streams")
    if video.get("codec_name") != "h264":
        raise RuntimeError(f"expected H.264 video, got {video.get('codec_name')}")
    actual = (int(video.get("width", 0)), int(video.get("height", 0)))
    expected = (profile.width, profile.height)
    if actual != expected:
        raise RuntimeError(f"wrong video dimensions: expected {expected}, got {actual}")
    try:
        duration = float(metadata.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        duration = 0
    if not math.isfinite(duration) or duration < minimum_duration:
        raise RuntimeError(f"rendered video duration is invalid: {duration}")
    return {
        "path": str(path),
        "bytes": path.stat().st_size,
        "duration": duration,
        "width": actual[0],
        "height": actual[1],
        "video_codec": video["codec_name"],
        "audio_codec": audio.get("codec_name", "unknown"),
    }
