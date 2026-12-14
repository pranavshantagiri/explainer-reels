"""Two meshing gears, 36 and 18 teeth: one turn of the big one is two of the small one.

A scene module exposes SECONDS and build(total_frames), which returns a function
that poses the scene for a given 0-based frame. The last frame leads back into the first.
"""
import math
import os

import bpy
from mathutils import Vector

SECONDS = 6

MODULE = 0.1
BIG, SMALL = 36, 18
PRESSURE = math.radians(20)
FONT = r"C:\Windows\Fonts\segoeuib.ttf"


def material(name, color, rough=0.35, metal=0.0, glow=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def gear_outline(teeth):
    """Involute tooth profile, with one tooth centred on angle 0."""
    pitch = MODULE * teeth / 2
    base = pitch * math.cos(PRESSURE)
    tip, root = pitch + MODULE, pitch - 1.25 * MODULE
    inv = lambda a: math.tan(a) - a

    def half_angle(r):
        a = math.acos(min(1, base / r))
        return math.pi / (2 * teeth) * 0.96 + inv(PRESSURE) - inv(a)

    start = max(base, root)
    flank = [(start + (tip - start) * i / 8) for i in range(9)]
    pts = []
    for t in range(teeth):
        mid = 2 * math.pi * t / teeth
        pts.append((root, mid - half_angle(start)))
        pts += [(r, mid - half_angle(r)) for r in flank]
        pts += [(r, mid + half_angle(r)) for r in reversed(flank)]
        pts.append((root, mid + half_angle(start)))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in pts]


def circle(x, y, r, n=64):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def make_gear(name, teeth, y, mat, hub_mat, mark_mat):
    pitch = MODULE * teeth / 2
    loops = [gear_outline(teeth), circle(0, 0, 0.16)]
    if teeth > 24:
        loops += [circle(pitch * 0.56 * math.cos(a), pitch * 0.56 * math.sin(a), pitch * 0.2)
                  for a in (2 * math.pi * k / 6 for k in range(6))]
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = 0.16
    curve.bevel_depth = 0.014
    curve.bevel_resolution = 2
    curve.offset = -0.014
    for pts in loops:
        sp = curve.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, (px, py) in zip(sp.points, pts):
            p.co = (px, py, 0, 1)
        sp.use_cyclic_u = True
    gear = bpy.data.objects.new(name, curve)
    gear.location = (0, y, 0.45)
    curve.materials.append(mat)
    bpy.context.collection.objects.link(gear)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.155, depth=1.1, vertices=64, location=(0, y, 0.2))
    shaft = bpy.context.object
    shaft.data.materials.append(hub_mat)
    bevel = shaft.modifiers.new("bevel", "BEVEL")
    bevel.width, bevel.segments = 0.025, 3
    bpy.ops.object.shade_auto_smooth()

    # A painted dot makes whole turns countable.
    bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=0.03, vertices=48)
    dot = bpy.context.object
    dot.data.materials.append(mark_mat)
    dot.parent = gear
    a = math.pi / 2 if teeth == SMALL else -math.pi / 2
    dot.location = ((pitch - 0.3) * math.cos(a), (pitch - 0.3) * math.sin(a), 0.18)
    return gear


def text(cam, body, x, y, size, mat, align="CENTER"):
    data = bpy.data.curves.new("text", "FONT")
    if os.path.exists(FONT):
        data.font = bpy.data.fonts.load(FONT, check_existing=True)
    data.body, data.size = body, size
    data.align_x, data.align_y = align, "CENTER"
    data.materials.append(mat)
    obj = bpy.data.objects.new("text", data)
    bpy.context.collection.objects.link(obj)
    obj.parent = cam
    obj.location = (x, y, -10)
    obj.visible_shadow = False
    return data


def area_light(name, loc, target, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = power, size, color
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(obj)


def build(total_frames):
    scene = bpy.context.scene
    amber = material("amber", (0.9, 0.2, 0.01))
    teal = material("teal", (0.0, 0.25, 0.3))
    steel = material("steel", (0.75, 0.78, 0.82), rough=0.25, metal=1.0)
    white = material("white", (1, 1, 1), glow=4.0)
    floor_mat = material("floor", (0.008, 0.014, 0.035), rough=0.9)
    amber_t = material("amber text", (1.0, 0.42, 0.08), glow=1.2)
    teal_t = material("teal text", (0.1, 0.8, 0.8), glow=1.2)

    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(floor_mat)

    distance = MODULE * (BIG + SMALL) / 2
    big = make_gear("big", BIG, 0, amber, steel, white)
    small = make_gear("small", SMALL, distance, teal, steel, white)

    target = Vector((0, 0.95, 0.3))
    area_light("key", (-5, 5, 8), target, 750, 4, (1, 0.95, 0.88))
    area_light("fill", (6, -3, 6), target, 260, 6, (0.7, 0.82, 1))
    area_light("rim", (4, 7, 5), target, 260, 3, (0.8, 0.9, 1))
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.16, 0.25, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world

    cam_data = bpy.data.cameras.new("cam")
    cam_data.sensor_fit, cam_data.sensor_height, cam_data.lens = "VERTICAL", 36, 85
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    text(cam, "1 turn in.", 0, 1.50, 0.32, white)
    text(cam, "2 turns out.", 0, 1.20, 0.32, white)
    text(cam, "36 teeth", -0.5, -1.2, 0.15, amber_t)
    text(cam, "18 teeth", 0.5, -1.2, 0.15, teal_t)
    big_count = text(cam, "", -0.5, -1.42, 0.28, amber_t)
    small_count = text(cam, "", 0.5, -1.42, 0.28, teal_t)

    def pose(frame):
        t = frame / total_frames
        big.rotation_euler.z = -2 * math.pi * t
        small.rotation_euler.z = 2 * math.pi * t * BIG / SMALL
        big_count.body = f"{t:.2f}"
        small_count.body = f"{t * BIG / SMALL:.2f}"
        sway = math.radians(9) * math.sin(2 * math.pi * t)
        tilt = math.radians(30)
        offset = Vector((math.sin(tilt) * math.sin(sway), -math.sin(tilt) * math.cos(sway), math.cos(tilt)))
        cam.location = target + offset * 23
        cam.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()

    return pose
