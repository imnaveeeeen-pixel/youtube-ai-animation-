"""FFprobe-based checks of the finished file. Each check returns (status, message)."""
import json
import subprocess

PASS, WARNING, FAIL = "PASS", "WARNING", "FAIL"
PROFILES = {"short": (1080, 1920), "long": (1280, 720)}


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError(f"ffprobe could not read the file: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout)


def validate_video(path, fmt):
    checks = []
    try:
        info = probe(path)
    except (ValueError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        return [("file_readable", FAIL, str(e))]
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    checks.append(("video_stream", PASS if v else FAIL, v["codec_name"] if v else "no video stream"))
    checks.append(("audio_stream", PASS if a else FAIL, a["codec_name"] if a else "no audio stream"))
    if v:
        want = PROFILES[fmt]
        got = (v["width"], v["height"])
        checks.append(("dimensions", PASS if got == want else FAIL, f"{got[0]}x{got[1]} (expected {want[0]}x{want[1]})"))
        num, den = map(int, v["r_frame_rate"].split("/"))
        fps = num / den if den else 0
        checks.append(("fps", PASS if 20 <= fps <= 61 else FAIL, f"{fps:.1f} fps"))
        checks.append(("codec", PASS if v["codec_name"] == "h264" else WARNING, v["codec_name"]))
    dur = float(info["format"].get("duration", 0))
    limit_ok = dur <= 180 if fmt == "short" else dur >= 60
    checks.append(("duration", PASS if dur > 0 and limit_ok else FAIL, f"{dur:.1f} s"))
    if v and a and a.get("duration"):
        diff = abs(float(v.get("duration", dur)) - float(a["duration"]))
        checks.append(("av_sync", PASS if diff < 0.5 else WARNING if diff < 1.5 else FAIL, f"audio/video length differ by {diff:.2f} s"))
    size = int(info["format"].get("size", 0))
    checks.append(("file_size", PASS if 10_000 < size < 8 * 1024**3 else FAIL, f"{size/1e6:.1f} MB"))
    return checks
