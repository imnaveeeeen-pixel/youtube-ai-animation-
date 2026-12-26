"""Pure-numpy procedural mood music beds + story-matched timed SFX ($0/mo, zero copyright).

4 genuinely distinct subtle backing beds matched to Ur Daily AI's Chameleon engines:
- tense_pulse    : dark muted bass pulse + eerie minor pad + subtle clockwork tick
- bright_synth   : warm major-7th electric arpeggio + airy soft chord bed
- editorial_tick : crisp muted marimba-like plucks + gentle brushed shaker
- minimal_lofi   : mellow low-pass chord cushion + soft heartbeat kick pocket

Includes smooth RMS sidechain ducking under KAI's narration so voice always cuts cleanly.
"""
import math
import numpy as np


def _env_ar(n, attack, release):
    env = np.ones(n, dtype=np.float32)
    a = min(max(int(attack), 1), n)
    r = min(max(int(release), 1), n)
    env[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32)
    env[-r:] *= np.linspace(1.0, 0.0, r, dtype=np.float32)
    return env


def _soft_lowpass(sig, win):
    w = max(int(win), 1)
    if w <= 1 or len(sig) < w:
        return sig
    kernel = np.ones(w, dtype=np.float32) / float(w)
    return np.convolve(sig, kernel, mode="same").astype(np.float32)


def _norm(sig, gain):
    peak = float(np.abs(sig).max()) + 1e-9
    return (sig / peak * float(gain)).astype(np.float32)


# ---------- 7 timed story-matched SFX ----------
def sfx_whoosh(rate, dur=0.26, seed=1, gain=0.16):
    n = max(int(rate * dur), 32)
    noise = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    k = np.clip(np.sin(np.linspace(0.0, math.pi, n, dtype=np.float32)), 0.0, 1.0)
    out = (_soft_lowpass(noise, 7) * k + _soft_lowpass(noise, 26) * (1.0 - k)) * (k ** 1.6)
    return _norm(out, gain)


def sfx_pop(rate, f0=660.0, f1=210.0, dur=0.08, gain=0.14):
    n = max(int(rate * dur), 24)
    t = np.arange(n, dtype=np.float32) / rate
    freq = f0 * ((f1 / f0) ** (t / dur))
    body = np.sin(2.0 * math.pi * np.cumsum(freq) / rate) * np.exp(-t * 38.0)
    return _norm(body * _env_ar(n, int(rate * 0.002), int(rate * 0.012)), gain)


def sfx_riser(rate, dur=0.52, seed=3, gain=0.14):
    n = max(int(rate * dur), 64)
    t = np.arange(n, dtype=np.float32) / rate
    u = t / dur
    freq = 140.0 * (4.2 ** u)
    tone = np.sin(2.0 * math.pi * np.cumsum(freq) / rate) * 0.45
    air = _soft_lowpass(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 10) * 0.55
    env = (u ** 1.8) * _env_ar(n, int(rate * 0.02), int(rate * 0.04))
    return _norm((tone + air) * env, gain)


def sfx_sub_hit(rate, dur=0.42, gain=0.22):
    n = max(int(rate * dur), 64)
    t = np.arange(n, dtype=np.float32) / rate
    freq = 115.0 * np.exp(-t * 8.5) + 42.0
    sub = np.sin(2.0 * math.pi * np.cumsum(freq) / rate) * np.exp(-t * 6.5)
    snap = _soft_lowpass(np.random.default_rng(11).standard_normal(n).astype(np.float32), 5) * np.exp(-t * 48.0) * 0.35
    return _norm(sub + snap, gain)


def sfx_type_tick(rate, dur=0.14, gain=0.10):
    n = max(int(rate * dur), 32)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(19)
    for k in range(3):
        a = int(k * rate * 0.042)
        ln = min(int(rate * 0.014), n - a)
        if ln > 4:
            tt = np.arange(ln, dtype=np.float32) / rate
            click = np.sin(2.0 * math.pi * (1700 + k * 140) * tt) * np.exp(-tt * 260.0)
            click += rng.standard_normal(ln).astype(np.float32) * 0.15 * np.exp(-tt * 300.0)
            out[a:a + ln] += click
    return _norm(out, gain)


def sfx_shutter(rate, dur=0.11, gain=0.13):
    n = max(int(rate * dur), 32)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(23)
    for offset, f in ((0.0, 2200.0), (0.042, 1450.0)):
        a = int(offset * rate)
        ln = min(int(rate * 0.025), n - a)
        if ln > 4:
            tt = np.arange(ln, dtype=np.float32) / rate
            out[a:a + ln] += (_soft_lowpass(rng.standard_normal(ln).astype(np.float32), 3) + 0.4 * np.sin(2.0 * math.pi * f * tt)) * np.exp(-tt * 140.0)
    return _norm(out, gain)


