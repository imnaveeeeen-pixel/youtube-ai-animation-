import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from quality import audio_validator, quality_report


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


class QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        d = cls.d
        tone = ["-f", "lavfi", "-i", "sine=frequency=440:duration=6"]
        ff("-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=6", *tone, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(d / "good.mp4"))
        ff("-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=6", *tone, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(d / "wrongsize.mp4"))
        ff("-f", "lavfi", "-i", "color=c=black:size=1080x1920:rate=30:duration=6", *tone, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(d / "black.mp4"))
        ff("-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "noaudio.mp4"))
        (d / "garbage.mp4").write_bytes(b"not a video")
        sf.write(d / "tone.wav", (0.3 * np.sin(np.arange(48000) / 10)).astype("float32"), 24000)
        sf.write(d / "silent.wav", np.zeros(48000, dtype="float32"), 24000)

    def status(self, name, fmt="short"):
        r = quality_report.build_report(self.d / name, fmt)
        return r["status"], {c["name"]: c["status"] for c in r["checks"]}

    def test_good_video_passes(self):
        s, checks = self.status("good.mp4")
        self.assertIn(s, ("PASS", "WARNING"))
        self.assertNotIn("FAIL", checks.values())

    def test_wrong_dimensions_rejected(self):
        s, c = self.status("wrongsize.mp4")
        self.assertEqual((s, c["dimensions"]), ("FAIL", "FAIL"))

    def test_black_video_rejected(self):
        s, c = self.status("black.mp4")
        self.assertEqual((s, c["frame_content"]), ("FAIL", "FAIL"))

    def test_missing_audio_rejected(self):
        s, c = self.status("noaudio.mp4")
        self.assertEqual((s, c["audio_stream"]), ("FAIL", "FAIL"))

    def test_garbage_and_missing_file_rejected(self):
        self.assertEqual(self.status("garbage.mp4")[0], "FAIL")
        self.assertEqual(self.status("nope.mp4")[0], "FAIL")

    def test_audio_checks(self):
        ok = {n: s for n, s, _ in audio_validator.validate_audio(self.d / "tone.wav", 2.0)}
        self.assertEqual(ok["not_silent"], "PASS")
        bad = {n: s for n, s, _ in audio_validator.validate_audio(self.d / "silent.wav")}
        self.assertEqual(bad["not_silent"], "FAIL")

    def test_fallback_is_reported_and_report_written(self):
        r = quality_report.build_report(self.d / "good.mp4", "short", self.d / "tone.wav", fallbacks=["scene 3 used the plain office"])
        self.assertTrue(any(c["name"] == "fallback_used" for c in r["checks"]))
        out = quality_report.write_report(r, self.d / "r" / "quality_report.json")
        self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
