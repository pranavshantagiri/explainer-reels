"""Render a scene or a spec at a chosen quality, with a time estimate measured on this computer.

  python render.py gears --estimate                    compare every quality, render nothing else
  python render.py gears --quality standard            estimate, ask, then render
  python render.py gears --quality high --yes          render without asking

  python render.py specs/hello.json --quality draft    render a spec (validated first)
  python render.py specs/gear_ratio.json --plan        which scenes are cached, which will render, how long
  python render.py specs/gear_ratio.json --still meet:3.5   one frame for a quick look (+ quick checks)

Stop with Ctrl+C at any time; the same command continues where it stopped.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")

QUALITY = {
    "draft":    dict(engine="eevee", width=540, height=960, fps=15, samples=16, raytracing=False),
    "standard": dict(engine="eevee", width=1080, height=1920, fps=30, samples=64, raytracing=True),
    "high":     dict(engine="cycles", width=1080, height=1920, fps=30, samples=64, raytracing=False),
    "max":      dict(engine="cycles", width=1080, height=1920, fps=30, samples=256, raytracing=False),
}
# Per-frame seconds measured on this laptop; used by --plan until a scene has been measured.
BASELINE = {"draft": 1.4, "standard": 18.0, "high": 98.0, "max": 390.0}
HISTORY = ROOT / "out" / "timing_history.json"


def clock(seconds):
    seconds = round(seconds)
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"


def scene_seconds(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("SECONDS"):
            return float(line.split("=")[1])
    sys.exit(f"{path.name} has no SECONDS line")


def run_blender(job, frames, on_frame=None, extra=None):
    """Render frames and return {frame: seconds}."""
    payload = {**job, "frames": frames, **(extra or {})}
    if "spec_scene" in job:  # big jobs go through a file (Windows limits command-line length)
        job_file = Path(job["out"]) / "job.json"
        job_file.write_text(json.dumps(job, sort_keys=True), encoding="utf-8")
        payload = {"job_file": str(job_file), "frames": frames, **(extra or {})}
    command = [str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1",
               "-P", str(ROOT / "blender_worker.py"), "--", json.dumps(payload)]
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    times, log = {}, []
    try:
        for line in proc.stdout:
            log.append(line)
            if line.startswith("@@FRAME"):
                _, frame, took = line.split()
                times[int(frame)] = float(took)
                if on_frame:
                    on_frame(times)
        proc.wait()
    except KeyboardInterrupt:
        proc.kill()
        sys.exit("\nStopped. Run the same command to continue.")
    if proc.returncode or len(times) != len(frames):
        sys.exit("Blender failed:\n" + "".join(log[-25:]))
    return times


def settings_for(name, args, spec_fps=None):
    settings = dict(QUALITY[name])
    if args.samples:
        settings["samples"] = args.samples
    if args.fps:
        settings["fps"] = args.fps
    elif spec_fps and name != "draft":
        settings["fps"] = spec_fps
    return settings


def make_job(scene, name, args):
    settings = settings_for(name, args)
    total = round(scene_seconds(scene) * settings["fps"])
    # Changing the scene, the worker or any setting starts a fresh set of frames.
    key = scene.read_bytes() + (ROOT / "blender_worker.py").read_bytes() + json.dumps(settings).encode()
    out = ROOT / "out" / "frames" / f"{scene.stem}_{name}_{hashlib.sha256(key).hexdigest()[:8]}"
    out.mkdir(parents=True, exist_ok=True)
    return {**settings, "scene": str(scene), "total": total, "out": str(out)}


def remember(quality, per_frame):
    data = json.loads(HISTORY.read_text()) if HISTORY.exists() else {}
    data[quality] = round(per_frame, 3)
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(data, indent=1))


def estimate(job):
    """Time real frames from across the clip. They are kept, so no work is wasted."""
    cache = Path(job["out"]) / "timing.json"
    if cache.exists():
        return json.loads(cache.read_text())["per_frame"]
    total = job["total"]
    if job["engine"] == "cycles":  # slow but steady, so two frames are enough
        times = run_blender(job, sorted({0, total // 2}))
        later = list(times.values())
    else:
        times = run_blender(job, sorted({0, total // 4, total // 2, 3 * total // 4}))
        later = list(times.values())[1:] or list(times.values())  # the first frame also compiles materials
    per_frame = sum(later) / len(later)
    cache.write_text(json.dumps({"per_frame": per_frame, "samples": times}))
    if job.get("quality"):
        remember(job["quality"], per_frame)
    return per_frame


def complete_png(path):
    """True only for a whole PNG: a crash or power cut can leave a full-size file of zeros."""
    try:
        data = path.read_bytes()
    except OSError:
        return False
    return data[:8] == b"\x89PNG\r\n\x1a\n" and data[-8:-4] == b"IEND"


def missing(job):
    return [f for f in range(job["total"]) if not complete_png(Path(job["out"]) / f"{f:05d}.png")]


def encode(frames_dir, fps, video):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps),
                    "-i", str(Path(frames_dir) / "%05d.png"), "-c:v", "libx264", "-crf", "16",
                    "-preset", "slow", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)], check=True)


# ---------------------------------------------------------------- scene modules (scenes/*.py)
def render_module(args):
    scene = ROOT / "scenes" / f"{args.target}.py"
    if not scene.exists():
        sys.exit(f"No scene called {args.target}")

    if args.estimate:
        length = scene_seconds(scene)
        print(f"{'quality':<10}{'size':<12}{'fps':<5}{'per frame':<11}{f'this {length:g}s clip':<16}35s Reel")
        for name in QUALITY:
            job = make_job(scene, name, args)
            per = estimate(job)
            size = f"{job['width']}x{job['height']}"
            print(f"{name:<10}{size:<12}{job['fps']:<5}{f'{per:.1f}s':<11}"
                  f"{clock(per * job['total']):<16}{clock(per * job['fps'] * 35)}", flush=True)
        return

    job = make_job(scene, args.quality, args)
    print("Measuring a few frames...", flush=True)
    per = estimate(job)
    todo = missing(job)
    expected = per * len(todo)
    print(f"{args.quality}: {len(todo)} of {job['total']} frames left, {per:.1f}s each, about {clock(expected)}")
    if todo and not args.yes and input("Render now? [y/N] ").strip().lower() != "y":
        return
    if todo:
        render_frames(job, todo, expected)
    video = ROOT / "out" / f"{scene.stem}_{args.quality}.mp4"
    encode(job["out"], job["fps"], video)
    print(f"Saved {video.relative_to(ROOT)}")


def render_frames(job, todo, expected, extra=None, label=""):
    started = time.time()

    def progress(times):
        done = len(times)
        left = (time.time() - started) / done * (len(todo) - done)
        if done % 10 == 0 or done == len(todo):
            print(f"  {label}{done}/{len(todo)} frames, {clock(left)} left", flush=True)

    run_blender(job, todo, progress, extra)
    print(f"  {label}estimated {clock(expected)}, took {clock(time.time() - started)}", flush=True)


# ---------------------------------------------------------------- specs (specs/*.json)
# Engine code that runs inside Blender (the resolved scene itself is hashed separately, so the
# validator, spec resolver, captions, assembly and checks can change without re-rendering).
BLENDER_CODE = ["camera.py", "gearmath.py", "layout.py", "motion.py", "relations.py", "timing.py", "__init__.py"]


def code_fingerprint():
    """Everything that changes pixels: the worker, the Blender-side engine code and the style packs."""
    engine = ROOT / "engine"
    files = ([ROOT / "blender_worker.py"] + [engine / f for f in BLENDER_CODE]
             + sorted((engine / "bl").glob("*.py")) + sorted((engine / "styles").glob("*.json")))
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(ROOT).as_posix().encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.digest()


def spec_jobs(spec_path, quality, args, scenes, spec):
    from engine.spec import scene_hash
    settings = settings_for(quality, args, spec.get("fps"))
    code = code_fingerprint()
    jobs = []
    for sc in scenes:
        key = scene_hash(sc, code + json.dumps(settings, sort_keys=True).encode())
        out = ROOT / "out" / "frames" / spec_path.stem / f"{sc['id']}_{quality}_{key[:8]}"
        total = max(1, round(sc["duration"] * settings["fps"]))
        jobs.append({**settings, "quality": quality, "spec_scene": sc, "total": total, "out": str(out),
                     "checks": sc["checks"], "key": key})
    return jobs


def per_frame_guess(job):
    cache = Path(job["out"]) / "timing.json"
    if cache.exists():
        return json.loads(cache.read_text())["per_frame"], "measured"
    if HISTORY.exists():
        hist = json.loads(HISTORY.read_text())
        if job["quality"] in hist:
            return hist[job["quality"]], "from last run"
    return BASELINE[job["quality"]], "baseline"


def load_spec(path, args):
    sys.path.insert(0, str(ROOT))
    from engine.spec import load_and_resolve
    from engine.validate import SpecError
    try:
        return load_and_resolve(path, args.voice, args.captions)
    except SpecError as e:
        print(f"{path.name} has problems (nothing was rendered):")
        for line in e.problems:
            print(f"  - {line}")
        sys.exit(1)


def cached_frames(job):
    out = Path(job["out"])
    if not out.exists():
        return 0
    return sum(1 for f in range(job["total"]) if complete_png(out / f"{f:05d}.png"))


def plan(spec_path, args, spec, scenes):
    jobs = spec_jobs(spec_path, args.quality, args, scenes, spec)
    print(f"Plan for {spec_path.name} at {args.quality} ({jobs[0]['width']}x{jobs[0]['height']}, {jobs[0]['fps']} fps)")
    print(f"  {'scene':<14}{'length':<9}{'frames':<9}{'status':<20}{'per frame':<22}time")
    total_time = 0.0
    for sc, job in zip(scenes, jobs):
        have = cached_frames(job)
        left = job["total"] - have
        per, source = per_frame_guess(job)
        status = "cached" if left == 0 else ("will render" if have == 0 else f"resume ({have} done)")
        total_time += per * left
        print(f"  {sc['id']:<14}{sc['duration']:<9.2f}{job['total']:<9}{status:<20}{f'{per:.1f}s ({source})':<22}"
              f"{clock(per * left) if left else '-'}")
    print(f"  Total to render: {clock(total_time)}  (+ ~10s per scene for checks, ~15s to assemble)")
    voiced = [sc["id"] for sc in scenes if sc["narration"]["audio"]]
    print(f"  Narration audio: {', '.join(voiced) if voiced else 'none yet (silent video, estimated word timing)'}")
    return jobs


def parse_still(value, scenes):
    try:
        sid, sec = value.rsplit(":", 1)
        sec = float(sec)
    except ValueError:
        sys.exit("--still needs SCENE:SECONDS, for example --still intro:2.5")
    ids = [s["id"] for s in scenes]
    if sid not in ids:
        sys.exit(f"--still: no scene \"{sid}\". Scenes: {', '.join(ids)}")
    return ids.index(sid), sec


def still(spec_path, args, spec, scenes):
    from engine import checks
    idx, sec = parse_still(args.still, scenes)
    job = spec_jobs(spec_path, args.quality, args, scenes, spec)[idx]
    sc = scenes[idx]
    frame = min(max(0, round(sec * job["fps"])), job["total"] - 1)
    Path(job["out"]).mkdir(parents=True, exist_ok=True)
    png = Path(job["out"]) / f"{frame:05d}.png"
    analysis = Path(job["out"]) / f"still_{frame:05d}.json"
    started = time.time()
    if not (complete_png(png) and analysis.exists()):
        run_blender(job, [] if complete_png(png) else [frame],
                    extra={"analyze": str(analysis), "analyze_frames": [frame], "checks": []})
    dest = ROOT / "out" / "stills" / f"{spec_path.stem}_{sc['id']}_{sec:g}s_{args.quality}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(png, dest)
    print(f"Saved {dest.relative_to(ROOT)} (frame {frame}, {clock(time.time() - started)})")
    an = json.loads(analysis.read_text())
    results = checks.run([sc], [an], [job["out"]], [job["fps"]], still=True)
    checks.print_report(results)


def render_spec(spec_path, args):
    from engine import assemble, captions, checks
    spec, scenes = load_spec(spec_path, args)
    for sc in scenes:
        if sc["narration"]["note"]:
            print(f"Note ({sc['id']}): {sc['narration']['note']}")
    if args.plan:
        plan(spec_path, args, spec, scenes)
        return
    if args.still:
        still(spec_path, args, spec, scenes)
        return
    if args.estimate:
        longest = max(range(len(scenes)), key=lambda i: scenes[i]["duration"])
        seconds = sum(s["duration"] for s in scenes)
        print(f"Measured on scene \"{scenes[longest]['id']}\", scaled to all {len(scenes)} scene(s) ({seconds:.1f}s)")
        print(f"{'quality':<10}{'size':<12}{'fps':<5}{'per frame':<11}{'this spec':<16}35s Reel")
        for name in QUALITY:
            job = spec_jobs(spec_path, name, args, scenes, spec)[longest]
            Path(job["out"]).mkdir(parents=True, exist_ok=True)
            per = estimate(job)
            print(f"{name:<10}{job['width']}x{job['height']:<7}{job['fps']:<5}{f'{per:.1f}s':<11}"
                  f"{clock(per * seconds * job['fps']):<16}{clock(per * job['fps'] * 35)}", flush=True)
        return

    jobs = plan(spec_path, args, spec, scenes)
    need = [j for j in jobs if cached_frames(j) < j["total"]]
    expected = 0.0
    if need:
        print("Measuring a few frames of each scene to render...", flush=True)
        for j in need:
            Path(j["out"]).mkdir(parents=True, exist_ok=True)
            expected += estimate(j) * len(missing(j))
        print(f"{args.quality}: {sum(len(missing(j)) for j in need)} frames left in {len(need)} scene(s), about {clock(expected)}")
        if not args.yes and input("Render now? [y/N] ").strip().lower() != "y":
            return
    started = time.time()
    for sc, job in zip(scenes, jobs):
        Path(job["out"]).mkdir(parents=True, exist_ok=True)
        todo = missing(job)
        analysis = Path(job["out"]) / "analysis.json"
        extra = {"analyze": str(analysis), "checks": job["checks"]}
        if todo:
            print(f"Rendering scene {sc['id']}...", flush=True)
            per = json.loads((Path(job["out"]) / "timing.json").read_text())["per_frame"]
            render_frames(job, todo, per * len(todo), extra, label=f"{sc['id']}: ")
        elif not analysis.exists():
            run_blender(job, [], extra=extra)
    if need:
        print(f"All scenes rendered in {clock(time.time() - started)}")

    # ---- assemble
    style = scenes[0]["style"]
    offset, cap_items, words_note = 0.0, [], []
    use_captions = spec.get("captions", True) if args.captions is None else args.captions
    for sc, job in zip(scenes, jobs):
        n = sc["narration"]
        for w in n["words"]:
            cap_items.append({"word": w["word"], "start": offset + n["lead_in"] + w["start"],
                              "end": offset + n["lead_in"] + w["end"]})
        offset += job["total"] / job["fps"]
        if n["text"] and not n["audio"]:
            words_note.append(sc["id"])
    work = ROOT / "out" / "frames" / spec_path.stem / "_assembly"
    work.mkdir(parents=True, exist_ok=True)
    cap_file = None
    phrases = captions.phrases(cap_items) if use_captions and cap_items else []
    if phrases:
        cap_file = work / "captions.ass"
        captions.write_ass(cap_file, phrases, style)
    font = Path(r"C:\Windows\Fonts") / style["captions"]["font_file"]
    parts = []
    for i, (sc, job) in enumerate(zip(scenes, jobs)):
        parts.append({"frames": job["out"], "fps": job["fps"], "count": job["total"], "transition": sc["transition"],
                      "next_transition": scenes[i + 1]["transition"] if i + 1 < len(scenes) else None,
                      "fade_color": style["palette"].get("fade", style["palette"]["background"]), "audio": sc["narration"]["audio"],
                      "lead_in": sc["narration"]["lead_in"]})
    video = ROOT / "out" / f"{spec_path.stem}_{args.quality}.mp4"
    has_audio = assemble.assemble(parts, video, work, cap_file, font)
    if words_note:
        print(f"Note: no narration audio for scene(s) {', '.join(words_note)}; "
              f"those parts are silent (expected out/voice/{spec_path.stem}/<scene>/narration.wav + words.json)")
    print(f"Saved {video.relative_to(ROOT)}" + (" with narration" if has_audio else " (silent)")
          + (f", {len(phrases)} caption phrases" + (" from estimated timing" if words_note else "") if phrases else ""))

    # ---- checks
    analyses = [json.loads((Path(j["out"]) / "analysis.json").read_text()) for j in jobs]
    info = assemble.probe(video)
    results = checks.run(scenes, analyses, [j["out"] for j in jobs], [j["fps"] for j in jobs],
                         info, phrases, style)
    print("Checks:")
    checks.print_report(results)
    report = {"spec": str(spec_path), "quality": args.quality, "video": str(video), "result": checks.summary(results),
              "duration": info["video"], "audio": has_audio, "scenes": [
                  {"id": sc["id"], "frames": j["total"], "fps": j["fps"], "cache": j["out"], "key": j["key"][:8],
                   "timing": json.loads((Path(j["out"]) / "timing.json").read_text()) if (Path(j["out"]) / "timing.json").exists() else None}
                  for sc, j in zip(scenes, jobs)],
              "checks": results}
    report_path = video.with_suffix(".report.json")
    report_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"Report saved to {report_path.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="a scene in scenes/ (without .py) or a spec file (.json)")
    parser.add_argument("--quality", choices=QUALITY, default="draft")
    parser.add_argument("--samples", type=int, help="override: more is cleaner and slower")
    parser.add_argument("--fps", type=int, help="override frames per second")
    parser.add_argument("--estimate", action="store_true", help="compare all qualities and stop")
    parser.add_argument("--yes", action="store_true", help="do not ask before rendering")
    parser.add_argument("--plan", action="store_true", help="spec: show cached/re-render per scene and the time, render nothing")
    parser.add_argument("--still", metavar="SCENE:SECONDS", help="spec: render one frame for a quick look")
    parser.add_argument("--captions", dest="captions", action="store_true", default=None, help="spec: burn captions (default: spec's setting)")
    parser.add_argument("--no-captions", dest="captions", action="store_false", help="spec: no captions")
    parser.add_argument("--voice", help="spec: folder holding <scene>/narration.wav + words.json (default out/voice/<spec name>)")
    args = parser.parse_args()

    target = Path(args.target)
    if target.suffix.lower() == ".json" or (ROOT / "specs" / f"{args.target}.json").exists() and not (ROOT / "scenes" / f"{args.target}.py").exists():
        spec_path = target if target.suffix.lower() == ".json" else ROOT / "specs" / f"{args.target}.json"
        if not spec_path.exists():
            sys.exit(f"No spec file {spec_path}")
        render_spec(spec_path.resolve(), args)
    else:
        render_module(args)


if __name__ == "__main__":
    main()
