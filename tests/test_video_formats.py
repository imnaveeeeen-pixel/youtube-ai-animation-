import unittest

from visuals2d.format_profiles import FormatError, get_profile, validate_narration_length, validate_timeline


def shots(count, duration):
    return [{"duration_seconds": duration} for _ in range(count)]


class VideoFormatTests(unittest.TestCase):
    def test_shorts_profile_is_vertical_and_under_25_seconds(self):
        profile = get_profile("shorts")
        self.assertEqual((profile["width"], profile["height"]), (1080, 1920))
        self.assertLess(profile["max_duration_seconds"], 25)
        self.assertAlmostEqual(validate_timeline("shorts", shots(8, 2.8)), 22.4)

    def test_shorts_rejects_25_seconds(self):
        with self.assertRaisesRegex(FormatError, "shorter than"):
            validate_timeline("shorts", shots(7, 3.6))  # 25.2s

    def test_longform_targets_eight_minutes(self):
        profile = get_profile("longform")
        self.assertEqual(profile["target_duration_seconds"], 480)
        self.assertAlmostEqual(validate_timeline("longform", shots(80, 6)), 480)

    def test_longform_rejects_wrong_runtime(self):
        with self.assertRaisesRegex(FormatError, "target is"):
            validate_timeline("longform", shots(60, 5))

    def test_narration_word_count_is_checked(self):
        with self.assertRaises(FormatError):
            validate_narration_length("shorts", 100)


if __name__ == "__main__":
    unittest.main()
