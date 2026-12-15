"""Blender kit: the reusable studio for hero 3D shots, as code (Blender 4.2+ / 5.x, also the `bpy` pip module).

Every scene script in blender/kit/scenes/ imports this, so all hero shots share one look:
near-black world, warm key from top-left, saffron #FF6B2C rim, shallow depth of field, AgX, bloom on emissives,
camera that never sits still. Shots render in both formats from the same script: --aspect reel (1080x1920)
or --aspect long (1920x1080); the camera rig widens the lens for 16:9 so framing holds.

Pieces:
  setup(a, seconds)        scene, units (1 BU = 1 cm, real DOF), world, colour, resolution per aspect
  studio(target)           key / rim / fill / kicker lights, optional floor and haze
  camera_rig(target)       camera + aim empty + DOF focus; push_in(), orbit(), follow() helpers
  M.<material>()           brushed_alu, gold, copper, pcb, black_plastic, glass, rubber, screen, glow, led, image
  parts.<thing>()          slab, card, chip, pcb_board, coil, server, phone, tube, pulse, image_plane, label_anchor
  key()/keys()             keyframes (Bezier auto-clamped = eased), linear() for constant motion
  export_tracks(objs)      2D screen positions of objects per frame -> <out>/tracks.json (engine pins labels to them)
  render(a, sc)            Cycles (GPU with --gpu) or EEVEE, previews, stills, animation
CLI common to every scene: --aspect reel|long --out DIR --preview --stills F.. --anim --frames A B --samples N
  --res-scale F --gpu --eevee --save file.blend --spec spec.json
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

SAFFRON = (1.0, 0.42, 0.17)
WARM = (1.0, 0.86, 0.72)
COOL = (0.62, 0.74, 1.0)
FPS = 30
ASPECTS = {"reel": (1080, 1920), "long": (1920, 1080)}


# ------------------------------------------------------------------ CLI
def args(extra=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--aspect", choices=ASPECTS, default="reel")
    p.add_argument("--out", default="//render/")
    p.add_argument("--preview", action="store_true", help="40%% res, few samples")
    p.add_argument("--stills", type=int, nargs="*")
    p.add_argument("--anim", action="store_true")
    p.add_argument("--frames", type=int, nargs=2)
    p.add_argument("--samples", type=int)
    p.add_argument("--res-scale", type=float)
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--eevee", action="store_true")
    p.add_argument("--save")
    p.add_argument("--spec", help="JSON spec for the scene (see blender/kit/specs/)")
    p.add_argument("--no-tracks", action="store_true")
    if extra:
        extra(p)
    return p.parse_args(argv)


def load_spec(a, default):
    if not a.spec:
        return default
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    return {**default, **spec}


# ------------------------------------------------------------------ scene
def setup(a, seconds):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.scale_length = 0.01  # 1 BU = 1 cm
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, int(round(seconds * FPS))
    if a.frames:
        sc.frame_start, sc.frame_end = a.frames
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.004, 0.0035, 0.003, 1)
    bg.inputs["Strength"].default_value = 1.0
    W, H = ASPECTS[a.aspect]
    sc.render.resolution_x, sc.render.resolution_y = W, H
    prefs = bpy.context.preferences.edit
    prefs.keyframe_new_interpolation_type = "BEZIER"
    prefs.keyframe_new_handle_type = "AUTO_CLAMPED"
    sc["aspect"] = a.aspect
    return sc


def empty(name, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    bpy.context.collection.objects.link(ob)
    return ob


def area_light(name, loc, target, power, color, size=20.0, spread=None):
    li = bpy.data.lights.new(name, "AREA")
    li.energy, li.color, li.size = power, color, size
    if spread is not None and hasattr(li, "spread"):
        li.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    if hasattr(ob, "visible_camera"):
        ob.visible_camera = False   # light the subject, never show the softbox
    bpy.context.collection.objects.link(ob)
    c = ob.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    return ob


def studio(target, scale=1.0, floor=False, haze=0.0, rim_color=SAFFRON, rim=1.0, key=1.0):
    """The house lighting. scale = rough subject size in cm / 10 (a card is ~1, a server rack ~6)."""
    s = scale
    L = {
        "key": area_light("key", (-30 * s, -25 * s, 38 * s), target, 2600 * s * s * key, WARM, 18 * s, 60),
        "rim": area_light("rim", (34 * s, 30 * s, 14 * s), target, 9000 * s * s * rim, rim_color, 8 * s, 40),
        "kick": area_light("kick", (-36 * s, 34 * s, 6 * s), target, 1500 * s * s, COOL, 12 * s, 50),
        "fill": area_light("fill", (10 * s, -45 * s, -6 * s), target, 150 * s * s, WARM, 40 * s),
    }
    if floor:
        bpy.ops.mesh.primitive_plane_add(size=220 * s, location=(target.location.x, target.location.y, target.location.z - floor))
        fl = bpy.context.active_object
        fl.name = "floor"
        m = M.principled("floor", (0.01, 0.009, 0.008), rough=0.32)
        fl.data.materials.append(m)
        L["floor"] = fl
    if haze:
        sc = bpy.context.scene
        nt = sc.world.node_tree
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Density"].default_value = haze * 0.0004 / s
        vol.inputs["Color"].default_value = (1, 0.9, 0.85, 1)
        nt.links.new(vol.outputs[0], nt.nodes["World Output"].inputs["Volume"])
    return L


# ------------------------------------------------------------------ camera
class Rig:
    def __init__(self, cam, aim):
        self.cam, self.aim = cam, aim

    def at(self, f, loc, look):
        key(self.cam, "location", f, Vector(loc))
        key(self.aim, "location", f, Vector(look))

    def push_in(self, f0, f1, look, start_dist, end_dist, dir_=(0.25, -1.0, 0.45)):
        d = Vector(dir_).normalized()
        self.at(f0, Vector(look) + d * start_dist, look)
        self.at(f1, Vector(look) + d * end_dist, look)

    def orbit(self, f0, f1, look, dist, deg0, deg1, height=0.4, steps=6):
        for i in range(steps + 1):
            f = round(f0 + (f1 - f0) * i / steps)
            a = math.radians(deg0 + (deg1 - deg0) * i / steps) - math.pi / 2
            loc = Vector(look) + Vector((math.cos(a), math.sin(a), height)).normalized() * dist
            self.at(f, loc, look)

    def focus(self, f, obj_or_dist, fstop=None):
        d = self.cam.data.dof
        if isinstance(obj_or_dist, bpy.types.Object):
            d.focus_object = obj_or_dist
        else:
            d.focus_object = None
            d.focus_distance = obj_or_dist
            d.keyframe_insert("focus_distance", frame=f)
        if fstop:
            d.aperture_fstop = fstop
            d.keyframe_insert("aperture_fstop", frame=f)


def camera_rig(target_loc=(0, 0, 0), fstop=2.8, lens=None):
    sc = bpy.context.scene
    aspect = sc.get("aspect", "reel")
    cd = bpy.data.cameras.new("cam")
    # vertical frame: 50 mm on the long (vertical) side; wide frame: same field of view on the short side
    # fit the field of view to the SHORT side in both formats: the subject fills the same share of the frame width
    # in 9:16 as of the frame height in 16:9, so one camera move frames well in both (16:9 shows more air around it)
    cd.sensor_fit = "HORIZONTAL" if aspect == "reel" else "VERTICAL"
    cd.sensor_width = cd.sensor_height = 24
    cd.lens = lens or 50
    cd.clip_start, cd.clip_end = 0.5, 20000
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    aim = empty("cam_aim", target_loc)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.focus_object = aim
    return Rig(cam, aim)


def handheld(rig, amount=0.15, seed=3):
    """Tiny noise on the camera so the shot breathes (speedy's camera is never locked off)."""
    for i in range(3):
        fc = rig.cam.driver_add("delta_location", i)
        fc.driver.expression = f"{amount}*(sin(frame/{37 + i * 7}+{seed + i})+0.5*sin(frame/{13 + i * 3}+{i}))"


# ------------------------------------------------------------------ keyframes
def key(obj, path, frame, value=None, index=-1):
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        else:
            setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)


