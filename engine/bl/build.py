"""Build a resolved spec scene in Blender. build_scene(job) -> (pose(frame), analyze(frames, checks))."""
import math
import re

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

from .. import camera as C
from .. import layout, motion
from ..timing import ease
from . import materials as M
from . import overlay as O
from . import parts as P

SAFE = layout.SAFE


def _world(style, center, radius, cam_cfg):
    scene = bpy.context.scene
    pal, light = style["palette"], style["lighting"]
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*M.linear(pal["background"]), 1)
    bg.inputs[1].default_value = light["world"]
    scene.world = world

    ref = light["reference_distance"]
    dist = max(ref * 0.6, radius * 4.5)
    for key in ("key", "fill", "rim"):
        cfg = light[key]
        d = Vector(cfg["dir"]).normalized()
        data = bpy.data.lights.new(key, "AREA")
        data.energy = cfg["power"] * (dist / ref) ** 2
        data.size = cfg["size"] * dist / ref
        data.color = M.linear(cfg["color"])
        obj = bpy.data.objects.new(key, data)
        obj.location = Vector(center) + d * dist
        obj.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)

    f, _, _ = C.basis(math.radians(cam_cfg["yaw"]), math.radians(cam_cfg["pitch"]))
    f = Vector(f)
    bpy.ops.mesh.primitive_plane_add(size=1)
    plane = bpy.context.object
    plane.name = "backdrop"
    plane.scale = (radius * 120, radius * 120, 1)
    plane.location = Vector(center) + f * (radius * 1.25 + 0.8)
    plane.rotation_euler = (-f).to_track_quat("Z", "Y").to_euler()
    plane.data.materials.append(M.backdrop(style, radius * style["backdrop"].get("grid_spacing", 0.15)))

    view = style["view"]
    scene.view_settings.view_transform = view["transform"]
    scene.view_settings.look = view["look"]
    scene.view_settings.exposure = view.get("exposure", 0.0)


def world_corners(obj, dg=None):
    """World-space bounding-box corners. Evaluated 3D curves (springs) report a wrong box in
    Blender 4.5, so curves use the original object's box, which is kept up to date."""
    dg = dg or bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    box = obj.bound_box if obj.type == "CURVE" else ev.bound_box
    return [ev.matrix_world @ Vector(c) for c in box]


def _projected_box(cam, objs):
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys = [], []
    for o in objs:
        for w in world_corners(o, dg):
            p = world_to_camera_view(scene, cam, w)
            if p.z > 0:
                xs.append(p.x)
                ys.append(p.y)
    if not xs:
        return None
    return [min(xs), min(ys), max(xs), max(ys)]


