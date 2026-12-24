"""Validation for the story-directed 2D visual pipeline.

This module deliberately validates editorial/continuity requirements before a
renderer starts. It does not generate artwork or pretend a valid manifest is
proof of visual quality.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REQUIRED_SHOT_FIELDS = {
    "shot_id", "narration", "purpose", "visual_description",
    "composition", "camera", "layers", "duration_seconds",
}
ALLOWED_PURPOSES = {
    "hook", "reveal", "explanation", "contrast", "consequence",
    "transition", "reaction", "recap",
}
ALLOWED_FRAMINGS = {"extreme_wide", "wide", "medium", "close_up", "extreme_close_up", "insert"}
ALLOWED_MOVES = {"static", "push_in", "pull_out", "pan_left", "pan_right", "track", "parallax"}
HOST_EXPRESSIONS = {
    "neutral", "curious", "skeptical", "surprised", "worried",
    "excited", "serious", "empathetic",
}


class ManifestError(ValueError):
    """Raised when a shot manifest violates the production contract."""


def load_manifest(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    validate_manifest(data)
    return data


def validate_manifest(data: dict[str, Any]) -> None:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ManifestError("manifest must be an object with schema_version=1")
    shots = data.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ManifestError("manifest.shots must be a non-empty list")

    seen_ids: set[str] = set()
    host_asset_ids: set[str] = set()
    for index, shot in enumerate(shots, start=1):
        prefix = f"shots[{index}]"
        if not isinstance(shot, dict):
            raise ManifestError(f"{prefix} must be an object")
        missing = REQUIRED_SHOT_FIELDS - shot.keys()
        if missing:
            raise ManifestError(f"{prefix} missing fields: {', '.join(sorted(missing))}")
        shot_id = str(shot["shot_id"]).strip()
        if not shot_id or shot_id in seen_ids:
            raise ManifestError(f"{prefix}.shot_id must be non-empty and unique")
        seen_ids.add(shot_id)
        if shot["purpose"] not in ALLOWED_PURPOSES:
            raise ManifestError(f"{prefix}.purpose is unsupported")
        if not str(shot["narration"]).strip() or not str(shot["visual_description"]).strip():
            raise ManifestError(f"{prefix} narration and visual_description cannot be empty")
        duration = shot["duration_seconds"]
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not 0.5 <= duration <= 20:
            raise ManifestError(f"{prefix}.duration_seconds must be between 0.5 and 20")
        composition = shot["composition"]
        camera = shot["camera"]
        layers = shot["layers"]
        if not isinstance(composition, dict) or composition.get("framing") not in ALLOWED_FRAMINGS:
            raise ManifestError(f"{prefix}.composition.framing is invalid")
        if not isinstance(camera, dict) or camera.get("move") not in ALLOWED_MOVES:
            raise ManifestError(f"{prefix}.camera.move is invalid")
        if not isinstance(layers, list) or not layers:
            raise ManifestError(f"{prefix}.layers must contain at least one layer")
        layer_types = [layer.get("type") for layer in layers if isinstance(layer, dict)]
        if "background" not in layer_types:
            raise ManifestError(f"{prefix} needs a background layer")
        if len(layer_types) != len(layers):
            raise ManifestError(f"{prefix}.layers entries must be objects")

        host = shot.get("host")
        if host is not None:
            if not isinstance(host, dict):
                raise ManifestError(f"{prefix}.host must be an object")
            if host.get("character_id") != "channel_host":
                raise ManifestError(f"{prefix} must use the canonical channel_host identity")
            if host.get("expression") not in HOST_EXPRESSIONS:
                raise ManifestError(f"{prefix}.host.expression is invalid")
            if not host.get("reference_asset"):
                raise ManifestError(f"{prefix}.host.reference_asset is required")
            if not host.get("action"):
                raise ManifestError(f"{prefix}.host.action is required")
            host_asset_ids.add(str(host["reference_asset"]))

        provenance = shot.get("asset_provenance", [])
        if not isinstance(provenance, list):
            raise ManifestError(f"{prefix}.asset_provenance must be a list")
        for asset in provenance:
            if not isinstance(asset, dict) or not asset.get("asset_id") or not asset.get("source"):
                raise ManifestError(f"{prefix}.asset_provenance entries need asset_id and source")

    # The host reference is deliberately stable across a project.
    if len(host_asset_ids) > 1:
        raise ManifestError("host reference_asset changed within one video; use the canonical host reference")


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Validate a story-directed 2D shot manifest")
    parser.add_argument("manifest", help="Path to a JSON shot manifest")
    args = parser.parse_args()
    try:
        data = load_manifest(args.manifest)
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        print(f"INVALID: {exc}")
        return 1
    print(f"VALID: {len(data['shots'])} shots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
