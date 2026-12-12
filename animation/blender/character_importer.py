"""Builds the ONE protagonist from animation/identity/protagonist.json. All colours and proportions come from the locked identity; nothing is chosen per scene."""
import bpy

from animation.identity import identity

from .material_manager import assign, mat


def _joint(name, parent, loc):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def _mesh(kind, name, parent, loc, scale, color, emission=0.0, rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=(0, 0, 0), **kw)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    o.parent = parent
    o.location = loc
    assign(o, mat(name, color, emission))
    return o


def build_protagonist(position=(0, 0, 0)):
    p = identity.verify_lock()
    idn = p["identity"]
    h = idn["body"]["height"]
    k = h / 1.75
    skin, hair, top, bot = idn["face"]["skin_tone"], idn["hair"]["color"], idn["clothing"]["top_color"], idn["clothing"]["bottom_color"]
    hr = idn["face"]["head_radius"] * k
    tw = idn["body"]["torso_width"] * k
    lt = idn["body"]["limb_thickness"] * k
    J = {}
    J["root"] = _joint("root", None, position)
    J["hips"] = _joint("hips", J["root"], (0, 0, 0.95 * k))
    J["spine"] = _joint("spine", J["hips"], (0, 0, 0.1 * k))
    J["neck"] = _joint("neck", J["spine"], (0, 0, 0.55 * k))
    J["head"] = _joint("head", J["neck"], (0, 0, 0.12 * k + hr))
    for side, sx in (("l", -1), ("r", 1)):
        J[f"shoulder_{side}"] = _joint(f"shoulder_{side}", J["spine"], (sx * (tw / 2 + lt * 0.6), 0, 0.5 * k))
        J[f"elbow_{side}"] = _joint(f"elbow_{side}", J[f"shoulder_{side}"], (0, 0, -0.32 * k))
        J[f"hip_{side}"] = _joint(f"hip_{side}", J["hips"], (sx * tw * 0.22, 0, 0))
        J[f"knee_{side}"] = _joint(f"knee_{side}", J[f"hip_{side}"], (0, 0, -0.45 * k))
    _mesh("cube", "torso", J["spine"], (0, 0, 0.27 * k), (tw / 2, 0.15 * k, 0.32 * k), top)
    _mesh("cube", "hips_m", J["hips"], (0, 0, -0.02 * k), (tw / 2 * 0.95, 0.14 * k, 0.12 * k), bot)
    _mesh("uv_sphere", "head_m", J["head"], (0, 0, 0), (hr, hr * 0.92, hr), skin)
    _mesh("uv_sphere", "hair_m", J["head"], (0, 0.03 * k, hr * 0.35), (hr * 1.04, hr * 0.98, hr * 0.8), hair)
    for sx in (-1, 1):
        ex = sx * idn["eyes"]["spacing"] * k
        _mesh("uv_sphere", "eye", J["head"], (ex, -hr * 0.9, hr * 0.12), (0.045 * k, 0.03 * k, 0.055 * k), idn["eyes"]["color"])
        _mesh("cube", f"brow_{'l' if sx < 0 else 'r'}", J["head"], (ex, -hr * 0.93, hr * 0.38), (0.07 * k, 0.015 * k, 0.015 * k), idn["eyebrows"]["color"])
        _mesh("torus", "glass", J["head"], (ex, -hr * 0.93, hr * 0.12), (0.09 * k, 0.09 * k, 0.09 * k), idn["glasses_color"], rot=(1.5708, 0, 0), major_radius=0.5, minor_radius=0.06)
        J[f"brow_{'l' if sx < 0 else 'r'}"] = bpy.data.objects[f"brow_{'l' if sx < 0 else 'r'}"]
        J[f"leg_{'l' if sx < 0 else 'r'}"] = _mesh("cylinder", "leg", J[f"hip_{'l' if sx < 0 else 'r'}"], (0, 0, -0.4 * k), (lt * 0.9, lt * 0.9, 0.42 * k), bot)
        _mesh("cube", "shoe", J[f"knee_{'l' if sx < 0 else 'r'}"], (0, -0.05 * k, -0.52 * k), (lt * 1.1, 0.14 * k, 0.05 * k), idn["clothing"]["shoes_color"])
        side = "l" if sx < 0 else "r"
        _mesh("cylinder", "upper_arm", J[f"shoulder_{side}"], (0, 0, -0.16 * k), (lt, lt, 0.17 * k), top)
        _mesh("cylinder", "fore_arm", J[f"elbow_{side}"], (0, 0, -0.14 * k), (lt * 0.9, lt * 0.9, 0.15 * k), top)
        _mesh("uv_sphere", "hand", J[f"elbow_{side}"], (0, 0, -0.3 * k), (lt * 1.1, lt * 1.1, lt * 1.1), skin)
    _mesh("uv_sphere", "nose", J["head"], (0, -hr * 0.98, -hr * 0.05), (0.035 * k, 0.03 * k, 0.035 * k), [c * 0.92 for c in skin])
    J["mouth"] = _mesh("cube", "mouth", J["head"], (0, -hr * 0.93, -hr * 0.38), (0.07 * k, 0.012 * k, 0.012 * k), idn["mouth"]["color"])
    J["teeth"] = _mesh("cube", "teeth", J["head"], (0, -hr * 0.945, -hr * 0.36), (0.055 * k, 0.008 * k, 0.001 * k), (0.97, 0.97, 0.97))
    return J