def build_scene(job):
    sd = job["spec_scene"]
    fps = job["fps"]
    style = sd["style"]
    scene = bpy.context.scene
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = job["width"], job["height"], 100

    # ---- parts
    cutaways = {a["target"]: a for a in sd["animations"] if a["block"] == "cutaway"}
    parts = {}
    for o in sd["objects"]:
        parts[o["id"]] = P.build(o, style, cutaways.get(o["id"]))
    objs = {o["id"]: o for o in sd["objects"]}

    # ---- camera
    cfg = sd["camera"]
    cam_data = bpy.data.cameras.new("cam")
    cam_data.sensor_fit, cam_data.sensor_height = "VERTICAL", layout.SENSOR
    cam_data.lens = cfg["lens"]
    cam_data.shift_x, cam_data.shift_y = cfg["shift_x"], cfg["shift_y"]
    cam_data.clip_start, cam_data.clip_end = 0.05, 20000
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # scene size for lights and backdrop
    pts = []
    for o in sd["objects"]:
        pts += C.corners(o["location"], o["half"])
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    center = [(a + b) / 2 for a, b in zip(lo, hi)]
    radius = max(max(b - a for a, b in zip(lo, hi)) / 2, 0.2)
    _world(style, center, radius, cfg)

    screen = O.Screen(scene, cam)
    H = screen.height
    overlays = []

    def apply(t):
        st = motion.evaluate(sd, t)
        for oid, part in parts.items():
            s = st["objects"][oid]
            part.root.location = motion.location(objs[oid], s)
            part.root.scale = (s["scale"],) * 3
            part.spin.rotation_euler.z = s["spin"]
            part.update(s)
            for m in part.mats:
                M.set_glow(m, s["glow_color"], s["glow"])
        c = C.at(t, cfg)
        cam.location = c["pos"]
        cam.rotation_euler = c["euler"]
        return st, c

    def pose_at(t):
        st, c = apply(t)
        bpy.context.view_layer.update()
        return st, c

    # ---- titles, text and counters
    tx = style["text"]
    for item in sd["texts"]:
        sizes = {"l": tx["title_size"], "m": tx["counter_size"] if item["block"] == "counter" else tx["text_size"],
                 "s": tx["text_size"] * 0.8}
        hex_color = item.get("color") or tx["color"]
        strength = tx["glow"] if hex_color == tx["color"] else max(1.0, tx["glow"] * 0.45)
        mat = M.emissive(f"{item['id']}_mat", hex_color, strength)
        h = O.holder(item["id"] + "_holder", cam)
        if item["block"] == "counter":
            st, _ = pose_at(item["end"])  # measure the widest value it will show
            body = re.sub(r"\d", "8", motion.format_counter(item, st["overlays"][item["id"]]["value"] or 0.0))
        else:
            body = item["text"]
        obj = O.text(item["id"], body, sizes[item["size"]] * H, mat, tx["font"], h)
        bpy.context.view_layer.update()
        x0, y0, x1, y1 = O.local_bounds([obj])
        max_w = (SAFE["right"] - SAFE["left"] - 0.03) * screen.width
        if x1 - x0 > max_w:
            obj.data.size *= max_w / (x1 - x0)
            bpy.context.view_layer.update()
            x0, y0, x1, y1 = O.local_bounds([obj])
        wn, hn = (x1 - x0) / screen.width, (y1 - y0) / screen.height
        pos = item.get("position")
        if "near" in item:
            tm = item["start"] + min(0.6, (item["end"] - item["start"]) / 2)
            pose_at(tm)
            box = _projected_box(cam, parts[item["near"]["object"]].meshes) or [0.4, 0.4, 0.6, 0.6]
            side = item["near"].get("side", "below")
            xn, yn = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if side == "below":
                yn = box[1] - 0.015 - hn / 2
            elif side == "above":
                yn = box[3] + 0.015 + hn / 2
            elif side == "left":
                xn = box[0] - 0.02 - wn / 2
            else:
                xn = box[2] + 0.02 + wn / 2
        elif isinstance(pos, dict):
            xn = SAFE["left"] + pos["x"] * (SAFE["right"] - SAFE["left"])
            yn = SAFE["bottom"] + pos["y"] * (SAFE["top"] - SAFE["bottom"])
        else:
            xn, yn = layout.named_position(pos or "center")
        m = 0.006
        xn = min(max(xn, SAFE["left"] + m + wn / 2), SAFE["right"] - m - wn / 2)
        yn = min(max(yn, SAFE["bottom"] + m + hn / 2), SAFE["top"] - m - hn / 2)
        if item["block"] == "counter":
            obj.data.body = motion.format_counter(item, 0.0)
        h.location = screen.to_cam(xn, yn) - Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
        overlays.append({"id": item["id"], "kind": item["block"], "item": item, "holder": h, "objs": [obj], "text": obj})

    # ---- labels
    lb = style["label"]
    placed = []
    for item in sd["labels"]:
        size = lb["size"] * H
        h = O.holder(item["id"] + "_holder", cam)
        text_mat = M.emissive(f"{item['id']}_text", lb["text"], tx["glow"] if lb["text"] == tx["color"] else 1.0)
        plate_mat = M.emissive(f"{item['id']}_plate", lb["plate"], 1.0, lb["plate_alpha"])
        accent_mat = M.emissive(f"{item['id']}_accent", item["color"], 1.6)
        line_mat = M.emissive(f"{item['id']}_line", lb["line"], tx["glow"] if lb["line"] == tx["color"] else 1.0)
        txt = O.text(item["id"], item["text"], size, text_mat, tx["label_font"], h)
        bpy.context.view_layer.update()
        x0, y0, x1, y1 = O.local_bounds([txt])
        padx, pady, bar_w = 0.6 * size, 0.42 * size, 0.55 * size
        pw, ph = (x1 - x0) + 2 * padx + bar_w, (y1 - y0) + 2 * pady
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        plate = O.rounded_rect(item["id"] + "_plate", pw, ph, ph * lb["corner"], plate_mat, h, z=-0.002)
        bar = O.rounded_rect(item["id"] + "_bar", size * 0.17, ph - 2 * pady * 0.75, size * 0.085, accent_mat, h, z=-0.001)
        wn, hn = pw / screen.width, ph / screen.height

        tm = item["start"] + min(0.6, (item["end"] - item["start"]) / 2)
        _, c = pose_at(tm)
        part = parts[item["target"]]
        box = _projected_box(cam, part.meshes) or [0.4, 0.4, 0.6, 0.6]
        side = item["side"]
        if side == "auto":
            space_l, space_r = box[0] - SAFE["left"], SAFE["right"] - box[2]
            side = "left" if space_l > space_r else "right"
        bx = (box[0] + box[2]) / 2
        by = (box[1] + box[3]) / 2
        gap = 0.03
        if side == "right":
            xn, yn = box[2] + gap + wn / 2, by
        elif side == "left":
            xn, yn = box[0] - gap - wn / 2, by
        elif side == "top":
            xn, yn = bx, box[3] + gap + hn / 2
        else:
            xn, yn = bx, box[1] - gap - hn / 2
        st = sd["stage"]
        lo_y = max(SAFE["bottom"], st["bottom"] - 0.02) + hn / 2 + 0.005
        hi_y = min(SAFE["top"], st["top"] + 0.02) - hn / 2 - 0.005
        xn = min(max(xn, SAFE["left"] + wn / 2 + 0.008), SAFE["right"] - wn / 2 - 0.008)
        yn = min(max(yn, lo_y), hi_y)
        for _ in range(12):  # keep clear of labels shown at the same time
            clash = [p for p in placed if p["start"] < item["end"] and item["start"] < p["end"]
                     and abs(p["x"] - xn) < (p["w"] + wn) / 2 + 0.01 and abs(p["y"] - yn) < (p["h"] + hn) / 2 + 0.01]
            if not clash:
                break
            p = clash[0]
            yn = p["y"] - (p["h"] + hn) / 2 - 0.012 if yn <= p["y"] else p["y"] + (p["h"] + hn) / 2 + 0.012
            yn = min(max(yn, lo_y), hi_y)
        placed.append({"x": xn, "y": yn, "w": wn, "h": hn, "start": item["start"], "end": item["end"]})
        # the accent bar sits on the side facing the part; the text moves over to make room
        toward = -1 if side != "left" else 1
        pcx = cx + toward * bar_w / 2
        plate.location = (pcx, cy, 0)
        bar.location = (pcx + toward * (pw / 2 - padx * 0.75), cy, 0)
        cx = pcx
        h.location = screen.to_cam(xn, yn) - Vector((cx, cy, 0))

        # anchor: on the part, toward the label, fixed to the part's (non-spinning) root
        _, right, up = C.basis(c["yaw"], c["pitch"])
        half = objs[item["target"]]["half"]
        reach_x = sum(abs(a) * b for a, b in zip(right, half))
        reach_y = sum(abs(a) * b for a, b in zip(up, half))
        k = 0.5
        if side in ("left", "right"):
            delta = Vector(right) * (k * reach_x * (1 if side == "right" else -1))
        else:
            delta = Vector(up) * (k * reach_y * (1 if side == "top" else -1))
        leader = O.line(item["id"] + "_line", lb["line_width"] * H, line_mat, cam)
        ring = O.disc(item["id"] + "_ring", 0.0082 * H, line_mat, cam)
        dot = O.disc(item["id"] + "_dot", 0.0052 * H, accent_mat, cam, z=0.0001)
        dot.parent = ring
        overlays.append({"id": item["id"], "kind": "label", "item": item, "holder": h, "objs": [plate, bar, txt],
                         "extra": [leader, ring, dot], "leader": leader, "ring": ring, "delta": delta,
                         "rect": (cx, cy, pw, ph)})

    def pose(frame):
        t = frame / fps
        st, c = apply(t)
        cam_inv = Matrix.LocRotScale(Vector(c["pos"]), Euler(c["euler"]), None).inverted()
        for ov in overlays:
            s = st["overlays"][ov["id"]]
            a = s["alpha"]
            ov["holder"].scale = (s["scale"],) * 3
            for o in ov["objs"] + ov.get("extra", []):
                o.color = (1, 1, 1, a)
                o.hide_render = a < 0.002
            if ov["kind"] == "counter":
                ov["text"].data.body = motion.format_counter(ov["item"], s["value"] or 0.0)
            if ov["kind"] == "label":
                part = parts[ov["item"]["target"]]
                anchor = Vector(part.root.location) + ov["delta"]
                p = cam_inv @ anchor
                q = p * (O.DEPTH / -p.z) if p.z < -1e-6 else Vector((0, 0, -O.DEPTH))
                q.z = -O.DEPTH - 0.003
                cx, cy, pw, ph = ov["rect"]
                hl = ov["holder"].location
                sc = s["scale"]
                rx0, rx1 = hl.x + (cx - pw / 2) * sc, hl.x + (cx + pw / 2) * sc
                ry0, ry1 = hl.y + (cy - ph / 2) * sc, hl.y + (cy + ph / 2) * sc
                start = Vector((min(max(q.x, rx0), rx1), min(max(q.y, ry0), ry1), q.z))
                if rx0 < q.x < rx1 and ry0 < q.y < ry1:
                    start = q.copy()
                grow = ease("out", (t - ov["item"]["start"] - 0.1) / 0.35)
                end = start + (q - start) * grow
                O.set_line(ov["leader"], start, end)
                ov["ring"].location = (end.x, end.y, -O.DEPTH + 0.0004)
                vis = a > 0.002 and grow > 0.02
                ov["leader"].hide_render = not vis
                ov["ring"].hide_render = ov["ring"].children[0].hide_render = not (vis and grow > 0.9)
                ov["anchor"] = q
        return st

    def analyze(frames, checks):
        out = {"overlays": {ov["id"]: [] for ov in overlays}, "anchors": {}, "cues": []}
        for f in frames:
            pose(f)
            bpy.context.view_layer.update()
            for ov in overlays:
                a = ov["objs"][0].color[3]
                if a <= 0.01:
                    continue
                box = _projected_box(cam, ov["objs"])
                if box:
                    out["overlays"][ov["id"]].append([f] + [round(v, 4) for v in box] + [round(a, 3)])
                if ov["kind"] == "label" and "anchor" in ov:
                    q = ov["anchor"]
                    out["anchors"].setdefault(ov["id"], []).append([f, round((q.x - screen.left) / screen.width, 4),
                                                                    round((q.y - screen.bottom) / screen.height, 4)])
        for chk in checks:
            f = min(max(int(round(chk["time"] * fps)), 0), job["total"] - 1)
            pose(f)
            bpy.context.view_layer.update()
            part = parts[chk["object"]]
            box = _projected_box(cam, part.meshes)
            out["cues"].append({**chk, "frame": f, "bbox": box, "in_frame": _inside_fraction(box),
                                "visible": _visible_fraction(scene, cam, part, parts)})
        return out

    return pose, analyze


