"""Writes the GitHub workflow files for each channel from one template.

python make_workflows.py        (re)creates <track>-shorts.yml and <track>-long.yml for space, history, crime
Add a channel: add it to NICHES in pipeline.py and to TRACKS here, then run this and push.
"""
import re
from pathlib import Path

TRACKS = {  # track: (morning Short hour ET, evening Short hour ET, long hour ET, long weekdays 0=Mon)
    "space": (8, 16, 15, (1, 3, 5)),
    "history": (10, 18, 16, (0, 2, 5)),
    "crime": (12, 20, 19, (2, 4, 6)),
}
flows = Path(".github/workflows")
shorts = (flows / "ai-shorts.yml").read_text()
longs = (flows / "ai-long.yml").read_text()


def cron(hour, minute, days="*"):
    return f'"{minute} {hour % 24} * * {days}"'


for track, (am, pm, long_hour, days) in TRACKS.items():
    for kind, base in (("shorts", shorts), ("long", longs)):
        if kind == "shorts":  # run about 2.5 hours before the publish time (UTC = New York + 5)
            crons = [(am + 2, 17, "*", "morning Short"), (am + 4, 0, "*", "backup"),
                     (pm + 2, 17, "*", "evening Short"), (pm + 4, 0, "*", "backup")]
        else:
            dow = ",".join(str((d + 1) % 7) for d in days)
            crons = [(long_hour + 2, 0, dow, "roundup"), (long_hour + 3, 30, dow, "backup")]
        block = "\n".join(f"    - cron: {cron(h, m, d)}   # {why}" for h, m, d, why in crons)
        text = re.sub(r"(  schedule:\n)(?:    - cron:.*\n)+", lambda m: m.group(1) + block + "\n", base)
        text = text.replace("name: ai-" + kind, f"name: {track}-{kind}")
        text = text.replace("concurrency: ai-channel", f"concurrency: {track}-channel")
        text = text.replace("TRACK: ai", f"TRACK: {track}").replace("YT_REFRESH_TOKEN_AI", f"YT_REFRESH_TOKEN_{track.upper()}")
        text = text.replace("history_ai.json", f"history_{track}.json")
        text = re.sub(r"          (META_PAGE_TOKEN|FB_PAGE_ID|IG_USER_ID):.*\n", "", text)
        (flows / f"{track}-{kind}.yml").write_text(text)
        print("wrote", f"{track}-{kind}.yml")
