"""Poses, expressions and mouth shapes for the protagonist rig. Pure keyframing of joint rotations; identity is never touched."""
import math

R = math.radians
POSES = {  # joint: (x, y, z) rotation in degrees
    "stand": {"shoulder_l": (0, 0, 8), "shoulder_r": (0, 0, -8), "elbow_l": (-10, 0, 0), "elbow_r": (-10, 0, 0)},
    "explain": {"shoulder_r": (-40, 0, -35), "elbow_r": (-70, 0, 0), "shoulder_l": (0, 0, 10), "elbow_l": (-20, 0, 0), "head": (0, 0, -8)},
    "point": {"shoulder_r": (-85, 0, -40), "elbow_r": (-5, 0, 0), "shoulder_l": (0, 0, 10), "head": (0, 0, -15), "spine": (0, 0, -8)},
    "think": {"shoulder_r": (-60, 0, -10), "elbow_r": (-120, 0, 0), "shoulder_l": (0, 0, 10), "head": (8, 0, 12)},
    "surprised": {"shoulder_l": (-30, 0, 55), "shoulder_r": (-30, 0, -55), "elbow_l": (-40, 0, 0), "elbow_r": (-40, 0, 0), "head": (-8, 0, 0), "spine": (-4, 0, 0)},
    "sit": {"hip_l": (-85, 0, 0), "hip_r": (-85, 0, 0), "knee_l": (85, 0, 0), "knee_r": (85, 0, 0), "shoulder_l": (-25, 0, 8), "shoulder_r": (-25, 0, -8)},
}
BROWS = {"neutral": (0, 0), "serious": (-14, 14), "worried": (14, -14), "excited": (10, -10), "curious": (0, 12), "surprised": (18, -18)}  # (left, right) z tilt, degrees
BROW_LIFT = {"neutral": 0, "serious": -0.01, "worried": 0.008, "excited": 0.02, "curious": 0.012, "surprised": 0.03}
VISEMES = {  # mouth scale (x, z) and whether teeth show
    "closed": (1.0, 0.25, False), "neutral": (1.0, 0.7, False), "open": (0.8, 3.0, False), "wide": (1.5, 1.6, True), "rounded": (0.55, 2.2, False), "teeth": (1.2, 1.0, True)}
EXPR_MOUTH = {"excited": "wide", "surprised": "open", "worried": "neutral", "serious": "closed"}


def _rot(joint, rx, ry, rz, frame):
    joint.rotation_euler = (R(rx), R(ry), R(rz))
    joint.keyframe_insert("rotation_euler", frame=frame)


def apply_pose(rig, pose, frame=1, expression="neutral", viseme=None, look=0.0):
    base = POSES.get(pose, POSES["stand"])
    for name, j in rig.items():
        if name in ("mouth", "teeth", "brow_l", "brow_r") or not hasattr(j, "rotation_euler") or j.type != "EMPTY":
            continue
        _rot(j, *base.get(name, (0, 0, 0)), frame) if name != "head" else _rot(j, base.get("head", (0, 0, 0))[0], 0, base.get("head", (0, 0, 0))[2] + look, frame)
    for side, tilt in zip("lr", BROWS.get(expression, BROWS["neutral"])):
        b = rig[f"brow_{side}"]
        b.rotation_euler = (0, 0, R(tilt))
        b.location.z = b.location.z if frame > 1 else b.location.z
        b.keyframe_insert("rotation_euler", frame=frame)
    set_viseme(rig, viseme or EXPR_MOUTH.get(expression, "neutral"), frame)


def set_viseme(rig, viseme, frame):
    sx, sz, teeth = VISEMES.get(viseme, VISEMES["neutral"])
    base = rig["mouth"].get("base_scale") or tuple(rig["mouth"].scale)
    rig["mouth"]["base_scale"] = base
    rig["mouth"].scale = (base[0] * sx, base[1], base[2] * sz)
    rig["mouth"].keyframe_insert("scale", frame=frame)
    tb = rig["teeth"].get("base_scale") or tuple(rig["teeth"].scale)
    rig["teeth"]["base_scale"] = tb
    rig["teeth"].scale = (tb[0], tb[1], tb[2] * (30 if teeth else 0.01))
    rig["teeth"].keyframe_insert("scale", frame=frame)


def breathe(rig, frames, fps=24):
    sp = rig["spine"]
    for f, s in ((1, 1.0), (max(frames // 2, 2), 1.018), (max(frames, 3), 1.0)):
        sp.scale = (1, 1, s)
        sp.keyframe_insert("scale", frame=f)


def animate_pose_change(rig, from_pose, to_pose, frames, expression="neutral"):
    """Ease between two poses at the start of a scene so gestures start from rest rather than popping."""
    apply_pose(rig, from_pose, 1, "neutral")
    apply_pose(rig, to_pose, min(10, frames), expression)
