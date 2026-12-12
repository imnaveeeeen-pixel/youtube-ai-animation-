"""SQLite access layer. All SQL lives here so another database can replace it later. Parameterised queries, foreign keys, transactions, migrations."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = [
    ("001_initial", """
    CREATE TABLE channels(id INTEGER PRIMARY KEY, channel_id TEXT UNIQUE NOT NULL, name TEXT NOT NULL, niche TEXT, language TEXT DEFAULT 'en',
        timezone TEXT DEFAULT 'UTC', configuration_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE videos(id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE, title TEXT NOT NULL, script TEXT,
        format TEXT NOT NULL CHECK(format IN ('short','long')), duration REAL, status TEXT NOT NULL DEFAULT 'draft', video_path TEXT, thumbnail_path TEXT,
        subtitle_path TEXT, youtube_video_id TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE scenes(id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE, scene_number INTEGER NOT NULL,
        start_time REAL NOT NULL, end_time REAL NOT NULL, location TEXT, character_ids TEXT, scene_json TEXT, UNIQUE(video_id, scene_number));
    CREATE TABLE characters(id INTEGER PRIMARY KEY, character_key TEXT UNIQUE NOT NULL, display_name TEXT NOT NULL, configuration_json TEXT NOT NULL);
    CREATE TABLE jobs(id INTEGER PRIMARY KEY, video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE, job_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
        attempts INTEGER NOT NULL DEFAULT 0, next_retry_at TEXT, error_message TEXT, idempotency_key TEXT UNIQUE,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE publishing_schedule(id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
        video_id INTEGER REFERENCES videos(id) ON DELETE SET NULL, scheduled_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(channel_id, scheduled_at));
    CREATE TABLE analytics_snapshots(id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
        video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE, collected_at TEXT NOT NULL, metrics_json TEXT NOT NULL);
    CREATE TABLE quality_reports(id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE, status TEXT NOT NULL,
        report_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX idx_videos_channel ON videos(channel_id, status);
    CREATE INDEX idx_scenes_video ON scenes(video_id);
    CREATE INDEX idx_jobs_status ON jobs(status, next_retry_at);
    CREATE INDEX idx_sched_time ON publishing_schedule(scheduled_at, status);
    CREATE INDEX idx_snap_video ON analytics_snapshots(video_id, collected_at);
    CREATE INDEX idx_quality_video ON quality_reports(video_id);
    """),
]


class Database:
    def __init__(self, path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.migrate()

    def migrate(self):
        self.conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(name TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        done = {r["name"] for r in self.conn.execute("SELECT name FROM schema_migrations")}
        for name, sql in MIGRATIONS:
            if name in done:
                continue
            with self.tx():
                for stmt in filter(None, (s.strip() for s in sql.split(";"))):
                    self.conn.execute(stmt)
                self.conn.execute("INSERT INTO schema_migrations(name) VALUES (?)", (name,))

    @contextmanager
    def tx(self):
        try:
            self.conn.execute("BEGIN")
            yield self.conn
            self.conn.execute("COMMIT")
        except BaseException:
            self.conn.execute("ROLLBACK")
            raise

    def one(self, sql, args=()):
        return self.conn.execute(sql, args).fetchone()

    def all(self, sql, args=()):
        return self.conn.execute(sql, args).fetchall()

    def execute(self, sql, args=()):
        with self.tx() as c:
            return c.execute(sql, args).lastrowid

    def close(self):
        self.conn.close()


def dumps(obj):
    return json.dumps(obj, sort_keys=True)