def keys(obj, path, pairs, index=-1):
    for f, v in pairs:
        key(obj, path, f, v, index)


class linear:
    """with linear(): ...  -> keys inserted inside are linear (constant-speed pulses, spins)."""

    def __enter__(self):
        self.p = bpy.context.preferences.edit
        self.old = self.p.keyframe_new_interpolation_type
        self.p.keyframe_new_interpolation_type = "LINEAR"

    def __exit__(self, *_):
        self.p.keyframe_new_interpolation_type = self.old


def node_key(sock, frame, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ materials
class M:
    @staticmethod
    def principled(name, color, metal=0.0, rough=0.5, **kw):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        for k, v in kw.items():
            if k in b.inputs:
                b.inputs[k].default_value = v
        return m

    @staticmethod
    def grain(mat, scale=900.0, amount=0.08, bump=0.02):
        """Micro roughness variation + fine bump: kills the CG-perfect look."""
        nt = mat.node_tree
        b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        base = b.inputs["Roughness"].default_value
        mr.inputs["To Min"].default_value = max(0.0, base - amount)
        mr.inputs["To Max"].default_value = base + amount
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        return mat

    @staticmethod
    def brushed_alu():
        m = M.principled("brushed_alu", (0.72, 0.72, 0.74), metal=1.0, rough=0.28, **{"Anisotropic": 0.7})
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1, 400, 1)  # stretched noise = brush lines
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 30
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.2, 0.36
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        return m

    gold = staticmethod(lambda: M.grain(M.principled("gold", (1.0, 0.77, 0.34), metal=1.0, rough=0.3), 2500, 0.07, 0.004))
    copper = staticmethod(lambda: M.principled("copper", (0.95, 0.55, 0.38), metal=1.0, rough=0.28))
    black_plastic = staticmethod(lambda: M.grain(M.principled("black_plastic", (0.012, 0.012, 0.013), rough=0.55, **{"Coat Weight": 0.3, "Coat Roughness": 0.15}), 700, 0.06, 0.015))
    rubber = staticmethod(lambda: M.grain(M.principled("rubber", (0.03, 0.03, 0.032), rough=0.8), 900, 0.05, 0.03))
    glass = staticmethod(lambda: M.principled("glass", (0.9, 0.92, 0.95), rough=0.03, **{"Transmission Weight": 1.0, "IOR": 1.5}))
    solder_mask = staticmethod(lambda: M.grain(M.principled("pcb", (0.02, 0.12, 0.06), rough=0.3, **{"Coat Weight": 0.5}), 400, 0.05, 0.01))

    @staticmethod
    def glow(name, color=SAFFRON, strength=0.0):
        """Pure emission (field lines, tubes, LEDs). Returns (material, strength socket)."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*color, 1)
        em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        return m, em.inputs["Strength"]

    @staticmethod
    def screen(name, color=(0.08, 0.1, 0.16), strength=2.0, image=None):
        """Display glass: emissive colour or an image (a UI still) under a glossy coat."""
        m = M.principled(name, (0, 0, 0), rough=0.25, **{"Coat Weight": 1.0, "Coat Roughness": 0.03})
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Emission Strength"].default_value = strength
        if image and os.path.exists(image):
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = bpy.data.images.load(image)
            nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        else:
            b.inputs["Emission Color"].default_value = (*color, 1)
        return m, b.inputs["Emission Strength"]

    @staticmethod
    def image(name, path, emission=0.0):
        """A ChatGPT still (PNG with alpha) on a plane: cut-outs placed in real 3D space."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(path)
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Roughness"].default_value = 0.5
        if emission:
            nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emission
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        return m, tx.image

    @staticmethod
    def sweep(mat, color=SAFFRON):
        """Bright arc sweeping around the object's Z axis = current flowing in a loop. Returns (power socket, mapping)."""
        nt = mat.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (*color, 1)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        gr = nt.nodes.new("ShaderNodeTexGradient")
        gr.gradient_type = "RADIAL"
        nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        e = cr.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.25, 0.25, 0.25, 1)
        e[1].position, e[1].color = 0.80, (0.25, 0.25, 0.25, 1)
        e.new(0.97).color = (6, 6, 6, 1)
        e.new(1.0).color = (0.25, 0.25, 0.25, 1)
        nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
        pw = nt.nodes.new("ShaderNodeValue")
        pw.outputs[0].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(cr.outputs["Color"], mul.inputs[0])
        nt.links.new(pw.outputs[0], mul.inputs[1])
        nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
        return pw.outputs[0], mp

    @staticmethod
    def edge_glow(obj, w, h, r=0.3, color=SAFFRON, strength=0.0, wire=0.03):
        """Saffron glowing outline round a plate (the exploded-view look). Thin emissive curve on the rim,
        parented to obj. Returns (outline object, strength socket) so the glow can be keyframed."""
        m, s = M.glow(obj.name + "_edge_mat", color, strength)
        pts = [(x, y, 0.0) for x, y in rrect_pts(w, h, max(r, 0.01), 8)]
        ol = parts.curve(obj.name + "_edge", pts, wire, 2, cyclic=True, mat=m)
        ol.parent = obj
        return ol, s


