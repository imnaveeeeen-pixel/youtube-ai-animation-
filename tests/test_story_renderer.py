"""Regression tests for the shared cartoon story renderer."""
import unittest

import story


class StoryRendererTests(unittest.TestCase):
    def setUp(self):
        self.words = [
            (0.0, "Meet"), (0.35, "the"), (0.7, "robot"),
            (1.1, "that"), (1.45, "helps"), (1.8, "teams"),
            (2.2, "build"), (2.55, "software"),
            (3.0, "faster"), (3.4, "and"), (3.8, "safer"),
        ]

    def test_builds_non_overlapping_beats(self):
        beats = story.build(
            self.words,
            [(0.0, "Meet the new robot", "excited"), (2.0, "", "thinking")],
            total=4.0,
            beat_len=1.0,
            W=640,
            H=360,
        )
        self.assertGreaterEqual(len(beats), 3)
        self.assertAlmostEqual(beats[0]["start"], 0.0)
        for previous, current in zip(beats, beats[1:]):
            self.assertAlmostEqual(previous["end"], current["start"], places=6)

    def test_renders_landscape_frame(self):
        beats = story.build(self.words, [(0.0, "A robot joins the team", "excited")],
                            4.0, 2.0, 640, 360)
        frame = story.render(beats, 0.8, self.words, 2, 0.7, 640, 360)
        self.assertEqual(frame.size, (640, 360))
        self.assertEqual(frame.mode, "RGB")

    def test_renders_portrait_frame(self):
        beats = story.build(self.words, [(0.0, "A robot joins the team", "excited")],
                            4.0, 2.0, 360, 640)
        frame = story.render(beats, 1.2, self.words, 4, 0.5, 360, 640)
        self.assertEqual(frame.size, (360, 640))
        self.assertEqual(frame.mode, "RGB")

    def test_scene_changes_are_selected_from_narration(self):
        beats = story.build(
            self.words,
            [(0.0, "Meet the robot", "excited"), (2.0, "", "thinking")],
            4.0, 1.0, 640, 360,
        )
        self.assertTrue(all(beat["kind"] for beat in beats))
        self.assertGreater(len({beat["kind"] for beat in beats}), 1)


if __name__ == "__main__":
    unittest.main()
