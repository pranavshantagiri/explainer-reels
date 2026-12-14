"""Parametric parts. Each builder makes geometry centred on the origin with its axis on local Z
and returns a Part: root (placement), spin (rotates about local Z), materials (for highlight)."""
import math

import bmesh
import bpy
from mathutils import Vector

from .. import gearmath, relations
from . import materials as M


class Part:
    def __init__(self, oid, root, spin, mats):
        self.id, self.root, self.spin, self.mats = oid, root, spin, mats
        self.spring = None   # (curve data, params) for springs
        self.cutter = None   # (cutter object, start, end) for cutaways
        self.meshes = []     # objects whose geometry belongs to this part

    def update(self, st):
        if self.spring and st.get("length") is not None:
            data, p = self.spring
            write_spring(data, p, st["length"])
        if self.cutter:
            obj, start, end = self.cutter
            k = st.get("cut", 0.0)
            obj.location = [a + (b - a) * k for a, b in zip(start, end)]
            obj.hide_viewport = False


def _link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _empty(name, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    return _link(e, parent)


def _mesh_obj(name, bm, mat, parent, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me), parent)


def _bevel(obj, width, segments=3):
    if width <= 0:
        return
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = width, segments, "ANGLE"
    mod.harden_normals = True


def cylinder_bm(radius, length, segments=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=length)
    return bm


def curve_2d(name, loops, depth, bevel, mat, parent):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = max(depth / 2 - bevel, 1e-4)
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    for pts in loops:
        sp = curve.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, (px, py) in zip(sp.points, pts):
            p.co = (px, py, 0, 1)
        sp.use_cyclic_u = True
    curve.materials.append(mat)
    return _link(bpy.data.objects.new(name, curve), parent)


