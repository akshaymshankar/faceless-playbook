"""Exploded stack: layers of a device float apart in Z with saffron edge glow while the camera orbits.
The classic speedy_devv "inside the thing" hero, as real 3D. Spec (JSON, all optional; defaults = contactless card):
  {"seconds": 6, "gap": null, "open": [0.6, 2.6], "close": null, "orbit": [-25, 20], "dist": 26, "height": 0.55,
   "fstop": 2.8, "edge_glow": true,
   "layers": [  bottom first
     {"name": "back",  "kind": "slab", "w": 8.56, "h": 5.4, "t": 0.03, "r": 0.32, "mat": "black_plastic"},
     {"name": "coil",  "kind": "coil", "w": 8.0, "h": 4.9, "turns": 5, "hot": [2.8, 6]},
     {"name": "chip",  "kind": "chip", "w": 1.2, "pos": [-2.6, 0.45]},
     {"name": "front", "kind": "slab", ..., "glass": true},
     {"name": "art",   "kind": "image", "path": "C:/Faceless/episodes/x/stills/layer.png", "height": 5}]}
Kinds: slab, coil, chip, pcb, image, glass. Each layer gets an anchor empty named after it -> tracks.json.

  blender -b -P blender/kit/scenes/exploded_stack.py -- --preview --stills 1 60 120 --out out/
  blender -b -P blender/kit/scenes/exploded_stack.py -- --gpu --anim --aspect long --spec my.json --out <media>/episodes/<slug>/blender/stack/
"""
import _boot  # noqa: F401
import kit
from kit import M, parts, key, FPS

DEFAULT = {
    "seconds": 6, "gap": None, "open": [0.6, 2.6], "close": None, "orbit": [-25, 20], "dist": None, "height": 0.42,
    "fstop": 2.8, "edge_glow": True,
    "layers": [
        {"name": "back", "kind": "slab", "w": 8.56, "h": 5.398, "t": 0.03, "r": 0.318, "mat": "black_plastic"},
        {"name": "coil", "kind": "coil", "w": 8.0, "h": 4.85, "turns": 5, "hot": [2.8, 6]},
        {"name": "chip", "kind": "chip", "w": 1.2, "pos": [-2.6, 0.45]},
        {"name": "front", "kind": "slab", "w": 8.56, "h": 5.398, "t": 0.03, "r": 0.318, "glass": True},
    ],
}


def build_layer(L):
    k = L.get("kind", "slab")
    L = {**L, "name": L["name"] + "_geo"}   # the plain name is kept for the label anchor
    if k == "slab":
        mat = M.glass() if L.get("glass") else getattr(M, L.get("mat", "black_plastic"))()
        return parts.slab(L["name"], L.get("w", 8), L.get("h", 5), L.get("t", 0.05), L.get("r", 0.3), 0.01, mat), None
    if k == "coil":
        cu = M.copper()
        power, _ = M.sweep(cu)
        return parts.coil(L["name"], L.get("w", 8), L.get("h", 5), L.get("turns", 5), mat=cu), power
    if k == "chip":
        return parts.chip(L["name"], L.get("w", 1.4)), None
    if k == "pcb":
        return parts.pcb_board(L["name"], L.get("w", 10), L.get("h", 7)), None
    if k == "image":
        return parts.image_plane(L["name"], L["path"], L.get("height", 5), L.get("emission", 0.0)), None
    raise SystemExit(f"unknown layer kind {k}")


def main():
    a = kit.args()
    S = kit.load_spec(a, DEFAULT)
    sc = kit.setup(a, S["seconds"])
    size = max(max(L.get("w", 8), L.get("h", 5)) for L in S["layers"])
    S["gap"] = S["gap"] or round(size * 0.2, 3)           # layers part by ~20% of the biggest layer
    S["dist"] = S["dist"] or size * 2.6 + S["gap"] * len(S["layers"])
    root = kit.empty("stack")
    f_open = [round(x * FPS) + 1 for x in S["open"]]
    n = len(S["layers"])
    anchors = []
    for i, L in enumerate(S["layers"]):
        ob, power = build_layer(L)
        px, py = L.get("pos", [0, 0])
        z_closed = i * 0.04
        z_open = (i - (n - 1) / 2) * S["gap"] + (n - 1) / 2 * 0.04
        key(ob, "location", 1, (px, py, z_closed))
        key(ob, "location", f_open[0], (px, py, z_closed))
        key(ob, "location", f_open[1], (px, py, z_open))
        if S.get("close"):
            fc = [round(x * FPS) + 1 for x in S["close"]]
            key(ob, "location", fc[0], (px, py, z_open))
            key(ob, "location", fc[1], (px, py, z_closed))
        if S.get("edge_glow") and L.get("kind", "slab") in ("slab", "pcb") and not L.get("glass"):
            _, s = M.edge_glow(ob, L.get("w", 8), L.get("h", 5), L.get("r", 0.3))
            kit.node_key(s, 1, 0.0)
            kit.node_key(s, f_open[0], 0.0)
            kit.node_key(s, f_open[1], 5.0)
        if power is not None:
            hot = L.get("hot", [S["open"][1], S["seconds"]])
            kit.node_key(power, 1, 0.0)
            kit.node_key(power, round(hot[0] * FPS), 0.0)
            kit.node_key(power, round(hot[0] * FPS) + 12, 3.0)
            kit.node_key(power, round(hot[1] * FPS), 3.0)
        an = kit.empty(L["name"])          # anchor for labels in the 2D engine
        an.parent = ob
        anchors.append(an)
    kit.studio(root, scale=1.0)
    rig = kit.camera_rig((0, 0, 0), fstop=S["fstop"])
    end = sc.frame_end
    rig.orbit(1, end, (0, 0, 0), S["dist"], S["orbit"][0], S["orbit"][1], S["height"])
    # push in a little while it opens
    rig.cam.data.lens *= 0.92
    rig.cam.data.keyframe_insert("lens", frame=1)
    rig.cam.data.lens /= 0.92
    rig.cam.data.keyframe_insert("lens", frame=end)
    kit.handheld(rig, 0.06)
    kit.render(a, sc, anchors)


main()