# ------------------------------------------------------------------ parts
import bmesh  # noqa: E402


def rrect_pts(w, h, r, seg=10):
    pts = []
    for cx, cy, a0 in [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


class parts:
    @staticmethod
    def slab(name, w, h, t, r=0.0, bevel=0.0, mat=None, seg=10):
        """Rounded-rectangle plate, centred, thickness t along Z. The base of cards, boards, phones, layers."""
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        pts = rrect_pts(w, h, max(r, 1e-4), seg) if r > 0 else [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
        f = bm.faces.new([bm.verts.new((x, y, -t / 2)) for x, y in pts])
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in ext["geom"]:
            if isinstance(v, bmesh.types.BMVert):
                v.co.z += t
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        if bevel > 0:
            m = ob.modifiers.new("bevel", "BEVEL")
            m.width, m.segments, m.limit_method = bevel, 3, "ANGLE"
            m.angle_limit = math.radians(50)
            m.harden_normals = True
        for p in me.polygons:
            p.use_smooth = True
        if mat:
            me.materials.append(mat)
        return ob

    @staticmethod
    def curve(name, pts, depth, res=4, cyclic=False, mat=None):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = depth, res, True
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1)
        sp.use_cyclic_u = cyclic
        ob = bpy.data.objects.new(name, cu)
        bpy.context.collection.objects.link(ob)
        if mat:
            cu.materials.append(mat)
        return ob

    @staticmethod
    def card(name="card", mat=None):
        """ISO ID-1 card 8.56 x 5.398 x 0.076 cm with a gold contact pad."""
        body = parts.slab(name, 8.56, 5.398, 0.076, 0.318, 0.01, mat or M.black_plastic())
        pad = parts.slab(name + "_pad", 1.2, 1.0, 0.02, 0.12, 0.004, M.gold())
        pad.location = (-8.56 / 2 + 1.6, 0.45, 0.04)
        pad.parent = body
        return body

    @staticmethod
    def chip(name="chip", w=1.4, pins=8, mat=None):
        """Square IC package with gull-wing pins on four sides and a laser-etched top."""
        body = parts.slab(name, w, w, 0.18, 0.03, 0.01, mat or M.black_plastic())
        g = M.gold() if not bpy.data.materials.get("pin_metal") else bpy.data.materials["pin_metal"]
        g.name = "pin_metal"
        pitch = w * 0.8 / pins
        for side in range(4):
            for i in range(pins):
                p = parts.slab(f"{name}_pin{side}_{i}", 0.06, 0.22, 0.03, 0, 0, g)
                off = -w * 0.4 + pitch * (i + 0.5)
                ang = side * math.pi / 2
                d = w / 2 + 0.08
                p.location = (math.cos(ang) * d - math.sin(ang) * off, math.sin(ang) * d + math.cos(ang) * off, -0.06)
                p.rotation_euler.z = ang + math.pi / 2
                p.parent = body
        return body

    @staticmethod
    def pcb_board(name="pcb", w=10, h=7, chips=3, seed=4):
        """Green board with copper traces and a few chips: the 'inside of the device' shot."""
        import random
        R = random.Random(seed)
        board = parts.slab(name, w, h, 0.16, 0.2, 0.02, M.solder_mask())
        cu = M.copper()
        for i in range(26):
            x0, y0 = R.uniform(-w / 2 + 0.5, w / 2 - 0.5), R.uniform(-h / 2 + 0.5, h / 2 - 0.5)
            x1 = x0 + R.choice([-1, 1]) * R.uniform(0.8, 3)
            y1 = y0 + R.choice([-1, 1]) * R.uniform(0.3, 1.5)
            pts = [(x0, y0, 0.09), (x1, y0, 0.09), (x1 + (y1 - y0) * 0.0, y1, 0.09)]
            tr = parts.curve(f"{name}_trace{i}", pts, 0.025, 1, mat=cu)
            tr.parent = board
        for i in range(chips):
            c = parts.chip(f"{name}_ic{i}", R.uniform(1.0, 2.0))
            c.location = (R.uniform(-w / 3, w / 3), R.uniform(-h / 3, h / 3), 0.18)
            c.parent = board
        return board

    @staticmethod
    def coil(name="coil", w=8.0, h=5.0, turns=5, pitch=0.09, wire=0.016, z=0.0, mat=None):
        """Flat rectangular spiral antenna (cards, phones, wireless chargers)."""
        pts = []
        for t in range(turns):
            m = t * pitch
            for x, y in rrect_pts(w - 2 * m, h - 2 * m, max(0.05, 0.25 - t * 0.03), 6):
                pts.append((x, y, z))
        return parts.curve(name, pts, wire, 3, mat=mat or M.copper())

    @staticmethod
    def server(name="server", units=8, w=48, d=60, u_h=4.4):
        """Rack of 1U servers with status LEDs, standing on z=0. Returns (rack, [led strength sockets])."""
        H = units * u_h + 4
        bp = M.black_plastic()
        rack = parts.slab(name, w + 4, d, H, 0.6, 0.2, bp)
        rack.location.z = H / 2
        leds = []
        alu = M.brushed_alu()
        for i in range(units):
            zc = -H / 2 + 2 + u_h * (i + 0.5)
            fr = parts.slab(f"{name}_u{i}", w, 1.0, u_h - 0.5, 0.15, 0.05, alu)
            fr.location = (0, -d / 2 - 0.5, zc)
            fr.parent = rack
            for j in range(3):
                m, s = M.glow(f"{name}_led{i}_{j}", SAFFRON if j == 0 else (0.25, 1.0, 0.45), 0.6)
                led = parts.slab(f"{name}_ledo{i}_{j}", 0.5, 0.3, 0.5, 0.1, 0, m)
                led.location = (w / 2 - 3 - j * 1.4, -d / 2 - 1.1, zc)
                led.parent = rack
                leds.append(s)
            for v in range(max(0, int((w - 9) / 4.2))):   # vent slots
                sl = parts.slab(f"{name}_vent{i}_{v}", 3.2, 0.3, 0.5, 0.1, 0, bp)
                sl.location = (-w / 2 + 4 + v * 4.2, -d / 2 - 1.05, zc)
                sl.parent = rack
        return rack, leds

    @staticmethod
    def phone(name="phone", screen_img=None):
        body = parts.slab(name, 7.1, 14.7, 0.8, 1.0, 0.08, M.brushed_alu())
        sm, s = M.screen(name + "_screen_mat", image=screen_img)
        scr = parts.slab(name + "_screen", 6.7, 14.3, 0.02, 0.85, 0, sm)
        scr.location = (0, 0, 0.41)
        scr.parent = body
        return body, s

    @staticmethod
    def image_plane(name, path, height=10.0, emission=0.0):
        """ChatGPT cut-out as a real object in the scene (keeps its aspect ratio)."""
        m, im = M.image(name + "_mat", path, emission)
        w = height * im.size[0] / max(1, im.size[1])
        ob = parts.slab(name, w, height, 0.001, 0, 0, m)
        me = ob.data
        uv = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (co.x / w + 0.5, co.y / height + 0.5)
        return ob

    @staticmethod
    def tube(name, a, b, radius=0.08, bend=0.25, steps=24, mat=None):
        """Curved connector between two points (data path). Returns (object, list of points along it)."""
        a, b = Vector(a), Vector(b)
        mid = (a + b) / 2 + Vector((0, 0, (b - a).length * bend))
        pts = []
        for i in range(steps + 1):
            t = i / steps
            p = a * (1 - t) ** 2 + mid * 2 * t * (1 - t) + b * t * t
            pts.append(tuple(p))
        return parts.curve(name, pts, radius, 3, mat=mat), pts

    @staticmethod
    def pulse(name, path_pts, f0, f1, radius=0.25, color=SAFFRON, strength=40.0):
        """Glowing packet travelling along path_pts from frame f0 to f1 (linear), hidden outside."""
        m, s = M.glow(name + "_mat", color, strength)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=16, ring_count=8)
        ob = bpy.context.active_object
        ob.name = name
        ob.data.materials.append(m)
        n = len(path_pts) - 1
        with linear():
            for i, p in enumerate(path_pts):
                key(ob, "location", round(f0 + (f1 - f0) * i / n), Vector(p))
        for f, v in ((f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0)):
            ob.scale = (v, v, v)
            ob.keyframe_insert("scale", frame=f)
        return ob


