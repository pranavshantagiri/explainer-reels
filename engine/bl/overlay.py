"""Camera-facing text, labels and leader lines.

Overlays are children of the camera on a plane DEPTH in front of it, so they always face the
viewer, never get hidden by parts, and are positioned in normalised frame coordinates.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

from . import materials as M

DEPTH = 1.0
FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


class Screen:
    """Maps normalised frame coordinates (0..1, y up) to the camera's overlay plane."""

    def __init__(self, scene, cam):
        frame = cam.data.view_frame(scene=scene)
        k = DEPTH / -frame[0].z
        xs = [v.x * k for v in frame]
        ys = [v.y * k for v in frame]
        self.left, self.right, self.bottom, self.top = min(xs), max(xs), min(ys), max(ys)
        self.height = self.top - self.bottom
        self.width = self.right - self.left

    def to_cam(self, x, y):
        return Vector((self.left + x * self.width, self.bottom + y * self.height, -DEPTH))

    def to_norm(self, v):
        return ((v.x - self.left) / self.width, (v.y - self.bottom) / self.height)


def _font(file_name):
    path = os.path.join(FONT_DIR, file_name)
    if os.path.exists(path):
        return bpy.data.fonts.load(path, check_existing=True)
    return None


def _flags(obj):
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)


def holder(name, cam):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = cam
    return e


def text(name, body, size, mat, font_file, parent, align="CENTER"):
    data = bpy.data.curves.new(name, "FONT")
    font = _font(font_file)
    if font:
        data.font = font
    data.body = body
    data.size = size
    data.align_x, data.align_y = align, "CENTER"
    data.space_line = 0.9
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    _flags(obj)
    return obj


def rounded_rect(name, w, h, radius, mat, parent, z=0.0):
    bm = bmesh.new()
    r = min(radius, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(9):
            a = math.radians(a0 + 90 * i / 8)
            pts.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    bm.faces.new(pts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    _flags(obj)
    return obj


def disc(name, radius, mat, parent, z=0.0, n=32):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    _flags(obj)
    return obj


def line(name, width, mat, parent):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = width / 2
    data.bevel_resolution = 2
    sp = data.splines.new("POLY")
    sp.points.add(1)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    _flags(obj)
    return obj


def set_line(obj, a, b):
    sp = obj.data.splines[0]
    sp.points[0].co = (a.x, a.y, a.z, 1)
    sp.points[1].co = (b.x, b.y, b.z, 1)


def local_bounds(objs):
    """(x0, y0, x1, y1) of evaluated objects in their parent's space (all share one parent)."""
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys = [], []
    for o in objs:
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            v = o.matrix_local @ Vector(c)
            xs.append(v.x)
            ys.append(v.y)
    return min(xs), min(ys), max(xs), max(ys)
