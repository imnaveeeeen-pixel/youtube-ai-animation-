import unittest

from animation import character_library as cl


class CharacterTests(unittest.TestCase):
    def test_all_valid(self):
        for cid in cl.list_characters():
            self.assertEqual(cl.validate_character(cid), [])

    def test_unknown_id_clear_error(self):
        with self.assertRaises(cl.UnknownCharacter) as e:
            cl.get_character("nobody")
        self.assertIn("host", str(e.exception))

    def test_expression_pose_gesture(self):
        self.assertEqual(cl.get_expression("host", "surprised"), "shock")
        self.assertEqual(cl.get_pose("host", "point"), "point")
        self.assertEqual(cl.get_gesture("host", "shrug"), "shrug")
        for bad in (lambda: cl.get_expression("host", "bored"), lambda: cl.get_pose("host", "fly"), lambda: cl.get_gesture("host", "dance")):
            with self.assertRaises(ValueError):
                bad()

    def test_appearance_is_stable_and_distinct(self):
        a1 = cl.get_character_asset("host")
        a2 = cl.get_character_asset("host")
        self.assertEqual(a1.tobytes(), a2.tobytes())
        self.assertNotEqual(a1.tobytes(), cl.get_character_asset("boss").tobytes())
        self.assertNotEqual(a1.tobytes(), cl.get_character_asset("host", "surprised").tobytes())
        self.assertEqual(a1.size, (300, 450))

    def test_robot(self):
        self.assertEqual(cl.get_character_asset("robot").size, (300, 450))


if __name__ == "__main__":
    unittest.main()
