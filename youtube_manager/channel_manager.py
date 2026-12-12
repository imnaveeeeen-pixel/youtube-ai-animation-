"""Channels, videos, publishing schedule and jobs on top of Database."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import yaml

from .database import dumps

SECRET_HINTS = ("secret", "token", "password", "api_key", "apikey")


def validate_channel(cfg):
    for key in ("key", "name", "timezone"):
        if not cfg.get(key):
            raise ValueError(f"channel config is missing '{key}'")
    ZoneInfo(cfg["timezone"])  # raises on an unknown zone
    for k, v in cfg.items():  # credential_ref names a secret; it must never hold one
        if any(h in k.lower() for h in SECRET_HINTS) and k != "credential_ref":
            raise ValueError(f"'{k}' looks like a secret: keep it in the environment, not in channel configuration")
    return cfg


class Manager:
    def __init__(self, db):
        self.db = db

    # ---- channels
    def add_channel(self, cfg):
        validate_channel(cfg)
        existing = self.db.one("SELECT id FROM channels WHERE channel_id=?", (cfg["key"],))
        args = (cfg["name"], cfg.get("niche"), cfg.get("language", "en"), cfg["timezone"], dumps(cfg))
        if existing:
            self.db.execute("UPDATE channels SET name=?, niche=?, language=?, timezone=?, configuration_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", args + (existing["id"],))
            return existing["id"]
        return self.db.execute("INSERT INTO channels(name,niche,language,timezone,configuration_json,channel_id) VALUES (?,?,?,?,?,?)", args + (cfg["key"],))

    def load_channels_yaml(self, path):
        with open(path) as f:
            data = yaml.safe_load(f)
        return [self.add_channel(c) for c in data["channels"]]

    def channels(self):
        return self.db.all("SELECT * FROM channels ORDER BY id")

    # ---- videos
    def add_video(self, channel_key, title, fmt, script=None, **paths):
        ch = self.db.one("SELECT id FROM channels WHERE channel_id=?", (channel_key,))
        if not ch:
            raise KeyError(f"unknown channel {channel_key}")
        return self.db.execute("INSERT INTO videos(channel_id,title,script,format,video_path,thumbnail_path,subtitle_path) VALUES (?,?,?,?,?,?,?)",
                               (ch["id"], title, script, fmt, paths.get("video_path"), paths.get("thumbnail_path"), paths.get("subtitle_path")))

    def set_status(self, video_id, status):
        self.db.execute("UPDATE videos SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, video_id))

    def videos(self, channel_key=None):
        if channel_key:
            return self.db.all("SELECT v.* FROM videos v JOIN channels c ON c.id=v.channel_id WHERE c.channel_id=? ORDER BY v.id", (channel_key,))
        return self.db.all("SELECT * FROM videos ORDER BY id")

    # ---- approval gate: nothing is published without a passing quality report and (when required) a human approval
    def approve(self, video_id):
        v = self.db.one("SELECT status FROM videos WHERE id=?", (video_id,))
        if not v or v["status"] != "validated":
            raise ValueError("only a validated video can be approved")
        self.set_status(video_id, "approved")

    def can_publish(self, video_id, settings):
        q = self.db.one("SELECT status FROM quality_reports WHERE video_id=? ORDER BY id DESC LIMIT 1", (video_id,))
        v = self.db.one("SELECT status FROM videos WHERE id=?", (video_id,))
        if not settings.publish_enabled:
            return False, "PUBLISH_ENABLED is false"
        if not q or q["status"] == "FAIL":
            return False, "no passing quality report"
        if settings.approval_required and (not v or v["status"] != "approved"):
            return False, "human approval required"
        return True, "ok"

    # ---- schedule
    def plan_week(self, channel_key, start_date):
        """Expand the channel's schedule for 7 days from start_date into UTC slots. Duplicate slots are ignored."""
        row = self.db.one("SELECT * FROM channels WHERE channel_id=?", (channel_key,))
        import json
        cfg = json.loads(row["configuration_json"])
        tz = ZoneInfo(row["timezone"])
        made = 0
        for i in range(7):
            day = start_date + timedelta(days=i)
            for slot in cfg.get("schedule", []):
                if day.weekday() in slot["days"]:
                    h, m = map(int, slot["time"].split(":"))
                    when = datetime(day.year, day.month, day.day, h, m, tzinfo=tz).astimezone(timezone.utc).isoformat()
                    if not self.db.one("SELECT 1 FROM publishing_schedule WHERE channel_id=? AND scheduled_at=?", (row["id"], when)):
                        self.db.execute("INSERT INTO publishing_schedule(channel_id,scheduled_at) VALUES (?,?)", (row["id"], when))
                        made += 1
        return made

    def missed_slots(self, now=None):
        now = (now or datetime.now(timezone.utc)).isoformat()
        return self.db.all("SELECT * FROM publishing_schedule WHERE status='planned' AND scheduled_at < ? ORDER BY scheduled_at", (now,))

    # ---- jobs: idempotent by key, retried with exponential backoff
    def enqueue(self, job_type, key, video_id=None):
        ex = self.db.one("SELECT id FROM jobs WHERE idempotency_key=?", (key,))
        return ex["id"] if ex else self.db.execute("INSERT INTO jobs(video_id,job_type,idempotency_key) VALUES (?,?,?)", (video_id, job_type, key))

    def fail_job(self, job_id, error, max_attempts=5, base=60):
        j = self.db.one("SELECT attempts FROM jobs WHERE id=?", (job_id,))
        attempts = j["attempts"] + 1
        if attempts >= max_attempts:
            self.db.execute("UPDATE jobs SET status='failed', attempts=?, error_message=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (attempts, error[:500], job_id))
        else:
            nxt = (datetime.now(timezone.utc) + timedelta(seconds=base * 2 ** attempts)).isoformat()
            self.db.execute("UPDATE jobs SET status='retry', attempts=?, next_retry_at=?, error_message=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (attempts, nxt, error[:500], job_id))
