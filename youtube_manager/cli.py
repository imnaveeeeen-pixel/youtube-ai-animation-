"""python -m youtube_manager.cli <channels|videos|report|schedule>"""
import argparse
from datetime import date

from config.settings import ROOT, load_settings
from .channel_manager import Manager
from .database import Database


def main(argv=None):
    ap = argparse.ArgumentParser(prog="youtube_manager")
    ap.add_argument("command", choices=["channels", "videos", "report", "schedule"])
    a = ap.parse_args(argv)
    s = load_settings()
    db = Database(s.database_path)
    m = Manager(db)
    m.load_channels_yaml(ROOT / "config" / "channels.yaml")
    if a.command == "channels":
        for c in m.channels():
            print(f"{c['channel_id']:8} {c['name']:14} {c['niche']} [{c['timezone']}]")
    elif a.command == "videos":
        for v in m.videos():
            print(f"#{v['id']} {v['format']:5} {v['status']:10} {v['title']}")
    elif a.command == "schedule":
        for c in m.channels():
            print(f"{c['channel_id']}: {m.plan_week(c['channel_id'], date.today())} new slots planned")
        for r in m.db.all("SELECT scheduled_at,status FROM publishing_schedule ORDER BY scheduled_at LIMIT 20"):
            print(r["scheduled_at"], r["status"])
    else:
        n = db.one("SELECT COUNT(*) n FROM videos")["n"]
        by = db.all("SELECT status, COUNT(*) n FROM videos GROUP BY status")
        print(f"{n} videos;", ", ".join(f"{r['status']}={r['n']}" for r in by) or "none yet")
        print("publishing", "ENABLED" if s.publish_enabled else "disabled", "| approval", "required" if s.approval_required else "not required")


if __name__ == "__main__":
    main()