def sfx_chime(rate, dur=0.45, gain=0.12):
    n = max(int(rate * dur), 64)
    t = np.arange(n, dtype=np.float32) / rate
    out = np.zeros(n, dtype=np.float32)
    for idx, freq in enumerate((523.25, 659.25, 987.77)):
        a = int(idx * rate * 0.06)
        if a >= n:
            break
        lt = t[:n - a]
        out[a:] += (np.sin(2.0 * math.pi * freq * lt) + 0.25 * np.sin(4.0 * math.pi * freq * lt)) * np.exp(-lt * 8.5)
    return _norm(out * _env_ar(n, int(rate * 0.005), int(rate * 0.08)), gain)


SFX_MAP = {
    "whoosh": sfx_whoosh,
    "pop": sfx_pop,
    "riser": sfx_riser,
    "sub_hit": sfx_sub_hit,
    "type_tick": sfx_type_tick,
    "shutter": sfx_shutter,
    "chime": sfx_chime,
}


# ---------- 4 subtle mood music beds ----------
def _make_bed(name, n, rate):
    if n <= 0:
        return np.zeros(0, dtype=np.float32)
    t = np.arange(n, dtype=np.float32) / rate
    bed = np.zeros(n, dtype=np.float32)

    if name == "tense_pulse":
        # Deep minor investigative pulse (A minor -> F -> G -> E minor)
        beat = 60.0 / 92.0
        chords = [(55.0, 110.0, 130.81), (43.65, 87.31, 130.81), (49.0, 98.0, 146.83), (41.2, 82.41, 123.47)]
        bar = beat * 4.0
        for b in range(int(math.ceil((n / rate) / bar)) + 1):
            a, z = int(b * bar * rate), min(int((b + 1) * bar * rate), n)
            if a >= n:
                break
            lt = t[a:z] - b * bar
            c = chords[b % len(chords)]
            pad = (np.sin(2 * math.pi * c[0] * lt) * 0.55 + np.sin(2 * math.pi * c[1] * lt) * 0.30 + np.sin(2 * math.pi * c[2] * lt) * 0.18)
            pulse = 0.65 + 0.35 * np.sin(2 * math.pi * (2.0 / beat) * lt)
            bed[a:z] += (pad * pulse * _env_ar(z - a, int(rate * 0.18), int(rate * 0.22))).astype(np.float32)
        # Soft muted clockwork tick on half-beats
        tick_len = int(rate * 0.018)
        tt = np.arange(tick_len, dtype=np.float32) / rate
        tick = _soft_lowpass(np.random.default_rng(5).standard_normal(tick_len).astype(np.float32), 4) * np.exp(-tt * 220.0) * 0.12
        for s in range(int(math.ceil((n / rate) / (beat * 0.5)))):
            a = int(s * beat * 0.5 * rate)
            z = min(a + tick_len, n)
            if a < n:
                bed[a:z] += tick[:z - a] * (1.0 if s % 2 == 0 else 0.5)
        return _norm(_soft_lowpass(bed, 12), 0.08)

    if name == "bright_synth":
        # Warm optimistic major-7th arpeggio groove
        beat = 60.0 / 116.0
        chords = [
            (261.63, 329.63, 392.00, 493.88),
            (220.00, 261.63, 329.63, 392.00),
            (174.61, 220.00, 261.63, 329.63),
            (196.00, 246.94, 293.66, 392.00),
        ]
        bar = beat * 4.0
        for b in range(int(math.ceil((n / rate) / bar)) + 1):
            a, z = int(b * bar * rate), min(int((b + 1) * bar * rate), n)
            if a >= n:
                break
            lt = t[a:z] - b * bar
            c = chords[b % len(chords)]
            pad = (np.sin(2 * math.pi * (c[0] / 2) * lt) * 0.42 + np.sin(2 * math.pi * c[1] * lt) * 0.16)
            bed[a:z] += (pad * _env_ar(z - a, int(rate * 0.12), int(rate * 0.18))).astype(np.float32)
        step = beat * 0.5
        pl_len = int(rate * 0.22)
        pt = np.arange(pl_len, dtype=np.float32) / rate
        pat = (0, 2, 1, 3, 2, 1, 3, 0)
        for s in range(int(math.ceil((n / rate) / step))):
            a = int(s * step * rate)
            if a >= n:
                break
            bar_i = int((s * step) / bar)
            freq = chords[bar_i % len(chords)][pat[s % len(pat)]]
            pluck = (np.sin(2 * math.pi * freq * pt) + 0.18 * np.sin(4 * math.pi * freq * pt)) * np.exp(-pt * 14.0) * 0.24
            z = min(a + pl_len, n)
            bed[a:z] += pluck[:z - a]
        return _norm(_soft_lowpass(bed, 6), 0.065)

    if name == "editorial_tick":
        # Curious Vox-inspired muted pluck + light brushed rhythm
        beat = 60.0 / 104.0
        chords = [(146.83, 220.00, 261.63, 329.63), (130.81, 196.00, 246.94, 293.66), (110.00, 164.81, 220.00, 261.63), (116.54, 174.61, 220.00, 261.63)]
        bar = beat * 4.0
        step = beat * 0.5
        pl_len = int(rate * 0.18)
        pt = np.arange(pl_len, dtype=np.float32) / rate
        pat = (0, 1, 3, 2, 0, 2, 1, 3)
        for s in range(int(math.ceil((n / rate) / step))):
            a = int(s * step * rate)
            if a >= n:
                break
            c = chords[int((s * step) / bar) % len(chords)]
            freq = c[pat[s % len(pat)]]
            pluck = np.sin(2 * math.pi * freq * pt) * np.exp(-pt * 18.0) * 0.30
            z = min(a + pl_len, n)
            bed[a:z] += pluck[:z - a]
            if s % 2 == 1:
                sh_len = min(int(rate * 0.05), n - a)
                st = np.arange(sh_len, dtype=np.float32) / rate
                bed[a:a + sh_len] += np.random.default_rng(s + 40).standard_normal(sh_len).astype(np.float32) * np.exp(-st * 65.0) * 0.04
        return _norm(_soft_lowpass(bed, 8), 0.068)

    # minimal_lofi default: mellow warm Rhodes-style chord bed + soft low kick pocket
    beat = 60.0 / 88.0
    chords = [(130.81, 196.00, 246.94, 293.66), (110.00, 164.81, 196.00, 261.63), (87.31, 130.81, 174.61, 220.00), (98.00, 146.83, 196.00, 246.94)]
    bar = beat * 4.0
    for b in range(int(math.ceil((n / rate) / bar)) + 1):
        a, z = int(b * bar * rate), min(int((b + 1) * bar * rate), n)
        if a >= n:
            break
        lt = t[a:z] - b * bar
        c = chords[b % len(chords)]
        pad = sum(np.sin(2 * math.pi * f * lt) for f in c[:3]) * 0.25
        trem = 0.88 + 0.12 * np.sin(2 * math.pi * 2.4 * lt)
        bed[a:z] += (pad * trem * _env_ar(z - a, int(rate * 0.22), int(rate * 0.28))).astype(np.float32)
    k_len = int(rate * 0.14)
    kt = np.arange(k_len, dtype=np.float32) / rate
    kick = np.sin(2 * math.pi * np.cumsum(90.0 * np.exp(-kt * 16.0) + 46.0) / rate) * np.exp(-kt * 18.0) * 0.22
    for s in range(int(math.ceil((n / rate) / (beat * 2.0)))):
        a = int(s * beat * 2.0 * rate)
        z = min(a + k_len, n)
        if a < n:
            bed[a:z] += kick[:z - a]
    return _norm(_soft_lowpass(bed, 14), 0.058)


