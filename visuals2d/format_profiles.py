"""Strict output profiles for the channel's two YouTube formats."""
from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("video_formats.json")


class FormatError(ValueError):
    pass


def load_profiles(path: str | Path = CONFIG_PATH) -> dict:
    with Path(path).open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    if config.get("schema_version") != 1:
        raise FormatError("Unsupported video format schema")
    return config


def get_profile(format_name: str, profiles: dict | None = None) -> dict:
    profiles = profiles or load_profiles()
    if format_name not in ("shorts", "longform"):
        raise FormatError("format_name must be 'shorts' or 'longform'")
    return profiles[format_name]


def validate_timeline(format_name: str, shots: list[dict], profiles: dict | None = None) -> float:
    """Validate shot durations, count and output duration. Returns total duration."""
    profile = get_profile(format_name, profiles)
    if not isinstance(shots, list) or not shots:
        raise FormatError("At least one shot is required")
    limits = profile["shot_duration_seconds"]
    total = 0.0
    for index, shot in enumerate(shots, start=1):
        duration = shot.get("duration_seconds")
        if not isinstance(duration, (int, float)) or isinstance(duration, bool):
            raise FormatError(f"Shot {index} has no numeric duration_seconds")
        if not limits["min"] <= duration <= limits["max"]:
            raise FormatError(
                f"Shot {index} duration {duration}s is outside "
                f"{limits['min']}–{limits['max']}s"
            )
        total += float(duration)

    count_limits = profile["target_shot_count"]
    if not count_limits["min"] <= len(shots) <= count_limits["max"]:
        raise FormatError(
            f"{format_name} requires {count_limits['min']}–{count_limits['max']} shots; "
            f"received {len(shots)}"
        )

    if format_name == "shorts":
        if total >= profile["max_duration_seconds"]:
            raise FormatError(
                f"Shorts must be shorter than {profile['max_duration_seconds']} seconds; "
                f"timeline is {total:.2f}s"
            )
    else:
        target = profile["target_duration_seconds"]
        tolerance = profile["duration_tolerance_seconds"]
        if abs(total - target) > tolerance:
            raise FormatError(
                f"Long-form target is {target}s ±{tolerance}s; timeline is {total:.2f}s"
            )
    return total


def validate_narration_length(format_name: str, word_count: int, profiles: dict | None = None) -> None:
    profile = get_profile(format_name, profiles)
    limits = profile["target_narration_words"]
    if not limits["min"] <= word_count <= limits["max"]:
        raise FormatError(
            f"{format_name} narration should contain {limits['min']}–{limits['max']} words; "
            f"received {word_count}"
        )
