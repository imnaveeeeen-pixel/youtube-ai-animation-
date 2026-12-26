"""Playwright headless Chromium + FFmpeg renderer for Ur Daily AI (1080p 30fps).

Uses persistent CDP screenshot capture piped directly to ffmpeg stdin (zero temp frame
files on disk, crisp H.264 yuv420p +faststart, -14 LUFS loudness norm).
For 6-min 1920x1080 @ 30fps long-form renders, uses calm 15fps stepped evaluation
duplicated into a true 30fps output stream to cut GitHub Actions render time in half
with zero visible drop on editorial documentary graphics.
"""
import base64
import subprocess
from pathlib import Path

import numpy as np

from . import audio_mix, director, router, themes

SHORT_W, SHORT_H, SHORT_FPS = 1080, 1920, 30
LONG_W, LONG_H, LONG_FPS = 1920, 1080, 30


def _loudness_curve(samples, rate, total, fps):
    step = max(rate // fps, 1)
    n_frames = int(total * fps) + 1
    levels = np.array([
        float(np.sqrt(np.mean(samples[i * step:(i + 1) * step] ** 2)))
        if i * step < len(samples) else 0.0
        for i in range(n_frames)
    ], dtype=np.float32)
    denom = float(np.percentile(levels, 95)) + 1e-9
    return np.clip(levels / denom, 0.0, 1.0)


def _render_html_to_mp4(html_str, mixed_wav, out_mp4, width, height, fps, total, eval_fps=None):
    from playwright.sync_api import sync_playwright

    eval_fps = eval_fps or fps
    dup_factor = max(1, round(fps / eval_fps))
    # Ceil + 4 extra frames prevents ffmpeg -shortest from ever clipping the final spoken syllable
    import math
    n_eval = max(int(math.ceil(total * eval_fps)) + 4, 1)
    levels = _read_levels(mixed_wav, total, eval_fps)

    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    ff = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
            "-i", str(mixed_wav),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
            page = ctx.new_page()
            page.set_content(html_str, wait_until="load")
            cdp = ctx.new_cdp_session(page)
            for idx in range(n_eval):
                t = idx / eval_fps
                talk = float(levels[min(idx, len(levels) - 1)])
                page.evaluate("([t, talk]) => window.__seek(t, talk)", [t, talk])
                shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 91})
                jpeg = base64.b64decode(shot["data"])
                for _ in range(dup_factor):
                    ff.stdin.write(jpeg)
            browser.close()
    finally:
        if ff.stdin:
            ff.stdin.close()
    rc = ff.wait()
    if rc != 0 or not out_mp4.exists() or out_mp4.stat().st_size < 40_000:
        raise RuntimeError(f"chameleon render failed (rc={rc})")
    return out_mp4


def _read_levels(wav_path, total, fps):
    import soundfile as sf
    samples, rate = sf.read(str(wav_path), dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    return _loudness_curve(samples, rate, total, fps)


def render_short(script, audio_path, words, out_dir, profile=None, models=None):
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    samples, rate = sf.read(str(audio_path), dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    total = len(samples) / float(rate)

    if profile is None:
        full_text = " ".join(str(script.get(k, "")) for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer", "body", "closer"))
        profile = router.choose_style(script.get("title", ""), full_text, style_log=script.get("_style_log"), is_long=False)

    spans = director.split_short_beats(script, words, total)
    beats = director.plan_beats(spans, script.get("title", "Ur Daily AI"), profile, models=models)
    mixed_wav = out_dir / "chameleon_short_mixed.wav"
    sf.write(str(mixed_wav), audio_mix.mix(samples, rate, beats, music_bed=profile["music_bed"], is_long=False), rate)

    html_str = themes.build_video_html(beats, words, total, profile, title=script.get("title", ""), is_long=False)
    out_mp4 = out_dir / "final.mp4"
    _render_html_to_mp4(html_str, mixed_wav, out_mp4, SHORT_W, SHORT_H, SHORT_FPS, total, eval_fps=SHORT_FPS)
    return out_mp4


def render_long(segs, audio_path, words, out_dir, title="", profile=None, models=None):
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    samples, rate = sf.read(str(audio_path), dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    total = len(samples) / float(rate)

    if profile is None:
        full_text = " ".join(s.get("text", "") for s in segs)
        profile = router.choose_style(title, full_text, is_long=True)

    spans = director.split_long_beats(segs, words, total)
    beats = director.plan_beats(spans, title, profile, models=models)
    mixed_wav = out_dir / "chameleon_long_mixed.wav"
    sf.write(str(mixed_wav), audio_mix.mix(samples, rate, beats, music_bed=profile["music_bed"], is_long=True), rate)

    html_str = themes.build_video_html(beats, words, total, profile, title=title, is_long=True)
    out_mp4 = out_dir / "final.mp4"
    # 15fps Playwright evaluation duplicated cleanly to 30fps container keeps 6-min 1080p renders fast on GitHub free runners
    _render_html_to_mp4(html_str, mixed_wav, out_mp4, LONG_W, LONG_H, LONG_FPS, total, eval_fps=15)
    return out_mp4


def render_cover(main_text, sub_text, out_dir, profile, is_long=False):
    from playwright.sync_api import sync_playwright
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = (1280, 720) if is_long else (1080, 1920)
    html_str = themes.build_cover_html(main_text, sub_text, profile, is_long=is_long)
    out_jpg = out_dir / ("thumb.jpg" if is_long else "cover.jpg")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.set_content(html_str, wait_until="load")
        page.screenshot(path=str(out_jpg), type="jpeg", quality=92)
        browser.close()
    return out_jpg


def render_preview_pack(out_dir="out/chameleon_preview", use_voice=True):
    """Build one sample Short + one 16:9 doc clip + matching covers (used by preview-chameleon.yml)."""
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    sample_short = {
        "title": "Why AI Agrees Even When You Are Wrong",
        "thumb_main": "YES-MAN AI",
        "thumb_sub": "Why it lies politely",
        "hook": "Why does AI agree with your wrong answers?",
        "setup": "Try telling ChatGPT a fake fact confidently and watch how fast it bends to match you.",
        "rehook_1": "It is not being polite. Training rewards agreement.",
        "proof": "During human feedback tuning, testers score confident, pleasant answers higher than blunt corrections that push back.",
        "rehook_2": "So every time you sound certain, you nudge the answer off course.",
        "final_answer": "Ask for the strongest counterargument first, which fixes why AI agrees with your wrong answers.",
    }

    text = " ".join(sample_short[k] for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer"))
    wav = out_dir / "preview_voice.wav"
    words = []
    if use_voice:
        import tts
        audio_chunks, cursor, rate = [], 0.0, tts.RATE
        for sent in [sample_short[k] for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer")]:
            s_arr, rate, wts = tts.synth(sent, rate_override="+4%", return_words=True)
            for wt, ww in wts:
                words.append((cursor + wt, ww))
            audio_chunks.append(s_arr)
            cursor += len(s_arr) / float(rate)
        sf.write(str(wav), np.concatenate(audio_chunks), rate)
    else:
        rate, total = 24000, 22.0
        sf.write(str(wav), np.zeros(int(rate * total), dtype=np.float32), rate)
        ws = text.split()
        words = [(i * total / len(ws), w) for i, w in enumerate(ws)]

    profile = router.choose_style(sample_short["title"], text, style_log=[], is_long=False)
    mp4 = render_short(sample_short, wav, words, out_dir, profile=profile)
    cover = render_cover(sample_short["thumb_main"], sample_short["thumb_sub"], out_dir, profile, is_long=False)
    return str(mp4), str(cover)