def _duck_envelope(voice, rate):
    """Smooth gain envelope that lowers music when KAI speaks and lifts gently in pauses."""
    win = max(int(rate * 0.08), 16)
    rms = np.sqrt(np.convolve(voice * voice, np.ones(win, dtype=np.float32) / win, mode="same"))
    speaking = np.clip((rms - 0.015) / 0.06, 0.0, 1.0)
    # 1.0 during pause, 0.34 (-9.4 dB) while speaking
    raw_gain = 1.0 - 0.66 * speaking
    return _soft_lowpass(raw_gain, int(rate * 0.14))


def mix(voice, rate, beats, music_bed="minimal_lofi", is_long=False):
    """Layer mood-matched music bed + timed beat SFX + sidechain ducking onto narration."""
    v = np.asarray(voice, dtype=np.float32)
    n = len(v)
    bed = _make_bed(music_bed, n, rate)
    if is_long:
        bed *= 0.80  # calmer background level on 6-min documentaries
    duck = _duck_envelope(v, rate)
    out = v.copy() + bed * duck

    # Fade bed cleanly on last 0.2s (still loops crisply on Shorts!)
    fade_n = min(int(rate * (0.6 if is_long else 0.18)), n)
    if fade_n > 0:
        tail = np.linspace(1.0, 0.25 if not is_long else 0.0, fade_n, dtype=np.float32)
        out[-fade_n:] = v[-fade_n:] + (bed[-fade_n:] * duck[-fade_n:] * tail)

    # Place story-matched SFX at exact beat transitions
    for idx, b in enumerate(beats or []):
        t0 = float(b.get("start", 0.0))
        if idx == 0 and t0 < 0.05:
            # Tiny subtle opening hit on frame 1 hook
            sfx_name = b.get("sfx", "sub_hit")
            if sfx_name not in ("sub_hit", "riser", "shutter"):
                sfx_name = "sub_hit"
            clip = SFX_MAP[sfx_name](rate, gain=0.14 if not is_long else 0.09)
            z = min(len(clip), n)
            out[:z] += clip[:z]
            continue
        sfx_name = b.get("sfx", "whoosh")
        fn = SFX_MAP.get(sfx_name, sfx_whoosh)
        # Risers peak slightly BEFORE the rehook lands
        if sfx_name == "riser":
            clip = fn(rate, gain=0.13 if not is_long else 0.08)
            start_i = max(0, int(t0 * rate) - int(len(clip) * 0.72))
        else:
            clip = fn(rate, gain=0.13 if not is_long else 0.08)
            start_i = max(0, int(t0 * rate) - int(rate * 0.04))
        if start_i < n:
            z = min(start_i + len(clip), n)
            out[start_i:z] += clip[:z - start_i]

    peak = float(np.abs(out).max())
    if peak > 0.96:
        out *= 0.95 / peak
    return out.astype(np.float32)
