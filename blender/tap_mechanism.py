"""Tap-to-pay mechanism: photoreal 3D one-take (Blender 5.x, Cycles).

Builds the whole scene from code (no external assets), so it renders the same on any machine.
Story (30 fps, 720 frames = 24 s):
  A   0- 90  Hero: the card floats, slow push-in.                      "Your card has no battery."
  B  90-270  Exploded view: back overlay, inlay with copper antenna, front overlay, chip module
             lifts and tilts to show the die and the two antenna pads under it.
  C 270-345  Hold on the coil: it is one copper wire, 5 turns, both ends wired to the chip.
  D 345-430  Layers close up, card moves down toward the terminal, terminal revealed.
  E 430-540  The terminal's reader coil drives a 13.56 MHz magnetic field (field lines grow).
             Card enters the field: current is induced in the coil, the chip wakes up.
  F 540-650  Exchange: terminal sends commands (saffron pulses), card answers by load
             modulation (white pulses), the 4 EMV status lights come on one by one.
  G 650-720  All 4 lights green, approved. Field relaxes, card lifts away.

Run:
  blender -b -P blender/tap_mechanism.py -- --out C:/Users/vijay/Videos/tap3d/frames/ --anim
  blender -b -P blender/tap_mechanism.py -- --preview --stills 45 200 300 500 600 700 --out out/
  python blender/tap_mechanism.py -- ...        (same, with the `bpy` pip module)
Options: --preview (half res, few samples), --samples N, --res-scale F, --save file.blend,
         --gpu (use OptiX/CUDA), --eevee, --frames START END.
"""
import math
import sys
import argparse

import bpy
import bmesh
from mathutils import Vector

SAFFRON = (1.0, 0.42, 0.17)
FPS = 30
END = 720

# ------------------------------------------------------------------ helpers

def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="//render/")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--stills", type=int, nargs="*")
    p.add_argument("--anim", action="store_true")
    p.add_argument("--frames", type=int, nargs=2)
    p.add_argument("--samples", type=int)
    p.add_argument("--res-scale", type=float)
    p.add_argument("--save")
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--eevee", action="store_true")
    return p.parse_args(argv)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def fcurves_of(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:  # Blender 4.4+ layered actions
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves) if cb else []
    except Exception:
        return list(getattr(act, "fcurves", []))


def key(obj, path, frame, value=None, index=-1, interp=None):
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        else:
            setattr(obj, path, value) if not hasattr(getattr(obj, path), "__len__") else setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)
    if interp:
        for fc in fcurves_of(obj.id_data if hasattr(obj, "id_data") else obj):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == frame:
                    kp.interpolation = interp


def keys(obj, path, pairs, interp=None):
    for f, v in pairs:
        key(obj, path, f, v, interp=interp)


