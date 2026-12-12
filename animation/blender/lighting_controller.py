import math

import bpy

MOODS = {"professional": ((1.0, 0.96, 0.9), 1.6, (0.5, 0.55, 0.7), 0.35), "dramatic": ((1.0, 0.7, 0.55), 2.4, (0.15, 0.15, 0.3), 0.25),
         "bright": ((1.0, 1.0, 0.95), 2.2, (0.7, 0.8, 1.0), 0.5)}


def apply(spec):
    mood = MOODS.get(spec.get("mood", "professional"), MOODS["professional"])
    color, power, world, wstr = mood
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(-30)))
    s = bpy.context.object
    s.data.energy, s.data.color = power * (0.8 if spec.get("key_light") == "soft" else 1), color
    bpy.ops.object.light_add(type="AREA", location=(2, -5, 3))
    f = bpy.context.object
    f.data.energy, f.data.size, f.data.color = 120, 4, (0.8, 0.85, 1.0)
    w = bpy.context.scene.world or bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*world, 1), wstr
