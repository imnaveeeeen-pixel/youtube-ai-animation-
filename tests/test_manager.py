import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from config.settings import ROOT, Settings, redact
from youtube_manager.channel_manager import Manager, validate_channel
from youtube_manager.database import Database


def mem():
    db = Database(":memory:")
    m = Manager(db)
    m.load_channels_yaml(ROOT / "config" / "channels.yaml")
    return db, m


def settings(publish=False, approval=True):
    return Settings(Path("db"), Path("out"), "INFO", publish, approval, "private")


class DatabaseTests(unittest.TestCase):
    def test_migrations_idempotent_and_tables(self):
        db = Database(":memory:")
        db.migrate()
        names = {r["name"] for r in db.all("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ("channels", "videos", "scenes", "characters", "jobs", "publishing_schedule", "analytics_snapshots", "quality_reports"):
            self.assertIn(t, names)

    def test_foreign_keys_enforced(self):
        db = Database(":memory:")
        with self.assertRaises(Exception):
            db.execute("INSERT INTO videos(channel_id,title,format) VALUES (999,'x','short')")

    def test_transaction_rolls_back(self):
        db = Database(":memory:")
        with self.assertRaises(RuntimeError):
            with db.tx() as c:
                c.execute("INSERT INTO characters(character_key,display_name,configuration_json) VALUES ('a','A','{}')")
                raise RuntimeError
        self.assertIsNone(db.one("SELECT 1 FROM characters"))


class ManagerTests(unittest.TestCase):
    def test_channels_loaded_and_updated_not_duplicated(self):
        db, m = mem()
        m.load_channels_yaml(ROOT / "config" / "channels.yaml")
        self.assertEqual(len(m.channels()), 1)

    def test_secret_in_channel_config_rejected(self):
        with self.assertRaises(ValueError):
            validate_channel({"key": "x", "name": "X", "timezone": "UTC", "client_secret": "abc"})
        with self.assertRaises(Exception):
            validate_channel({"key": "x", "name": "X", "timezone": "Mars/Base"})

    def test_publish_gate(self):
        db, m = mem()
        vid = m.add_video("ai", "t", "short")
        self.assertFalse(m.can_publish(vid, settings(publish=False))[0])
        self.assertFalse(m.can_publish(vid, settings(publish=True))[0])  # no quality report
        db.execute("INSERT INTO quality_reports(video_id,status,report_json) VALUES (?,?,?)", (vid, "FAIL", "{}"))
        self.assertFalse(m.can_publish(vid, settings(publish=True, approval=False))[0])
        db.execute("INSERT INTO quality_reports(video_id,status,report_json) VALUES (?,?,?)", (vid, "PASS", "{}"))
        self.assertTrue(m.can_publish(vid, settings(publish=True, approval=False))[0])
        self.assertFalse(m.can_publish(vid, settings(publish=True, approval=True))[0])
        m.set_status(vid, "validated")
        m.approve(vid)
        self.assertTrue(m.can_publish(vid, settings(publish=True, approval=True))[0])

    def test_approve_requires_validation(self):
        db, m = mem()
        with self.assertRaises(ValueError):
            m.approve(m.add_video("ai", "t", "short"))

    def test_schedule_is_timezone_aware_and_deduplicated(self):
        db, m = mem()
        monday = date(2026, 12, 14)
        first = m.plan_week("ai", monday)
        self.assertEqual(first, 14 + 3)  # 2 Shorts x 7 days + Mon, Wed, Fri long
        self.assertEqual(m.plan_week("ai", monday), 0)
        row = db.one("SELECT scheduled_at FROM publishing_schedule ORDER BY scheduled_at LIMIT 1")
        self.assertEqual(datetime.fromisoformat(row["scheduled_at"]).hour, 14)  # 9:00 New York in December = 14:00 UTC

    def test_missed_slot_detection(self):
        db, m = mem()
        m.plan_week("ai", date(2026, 12, 14))
        late = datetime(2026, 12, 15, tzinfo=timezone.utc)
        self.assertGreater(len(m.missed_slots(late)), 0)

    def test_jobs_idempotent_with_backoff(self):
        db, m = mem()
        j = m.enqueue("render", "k1")
        self.assertEqual(j, m.enqueue("render", "k1"))
        m.fail_job(j, "boom")
        r = db.one("SELECT * FROM jobs WHERE id=?", (j,))
        self.assertEqual((r["status"], r["attempts"]), ("retry", 1))
        for _ in range(5):
            m.fail_job(j, "boom")
        self.assertEqual(db.one("SELECT status FROM jobs WHERE id=?", (j,))["status"], "failed")


class SettingsTests(unittest.TestCase):
    def test_safe_path_blocks_escape(self):
        s = settings()
        s = Settings(s.database_path, Path(tempfile.mkdtemp()), "INFO", False, True, "private")
        s.safe_path("shorts", "a.mp4")
        with self.assertRaises(ValueError):
            s.safe_path("..", "etc", "passwd")

    def test_publish_defaults_are_safe(self):
        import os
        for k in ("PUBLISH_ENABLED", "APPROVAL_REQUIRED", "DEFAULT_PRIVACY"):
            os.environ.pop(k, None)
        from config.settings import load_settings
        s = load_settings()
        self.assertFalse(s.publish_enabled)
        self.assertTrue(s.approval_required)
        self.assertEqual(s.default_privacy, "private")

    def test_redact(self):
        import os
        os.environ["LLM_API_KEY"] = "supersecretvalue"
        self.assertNotIn("supersecretvalue", redact("key=supersecretvalue"))


if __name__ == "__main__":
    unittest.main()
