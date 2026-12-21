"""Procedural comic-infographic SFX and subtle upbeat backing bed (pure numpy, zero copyright)."""
import math
import numpy as np


def _env_ar(n, attack, release):
    env = np.ones(n, dtype=np.float32)
    a = min(max(int(attack), 1), n)
    r = min(max(int(release), 1), n)
    env[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32)
    env[-r:] *= np.linspace(1.0, 0.0, r, dtype=np.float32)
    return env


def whoosh(rate, dur=0.28, seed=1, gain=0.18):
    """Snappy filtered air sweep for scene transitions."""
    n = max(int(rate * dur), 16)
    noise = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    # Time-varying simple lowpass feel by blending narrow & wide moving averages
    narrow = np.convolve(noise, np.ones(6, dtype=np.float32) / 6.0, mode="same")
    wide = np.convolve(noise, np.ones(24, dtype=np.float32) / 24.0, mode="same")
    k = np.clip(np.sin(np.linspace(0.0, math.pi, n, dtype=np.float32)), 0.0, 1.0)
    sweep = narrow * k + wide * (1.0 - k)
    window = k ** 1.7
    out = sweep * window
    peak = float(np.abs(out).max()) + 1e-9
    return (out / peak * gain).astype(np.float32)


def pop(rate, f0=680.0, f1=220.0, dur=0.085, gain=0.15):
    """Crisp UI pop for badges, pills, chart bars and comparison cards."""
    n = max(int(rate * dur), 16)
    t = np.arange(n, dtype=np.float32) / rate
    freq = f0 * ((f1 / f0) ** (t / dur))
    phase = 2.0 * math.pi * np.cumsum(freq) / rate
    body = np.sin(phase) * np.exp(-t * 36.0)
    click = np.random.default_rng(7).standard_normal(min(n, int(rate * 0.008))).astype(np.float32) * 0.25
    out = body.astype(np.float32)
    out[:len(click)] += click * np.linspace(1.0, 0.0, len(click), dtype=np.float32)
    out *= _env_ar(n, int(rate * 0.003), int(rate * 0.015))
    peak = float(np.abs(out).max()) + 1e-9
    return (out / peak * gain).astype(np.float32)


def ding(rate, notes=(880.0, 1318.5), dur=0.32, gain=0.11):
    """Bright soft chime for checkmarks, stat reveals, and SUBSCRIBE -> SUBSCRIBED flip."""
    n = max(int(rate * dur), 32)
    t = np.arange(n, dtype=np.float32) / rate
    out = np.zeros(n, dtype=np.float32)
    for idx, freq in enumerate(notes):
        delay = int(idx * rate * 0.075)
        if delay >= n:
            break
        lt = t[:n - delay]
        tone = (np.sin(2.0 * math.pi * freq * lt) + 0.35 * np.sin(4.0 * math.pi * freq * lt))
        out[delay:] += (tone * np.exp(-lt * 10.5)).astype(np.float32)
    out *= _env_ar(n, int(rate * 0.004), int(rate * 0.05))
    peak = float(np.abs(out).max()) + 1e-9
    return (out / peak * gain).astype(np.float32)


