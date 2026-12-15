"""Hero turntable: one object, slow orbit + push-in, shallow depth of field, rim light. For "this is the thing" beats.
The object is a built-in part (card, chip, pcb, phone, server) or a model file (.glb/.gltf/.obj/.fbx/.blend),
e.g. a free Poly Haven / Sketchfab CC model. Spec:
  {"seconds": 5, "object": "card" | "C:/models/router.glb", "size": 10, "orbit": [-30, 10], "push": [1.0, 0.82],
   "height": 0.35, "fstop": 2.0, "spin": 0, "floor": false, "anchors": {"chip": [-2.6, 0.45, 0.05]}}
size = longest side in cm after import (models are rescaled). anchors = named points (object space) -> tracks.json.

  blender -b -P blender/kit/scenes/hero_turntable.py -- --preview --stills 1 75 150 --out out/
"""
import math
import os

import _boot  # noqa: F401
import bpy
import kit
from kit import parts, key
from mathutils import Vector

DEFAULT = {"seconds": 5, "object": "card", "size": 10, "orbit": [-32, 8], "push": [1.0, 0.8], "height": 0.32,
           "fstop": 2.0, "spin": 0, "floor": False, "anchors": {"chip": [-2.68, 0.45, 0.05]}}


def import_model(path):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            bpy.context.collection.objects.link(o)
    else:
        raise SystemExit(f"unsupported model {path}")
    new = [o for o in bpy.data.objects if o not in before]
    root = kit.empty("model")
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, new


def main():
    a = kit.args()
    S = kit.load_spec(a, DEFAULT)
    sc = kit.setup(a, S["seconds"])
    obj = S["object"]
    if os.path.exists(str(obj)):
        root, meshes = import_model(obj)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in meshes if o.type == "MESH" for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        k = S["size"] / max(hi - lo)
        root.scale = (k, k, k)
        root.location = -(lo + hi) / 2 * k
        hero = root
    else:
        hero = {"card": lambda: parts.card(), "chip": lambda: parts.chip("chip", 4), "pcb": lambda: parts.pcb_board(),
                "phone": lambda: parts.phone()[0], "server": lambda: parts.server()[0]}[obj]()
    if S["spin"]:
        with kit.linear():
            key(hero, "rotation_euler", 1, (hero.rotation_euler.x, 0, 0))
            key(hero, "rotation_euler", sc.frame_end, (hero.rotation_euler.x, 0, math.radians(S["spin"])))
    anchors = []
    for name, p in S.get("anchors", {}).items():
        an = kit.empty(name, p)
        an.parent = hero
        anchors.append(an)
    kit.studio(hero, scale=S["size"] / 10, floor=S["size"] * 0.6 if S["floor"] else False)
    rig = kit.camera_rig((0, 0, 0), fstop=S["fstop"])
    dist = S["size"] * 2.6
    n = 6
    for i in range(n + 1):
        f = round(1 + (sc.frame_end - 1) * i / n)
        t = kit.smooth(i / n)
        ang = math.radians(S["orbit"][0] + (S["orbit"][1] - S["orbit"][0]) * t) - math.pi / 2
        d = dist * (S["push"][0] + (S["push"][1] - S["push"][0]) * t)
        rig.at(f, Vector((math.cos(ang), math.sin(ang), S["height"])).normalized() * d, (0, 0, 0))
    kit.handheld(rig, 0.03 * S["size"] / 10)
    kit.render(a, sc, anchors)


main()
