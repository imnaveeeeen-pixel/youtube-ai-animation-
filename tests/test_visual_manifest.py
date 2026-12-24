import unittest

from visuals2d.manifest import ManifestError, validate_manifest


def valid_manifest():
    return {
        "schema_version": 1,
        "shots": [{
            "shot_id": "shot_001",
            "narration": "A test line.",
            "purpose": "hook",
            "visual_description": "A detailed illustrated scene.",
            "composition": {"framing": "wide"},
            "camera": {"move": "push_in"},
            "duration_seconds": 4.0,
            "layers": [{"type": "background", "asset": "background.png"}],
            "host": {
                "character_id": "channel_host",
                "reference_asset": "host/model_sheet.png",
                "expression": "curious",
                "action": "look_left"
            },
            "asset_provenance": [{"asset_id": "background", "source": "original artwork"}]
        }]
    }


class ManifestValidationTests(unittest.TestCase):
    def test_accepts_valid_manifest(self):
        validate_manifest(valid_manifest())

    def test_rejects_host_identity_drift(self):
        data = valid_manifest()
        second = dict(data["shots"][0])
        second["shot_id"] = "shot_002"
        second["host"] = dict(second["host"], reference_asset="host/other_model.png")
        data["shots"].append(second)
        with self.assertRaisesRegex(ManifestError, "host reference_asset changed"):
            validate_manifest(data)

    def test_rejects_icon_only_scene_without_background_layer(self):
        data = valid_manifest()
        data["shots"][0]["layers"] = [{"type": "foreground", "asset": "icon.png"}]
        with self.assertRaisesRegex(ManifestError, "needs a background layer"):
            validate_manifest(data)

    def test_rejects_invalid_duration(self):
        data = valid_manifest()
        data["shots"][0]["duration_seconds"] = 90
        with self.assertRaisesRegex(ManifestError, "duration_seconds"):
            validate_manifest(data)


if __name__ == "__main__":
    unittest.main()