def node_key(sock, frame, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def rrect_pts(w, h, r, seg=10):
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
               (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cx, cy, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, w, h, t, r, bevel=0.0, seg=10):
    """Rounded-rectangle plate, centred, thickness t along Z."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -t / 2)) for x, y in rrect_pts(w, h, r, seg)]
    f = bm.faces.new(vs)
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
        m.width = bevel
        m.segments = 3
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(50)
        m.harden_normals = True
    for p in me.polygons:
        p.use_smooth = True
    return ob


def curve_obj(name, pts, depth, res=4, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = depth
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    return ob


def parent(child, par):
    child.parent = par
    child.matrix_parent_inverse = par.matrix_world.inverted()


# ------------------------------------------------------------------ materials

def principled(name, color, metal=0.0, rough=0.5, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def add_grain(mat, scale=900.0, amount=0.08, bump=0.02):
    """Micro roughness variation + fine bump so surfaces don't look CG-perfect."""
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


def emissive_sweep(mat, color, base_strength_sock_name="power"):
    """Emission = power * (glow + bright arc sweeping around the object's Z axis).
    The arc is the visual for current circulating in a coil. Returns (power socket, mapping node)."""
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
    pw.name = base_strength_sock_name
    pw.outputs[0].default_value = 0.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(cr.outputs["Color"], mul.inputs[0])
    nt.links.new(pw.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    return pw.outputs[0], mp


def glow_mat(name, color, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m, em.inputs["Strength"], mix.inputs["Fac"]


# ------------------------------------------------------------------ scene

def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.scale_length = 0.01  # 1 BU = 1 cm (physically right depth of field)
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    if a.frames:
        sc.frame_start, sc.frame_end = a.frames

    # world: near-black with a faint warm gradient so reflections have something to show
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.004, 0.0035, 0.003, 1)
    bg.inputs["Strength"].default_value = 1.0

    # ---------------- materials
    m_black = add_grain(principled("card_black", (0.018, 0.017, 0.016), rough=0.42,
                                   **{"Coat Weight": 0.35, "Coat Roughness": 0.12}), 700, 0.06, 0.015)
    m_back = add_grain(principled("card_back", (0.012, 0.012, 0.012), rough=0.55), 700, 0.06, 0.01)
    m_pvc = principled("inlay_pvc", (0.92, 0.9, 0.86), rough=0.18,
                       **{"Transmission Weight": 1.0, "IOR": 1.54})
    m_gold = add_grain(principled("gold", (1.0, 0.77, 0.34), metal=1.0, rough=0.3), 2500, 0.07, 0.004)
    m_copper = principled("copper", (0.95, 0.55, 0.38), metal=1.0, rough=0.28)
    coil_power, coil_map = emissive_sweep(m_copper, SAFFRON)
    m_epoxy = principled("epoxy", (0.01, 0.01, 0.012), rough=0.25, **{"Coat Weight": 0.6})
    m_glob = principled("epoxy_clear", (0.75, 0.55, 0.35), rough=0.05,
                        **{"Transmission Weight": 1.0, "IOR": 1.5})
    m_die = principled("die", (0.06, 0.07, 0.1), metal=0.6, rough=0.15)
    db = m_die.node_tree.nodes["Principled BSDF"]
    db.inputs["Emission Color"].default_value = (*SAFFRON, 1)
    die_glow = db.inputs["Emission Strength"]
    m_print = principled("print", (0.55, 0.55, 0.55), rough=0.5)
    m_term = add_grain(principled("terminal", (0.022, 0.022, 0.024), rough=0.5), 600, 0.07, 0.02)
    m_key = add_grain(principled("keys", (0.05, 0.05, 0.055), rough=0.65), 900, 0.05, 0.02)
    m_glass = principled("screen_glass", (0.0, 0.0, 0.0), rough=0.04, **{"Coat Weight": 1.0})
    m_screen = principled("screen_ui", (0.0, 0.0, 0.0), rough=0.3)
    sb = m_screen.node_tree.nodes["Principled BSDF"]
    sb.inputs["Emission Color"].default_value = (0.08, 0.1, 0.16, 1)
    screen_glow = sb.inputs["Emission Strength"]
    m_tcoil = principled("reader_coil", (0.95, 0.55, 0.38), metal=1.0, rough=0.3)
    tcoil_power, tcoil_map = emissive_sweep(m_tcoil, SAFFRON, "tpower")

    # ---------------- CARD (ISO/IEC 7810 ID-1: 85.60 x 53.98 x 0.76 mm, r 3.18 mm)
    W, H, R = 8.56, 5.398, 0.318
    card = bpy.data.objects.new("CARD", None)
    bpy.context.collection.objects.link(card)

    back = slab("back_overlay", W, H, 0.024, R, bevel=0.006)
    back.data.materials.append(m_back)
    inlay = slab("inlay", W, H, 0.03, R, bevel=0.004)
    inlay.data.materials.append(m_pvc)
    front = slab("front_overlay", W, H, 0.024, R, bevel=0.006)
    front.data.materials.append(m_black)

    # chip module position (ISO 7816-2 contact area: left side, slightly above centre)
    CX, CY = -W / 2 + 1.0 + 0.6, 0.45
    cutter = slab("chip_cavity", 1.24, 1.14, 0.3, 0.12)
    cutter.location = (CX, CY, 0)
    cutter.hide_render = True
    cutter.hide_viewport = True
    for ob in (front,):
        bo = ob.modifiers.new("cavity", "BOOLEAN")
        bo.object = cutter
        bo.operation = "DIFFERENCE"
        ob.modifiers.move(len(ob.modifiers) - 1, 0)

    # contactless symbol printed on the front (4 arcs)
    sym = bpy.data.objects.new("contactless_symbol", None)
    bpy.context.collection.objects.link(sym)
    for i in range(4):
        rr = 0.16 + i * 0.11
        pts = [(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), 0)
               for a in range(-38, 39, 4)]
        arc = curve_obj(f"sym_arc{i}", pts, 0.018, 2)
        arc.data.materials.append(m_print)
        arc.parent = sym
    sym.location = (CX + 1.35, CY, 0.013)
    sym.scale = (1, 1, 0.2)
    sym.parent = front

    # antenna coil: 5 turns of copper wire round the perimeter, embedded in the inlay.
    # Inner end goes straight to the module pad; outer end crosses the turns on a bridge.
    turns, pitch, margin, wr = 5, 0.09, 0.32, 0.016
    path = []
    for t in range(turns):
        m = margin + t * pitch
        w2, h2 = W / 2 - m, H / 2 - m
        r = max(0.05, 0.25 - t * 0.03)
        pts = rrect_pts(2 * w2, 2 * h2, r, 6)
        # start each turn on the left edge, below the chip, and go round once
        k = min(range(len(pts)), key=lambda i: (pts[i][0] + w2) ** 2 + (pts[i][1] + 0.6) ** 2)
        ring = pts[k:] + pts[:k]
        path += [(x, y, 0) for x, y in ring]
    # inner end -> pad B under the module
    last = path[-1]
    path += [(last[0], CY - 0.25, 0), (CX - 0.25, CY - 0.25, 0)]
    coil = curve_obj("antenna_coil", path, wr, 3)
    coil.data.materials.append(m_copper)
    # outer start -> bridge over the 5 turns -> pad A under the module
    s = path[0]
    lead = curve_obj("antenna_lead", [
        (s[0], s[1], 0), (s[0] - 0.05, s[1] - 0.1, 0.0),
        (-W / 2 + margin - 0.06, s[1] - 0.15, 0.0),
        (-W / 2 + margin - 0.06, s[1] - 0.2, 0.03),
        (-W / 2 + margin + turns * pitch + 0.05, s[1] - 0.2, 0.03),
        (-W / 2 + margin + turns * pitch + 0.1, s[1] - 0.2, 0.0),
        (CX + 0.25, CY - 0.25, 0)], wr, 3)
    lead.data.materials.append(m_copper)
    pads = []
    for px in (CX - 0.25, CX + 0.25):
        pd = slab("antenna_pad", 0.16, 0.16, 0.02, 0.03)
        pd.location = (px, CY - 0.25, 0.006)
        pd.data.materials.append(m_gold)
        pads.append(pd)

    # chip module: gold contact plate (8 contacts) + epoxy glob with the silicon die underneath
    chip = bpy.data.objects.new("CHIP_MODULE", None)
    bpy.context.collection.objects.link(chip)
    plate = slab("contact_substrate", 1.18, 1.08, 0.012, 0.11)
    plate.data.materials.append(m_epoxy)
    plate.parent = chip
    gap = 0.03
    cw, ch = (1.18 - 3 * gap) / 2, (1.08 - 5 * gap) / 4
    for ix in range(2):
        for iy in range(4):
            c = slab(f"contact_{ix}{iy}", cw, ch, 0.008, 0.05 if iy in (0, 3) else 0.015, bevel=0.002)
            c.location = ((ix - 0.5) * (cw + gap), (iy - 1.5) * (ch + gap), 0.01)
            c.data.materials.append(m_gold)
            c.parent = chip
    cen = slab("contact_centre", 0.36, 0.5, 0.009, 0.06, bevel=0.002)
    cen.location = (0, 0, 0.012)
    cen.data.materials.append(m_gold)
    cen.parent = chip
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.4, segments=48, ring_count=24, location=(0, 0, -0.008))
    glob = bpy.context.object
    glob.name = "epoxy_glob"
    glob.scale = (1, 1, 0.2)
    bm = bmesh.new(); bm.from_mesh(glob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.001], context="VERTS")
    bm.to_mesh(glob.data); bm.free()
    glob.data.materials.append(m_glob)
    glob.parent = chip
    for p in glob.data.polygons:
        p.use_smooth = True
    die = slab("silicon_die", 0.34, 0.34, 0.02, 0.01)
    die.location = (0, 0, -0.035)
    die.data.materials.append(m_die)
    die.parent = chip
    for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1)]):
        p0 = (dx * 0.14, dy * 0.14, -0.045)
        p1 = (dx * 0.3, dy * 0.32, -0.008)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, -0.075)
        bw = curve_obj(f"bond_wire{i}", [p0, mid, p1], 0.004, 2)
        bw.data.splines[0].type = "NURBS"
        bw.data.splines[0].use_endpoint_u = True
        bw.data.splines[0].order_u = 3
        bw.data.materials.append(m_gold)
        bw.parent = chip
    for px in (-0.25, 0.25):
        mp_ = slab("module_pad", 0.16, 0.16, 0.012, 0.03)
        mp_.location = (px, -0.25, -0.012)
        mp_.data.materials.append(m_gold)
        mp_.parent = chip
    chip.location = (CX, CY, 0.025)

    for ob in (back, inlay, front, coil, lead, *pads, chip, cutter):
        ob.parent = card

    # ---------------- TERMINAL (countertop POS, lying flat, screen up)
    term = bpy.data.objects.new("TERMINAL", None)
    bpy.context.collection.objects.link(term)
    TW, TH, TT = 8.2, 17.5, 2.2
    body = slab("terminal_body", TW, TH, TT, 1.2, bevel=0.35, seg=14)
    body.location = (0, 0, TT / 2)
    body.data.materials.append(m_term)
    body.parent = term
    SCY = 4.2  # screen centre (y). The reader antenna sits under the screen glass.
    bezel = slab("screen_glass", TW - 1.0, 6.6, 0.06, 0.6, bevel=0.03)
    bezel.location = (0, SCY, TT + 0.01)
    bezel.data.materials.append(m_glass)
    bezel.parent = term
    scr = slab("screen_ui", TW - 1.8, 5.4, 0.01, 0.25)
    scr.location = (0, SCY, TT + 0.045)
    scr.data.materials.append(m_screen)
    scr.parent = term
    # contactless logo on screen (emissive arcs, part of the screen UI)
    m_ui, ui_str, _ = glow_mat("ui_logo", (1.0, 1.0, 1.0), 0.0)
    for i in range(4):
        rr = 0.35 + i * 0.28
        pts = [(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), 0)
               for a in range(-40, 41, 4)]
        arc = curve_obj(f"ui_arc{i}", pts, 0.05, 2)
        arc.location = (-0.7, SCY, TT + 0.06)
        arc.data.materials.append(m_ui)
        arc.parent = term
    # reader coil under the glass (shown when the body goes x-ray), 3 turns
    rpts = []
    for t in range(3):
        m = 0.4 + t * 0.22
        rp = rrect_pts(TW - 1.0 - 2 * m, 6.6 - 2 * m, 0.5, 8)
        rpts += [(x, y, 0) for x, y in rp]
    rcoil = curve_obj("reader_coil", rpts, 0.03, 3)
    rcoil.location = (0, SCY, TT - 0.15)
    rcoil.data.materials.append(m_tcoil)
    rcoil.parent = term
    # 4 EMV contactless status lights above the screen
    leds = []
    for i in range(4):
        mled, s_led, _ = glow_mat(f"led{i}", (0.1, 1.0, 0.35), 0.0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.06, location=((i - 1.5) * 0.7, SCY - 3.75, TT + 0.02))
        led = bpy.context.object
        led.name = f"status_led{i}"
        led.data.materials.append(mled)
        led.parent = term
        leds.append(s_led)
    # keypad 3x4 + 3 function keys
    for r_ in range(4):
        for c_ in range(3):
            k = slab(f"key{r_}{c_}", 1.9, 1.15, 0.25, 0.3, bevel=0.08, seg=8)
            k.location = ((c_ - 1) * 2.3, -1.4 - r_ * 1.5, TT + 0.05)
            k.data.materials.append(m_key)
            k.parent = term
    for c_, col in enumerate([(0.6, 0.05, 0.04), (0.75, 0.6, 0.05), (0.05, 0.45, 0.12)]):
        mk = principled(f"fkey{c_}", col, rough=0.55)
        k = slab(f"fkey{c_}", 1.9, 1.0, 0.25, 0.3, bevel=0.08, seg=8)
        k.location = ((c_ - 1) * 2.3, -7.6, TT + 0.05)
        k.data.materials.append(mk)
        k.parent = term

    # ---------------- 13.56 MHz field: near-field lines of the reader loop (magnetic dipole,
    # r = L sin^2(theta)); upper half only, rising through the coil and returning outside it.
    field_objs = []
    m_field, field_str, field_alpha = glow_mat("field", SAFFRON, 0.0, 0.0)
    for L in (2.6, 3.8, 5.0):
        for k in range(8):
            phi = 2 * math.pi * (k + 0.5 * (L > 3)) / 8
            pts = []
            for i in range(60):
                th = 0.10 + (math.pi / 2 - 0.10) * i / 59
                r = L * math.sin(th) ** 2
                rho, z = r * math.sin(th), r * math.cos(th)
                pts.append((rho * math.cos(phi) * 0.75, rho * math.sin(phi), z))
            fl = curve_obj(f"fieldline_{L}_{k}", pts, 0.008, 2)
            fl.data.bevel_factor_mapping_end = "SPLINE"
            fl.location = (0, SCY, TT + 0.1)
            fl.data.materials.append(m_field)
            fl.parent = term
            field_objs.append(fl)
    # expanding rings in the reader plane = the field oscillating (visual cue, not to scale)
    rings = []
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.015, major_segments=96,
                                         minor_segments=8, location=(0, SCY, TT + 0.12))
        rg = bpy.context.object
        rg.name = f"field_ring{i}"
        mr_, s_r, a_r = glow_mat(f"ring{i}", SAFFRON, 0.0, 0.0)
        rg.data.materials.append(mr_)
        rg.parent = term
        rings.append((rg, s_r, a_r))

    # data pulses
    pulses = []
    for i in range(8):
        down = i % 2 == 0  # terminal -> card (commands) are saffron, card -> terminal white
        col = SAFFRON if down else (0.85, 0.92, 1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, segments=24, ring_count=12)
        bpy.context.object.scale = (1, 1, 2.2)
        pu = bpy.context.object
        pu.name = f"pulse{i}"
        mp_, s_p, _ = glow_mat(f"pulse{i}", col, 0.0)
        pu.data.materials.append(mp_)
        pulses.append((pu, s_p, down))

    # ---------------- lights
    def area(name, loc, rot, size, power, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = size
        ld.energy = power
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(x) for x in rot]
        bpy.context.collection.objects.link(lo)
        return lo, ld

    # light rig follows the subject (card hero spot -> terminal). Lights aim at the rig origin.
    rig = bpy.data.objects.new("LIGHT_RIG", None)
    bpy.context.collection.objects.link(rig)
    def aimed(name, off, size, power, color):
        lo, ld = area(name, off, (0, 0, 0), size, power, color)
        lo.parent = rig
        c = lo.constraints.new("TRACK_TO")
        c.target = rig
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        return lo, ld
    # key: warm strip high on the left, behind the subject -> grazing light, no flat mirror flare
    key_l, key_d = aimed("key_warm", (-16, 10, 12), (3, 14), 5000, (1.0, 0.66, 0.4))
    # rim: saffron, right-back, gives the orange edge line from the approved still
    rim_l, rim_d = aimed("rim_saffron", (15, 14, 5), (2, 12), 6000, SAFFRON)
    # fill: very low, cool, from the camera side so the blacks keep some shape
    fill_l, _ = aimed("fill_cool", (5, -20, 6), (16, 16), 250, (0.7, 0.8, 1.0))
    # kicker under the subject for the gold/copper reflections
    kick_l, _ = aimed("kicker", (-4, -6, -10), (8, 3), 900, (1.0, 0.75, 0.5))

    # ---------------- camera rig
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = 42
    cam_d.sensor_fit = "VERTICAL"
    cam_d.sensor_height = 36
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = 8.0
    cam = bpy.data.objects.new("CAM", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    tgt = bpy.data.objects.new("CAM_TARGET", None)
    bpy.context.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    cam_d.dof.focus_object = tgt

    # ================================================================ ANIMATION
    B = "BEZIER"
    D = math.radians
    CARD_HI = Vector((-32.0, SCY, 9.0))            # hero spot: 32 cm left of the terminal, out of frame
    CARD_TAP = Vector((0.4, SCY + 0.2, TT + 2.3))  # ~2.3 cm above the reader: inside NFC range

    # card
    keys(rig, "location", [(1, CARD_HI), (345, CARD_HI), (440, CARD_TAP), (720, CARD_TAP)])
    keys(card, "location", [(1, CARD_HI), (345, CARD_HI), (440, CARD_TAP + Vector((0, 0, 4.5))),
                            (475, CARD_TAP), (660, CARD_TAP + Vector((0, 0, -0.1))),
                            (720, CARD_TAP + Vector((-0.6, 1.0, 3.2)))])
    keys(card, "rotation_euler", [(1, (D(26), D(-6), D(-18))), (90, (D(24), D(-3), D(-12))),
                                  (130, (D(8), 0, D(-8))), (330, (D(8), 0, D(-4))), (360, (D(14), 0, D(-6))),
                                  (440, (D(6), D(2), D(-6))), (475, (D(-2), D(1), D(-4))),
                                  (660, (D(-2), D(1), D(-4))), (720, (D(14), D(-6), D(-12)))])

    # explode (local z offsets inside the card)
    def explode(ob, off, f_open=(110, 200), f_close=(345, 400), base=0.0):
        p0 = Vector((ob.location.x, ob.location.y, base))
        p1 = p0 + Vector(off)
        keys(ob, "location", [(f_open[0], p0), (f_open[1], p1), (f_close[0], p1), (f_close[1], p0)])
    # staircase: front overlay up and back, back overlay down and forward, so every layer is seen
    explode(back, (0, -2.4, -2.2), (110, 190), (350, 400), -0.027)
    explode(front, (0, 2.6, 2.2), (120, 200), (345, 395), 0.027)
    for ob in (coil, lead, *pads):
        explode(ob, (0, 0, 0))
    explode(chip, (-3.4, 0.2, 4.0), (150, 225), (335, 392), 0.025)
    # flip the module over (-125 deg) so its underside faces the camera: die in clear epoxy + 2 antenna pads
    keys(chip, "rotation_euler", [(150, (0, 0, 0)), (225, (D(-125), 0, D(-10))),
                                  (300, (D(-125), 0, D(8))), (330, (D(-125), 0, 0)), (392, (0, 0, 0))])

    # coil current sweep: mapping z rotation runs continuously (linear)
    for mp in (coil_map, tcoil_map):
        r = mp.inputs["Rotation"]
        r.default_value = (0, 0, 0)
        r.keyframe_insert("default_value", frame=1)
        r.default_value = (0, 0, math.radians(360 * 18))
        r.keyframe_insert("default_value", frame=END)
    for idb in (m_copper.node_tree, m_tcoil.node_tree):
        for fc in fcurves_of(idb):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    # coil highlight during exploded hold (gentle), then induced current when tapped
    for f, v in [(1, 0.0), (240, 0.0), (270, 1.2), (330, 1.2), (360, 0.0), (480, 0.0), (500, 3.0),
                 (650, 3.0), (690, 0.0)]:
        node_key(coil_power, f, v)
    for f, v in [(1, 0.0), (400, 0.0), (430, 2.5), (650, 2.5), (700, 0.4)]:
        node_key(tcoil_power, f, v)
    for f, v in [(1, 0.0), (225, 0.0), (250, 0.8), (320, 0.8), (345, 0.0), (495, 0.0), (505, 4.0),
                 (520, 1.5), (650, 1.5), (690, 0.0)]:
        node_key(die_glow, f, v)
    for f, v in [(1, 0.0), (400, 0.0), (420, 1.5), (720, 1.5)]:
        node_key(screen_glow, f, v * 0.6)
        node_key(ui_str, f, v * 3)

    # terminal body turns partly see-through so the reader coil is visible (x-ray)
    tb = m_term.node_tree.nodes["Principled BSDF"]
    for f, v in [(1, 1.0), (415, 1.0), (440, 0.35), (640, 0.35), (680, 1.0)]:
        node_key(tb.inputs["Alpha"], f, v)
    gb = m_glass.node_tree.nodes["Principled BSDF"]
    for f, v in [(1, 1.0), (415, 1.0), (440, 0.4), (640, 0.4), (680, 1.0)]:
        node_key(gb.inputs["Alpha"], f, v)
    for mat, lo in ((m_black, 0.18), (m_back, 0.35)):
        nb = mat.node_tree.nodes["Principled BSDF"]
        for f, v in [(1, 1.0), (470, 1.0), (495, lo), (645, lo), (675, 1.0)]:
            node_key(nb.inputs["Alpha"], f, v)
    sbsdf = m_screen.node_tree.nodes["Principled BSDF"]
    for f, v in [(1, 1.0), (415, 1.0), (440, 0.2), (640, 0.2), (680, 1.0)]:
        node_key(sbsdf.inputs["Alpha"], f, v)

    # field lines grow, glow, then relax
    for i, fl in enumerate(field_objs):
        d = (i * 7) % 25
        keys(fl.data, "bevel_factor_end", [(410 + d, 0.0), (470 + d, 1.0)])
    for f, v in [(1, 0.0), (410, 0.0), (440, 1.0), (650, 1.0), (700, 0.0)]:
        node_key(field_alpha, f, v * 0.85)
    for f, v in [(1, 0.0), (410, 0.0), (440, 1.5), (500, 2.2), (650, 2.2), (700, 0.0)]:
        node_key(field_str, f, v)
    # rings expand outward on a loop
    for j, (rg, s_r, a_r) in enumerate(rings):
        for c in range(9):
            f0 = 420 + j * 11 + c * 30
            if f0 + 30 > 700:
                break
            keys(rg, "scale", [(f0, (0.6, 0.8, 1)), (f0 + 30, (4.5, 6.0, 1))])
            for f, v in [(f0, 0.0), (f0 + 4, 1.0), (f0 + 30, 0.0)]:
                node_key(a_r, f, v * 0.8)
                node_key(s_r, f, v * 5)

    # data exchange pulses between reader (below) and card chip (above)
    reader_pt = Vector((-0.7, SCY, TT + 0.2))
    for i, (pu, s_p, down) in enumerate(pulses):
        f0 = 530 + i * 14
        card_pt = CARD_TAP + Vector((CX - 0.3, CY, 0.05))
        a_, b_ = (reader_pt, card_pt) if down else (card_pt, reader_pt)
        keys(pu, "location", [(f0, a_), (f0 + 16, b_)])
        for f, v in [(1, 0.0), (f0 - 1, 0.0), (f0, 40.0), (f0 + 16, 40.0), (f0 + 17, 0.0)]:
            node_key(s_p, f, v)

    # EMV status lights 1..4 (1 = card detected ... 4 = done), then all four solid
    for i, s in enumerate(leds):
        on = [500, 560, 610, 655][i]
        for f, v in [(1, 0.0), (on - 1, 0.0), (on, 30.0), (720, 30.0)]:
            node_key(s, f, v)

    # rim light breathes up when the card is energised
    keys(rim_d, "energy", [(1, 14000), (480, 14000), (510, 22000), (650, 22000), (720, 14000)])

    def smooth_all():
        for idb in list(bpy.data.objects) + list(bpy.data.curves) + list(bpy.data.lights):
            for fc in fcurves_of(idb):
                for kp in fc.keyframe_points:
                    kp.interpolation = B
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                fc.update()
    smooth_all()

    def world(ob, f):
        sc.frame_set(f)
        return ob.matrix_world.translation.copy()

    # camera: one continuous take, subject kept in the upper 2/3 (face pop-in zone below).
    # A: hero. B: wide exploded view. C: push in to the flipped chip module, then pull back.
    # D: follow the card 32 cm right to the terminal (terminal was out of frame until now).
    # E-G: low 3/4 view across the reader so the field lines rise into the card.
    H0 = CARD_HI
    chip_c = world(chip, 270)
    card_380, card_410 = world(card, 380), world(card, 410)
    tap_c = Vector((0, SCY + 0.2, TT + 1.0))
    cam_keys = [
        (1, H0 + Vector((3.0, -23.0, 11.0)), H0 + Vector((0, 0.6, -1.2))),
        (90, H0 + Vector((2.0, -17.0, 8.5)), H0 + Vector((0, 0.6, -1.1))),
        (200, H0 + Vector((6.0, -23.0, 16.0)), H0 + Vector((0, 0.4, -0.4))),
        (245, chip_c + Vector((-1.6, -5.0, 2.4)), chip_c + Vector((0.0, 0, -0.25))),
        (290, chip_c + Vector((-0.9, -4.2, 2.0)), chip_c + Vector((0.0, 0, -0.2))),
        (330, H0 + Vector((5.0, -21.0, 14.0)), H0 + Vector((0, 0.4, -0.6))),
        (360, H0 + Vector((5.0, -21.0, 12.0)), H0 + Vector((1.2, 0.4, -1.0))),
        (380, card_380 + Vector((4.0, -21.0, 12.0)), card_380 + Vector((0, 0.4, -1.4))),
        (410, card_410 + Vector((7.0, -23.0, 12.0)), card_410 + Vector((0, 0, -2.6))),
        (440, tap_c + Vector((12.0, -26.0, 12.0)), tap_c + Vector((0, 0, -1.8))),
        (500, tap_c + Vector((8.5, -16.0, 6.5)), tap_c + Vector((0, -0.6, -1.3))),
        (650, tap_c + Vector((6.5, -13.0, 5.5)), tap_c + Vector((0, -0.8, -1.2))),
        (720, tap_c + Vector((8.0, -20.0, 8.0)), tap_c + Vector((0, 0.5, -0.6))),
    ]
    for f, cl, tl in cam_keys:
        key(cam, "location", f, Vector(cl))
        key(tgt, "location", f, tl)
    smooth_all()
    sc.frame_set(1)
    return sc


def setup_render(sc, a):
    r = sc.render
    r.resolution_x, r.resolution_y = 1080, 1920
    r.resolution_percentage = 100
    if a.preview:
        r.resolution_percentage = 50
    if a.res_scale:
        r.resolution_percentage = int(a.res_scale * 100)
    if a.eevee:
        r.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = a.samples or 64
    else:
        r.engine = "CYCLES"
        cy = sc.cycles
        cy.samples = a.samples or (24 if a.preview else 160)
        cy.use_denoising = True
        cy.max_bounces = 8
        cy.transmission_bounces = 8
        cy.glossy_bounces = 4
        cy.caustics_reflective = cy.caustics_refractive = False
        cy.blur_glossy = 1.0
        if a.gpu:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for t in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = t
                    prefs.refresh_devices()
                    if any(d.type == t for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = d.type == t
                        cy.device = "GPU"
                        break
                except Exception:
                    pass
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.5
    sc.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [
        i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
    r.film_transparent = False
    r.use_motion_blur = not a.preview
    r.motion_blur_shutter = 0.4
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    add_bloom(sc)


def add_bloom(sc):
    """Soft glare on the emissive parts (coil current, field, LEDs)."""
    try:
        if hasattr(sc, "compositing_node_group"):  # Blender 5.x
            ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
            sc.compositing_node_group = ng
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            out = ng.nodes.new("NodeGroupOutput")
            for nm, v in (("Type", "Fog Glow"), ("Quality", "High")):
                if nm in gl.inputs:
                    gl.inputs[nm].default_value = v
            for nm, v in (("Threshold", 1.0), ("Strength", 0.6), ("Size", 0.6)):
                if nm in gl.inputs:
                    gl.inputs[nm].default_value = v
            ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
            ng.links.new(gl.outputs["Image"], out.inputs[0])
        else:
            sc.use_nodes = True
            nt = sc.node_tree
            rl = nt.nodes["Render Layers"]
            comp = nt.nodes["Composite"]
            gl = nt.nodes.new("CompositorNodeGlare")
            gl.glare_type = "FOG_GLOW"
            gl.threshold = 1.0
            nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
            nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("bloom skipped:", repr(e))


def main():
    a = args()
    sc = build(a)
    setup_render(sc, a)
    out = a.out if a.out.endswith(("/", "\\")) else a.out + "/"
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=a.save)
    if a.stills:
        for f in a.stills:
            sc.frame_set(f)
            sc.render.filepath = f"{out}still_{f:04d}.png"
            bpy.ops.render.render(write_still=True)
    if a.anim:
        sc.render.filepath = out
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
