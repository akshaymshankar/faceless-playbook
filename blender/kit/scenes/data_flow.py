"""Data flow: real objects (phone, card, terminal, servers) connected by curved light paths, packets of light
travelling between them on cue. The system-design hero shot. Spec (JSON, defaults = tap to pay route):
  {"seconds": 8, "orbit": [-15, 15], "dist": 150, "height": 0.45, "fstop": 4,
   "nodes": [{"name": "card", "kind": "card", "pos": [-45, 0]}, {"name": "pos", "kind": "phone", "pos": [-15, 0]},
             {"name": "network", "kind": "server", "pos": [15, 0], "units": 4}, {"name": "bank", "kind": "server", "pos": [45, 0]}],
   "edges": [{"from": "card", "to": "pos", "at": [1.0, 1.8], "count": 2}, ...]}
Kinds: card, phone, server, chip, pcb, slab. "at" = seconds the packets fly; servers blink as packets arrive.
Each node has an anchor empty (its name) in tracks.json for engine labels.

  blender -b -P blender/kit/scenes/data_flow.py -- --preview --stills 1 90 200 --out out/
"""
import math

import _boot  # noqa: F401
import bpy
import kit
from kit import M, parts, FPS, SAFFRON
from mathutils import Vector

DEFAULT = {
    "seconds": 8, "orbit": [-18, 14], "dist": 165, "height": 0.42, "fstop": 5.6,
    "nodes": [
        {"name": "card", "kind": "card", "pos": [-48, 0]},
        {"name": "terminal", "kind": "phone", "pos": [-16, 0]},
        {"name": "network", "kind": "server", "pos": [16, 0], "units": 5},
        {"name": "bank", "kind": "server", "pos": [48, 0], "units": 8},
    ],
    "edges": [
        {"from": "card", "to": "terminal", "at": [1.0, 2.0], "count": 2},
        {"from": "terminal", "to": "network", "at": [2.4, 3.6], "count": 3},
        {"from": "network", "to": "bank", "at": [3.9, 5.1], "count": 3},
        {"from": "bank", "to": "terminal", "at": [5.6, 7.0], "count": 2, "color": [0.25, 1.0, 0.45]},
    ],
}


def build_node(N):
    k = N.get("kind", "slab")
    leds = []
    if k == "card":
        ob = parts.card(N["name"] + "_geo"); ob.scale = (2.2, 2.2, 2.2); ob.rotation_euler.x = math.radians(70); h = 6
    elif k == "phone":
        ob, _ = parts.phone(N["name"] + "_geo"); ob.rotation_euler.x = math.radians(75); h = 8
    elif k == "server":
        ob, leds = parts.server(N["name"] + "_geo", N.get("units", 8), 18, 22, 3.0); h = N.get("units", 8) * 1.5 + 2
    elif k == "chip":
        ob = parts.chip(N["name"] + "_geo", 4); h = 1
    elif k == "pcb":
        ob = parts.pcb_board(N["name"] + "_geo", 14, 10); ob.rotation_euler.x = math.radians(60); h = 5
    else:
        ob = parts.slab(N["name"] + "_geo", 10, 10, 2, 1, 0.1, M.black_plastic()); h = 2
    x, y = N["pos"]
    if bpy.context.scene.get("aspect") == "reel":   # 9:16: the chain recedes diagonally into depth instead of across
        x, y = x * 0.28, y - x * 1.1
    ob.location = (x, y, ob.location.z)
    return ob, leds, Vector((ob.location.x, ob.location.y, h))


def main():
    a = kit.args()
    S = kit.load_spec(a, DEFAULT)
    sc = kit.setup(a, S["seconds"])
    nodes, anchors = {}, []
    for N in S["nodes"]:
        ob, leds, top = build_node(N)
        nodes[N["name"]] = (ob, leds, top)
        an = kit.empty(N["name"], top)
        anchors.append(an)
    tube_mat, tube_s = M.glow("path", (1.0, 0.55, 0.3), 0.0)
    for i, E in enumerate(S["edges"]):
        a0, a1 = nodes[E["from"]][2], nodes[E["to"]][2]
        _, pts = parts.tube(f"path{i}", a0, a1, 0.12, 0.3, mat=tube_mat)
        f0, f1 = round(E["at"][0] * FPS), round(E["at"][1] * FPS)
        col = tuple(E.get("color", SAFFRON))
        for c in range(E.get("count", 2)):
            d = round((f1 - f0) * 0.18 * c)
            parts.pulse(f"pkt{i}_{c}", pts, f0 + d, f1 - round((f1 - f0) * 0.18 * (E.get("count", 2) - 1)) + d, 0.9, col, 60)
        for s in nodes[E["to"]][1]:   # receiving server blinks
            kit.node_key(s, f1 - 2, 0.0)
            kit.node_key(s, f1 + 2, 30.0)
            kit.node_key(s, f1 + 14, 4.0)
    kit.node_key(tube_s, 1, 0.0)
    kit.node_key(tube_s, round(S["edges"][0]["at"][0] * FPS), 1.5)
    root = kit.empty("center", (0, 0, 8))
    kit.studio(root, scale=6.0, floor=12)
    rig = kit.camera_rig((0, 0, 8), fstop=S["fstop"])
    rig.orbit(1, sc.frame_end, (0, 0, 8), S["dist"], S["orbit"][0], S["orbit"][1], S["height"])
    kit.handheld(rig, 0.25)
    kit.render(a, sc, anchors)


main()