def upbeat_bed(n, rate, bpm=112.0, gain=0.055):
    """Warm subtle explainer groove: muted marimba-like plucks + soft kick + airy chord bed."""
    if n <= 0:
        return np.zeros(0, dtype=np.float32)
    t = np.arange(n, dtype=np.float32) / rate
    beat = 60.0 / bpm
    bed = np.zeros(n, dtype=np.float32)

    # C - G - Am - F warm editorial progression (Hz)
    chords = [
        (130.81, 196.00, 261.63, 329.63),
        (98.00, 196.00, 246.94, 293.66),
        (110.00, 164.81, 220.00, 261.63),
        (87.31, 174.61, 220.00, 261.63),
    ]
    bar = beat * 4.0
    total_bars = int(math.ceil((n / rate) / bar)) + 1

    # Soft pad layer
    for b in range(total_bars):
        a = int(b * bar * rate)
        z = min(int((b + 1) * bar * rate + rate * 0.25), n)
        if a >= n:
            break
        lt = t[a:z] - b * bar
        chord = chords[b % len(chords)]
        env = np.clip(np.minimum(lt / 0.25, (bar + 0.25 - lt) / 0.35), 0.0, 1.0)
        pad = sum(np.sin(2.0 * math.pi * f * lt) for f in chord[:3]) * 0.2
        bed[a:z] += (pad * env).astype(np.float32)

    # Light rhythmic pluck (eighth-note bounce)
    pluck_len = int(rate * 0.16)
    pt = np.arange(pluck_len, dtype=np.float32) / rate
    pattern = [0, 2, 1, 3, 0, 2, 3, 2]
    step = beat * 0.5
    steps = int(math.ceil((n / rate) / step))
    for s in range(steps):
        a = int(s * step * rate)
        if a >= n:
            break
        z = min(a + pluck_len, n)
        bar_idx = int((s * step) / bar)
        chord = chords[bar_idx % len(chords)]
        freq = chord[pattern[s % len(pattern)]] * (2.0 if s % 4 == 2 else 1.0)
        lt = pt[:z - a]
        note = (np.sin(2.0 * math.pi * freq * lt) + 0.25 * np.sin(4.0 * math.pi * freq * lt)) * np.exp(-lt * 20.0)
        bed[a:z] += (note * (0.28 if s % 2 == 0 else 0.18)).astype(np.float32)

    # Soft muted kick on beats 1 and 3, light shaker on off-beats
    kick_len = int(rate * 0.14)
    kt = np.arange(kick_len, dtype=np.float32) / rate
    kick = (np.sin(2.0 * math.pi * (82.0 - 42.0 * kt / 0.14) * kt) * np.exp(-kt * 24.0)).astype(np.float32) * 0.34
    rng = np.random.default_rng(11)
    shk_len = int(rate * 0.045)
    shk_noise = rng.standard_normal(shk_len).astype(np.float32)
    shk_noise -= np.convolve(shk_noise, np.ones(4, dtype=np.float32) / 4.0, mode="same")  # mild high-pass
    shaker = shk_noise * np.exp(-np.arange(shk_len, dtype=np.float32) / rate * 70.0) * 0.08
    for bi in range(int(math.ceil((n / rate) / beat))):
        a = int(bi * beat * rate)
        if a < n and bi % 2 == 0:
            z = min(a + kick_len, n)
            bed[a:z] += kick[:z - a]
        off = int((bi + 0.5) * beat * rate)
        if off < n:
            z = min(off + shk_len, n)
            bed[off:z] += shaker[:z - off]

    # Fade in & out cleanly
    bed *= _env_ar(n, int(rate * 0.3), int(rate * 0.9))
    peak = float(np.abs(bed).max()) + 1e-9
    return (bed / peak * gain).astype(np.float32)


def _overlay(buf, clip, at_sec, rate):
    a = int(round(at_sec * rate))
    if a >= len(buf) or a + len(clip) <= 0:
        return
    src_a = max(0, -a)
    dst_a = max(0, a)
    length = min(len(clip) - src_a, len(buf) - dst_a)
    if length > 0:
        buf[dst_a:dst_a + length] += clip[src_a:src_a + length]


def mix(samples, rate, cut_times=(), pop_times=(), ding_times=(), bed_gain=0.055):
    """Mix locked voice narration with scene whooshes, reveal pops, chimes, and upbeat bed."""
    out = np.asarray(samples, dtype=np.float32).copy()
    if out.ndim > 1:
        out = out.mean(axis=1)
    n = len(out)
    fx = upbeat_bed(n, rate, gain=bed_gain)

    # Opening hook impact
    _overlay(fx, pop(rate, f0=420.0, f1=110.0, dur=0.18, gain=0.18), 0.02, rate)

    for idx, t in enumerate(cut_times):
        _overlay(fx, whoosh(rate, dur=0.26, seed=idx + 1, gain=0.17), t - 0.11, rate)
    for idx, t in enumerate(pop_times):
        _overlay(fx, pop(rate, f0=660.0 + (idx % 3) * 90.0, f1=260.0, dur=0.08, gain=0.11), t, rate)
    for t in ding_times:
        _overlay(fx, ding(rate, notes=(784.0, 1046.5), dur=0.34, gain=0.12), t, rate)

    # Gentle ducking of music bed/fx while voice speaks loudly
    if n > 0:
        voice_env = np.abs(out)
        win = max(int(rate * 0.08), 1)
        smooth = np.convolve(voice_env, np.ones(win, dtype=np.float32) / win, mode="same")
        duck = 1.0 - 0.38 * np.clip(smooth / (np.percentile(smooth, 90) + 1e-6), 0.0, 1.0)
        fx *= duck.astype(np.float32)

    return np.clip(np.nan_to_num(out + fx, nan=0.0, posinf=1.0, neginf=-1.0), -1.0, 1.0)
