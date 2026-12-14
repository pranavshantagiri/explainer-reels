"""Runs inside Blender (started by tests/test_blender_smoke.py): one still per block scene,
plus checks of the pure-Python camera maths and part sizes against Blender itself."""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import camera as C            # noqa: E402
from engine import relations              # noqa: E402
from engine.bl.build import build_scene, world_corners   # noqa: E402

job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
results = []
for item in job["items"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sd = item["scene"]
    fps = job["fps"]
    total = max(1, round(sd["duration"] * fps))
    pose, analyze = build_scene({"spec_scene": sd, "fps": fps, "width": job["width"], "height": job["height"], "total": total})
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = job["samples"]
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    frame = min(total - 1, round(item["time"] * fps))
    pose(frame)
    bpy.context.view_layer.update()
    out = {"name": item["name"], "frame": frame}

    # camera maths: engine.camera.project must agree with Blender
    cam = scene.camera
    c = C.at(frame / fps, sd["camera"])
    err = 0.0
    for o in sd["objects"]:
        for p in C.corners(o["location"], o["half"]):
            a = C.project(p, c)
            b = world_to_camera_view(scene, cam, Vector(p))
            err = max(err, abs(a[0] - b.x), abs(a[1] - b.y))
    out["projection_error"] = err

    # part sizes: analytic extents (used by the relation solver) vs Blender geometry at rest
    pose(0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sizes = {}
    for o in sd["objects"]:
        root = bpy.data.objects[o["id"] + "_root"]
        pts = []
        for child in root.children_recursive:
            if child.type in ("MESH", "CURVE", "FONT") and not child.hide_render:
                pts += world_corners(child, dg)
        if not pts:
            continue
        half = [(max(p[i] for p in pts) - min(p[i] for p in pts)) / 2 for i in range(3)]
        sizes[o["id"]] = {"blender": [round(h, 4) for h in half], "engine": o["half"]}
    out["sizes"] = sizes

    data = analyze([frame], sd["checks"])
    out["overlays"] = data["overlays"]
    out["cues"] = data["cues"]
    pose(frame)
    r.filepath = os.path.join(job["out"], item["name"] + ".png")
    bpy.ops.render.render(write_still=True)
    results.append(out)
    print("@@SMOKE", item["name"], flush=True)

with open(os.path.join(job["out"], "results.json"), "w", encoding="utf-8") as fh:
    json.dump(results, fh, indent=1)
