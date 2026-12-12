import json
import os
import tempfile
import unittest
from pathlib import Path

from agents import narrative_understanding_agent as nua
from agents import visual_director_agent as vda
from animation import scene_uniqueness as uq
from animation.identity import identity

HEALTH = ("Artificial intelligence is changing healthcare. At Mercy Hospital, a new AI model reads scans in seconds. Doctors say it caught 94 percent of early cancers. "
          "But a warning came from regulators about patient safety. Why does this matter to you? Your next scan could be read by an algorithm.")
FINANCE = ("Zephyr Foods was losing millions every month. Its CEO quit after a record loss of $4 billion. Investors sued the company and prices fell. "
           "Layoffs spread across Europe and Asia. What caused the collapse? Poor planning, because costs grew faster than sales.")


def board(text, fmt="short"):
    return vda.direct(nua.understand(text, "heuristic"), fmt)


class UnderstandingTests(unittest.TestCase):
    def test_segments_have_schema_and_meaning(self):
        u = nua.understand(HEALTH, "heuristic")
        self.assertEqual(u["engine"], "heuristic")
        for s in u["segments"]:
            nua.validate_segment(s)
        self.assertIn("Mercy Hospital", u["entities"])
        self.assertTrue(any("94" in n for s in u["segments"] for n in s["numbers"]))
        self.assertEqual(u["segments"][0]["role"], "hook")

    def test_llm_output_is_schema_validated_and_labelled(self):
        good = {"segments": [{k: "x" for k in nua.REQUIRED if k not in ("objects", "characters")} | {"objects": [], "characters": []}]}
        self.assertEqual(nua.understand("Hi.", "llm", llm_call=lambda s: good)["engine"], "llm")
        with self.assertRaises(nua.SchemaError):
            nua.understand("Hi.", "llm", llm_call=lambda s: {"segments": [{"segment_id": "a"}]})


class StoryboardTests(unittest.TestCase):  # Test A and F
    def test_unrelated_scripts_get_different_storyboards(self):
        a, b = board(HEALTH), board(FINANCE)
        envs_a = {s["environment"]["type"] for s in a["scenes"]}
        envs_b = {s["environment"]["type"] for s in b["scenes"]}
        self.assertNotEqual(envs_a, envs_b)
        objs_a = {o["type"] for s in a["scenes"] for o in s["objects"]}
        objs_b = {o["type"] for s in b["scenes"] for o in s["objects"]}
        self.assertTrue({"scan_display"} & objs_a and not {"scan_display"} & objs_b)
        self.assertTrue({"declining_chart"} & objs_b and not {"declining_chart"} & objs_a)
        rep = uq.compare_storyboards(a, b)
        self.assertFalse(uq.is_repetitive(rep), rep)

    def test_same_story_is_flagged_repetitive(self):
        self.assertTrue(uq.is_repetitive(uq.compare_storyboards(board(HEALTH), board(HEALTH))))

    def test_story_names_become_objects(self):
        self.assertTrue(any(o["type"] == "label:Zephyr Foods" for s in board(FINANCE)["scenes"] for o in s["objects"]))

    def test_protagonist_is_not_in_every_shot_and_anchors_hook_and_end(self):
        sc = board(HEALTH)["scenes"]
        self.assertTrue(sc[0]["protagonist"] and sc[-1]["protagonist"])
        self.assertTrue(any(s["protagonist"] is None for s in sc))
        self.assertTrue(all(a["camera"]["shot"] != b["camera"]["shot"] for a, b in zip(sc, sc[1:])))

    def test_vertical_and_landscape_framing_differ(self):
        self.assertEqual(board(HEALTH, "short")["format"], "short")
        self.assertEqual(board(HEALTH, "long")["scenes"][0]["camera"]["format"], "long")

    def test_history_records_and_compares(self):
        p = Path(tempfile.mkdtemp()) / "h.json"
        uq.record(board(HEALTH), "v1", "health", p)
        h = uq.load_history(p)
        self.assertEqual(len(h["videos"]), 1)
        self.assertTrue(uq.check_against_history(board(HEALTH), h)[0]["repetitive"])
        self.assertFalse(uq.check_against_history(board(FINANCE), h)[0]["repetitive"])


class IdentityTests(unittest.TestCase):
    def test_lock_verifies(self):
        self.assertEqual(identity.verify_lock()["character_id"], "main_character")

    def test_tampering_detected(self):
        d = identity.load()
        d["identity"]["clothing"]["top_color"] = [1, 0, 0]
        p = Path(tempfile.mkdtemp()) / "p.json"
        p.write_text(json.dumps(d))
        with self.assertRaises(identity.IdentityError):
            identity.verify_lock(p)

    def test_scene_cannot_redefine_protagonist(self):
        with self.assertRaises(identity.IdentityError):
            identity.validate_scene_character({"character_id": "main_character", "hair_color": [1, 0, 0]})
        with self.assertRaises(identity.IdentityError):
            identity.validate_scene_character({"character_id": "someone_else"})
        self.assertTrue(identity.validate_scene_character({"character_id": "main_character", "pose": "point", "expression": "serious"}))


if __name__ == "__main__":
    unittest.main()
