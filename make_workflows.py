"""Writes the GitHub workflow files for each channel from one template.

python make_workflows.py        (re)creates <track>-shorts.yml and <track>-long.yml for space, history, crime
Add a channel: add it to NICHES in pipeline.py and to TRACKS here, then run this and push.
"""
import re
from pathlib import Path

TRACKS = {  # track: (morning Short hour, evening Short hour, long hour, long weekdays 0=Mon, UTC offset in minutes)
    "space": (8, 16, 15, (1, 3, 5), -300),      # hours are in the audience's clock: New York
    "history": (10, 18, 16, (0, 2, 5), -300),
    "crime": (12, 20, 19, (2, 4, 6), -300),
    "india": (7, 20, 19, (0, 2, 5), 330),       # India
}
flows = Path(".github/workflows")
shorts = (flows / "ai-shorts.yml").read_text()
longs = (flows / "ai-long.yml").read_text()


def cron(hour, minute, days="*"):
    return f'"{minute} {hour % 24} * * {days}"'


def at(hour, early_minutes, offset):
    """UTC (hour, minute, day shift) of a run that starts early_minutes before the local publish hour."""
    total = hour * 60 - early_minutes - offset
    return (total // 60) % 24, total % 60, total // 1440


for track, (am, pm, long_hour, days, offset) in TRACKS.items():
    for kind, base in (("shorts", shorts), ("long", longs)):
        if kind == "shorts":  # start about 2.5 hours before the publish time; a backup 90 minutes later
            runs = [(at(am, 150, offset), "morning Short"), (at(am, 60, offset), "backup"),
                    (at(pm, 150, offset), "evening Short"), (at(pm, 60, offset), "backup")]
        else:
            runs = [(at(long_hour, 180, offset), "roundup"), (at(long_hour, 90, offset), "backup")]
        lines = []
        for (h, mi, shift), why in runs:
            dow = "*" if kind == "shorts" else ",".join(str((d + 1 + shift) % 7) for d in days)
            lines.append(f'    - cron: "{mi} {h} * * {dow}"   # {why}')
        text = re.sub(r"(  schedule:\n)(?:    - cron:.*\n)+", lambda m: m.group(1) + "\n".join(lines) + "\n", base)
        text = text.replace("name: ai-" + kind, f"name: {track}-{kind}")
        text = text.replace("concurrency: ai-channel", f"concurrency: {track}-channel")
        text = text.replace("TRACK: ai", f"TRACK: {track}").replace("YT_REFRESH_TOKEN_AI", f"YT_REFRESH_TOKEN_{track.upper()}")
        text = text.replace("GEMINI_API_KEY_AI ||", f"GEMINI_API_KEY_{track.upper()} ||")  # each channel has its own Gemini key (falls back to the shared one)
        text = text.replace("history_ai.json", f"history_{track}.json")
        if track == "india":  # Telugu captions need a Telugu font
            text = text.replace("fonts-dejavu-core", "fonts-dejavu-core fonts-noto-core")
        text = re.sub(r"          (META_PAGE_TOKEN|FB_PAGE_ID|IG_USER_ID):.*\n", "", text)
        (flows / f"{track}-{kind}.yml").write_text(text)
        print("wrote", f"{track}-{kind}.yml")
