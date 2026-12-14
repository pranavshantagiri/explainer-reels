"""Runs inside Blender: renders the requested frames of one scene. Called by render.py."""
import importlib.util
import json
import os
import sys
import time

import bpy

job = json.loads(sys.argv[sys.argv.index("--") + 1])

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = importlib.util.spec_from_file_location("scene_module", job["scene"])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
pose = module.build(job["total"])

scene = bpy.context.scene
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = job["width"], job["height"], 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.use_persistent_data = True
scene.view_settings.look = "AgX - Medium High Contrast"
if job["engine"] == "cycles":
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = job["samples"]
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
else:
    r.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = job["samples"]
    scene.eevee.use_raytracing = job["raytracing"]

for frame in job["frames"]:
    started = time.time()
    pose(frame)
    final = os.path.join(job["out"], f"{frame:05d}.png")
    partial = os.path.join(job["out"], f"partial_{frame:05d}.png")
    r.filepath = partial
    bpy.ops.render.render(write_still=True)
    os.replace(partial, final)  # an interrupted render never leaves a broken frame behind
    print(f"@@FRAME {frame} {time.time() - started:.3f}", flush=True)