# ------------------------------------------------------------------ tracks for the 2D engine
def export_tracks(sc, objs, out):
    """Write <out>/tracks.json: {"fps":30, "tracks": {name: [[x, y], ...] per frame}} in 0-1 frame coords (y down)."""
    from bpy_extras.object_utils import world_to_camera_view
    tracks = {o.name: [] for o in objs}
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        for o in objs:
            p = world_to_camera_view(sc, sc.camera, o.matrix_world.translation)
            tracks[o.name].append([round(p.x, 4), round(1 - p.y, 4)])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "tracks.json"), "w") as f:
        json.dump({"fps": FPS, "tracks": tracks}, f)
    sc.frame_set(sc.frame_start)


# ------------------------------------------------------------------ render
def add_bloom(sc, strength=0.6):
    try:
        if hasattr(sc, "compositing_node_group"):  # Blender 5.x
            ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
            sc.compositing_node_group = ng
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            out = ng.nodes.new("NodeGroupOutput")
            for nm, v in (("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", 1.0), ("Strength", strength), ("Size", 0.6)):
                if nm in gl.inputs:
                    gl.inputs[nm].default_value = v
            ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
            ng.links.new(gl.outputs["Image"], out.inputs[0])
        else:
            sc.use_nodes = True
            nt = sc.node_tree
            gl = nt.nodes.new("CompositorNodeGlare")
            gl.glare_type, gl.threshold = "FOG_GLOW", 1.0
            nt.links.new(nt.nodes["Render Layers"].outputs["Image"], gl.inputs["Image"])
            nt.links.new(gl.outputs["Image"], nt.nodes["Composite"].inputs["Image"])
    except Exception as e:  # never fail a render over a glow
        print("bloom skipped:", repr(e))


