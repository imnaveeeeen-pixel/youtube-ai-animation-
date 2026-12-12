"""Procedural props. Names come from the storyboard; unknown names become a generic labelled panel, so any story can get its own objects."""
import math

import bpy

from .material_manager import assign, mat

C = {"panel": (0.08, 0.10, 0.16), "screen": (0.2, 0.6, 1.0), "red": (0.9, 0.15, 0.15), "green": (0.15, 0.75, 0.35), "gold": (0.95, 0.75, 0.15), "white": (0.95, 0.95, 0.97),
     "metal": (0.5, 0.55, 0.6), "dark": (0.05, 0.05, 0.08), "paper": (0.96, 0.94, 0.86), "wood": (0.45, 0.28, 0.14), "blue": (0.15, 0.35, 0.9)}


def _prim(kind, loc, scale, color, emission=0.0, rot=(0, 0, 0), name="p", **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=loc, rotation=rot, **kw)
    o = bpy.context.object
    o.scale = scale
    o.name = name
    assign(o, mat(name, C[color] if isinstance(color, str) else color, emission))
    return o


def _text(body, loc, size, color="white", emission=1.0, rot=(math.pi / 2, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = str(body)[:24]
    o.data.size = size
    o.data.extrude = 0.02
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    bpy.ops.object.convert(target="MESH")
    assign(o, mat("text", C[color], emission))
    return o


def _screen(loc, w, h, color="screen", emission=2.5):
    _prim("cube", (loc[0], loc[1] + 0.05, loc[2]), (w / 2, 0.04, h / 2), "panel", name="frame")
    return _prim("cube", loc, (w / 2 - 0.05, 0.03, h / 2 - 0.05), color, emission, name="screen")


def _bars(loc, values, color):
    _screen(loc, 2.0, 1.3, "dark", 0.3)
    for i, v in enumerate(values):
        h = 0.9 * v
        _prim("cube", (loc[0] - 0.7 + i * 0.28, loc[1] - 0.04, loc[2] - 0.55 + h / 2), (0.1, 0.03, h / 2), color, 1.5, name="bar")


BUILD = {
    "declining_chart": lambda l, s: _bars(l, [1, 0.85, 0.7, 0.5, 0.3, 0.15], "red"),
    "rising_chart": lambda l, s: _bars(l, [0.15, 0.3, 0.45, 0.65, 0.8, 1], "green"),
    "financial_report": lambda l, s: [_prim("cube", l, (0.35, 0.02, 0.45), "paper", name="paper"), _text("$ REPORT", (l[0], l[1] - 0.03, l[2]), 0.09, "dark", 0)],
    "document": lambda l, s: _prim("cube", l, (0.35, 0.02, 0.45), "paper", name="paper"),
    "clipboard": lambda l, s: [_prim("cube", l, (0.3, 0.02, 0.42), "wood", name="board"), _prim("cube", (l[0], l[1] - 0.03, l[2]), (0.24, 0.01, 0.35), "paper", name="paper")],
    "model_display": lambda l, s: [_screen(l, 2.0, 1.2), _text("MODEL", (l[0], l[1] - 0.05, l[2] + 0.2), 0.22, "white", 2)],
    "scan_display": lambda l, s: [_screen(l, 1.6, 1.4, "dark", 0.5), _prim("uv_sphere", (l[0], l[1] - 0.05, l[2]), (0.4, 0.02, 0.5), "screen", 2.5, name="scan")],
    "info_panel": lambda l, s: _screen(l, 1.8, 1.1),
    "neural_nodes": lambda l, s: [_prim("uv_sphere", (l[0] + dx, l[1], l[2] + dz), (0.11, 0.11, 0.11), "screen", 3, name="node") for dx in (-0.7, 0, 0.7) for dz in (-0.45, 0, 0.45)],
    "server_rack": lambda l, s: [_prim("cube", l, (0.4, 0.35, 1.0), "metal", name="rack")] + [_prim("cube", (l[0], l[1] - 0.36, l[2] - 0.8 + k * 0.22), (0.35, 0.02, 0.06), "green" if k % 3 else "screen", 3, name="led") for k in range(8)],
    "chip": lambda l, s: [_prim("cube", l, (0.5, 0.5, 0.06), "dark", name="chip"), _prim("cube", (l[0], l[1], l[2] + 0.07), (0.3, 0.3, 0.02), "gold", 1, name="die")],
    "globe": lambda l, s: [_prim("uv_sphere", l, (0.8, 0.8, 0.8), "blue", 0.4, name="globe")] + [_prim("uv_sphere", (l[0] + 0.8 * math.sin(a) * 0.95, l[1] - 0.4, l[2] + 0.8 * math.cos(a) * 0.6), (0.07, 0.07, 0.07), "gold", 4, name="pin") for a in (0.4, 1.4, 2.4, 3.6)],
    "route_markers": lambda l, s: [_prim("uv_sphere", (l[0] + i * 0.4, l[1], l[2]), (0.08, 0.08, 0.08), "gold", 4, name="pin") for i in range(-2, 3)],
    "coin_stack": lambda l, s: [_prim("cylinder", (l[0], l[1], l[2] + k * 0.07), (0.3, 0.3, 0.03), "gold", 0.6, name="coin") for k in range(9)],
    "price_ticker": lambda l, s: [_screen(l, 2.4, 0.6, "dark", 0.3), _text("$ +/- %", l, 0.3, "green", 3)],
    "warning_sign": lambda l, s: [_prim("cone", l, (0.5, 0.05, 0.5), "gold", 0.8, rot=(math.pi / 2, 0, 0), vertices=3, name="warn"), _text("!", (l[0], l[1] - 0.06, l[2] - 0.05), 0.4, "dark", 0)],
    "shield": lambda l, s: [_prim("cylinder", l, (0.4, 0.05, 0.5), "blue", 1.0, rot=(math.pi / 2, 0, 0), name="shield")],
    "resignation_letter": lambda l, s: [_prim("cube", l, (0.3, 0.02, 0.4), "paper", rot=(0, 0.2, 0.15), name="letter"), _text("RESIGN", (l[0], l[1] - 0.03, l[2]), 0.07, "red", 0)],
    "door": lambda l, s: [_prim("cube", l, (0.5, 0.05, 1.0), "wood", name="door"), _prim("uv_sphere", (l[0] + 0.35, l[1] - 0.06, l[2]), (0.05, 0.05, 0.05), "gold", name="knob")],
    "gavel": lambda l, s: [_prim("cylinder", l, (0.08, 0.08, 0.5), "wood", rot=(0, math.pi / 2, 0.3), name="handle"), _prim("cube", (l[0] - 0.1, l[1], l[2] + 0.15), (0.2, 0.12, 0.12), "wood", name="head")],
    "question_mark": lambda l, s: _text("?", l, 1.4, "gold", 3),
    "two_panels": lambda l, s: [_screen((l[0] - 1.1, l[1], l[2]), 1.8, 1.2, "red", 1.2), _screen((l[0] + 1.1, l[1], l[2]), 1.8, 1.2, "green", 1.2), _text("VS", l, 0.5, "white", 3)],
    "arrow_chain": lambda l, s: [_prim("cone", (l[0] + i * 0.6, l[1], l[2]), (0.2, 0.2, 0.3), "gold", 1.5, rot=(0, math.pi / 2, 0), name="arrow") for i in range(-1, 2)],
    "desk_group": lambda l, s: [_prim("cube", (l[0] + i * 1.2, l[1], l[2] - 0.5), (0.5, 0.3, 0.04), "wood", name="desk") for i in range(-1, 2)],
    "number_card": lambda l, s: [_prim("cube", l, (0.8, 0.03, 0.5), "dark", name="card"), _text(s.get("number", "#"), (l[0], l[1] - 0.04, l[2]), 0.35, "gold", 3)],
}


def build(kind, loc, ctx=None):
    ctx = ctx or {}
    if kind.startswith("label:"):
        name = kind.split(":", 1)[1]
        _prim("cube", loc, (0.9, 0.04, 0.25), "panel", name="sign")
        _text(name, (loc[0], loc[1] - 0.05, loc[2]), 0.17, "white", 2)
        return
    BUILD.get(kind, BUILD["info_panel"])(loc, ctx)
