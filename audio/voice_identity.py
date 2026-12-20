"""The one narrator. The identity file is the single source of truth; nothing in the pipeline may pick a voice any other way."""
import hashlib
import json
import os
from pathlib import Path

PATH = Path(__file__).with_name("voice_identity.json")
FIELDS = ("voice_id", "language", "provider", "settings", "accent")


class VoiceError(RuntimeError):
    pass


def path_for(track=None):
    """Each channel has its own locked narrator: audio/voice_identity_<track>.json if it exists, otherwise the US narrator."""
    track = track or os.getenv("TRACK") or "ai"
    own = Path(__file__).with_name(f"voice_identity_{track}.json")
    return own if own.exists() else PATH


def load(path=None):
    v = json.loads(Path(path or path_for()).read_text())
    if v.get("gender_presentation") != "male" or v.get("language") not in ("en-US", "en-IN"):
        raise VoiceError("narrator must be a male English voice (en-US or en-IN)")
    if not v.get("voice_id") or v.get("status") not in ("approved", "approved_interim"):
        raise VoiceError("no approved voice_id configured: test samples and approve one before production")
    return v


def fingerprint(v):
    return hashlib.sha256(json.dumps({k: v[k] for k in FIELDS}, sort_keys=True).encode()).hexdigest()[:16]