def setup_render(sc, a):
    r = sc.render
    r.resolution_percentage = 40 if a.preview else 100
    if a.res_scale:
        r.resolution_percentage = int(a.res_scale * 100)
    if a.eevee:
        for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                r.engine = eng
                break
            except TypeError:
                pass
        sc.eevee.taa_render_samples = a.samples or 64
    else:
        r.engine = "CYCLES"
        cy = sc.cycles
        cy.samples = a.samples or (16 if a.preview else 160)
        cy.use_denoising = True
        cy.max_bounces, cy.transmission_bounces, cy.glossy_bounces = 8, 8, 4
        cy.caustics_reflective = cy.caustics_refractive = False
        cy.blur_glossy = 1.0
        if a.gpu:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for t in ("OPTIX", "CUDA", "HIP", "METAL"):
                try:
                    prefs.compute_device_type = t
                    prefs.refresh_devices()
                    if any(d.type == t for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = d.type == t
                        cy.device = "GPU"
                        print("GPU:", t)
                        break
                except Exception:
                    pass
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.5
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in looks else "None"
    r.use_motion_blur = not a.preview
    r.motion_blur_shutter = 0.4
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    add_bloom(sc)


def render(a, sc, track_objs=()):
    setup_render(sc, a)
    out = a.out if a.out.endswith(("/", "\\")) else a.out + "/"
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
    if track_objs and not a.no_tracks and (a.anim or a.stills):
        export_tracks(sc, track_objs, bpy.path.abspath(out))
    for f in a.stills or []:
        sc.frame_set(f)
        sc.render.filepath = f"{out}{a.aspect}_still_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
    if a.anim:
        sc.render.filepath = out
        bpy.ops.render.render(animation=True)
