import bpy

from .material_manager import mat
from .object_builder import C, _prim

ENVS = {  # name: (floor, wall, extras)
    "corporate_office": ((0.35, 0.33, 0.30), (0.75, 0.78, 0.82), "windows"), "open_office": ((0.4, 0.38, 0.35), (0.8, 0.82, 0.85), "desks"),
    "research_lab": ((0.82, 0.85, 0.88), (0.85, 0.92, 0.95), "benches"), "server_room": ((0.12, 0.13, 0.16), (0.08, 0.10, 0.14), "racks"),
    "data_space": ((0.05, 0.06, 0.12), (0.04, 0.05, 0.14), "grid"), "city_skyline": ((0.22, 0.24, 0.28), (0.55, 0.7, 0.9), "skyline"),
    "trading_floor": ((0.15, 0.15, 0.2), (0.08, 0.1, 0.16), "ticker"), "world_stage": ((0.12, 0.2, 0.35), (0.06, 0.1, 0.22), "stars"),
    "courtroom_hall": ((0.4, 0.28, 0.18), (0.55, 0.45, 0.35), "pillars"), "split_stage": ((0.18, 0.18, 0.22), (0.1, 0.1, 0.16), "stripes"),
}


def build(kind):
    floor, wall, extra = ENVS.get(kind, ENVS["data_space"])
    _prim("cube", (0, 0, -0.05), (14, 14, 0.05), floor, name="floor")
    _prim("cube", (0, 6, 3), (14, 0.1, 4), wall, name="wall")
    if extra == "windows":
        for x in (-4, 0, 4):
            _prim("cube", (x, 5.85, 2.2), (1.2, 0.04, 1.0), (0.55, 0.78, 1.0), 1.2, name="window")
    elif extra == "desks":
        for x in (-4, 4):
            _prim("cube", (x, 3, 0.55), (1.0, 0.5, 0.04), "wood", name="desk")
    elif extra == "benches":
        for x in (-4, 4):
            _prim("cube", (x, 3.5, 0.5), (1.4, 0.5, 0.5), "metal", name="bench")
    elif extra == "racks":
        for x in range(-5, 6, 2):
            _prim("cube", (x, 5, 1.2), (0.45, 0.4, 1.2), "dark", name="rack")
            _prim("cube", (x, 4.58, 1.6), (0.3, 0.02, 0.05), "green", 4, name="led")
    elif extra == "grid":
        for i in range(-6, 7, 2):
            _prim("cube", (i, 5.8, 3), (0.02, 0.02, 4), (0.15, 0.4, 1.0), 3, name="line")
    elif extra == "skyline":
        for i, x in enumerate(range(-9, 10, 2)):
            h = 1.5 + (i * 7 % 5)
            _prim("cube", (x, 5.2, h), (0.8, 0.8, h), (0.25, 0.3, 0.42), name="tower")
    elif extra == "ticker":
        _prim("cube", (0, 5.85, 3.4), (7, 0.04, 0.35), (0.1, 0.8, 0.4), 2, name="ticker")
    elif extra == "stars":
        for i in range(30):
            _prim("uv_sphere", (-8 + (i * 37 % 17), 5.7, 0.5 + (i * 13 % 6)), (0.04, 0.04, 0.04), "white", 5, name="star")
    elif extra == "pillars":
        for x in (-5, -2.5, 2.5, 5):
            _prim("cylinder", (x, 5, 2), (0.35, 0.35, 2), "paper", name="pillar")
    elif extra == "stripes":
        _prim("cube", (-3.5, 5.85, 3), (3.4, 0.04, 3.5), (0.5, 0.1, 0.12), 0.6, name="left")
        _prim("cube", (3.5, 5.85, 3), (3.4, 0.04, 3.5), (0.1, 0.4, 0.2), 0.6, name="right")
