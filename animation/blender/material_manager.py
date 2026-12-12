import bpy

_cache = {}


def mat(name, rgb, emission=0.0, rough=0.6):
    key = (name, tuple(round(c, 3) for c in rgb), emission)
    if key in _cache and _cache[key].name in bpy.data.materials:
        return _cache[key]
    m = bpy.data.materials.new(f"{name}_{len(_cache)}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emission
    _cache[key] = m
    return m


def assign(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)


def reset():
    _cache.clear()
