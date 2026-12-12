"""One permanent protagonist. The identity block is hashed and locked: a scene may change pose, expression, position and camera, never the face, hair, clothing or proportions."""
import hashlib
import json
from pathlib import Path

PATH = Path(__file__).with_name("protagonist.json")


class IdentityError(ValueError):
    pass


def compute_hash(identity):
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def load(path=PATH):
    return json.loads(Path(path).read_text())


def lock(path=PATH):
    d = load(path)
    d["identity_hash"] = compute_hash(d["identity"])
    d["locked"] = True
    Path(path).write_text(json.dumps(d, indent=2))
    return d["identity_hash"]


def verify_lock(path=PATH):
    d = load(path)
    if not d.get("locked") or d.get("identity_hash") != compute_hash(d["identity"]):
        raise IdentityError("protagonist identity does not match its locked hash; refusing to render")
    return d


def validate_scene_character(spec_char, protagonist=None):
    """Reject a scene that tries to redefine the protagonist."""
    p = protagonist or verify_lock()
    if spec_char.get("character_id") != p["character_id"]:
        raise IdentityError(f"unknown protagonist id {spec_char.get('character_id')!r}")
    banned = set(spec_char) - set(p["allowed_per_scene"]) - {"character_id"}
    if banned:
        raise IdentityError(f"scene may not change locked identity fields: {sorted(banned)}")
    return True


if __name__ == "__main__":
    print(lock())
