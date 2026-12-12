"""Character identities. Definitions are data (the same ones the renderer in scenes.py draws), so a character looks the same in every video."""
import scenes

ROLES = {"host": "presenter", "boss": "boss", "dev": "developer", "lead": "team lead", "exec": "executive", "doc": "researcher"}
EXPRESSIONS = {"flat": "neutral", "smile": "happy", "laugh": "excited", "frown": "sad", "angry": "angry", "worry": "worried", "shock": "surprised"}
POSES = ("stand", "explain", "point", "cheer", "cheeks", "chin", "shrug", "type")
GESTURES = {"explain": "explain", "point": "point", "cheer": "cheer", "shrug": "shrug", "cheeks": "react"}


class UnknownCharacter(KeyError):
    pass


def _require(cid):
    if cid != "robot" and cid not in scenes.CAST:
        raise UnknownCharacter(f"unknown character id '{cid}'. Known: {', '.join(list_characters())}")


def list_characters():
    return sorted(scenes.CAST) + ["robot"]


def get_character(cid):
    _require(cid)
    if cid == "robot":
        return {"id": "robot", "display_name": "Robot", "role": "assistant robot", "glow": (80, 230, 255)}
    c = dict(scenes.CAST[cid])
    return {"id": cid, "display_name": cid.title(), "role": ROLES[cid], **c}


def get_character_asset(cid, expression="flat", pose="stand"):
    """Render a portrait (PIL image) of the character."""
    _require(cid)
    pen = scenes.Pen(300, 450, 450)
    if cid == "robot":
        scenes.robot(pen, 150, 430, scale=1.0)
    else:
        scenes.person(pen, 150, 430, cid, pose=get_pose(cid, pose), face=get_expression(cid, expression), scale=1.0)
    return pen.img.resize((300, 450))


def get_expression(cid, expression):
    _require(cid)
    if expression not in EXPRESSIONS.values() and expression not in EXPRESSIONS:
        raise ValueError(f"unknown expression '{expression}'")
    return next((k for k, v in EXPRESSIONS.items() if expression in (k, v)))


def get_pose(cid, pose):
    _require(cid)
    if pose not in POSES:
        raise ValueError(f"unknown pose '{pose}'")
    return pose


def get_gesture(cid, gesture):
    _require(cid)
    if gesture not in GESTURES:
        raise ValueError(f"unknown gesture '{gesture}'")
    return GESTURES[gesture]


def validate_character(cid):
    c = get_character(cid)
    problems = []
    if cid != "robot":
        for k in ("hair", "hair_c", "skin", "outfit"):
            if k not in c:
                problems.append(f"missing {k}")
    return problems
