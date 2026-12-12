import numpy as np
import soundfile as sf

PASS, WARNING, FAIL = "PASS", "WARNING", "FAIL"


def validate_audio(path, expect_seconds=None):
    try:
        data, rate = sf.read(str(path), dtype="float32", always_2d=True)
    except Exception as e:
        return [("audio_readable", FAIL, str(e)[:200])]
    checks = [("sample_rate", PASS if rate >= 16000 else WARNING, f"{rate} Hz")]
    checks.append(("finite", PASS if np.isfinite(data).all() else FAIL, "all samples finite" if np.isfinite(data).all() else "NaN/inf samples"))
    dur = len(data) / rate
    if expect_seconds:
        checks.append(("duration", PASS if abs(dur - expect_seconds) < 1.0 else WARNING, f"{dur:.1f} s vs expected {expect_seconds:.1f} s"))
    rms = float(np.sqrt(np.mean(np.square(data)))) if len(data) else 0.0
    checks.append(("not_silent", PASS if rms > 0.003 else FAIL, f"rms {rms:.4f}"))
    peak = float(np.max(np.abs(data))) if len(data) else 0.0
    checks.append(("no_clipping", PASS if peak < 0.999 else WARNING, f"peak {peak:.3f}"))
    return checks
