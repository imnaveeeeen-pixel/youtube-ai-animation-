"""The one narrator. The identity file is the single source of truth; nothing in the pipeline may pick a voice any other way."""
import hashlib
import json
from pathlib import Path

PATH = Path(__file__).with_name("voice_identity.json")
FIELDS = ("voice_id", "language", "provider", "settings", "accent")


class VoiceError(RuntimeError):
    pass


def load(path=PATH):
    v = json.loads(Path(path).read_text())
    if v.get("gender_presentation") != "male" or v.get("language") != "en-US":
        raise VoiceError("narrator must be a US English male voice")
    if not v.get("voice_id") or v.get("status") not in ("approved", "approved_interim"):
        raise VoiceError("no approved voice_id configured: test samples and approve one before production")
    return v


def fingerprint(v):
    return hashlib.sha256(json.dumps({k: v[k] for k in FIELDS}, sort_keys=True).encode()).hexdigest()[:16]
