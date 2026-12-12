"""Convert one storyboard scene specification into a real Blender scene."""
import bpy

from . import animation_controller as anim, camera_controller, character_importer, environment_builder, lighting_controller, object_builder
from .material_manager import reset


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    reset()


def object_positions(n, fmt, with_protagonist):
    """Spread props in an arc beside the protagonist; vertical frames stack them closer to the centre."""
    spread = 1.4 if fmt == "short" else 2.0
    out = []
    for i in range(n):
        side = -1 if i % 2 == 0 else 1
        col = i // 2
        if with_protagonist:
            x = side * (spread + 0.5 * col)
            out.append((x if fmt != "short" else side * 1.1, 2.2 + col * 0.6, 1.6 - 0.1 * col))
        else:
            out.append(((i - (n - 1) / 2) * (spread * 0.85 if fmt != "short" else 0), 2.5, 1.5 if fmt != "short" else 1.0 + (n - 1 - i) * 1.25))
    return out


def build_scene(spec, fmt="short", frames=48):
    clear()
    environment_builder.build(spec["environment"]["type"])
    lighting_controller.apply(spec["lighting"])
    objs = spec["objects"][:5]
    ctx = {"number": (spec.get("numbers") or ["#"])[0]}
    rig = None
    prot = spec.get("protagonist")
    for o, pos in zip(objs, object_positions(len(objs), fmt, bool(prot))):
        object_builder.build(o["type"], pos, ctx)
    if prot:
        rig = character_importer.build_protagonist(tuple(prot.get("position", (0, 0, 0))))
        anim.animate_pose_change(rig, "stand", prot["pose"], frames, prot["expression"])
        anim.breathe(rig, frames)
    cam = camera_controller.place(spec["camera"], fmt)
    camera_controller.move(cam, spec["camera"].get("movement", "static"), frames)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames
    return rig
