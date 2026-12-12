import json
import tempfile
import unittest
from pathlib import Path

from audio import dialogue_sync, lip_sync, subtitles, voice_generator as vg, voice_identity as vi
from audio.pronunciation_dictionary import prepare
from audio.voice_provider import Provider, get_provider


class Fake(Provider):
    name = "edge_tts"

    def __init__(self, words=None):
        self.words, self.voices = words, []

    def synthesize(self, text, voice, out_path):
        self.voices.append(voice["voice_id"])
        Path(out_path).write_bytes(b"x")
        return self.words


class VoiceTests(unittest.TestCase):  # Test C
    def test_identity_is_us_male_and_approved(self):
        v = vi.load()
        self.assertEqual((v["language"], v["gender_presentation"], v["consistency"]), ("en-US", "male", "locked"))

    def test_unapproved_or_wrong_voice_refused(self):
        p = Path(tempfile.mkdtemp()) / "v.json"
        v = vi.load() | {"voice_id": ""}
        p.write_text(json.dumps(v))
        with self.assertRaises(vi.VoiceError):
            vi.load(p)
        p.write_text(json.dumps(vi.load() | {"gender_presentation": "female"}))
        with self.assertRaises(vi.VoiceError):
            vi.load(p)

    def test_two_videos_use_same_voice_and_fingerprint(self):
        f = Fake([("hello", 0.0, 0.4)])
        d = tempfile.mkdtemp()
        m1 = vg.generate("Hello world.", "a", d, f, duration_of=lambda p: 2.0)
        m2 = vg.generate("Another video.", "b", d, f, duration_of=lambda p: 3.0)
        self.assertEqual(len(set(f.voices)), 1)
        self.assertEqual(m1["voice_fingerprint"], m2["voice_fingerprint"])
        self.assertEqual((m1["provider"], m1["voice_id"]), (m2["provider"], m2["voice_id"]))

    def test_provider_mismatch_is_refused_not_switched(self):
        class Other(Fake):
            name = "elevenlabs"
        with self.assertRaises(vi.VoiceError):
            vg.generate("Hi.", "c", tempfile.mkdtemp(), Other(), duration_of=lambda p: 1.0)

    def test_estimated_timing_is_labelled(self):
        m = vg.generate("one two three four", "d", tempfile.mkdtemp(), Fake(None), duration_of=lambda p: 4.0)
        self.assertEqual(m["timing_source"], "estimated")
        self.assertAlmostEqual(m["word_timestamps"][-1]["end"], 4.0, places=3)

    def test_unknown_provider(self):
        with self.assertRaises(vi.VoiceError):
            get_provider({"provider": "nope"})

    def test_pronunciation(self):
        self.assertIn("A I", prepare("AI costs $4 billion"))
        self.assertIn("4 billion dollars", prepare("AI costs $4 billion"))


class SyncTests(unittest.TestCase):  # Test D
    words = [("Mercy", 0.0, 0.4), ("Hospital", 0.45, 1.0), ("uses", 1.0, 1.3), ("AI", 1.3, 1.6), ("now", 2.5, 2.9)]

    def test_mouth_closes_when_dialogue_stops(self):
        tl = lip_sync.from_words(self.words)
        self.assertEqual(lip_sync.viseme_at(tl, 2.0), "closed")  # gap between 'AI' and 'now'
        self.assertEqual(lip_sync.viseme_at(tl, 5.0), "closed")  # after the last word
        self.assertNotEqual(lip_sync.viseme_at(tl, 0.1), "closed")

    def test_energy_fallback(self):
        import numpy as np
        s = np.concatenate([0.3 * np.sin(np.arange(24000) / 5), np.zeros(24000)]).astype("float32")
        tl = lip_sync.from_energy(s, 24000)
        self.assertNotEqual(lip_sync.viseme_at(tl, 0.5), "closed")
        self.assertEqual(lip_sync.viseme_at(tl, 1.5), "closed")

    def test_subtitles_cover_all_words_in_order(self):
        w = [{"word": a, "start": s, "end": e} for a, s, e in self.words]
        srt, vtt = subtitles.srt(w), subtitles.vtt(w)
        for a, *_ in self.words:
            self.assertIn(a, srt)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:00,000 --> ", srt)

    def test_scenes_follow_words_without_overlap(self):
        sb = {"scenes": [{"scene_id": "s1", "narration": "Mercy Hospital uses"}, {"scene_id": "s2", "narration": "AI now"}]}
        w = [{"word": a, "start": s, "end": e} for a, s, e in self.words]
        tl = dialogue_sync.assign_scene_times(sb, w)
        self.assertTrue(dialogue_sync.validate(tl))
        self.assertEqual(tl[1]["start"], tl[0]["end"])
        self.assertEqual(tl[1]["end"], 2.9)


if __name__ == "__main__":
    unittest.main()
