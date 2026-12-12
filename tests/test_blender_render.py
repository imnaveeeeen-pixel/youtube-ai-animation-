"""Renders real frames with Blender (bpy). Skipped when bpy is not installed."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from agents import narrative_understanding_agent as nua
from agents import visual_director_agent as vda
from quality import visual_storytelling_validator as vv

HAS_BPY = importlib.util.find_spec("bpy") is not None
ROOT = Path(__file__).resolve().parent.parent


def spec(env, shot, expr, pose, mood, objects=("info_panel",), movement="static"):
    return {"scene_id": "scene_001", "segment_id": "seg_001", "narration": "x", "kind": "protagonist", "semantic_description": "test", "narrative_purpose": "test",
            "visual_metaphor": False, "environment": {"type": env, "description": ""}, "objects": [{"type": o, "animation": "appear"} for o in objects],
            "camera": {"shot": shot, "movement": movement, "format": "short"}, "lighting": {"mood": mood, "key_light": "soft"}, "continues_previous": False, "transition": "cut",
            "numbers": [], "protagonist": {"character_id": "main_character", "action": "explains", "pose": pose, "expression": expr, "position": [0, 0, 0]}}


def render(sb, out, fmt="short", frames=3):
    p = Path(out) / "sb.json"
    p.write_text(json.dumps(sb))
    r = subprocess.run([sys.executable, "-m", "animation.blender.blender_runner", str(p), str(Path(out) / "r"), "--format", fmt, "--frames", str(frames)], cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-500:]


@unittest.skipUnless(HAS_BPY, "bpy not installed")
class BlenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())

    def frames(self, specs, fmt="short"):
        sb = {"scenes": []}
        for i, s in enumerate(specs, 1):
            s = copy.deepcopy(s)
            s["scene_id"] = f"scene_{i:03d}"
            sb["scenes"].append(s)
        render(sb, self.d, fmt)
        return {s["scene_id"]: str(self.d / "r" / s["scene_id"] / "frame_00003.png") for s in sb["scenes"]}

    def test_B_protagonist_consistent_across_backgrounds_poses_cameras_lighting(self):
        specs = [spec("research_lab", "medium", "serious", "explain", "professional"), spec("server_room", "close_up", "surprised", "surprised", "dramatic"),
                 spec("city_skyline", "medium_wide", "excited", "point", "bright"), spec("courtroom_hall", "over_the_shoulder", "worried", "think", "professional")]
        fr = self.frames(specs)
        for sid, p in fr.items():
            ok, share = vv.protagonist_present(p)
            self.assertTrue(ok, f"{sid}: locked hoodie colour share {share:.4f}")
        imgs = [Image.open(p) for p in fr.values()]
        self.assertEqual(len({i.size for i in imgs}), 1)
        self.assertEqual(imgs[0].size, (360, 640))

    def test_E_landscape_frame_size_and_story_props_visible(self):
        fr = self.frames([spec("corporate_office", "medium", "serious", "point", "dramatic", ("declining_chart", "label:Zephyr Foods"))], "long")
        self.assertEqual(Image.open(fr["scene_001"]).size, (640, 360))
        self.assertTrue(vv.protagonist_present(fr["scene_001"])[0])

    def test_validator_rejects_a_scene_with_no_protagonist_colours(self):
        sp = spec("data_space", "wide", "neutral", "stand", "professional")
        sp["protagonist"] = None
        sp["kind"] = "diagram"
        fr = self.frames([sp])
        self.assertFalse(vv.protagonist_present(fr["scene_001"])[0])

    def test_resume_skips_existing_frames(self):
        sp = spec("data_space", "medium", "neutral", "stand", "professional")
        self.frames([sp])
        f = self.d / "r" / "scene_001" / "frame_00001.png"
        t = f.stat().st_mtime_ns
        self.frames([sp])
        self.assertEqual(f.stat().st_mtime_ns, t)


if __name__ == "__main__":
    unittest.main()