def lathe_bm(profile, segments=48):
    """Revolve [(r, z)] (bottom to top, r=0 at the poles) around Z."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segments),
                                        r * math.sin(2 * math.pi * i / segments), z)) for i in range(segments)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(segments):
                bm.faces.new((a[0], b[i], b[(i + 1) % segments]))
        elif len(b) == 1:
            for i in range(segments):
                bm.faces.new((a[(i + 1) % segments], a[i], b[0]))
        else:
            for i in range(segments):
                bm.faces.new((a[i], a[(i + 1) % segments], b[(i + 1) % segments], b[i]))
    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ------------------------------------------------------------------ blocks
def gear(oid, p, color, style, root):
    mat = M.part_material(f"{oid}_mat", color, style, "plastic")
    steel = M.part_material(f"{oid}_steel", style["palette"]["metal"], style, "metal")
    mark = M.emissive(f"{oid}_mark", style["palette"]["marker"], 2.0)
    teeth, module, thick = p["teeth"], p["module"], p["thickness"]
    loops = [gearmath.outline(teeth, module), gearmath.circle(0, 0, p["bore"])]
    loops += gearmath.holes(teeth, module, p["bore"])
    bevel = min(module * 0.14, thick * 0.2)
    spin = curve_2d(oid, loops, thick, bevel, mat, root)
    spin.data.offset = -bevel * 0.999
    part = Part(oid, root, spin, [mat])
    part.meshes.append(spin)
    if p["hub"]:
        hub = _mesh_obj(f"{oid}_hub", cylinder_bm(p["bore"] * 0.98, thick * 2.2), steel, spin)
        _bevel(hub, p["bore"] * 0.15)
        part.meshes.append(hub)
    if p["marker"]:
        r = gearmath.pitch_radius(teeth, module) - 2.6 * module
        dot_r = min(module * 0.8, r * 0.25)
        if r > p["bore"] + dot_r * 1.5:
            dot = _mesh_obj(f"{oid}_marker", cylinder_bm(dot_r, 0.01, 40), mark, spin)
            dot.location = (0, r, thick / 2 + 0.006)
            dot.visible_shadow = False
            part.meshes.append(dot)
    return part


def spring_points(p, length, per_turn=28):
    """Helix with one closed (flat) dead coil at each end."""
    turns, wire, radius, rest = p["turns"], p["wire"], p["radius"], p["length"]
    dead = 0.75
    total = turns + 2 * dead
    n = int(total * per_turn)
    usable = length - wire           # wire centre runs from wire/2 to length - wire/2
    active_pitch = max((usable - 2 * dead * wire) / turns, wire * 1.02)
    # pitch along the coil: wire at the ends, active pitch in the middle, smoothly blended
    def pitch(u):
        a = min(1.0, max(0.0, (u - dead + 0.25) / 0.5))
        b = min(1.0, max(0.0, (total - dead + 0.25 - u) / 0.5))
        s = (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))
        return wire + (active_pitch - wire) * s
    zs, z = [0.0], 0.0
    du = total / n
    for i in range(n):
        z += pitch((i + 0.5) * du) * du
        zs.append(z)
    scale = usable / zs[-1] if zs[-1] > 0 else 1.0
    fixed = p.get("fixed_end", "bottom")
    if fixed == "bottom":
        z0 = -rest / 2 + wire / 2
    elif fixed == "top":
        z0 = rest / 2 - wire / 2 - usable
    else:
        z0 = -usable / 2
    return [(radius * math.cos(2 * math.pi * i * du), radius * math.sin(2 * math.pi * i * du), z0 + zs[i] * scale)
            for i in range(n + 1)]


def write_spring(data, p, length):
    pts = spring_points(p, length)
    sp = data.splines[0]
    for point, (x, y, z) in zip(sp.points, pts):
        point.co = (x, y, z, 1)


def spring(oid, p, color, style, root):
    mat = M.part_material(f"{oid}_mat", color, style, "metal" if color == style["palette"]["metal"] else "plastic")
    data = bpy.data.curves.new(oid, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = p["wire"] / 2
    data.bevel_resolution = 4
    data.use_fill_caps = True
    pts = spring_points(p, p["length"])
    sp = data.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    data.materials.append(mat)
    obj = _link(bpy.data.objects.new(oid, data), root)
    part = Part(oid, root, obj, [mat])
    part.spring = (data, p)
    write_spring(data, p, p["length"])
    part.meshes.append(obj)
    return part


def shaft(oid, p, color, style, root):
    mat = M.part_material(f"{oid}_mat", color, style, "metal" if color == style["palette"]["metal"] else "plastic")
    obj = _mesh_obj(oid, cylinder_bm(p["radius"], p["length"]), mat, root)
    _bevel(obj, min(p["bevel"], p["radius"] * 0.5))
    part = Part(oid, root, obj, [mat])
    part.meshes.append(obj)
    return part


def pin(oid, p, color, style, root):
    mat = M.part_material(f"{oid}_mat", color, style, "metal" if color == style["palette"]["metal"] else "plastic")
    r, half = p["radius"], p["length"] / 2
    cap = min(r, half)
    prof = [(0.0, -half)]
    prof += [(cap * math.sin(a), -half + cap - cap * math.cos(a)) for a in (math.pi / 2 * i / 8 for i in range(1, 9))]
    if p["ends"] == "round":
        prof += [(cap * math.cos(a), half - cap + cap * math.sin(a)) for a in (math.pi / 2 * i / 8 for i in range(0, 8))]
        prof.append((0.0, half))
    elif p["ends"] == "point":
        tip = min(r * 1.6, half)
        prof += [(r, half - tip), (r * 0.25, half - tip * 0.1), (0.0, half)]
    else:
        prof += [(r, half - 0.15 * r), (r * 0.85, half), (0.0, half)]
    obj = _mesh_obj(oid, lathe_bm(prof), mat, root)
    part = Part(oid, root, obj, [mat])
    part.meshes.append(obj)
    return part


def housing(oid, p, color, style, root, cutaway=None):
    mat = M.part_material(f"{oid}_mat", color, style, "housing")
    if p["shape"] == "cylinder":
        bm = cylinder_bm(p["radius"], p["length"], 96)
        hx = hy = p["radius"]
        hz = p["length"] / 2
    else:
        w, d, h = p["size"]
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
        hx, hy, hz = w / 2, h / 2, d / 2
    obj = _mesh_obj(oid, bm, mat, root)
    _bevel(obj, min(p["corner"], hx * 0.5, hy * 0.5, hz * 0.5), 4)
    if p["hollow"]:
        sol = obj.modifiers.new("walls", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_even_offset = p["wall"], -1.0, True
    part = Part(oid, root, obj, [mat])
    part.meshes.append(obj)
    if cutaway:
        # The cutter works in world-aligned axes (whatever the housing's axis): it removes the
        # camera-facing (-Y) part of the housing, sweeping in from the chosen side.
        cut_mat = M.emissive(f"{oid}_cut", style["palette"]["cut"], 1.4)
        cut_mat.surface_render_method = "DITHERED"
        wx, wy, wz = relations.world_half_extents("housing", p)
        m = max(wx, wy, wz) * 0.2 + 0.05
        depth = cutaway["depth"] * 2 * wy
        sx, sy, sz = 2 * wx + 2 * m, depth + m, 2 * wz + 2 * m
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        cme = bpy.data.meshes.new(f"{oid}_cutter")
        bm.to_mesh(cme)
        bm.free()
        cme.materials.append(cut_mat)
        cutter = _link(bpy.data.objects.new(f"{oid}_cutter", cme), root)
        cutter.matrix_parent_inverse = root.rotation_euler.to_matrix().to_4x4().inverted()
        cutter.display_type = "WIRE"
        cutter.hide_render = True
        yc = -wy + depth / 2 - m / 2
        end = (0.0, yc, 0.0)
        side = cutaway["from"]
        start = {"right": (sx + 0.01, yc, 0.0), "left": (-sx - 0.01, yc, 0.0), "top": (0.0, yc, sz + 0.01)}[side]
        cutter.location = start
        boolean = obj.modifiers.new("cutaway", "BOOLEAN")
        boolean.operation, boolean.solver, boolean.object = "DIFFERENCE", "EXACT", cutter
        boolean.material_mode = "TRANSFER"
        part.cutter = (cutter, start, end)
    return part


def profile(oid, p, color, style, root):
    mat = M.part_material(f"{oid}_mat", color, style, "plastic")
    xs = [q[0] for q in p["points"]]
    ys = [q[1] for q in p["points"]]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    loops = [[(x - cx, y - cy) for x, y in p["points"]]]
    loops += [[(x - cx, y - cy) for x, y in hole] for hole in p.get("holes", [])]
    bevel = min(p["bevel"], p["depth"] * 0.3)
    obj = curve_2d(oid, loops, p["depth"], bevel, mat, root)
    obj.data.offset = -bevel * 0.999 if bevel > 0 else 0
    part = Part(oid, root, obj, [mat])
    part.meshes.append(obj)
    return part


BUILDERS = {"gear": gear, "spring": spring, "shaft": shaft, "pin": pin, "housing": housing, "profile": profile}


def build(obj, style, cutaway=None):
    root = _empty(obj["id"] + "_root")
    root.location = obj["location"]
    root.rotation_euler = obj["euler"]
    builder = BUILDERS[obj["block"]]
    if obj["block"] == "housing":
        part = builder(obj["id"], obj["params"], obj["color"], style, root, cutaway)
    else:
        part = builder(obj["id"], obj["params"], obj["color"], style, root)
    return part