def _inside_fraction(box):
    if not box:
        return 0.0
    w, h = box[2] - box[0], box[3] - box[1]
    if w <= 0 or h <= 0:
        return 0.0
    iw = max(0.0, min(box[2], 1) - max(box[0], 0))
    ih = max(0.0, min(box[3], 1) - max(box[1], 0))
    return round(iw * ih / (w * h), 3)


def _visible_fraction(scene, cam, part, parts, samples=48):
    """Share of the part's surface points that the camera can see (rays not blocked by other parts)."""
    dg = bpy.context.evaluated_depsgraph_get()
    own = {o.name for o in part.meshes}
    skip = {p.cutter[0].name for p in parts.values() if p.cutter}
    points = []
    for o in part.meshes:
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        n = len(me.vertices)
        step = max(1, n // max(1, samples // len(part.meshes)))
        mw = ev.matrix_world
        points += [mw @ me.vertices[i].co for i in range(0, n, step)]
        ev.to_mesh_clear()
    if not points:
        return 0.0
    origin = cam.matrix_world.translation
    seen = 0
    for p in points:
        d = p - origin
        dist = d.length
        d.normalize()
        start, travelled = origin + d * (O.DEPTH * 1.3), O.DEPTH * 1.3
        visible = True
        for _ in range(8):
            hit, loc, _n, _i, obj, _m = scene.ray_cast(dg, start, d, distance=dist - travelled + 1e-3)
            if not hit:
                break
            name = obj.name if obj else ""
            if name in own or (loc - origin).length >= dist - 1e-3 * dist:
                break
            if name in skip or name.endswith("_holder") or obj.parent == cam:
                step = (loc - start).length + 1e-4
                start, travelled = start + d * step, travelled + step
                continue
            visible = False
            break
        seen += visible
    return round(seen / len(points), 3)
