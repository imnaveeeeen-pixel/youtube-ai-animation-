"""Shots from the storyboard. Vertical frames get tighter, taller framing instead of a crop of the horizontal one."""
import math

import bpy

SHOTS = {  # shot: (distance, height, look-at height, lens mm)
    "establishing": (11.0, 2.4, 1.4, 28), "wide": (9.0, 1.9, 1.3, 30), "medium_wide": (7.0, 1.6, 1.2, 35), "medium": (5.0, 1.45, 1.35, 40),
    "close_up": (2.9, 1.65, 1.65, 50), "over_the_shoulder": (3.6, 1.8, 1.5, 38), "object_focus": (5.5, 1.5, 1.4, 45), "pov": (1.0, 1.7, 1.5, 24),
}


def place(camera_spec, fmt="short", target=(0, 0, 0)):
    dist, h, look, lens = SHOTS.get(camera_spec.get("shot", "medium"), SHOTS["medium"])
    if fmt == "short":  # portrait view is narrow and tall: stand back a little and look slightly higher
        dist *= 1.05
        look += 0.15
    else:  # landscape has less vertical room than the lens table assumes
        dist *= 1.3
    x = 0.9 if camera_spec.get("shot") == "over_the_shoulder" else 0.0
    bpy.ops.object.camera_add(location=(target[0] + x, target[1] - dist, h))
    cam = bpy.context.object
    cam.data.lens = lens
    cam.rotation_euler = (math.pi / 2 + math.atan2(look - h, dist), 0, math.atan2(x, dist) if x else 0)
    bpy.context.scene.camera = cam
    return cam


def move(cam, movement, frames):
    """Slow push-in, dolly, pan; static does nothing. Keyframes only: no random motion."""
    s = bpy.context.scene
    y0, x0 = cam.location.y, cam.location.x
    delta = {"slow_push_in": 0.7, "dolly_in": 1.1, "dolly_out": -1.1}.get(movement, 0.0)
    pan = {"pan_left": -0.8, "pan_right": 0.8}.get(movement, 0.0)
    cam.keyframe_insert("location", frame=1)
    cam.location.y = y0 + delta
    cam.location.x = x0 + pan
    cam.keyframe_insert("location", frame=max(frames, 2))
