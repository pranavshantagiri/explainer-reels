"""Runs inside Blender: renders the requested frames of one scene. Called by render.py.

The job is either a scene module (scenes/*.py with build(total_frames) -> pose(frame))
or a resolved spec scene ("spec_scene"), built by engine/bl/build.py.
With "analyze": path, it also writes per-frame overlay boxes and cue visibility for the checks.
"""
import importlib.util
import json
import os
import sys
import time

import bpy

job = json.loads(sys.argv[sys.argv.index("--") + 1])
if job.get("job_file"):
    with open(job["job_file"], encoding="utf-8") as fh:
        job = {**json.load(fh), **{k: v for k, v in job.items() if k != "job_file"}}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

bpy.ops.wm.read_factory_settings(use_empty=True)
analyze = None
if "spec_scene" in job:
    from engine.bl.build import build_scene
    pose, analyze = build_scene(job)
else:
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
if "spec_scene" not in job:  # spec scenes take colour management from their style pack
    scene.view_settings.look = "AgX - Medium High Contrast"
if job["engine"] == "cycles":
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = job["samples"]
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.seed = 0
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

if analyze and job.get("analyze"):
    started = time.time()
    data = analyze(job.get("analyze_frames", range(job["total"])), job.get("checks", []))
    data.update({"fps": job["fps"], "total": job["total"], "width": job["width"], "height": job["height"]})
    tmp = job["analyze"] + ".partial"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, job["analyze"])
    print(f"@@ANALYZED {time.time() - started:.1f}", flush=True)
