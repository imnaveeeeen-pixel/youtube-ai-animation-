"""Shared configuration, read from environment variables (and an optional .env file). Secrets are never defaulted or logged."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path=ROOT / ".env"):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _flag(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


SECRET_NAMES = ("YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN", "LLM_API_KEY", "YT_API_KEY")


@dataclass(frozen=True)
class Settings:
    database_path: Path
    output_dir: Path
    log_level: str
    publish_enabled: bool
    approval_required: bool
    default_privacy: str

    def safe_path(self, *parts):
        """Resolve a path inside the output directory; refuse anything that escapes it."""
        base = self.output_dir.resolve()
        target = base.joinpath(*parts).resolve()
        if base != target and base not in target.parents:
            raise ValueError(f"path escapes the output directory: {target}")
        return target


def load_settings():
    _load_dotenv()
    return Settings(
        database_path=ROOT / os.getenv("DATABASE_PATH", "state/database/app.db"),
        output_dir=ROOT / os.getenv("OUTPUT_DIR", "out"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        publish_enabled=_flag("PUBLISH_ENABLED", False),
        approval_required=_flag("APPROVAL_REQUIRED", True),
        default_privacy=os.getenv("DEFAULT_PRIVACY", "private"),
    )


def redact(text):
    """Remove the values of known secrets from a string before it is logged."""
    for name in SECRET_NAMES:
        v = os.getenv(name)
        if v and len(v) > 6:
            text = text.replace(v, "***")
    return text
