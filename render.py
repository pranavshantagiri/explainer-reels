"""Render a scene at a chosen quality, with a time estimate measured on this computer.

  python render.py gears --estimate              compare every quality, render nothing else
  python render.py gears --quality standard      estimate, ask, then render
  python render.py gears --quality high --yes    render without asking

Stop with Ctrl+C at any time; the same command continues where it stopped.
"""
import argparse
import hashlib
import json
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


def run_blender(job, frames, on_frame=None):
    """Render frames and return {frame: seconds}."""
    command = [str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1",
               "-P", str(ROOT / "blender_worker.py"), "--", json.dumps({**job, "frames": frames})]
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


def make_job(scene, name, args):
    settings = dict(QUALITY[name])
    if args.samples:
        settings["samples"] = args.samples
    if args.fps:
        settings["fps"] = args.fps
    total = round(scene_seconds(scene) * settings["fps"])
    # Changing the scene, the worker or any setting starts a fresh set of frames.
    key = scene.read_bytes() + (ROOT / "blender_worker.py").read_bytes() + json.dumps(settings).encode()
    out = ROOT / "out" / "frames" / f"{scene.stem}_{name}_{hashlib.sha256(key).hexdigest()[:8]}"
    out.mkdir(parents=True, exist_ok=True)
    return {**settings, "scene": str(scene), "total": total, "out": str(out)}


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
        later = list(times.values())[1:]  # the first frame also compiles materials
    per_frame = sum(later) / len(later)
    cache.write_text(json.dumps({"per_frame": per_frame, "samples": times}))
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scene", help="name of a file in scenes/, without .py")
    parser.add_argument("--quality", choices=QUALITY, default="draft")
    parser.add_argument("--samples", type=int, help="override: more is cleaner and slower")
    parser.add_argument("--fps", type=int, help="override frames per second")
    parser.add_argument("--estimate", action="store_true", help="compare all qualities and stop")
    parser.add_argument("--yes", action="store_true", help="do not ask before rendering")
    args = parser.parse_args()

    scene = ROOT / "scenes" / f"{args.scene}.py"
    if not scene.exists():
        sys.exit(f"No scene called {args.scene}")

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
        started = time.time()

        def progress(times):
            done = len(times)
            left = (time.time() - started) / done * (len(todo) - done)
            if done % 10 == 0 or done == len(todo):
                print(f"  {done}/{len(todo)} frames, {clock(left)} left", flush=True)

        run_blender(job, todo, progress)
        print(f"Estimated {clock(expected)}, took {clock(time.time() - started)}")

    video = ROOT / "out" / f"{scene.stem}_{args.quality}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(job["fps"]),
                    "-i", str(Path(job["out"]) / "%05d.png"), "-c:v", "libx264", "-crf", "16",
                    "-preset", "slow", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)], check=True)
    print(f"Saved {video.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
