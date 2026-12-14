"""Automatic checks after a render. Cheap and programmatic: text boxes come from Blender's
projected bounding boxes (analysis.json), pixels only for contrast and blank frames."""
import statistics
import subprocess
from pathlib import Path

from . import captions as CAP
from . import layout

MIN_TEXT_SECONDS = 1.2
CONTRAST_SMALL, CONTRAST_LARGE = 4.5, 3.0
MIN_VISIBLE, MIN_IN_FRAME = 0.25, 0.9


def _srgb_to_linear(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


_LUT = [_srgb_to_linear(i) for i in range(256)]


def read_region(png, box, width, height, margin=0.0):
    """RGB pixels of a normalised box (y up), optionally grown by margin. Returns (pixels, w, h, inner)."""
    x0 = max(0, int((box[0] - margin) * width))
    x1 = min(width, int((box[2] + margin) * width + 0.999))
    y0 = max(0, int((1 - box[3] - margin) * height))
    y1 = min(height, int((1 - box[1] + margin) * height + 0.999))
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(png), "-vf", f"crop={w}:{h}:{x0}:{y0}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    inner = (int(box[0] * width) - x0, int((1 - box[3]) * height) - y0,
             int(box[2] * width + 0.999) - x0, int((1 - box[1]) * height + 0.999) - y0)
    return raw, w, h, inner


def luminances(raw):
    return [0.2126 * _LUT[raw[i]] + 0.7152 * _LUT[raw[i + 1]] + 0.0722 * _LUT[raw[i + 2]] for i in range(0, len(raw), 3)]


def contrast_ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def text_contrast(png, box, width, height, kind):
    """Contrast of text against what is right behind it.

    Labels sit on a plate: background = the plate (median inside the box).
    Titles/counters: background = a ring of pixels just outside the text box.
    Text = the 3% of pixels inside the box furthest from that background.
    """
    if kind == "label":
        raw, w, h, _ = read_region(png, box, width, height)
        lum = luminances(raw)
        bg = statistics.median(lum)
        inside = lum
    else:
        margin = 0.02
        raw, w, h, (ix0, iy0, ix1, iy1) = read_region(png, box, width, height, margin)
        lum = luminances(raw)
        ring, inside = [], []
        for y in range(h):
            for x in range(w):
                v = lum[y * w + x]
                (inside if ix0 <= x < ix1 and iy0 <= y < iy1 else ring).append(v)
        bg = statistics.median(ring) if ring else statistics.median(lum)
    far = sorted(inside, key=lambda v: abs(v - bg))
    top = far[int(len(far) * 0.97):] or far[-1:]
    text = statistics.median(top)
    return contrast_ratio(text, bg), bg, text


def frame_stats(frames_dir, count):
    """(mean, stdev) of luminance for every frame, from tiny grey thumbnails."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-framerate", "30", "-i", str(Path(frames_dir) / "%05d.png"),
                          "-frames:v", str(count), "-vf", "scale=36:64:flags=area,format=gray",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    n = 36 * 64
    out = []
    for i in range(0, len(raw) - n + 1, n):
        px = raw[i:i + n]
        out.append((statistics.fmean(px), statistics.pstdev(px)))
    return out


def _result(name, ok, details, note=None, status=None):
    return {"name": name, "status": status or ("PASS" if ok else "FAIL"), "details": details, **({"note": note} if note else {})}


def run(scenes, analyses, frame_dirs, fps_list, video_info=None, caption_items=None, style=None, still=False):
    """Return a list of check results. analyses: one analysis.json dict per scene."""
    results = []
    width = analyses[0]["width"] if analyses else 540
    height = analyses[0]["height"] if analyses else 960

    # 1. safe area
    bad = []
    for sc, an in zip(scenes, analyses):
        for oid, rows in an["overlays"].items():
            off = [r for r in rows if r[5] >= 0.5 and not layout.inside(r[1:5])]
            if off:
                r = off[0]
                bad.append(f"{sc['id']}/{oid}: outside the safe area on {len(off)} frame(s), first at frame {r[0]} "
                           f"box x {r[1]:.3f}-{r[3]:.3f}, y {r[2]:.3f}-{r[4]:.3f} (safe x {layout.SAFE['left']}-{layout.SAFE['right']}, "
                           f"y {layout.SAFE['bottom']}-{layout.SAFE['top']})")
        for oid, rows in an.get("anchors", {}).items():
            off = [r for r in rows if not (0 <= r[1] <= 1 and 0 <= r[2] <= 1)]
            if off:
                bad.append(f"{sc['id']}/{oid}: leader line points off screen on {len(off)} frame(s)")
    for start, end, text in caption_items or []:
        b = CAP.box(text, style)
        if not layout.inside(b):
            bad.append(f"caption \"{text}\" at {start:.2f}s is estimated to leave the safe area")
    n_items = sum(len(an["overlays"]) for an in analyses)
    caps = f" + {len(caption_items)} caption phrases" if caption_items else ""
    results.append(_result("text inside safe area", not bad, bad or [f"{n_items} text items checked on every frame{caps}"]))

    # 2. text on screen long enough
    if not still:
        short = []
        for sc, an, fps in zip(scenes, analyses, fps_list):
            for oid, rows in an["overlays"].items():
                seconds = sum(1 for r in rows if r[5] >= 0.5) / fps
                if seconds < MIN_TEXT_SECONDS:
                    short.append(f"{sc['id']}/{oid}: readable for only {seconds:.2f}s (needs {MIN_TEXT_SECONDS}s); "
                                 f"show it earlier or lengthen the scene")
        results.append(_result("text on screen >= 1.2 s", not short, short or ["all text stays long enough"]))

    # 3. contrast
    low, lines = [], []
    for sc, an, fdir in zip(scenes, analyses, frame_dirs):
        kinds = {l["id"]: "label" for l in sc["labels"]}
        sizes = {t["id"]: t.get("size", "m") for t in sc["texts"]}
        for oid, rows in an["overlays"].items():
            full = [r for r in rows if r[5] >= 0.99] or rows
            if not full:
                continue
            r = full[len(full) // 2]
            png = Path(fdir) / f"{r[0]:05d}.png"
            if not png.exists():
                continue
            ratio, bg, fg = text_contrast(png, r[1:5], width, height, kinds.get(oid, "text"))
            large = kinds.get(oid) != "label" and sizes.get(oid) in ("l", "m")
            need = CONTRAST_LARGE if large else CONTRAST_SMALL
            line = f"{sc['id']}/{oid} (frame {r[0]}): {ratio:.1f}:1 (needs {need}:1)"
            lines.append(line)
            if ratio < need:
                low.append(line)
    results.append(_result("text contrast", not low, low or lines or ["no text"]))

    # 4. named parts visible when named
    hidden, seen = [], []
    for sc, an in zip(scenes, analyses):
        for c in an.get("cues", []):
            ok = c["in_frame"] >= MIN_IN_FRAME and c["visible"] >= MIN_VISIBLE
            line = (f"{sc['id']}: \"{c['cue']}\" at {c['time']:.2f}s -> {c['object']} "
                    f"{c['in_frame'] * 100:.0f}% in frame, {c['visible'] * 100:.0f}% unblocked")
            (seen if ok else hidden).append(line)
    if still:
        pass
    elif hidden or seen:
        results.append(_result("named part visible at its word cue", not hidden, hidden + seen))
    else:
        results.append(_result("named part visible at its word cue", True, ["no word cues on parts"], status="SKIP"))

    # 5. blank frames
    if not still:
        blank = []
        for sc, fdir, an in zip(scenes, frame_dirs, analyses):
            stats = frame_stats(fdir, an["total"])
            if len(stats) != an["total"]:
                blank.append(f"{sc['id']}: read {len(stats)} of {an['total']} frames")
            dead = [i for i, (m, sd) in enumerate(stats) if sd < 1.5]
            if dead:
                blank.append(f"{sc['id']}: {len(dead)} blank frame(s), first {dead[0]}")
        results.append(_result("no blank or black frames", not blank, blank or [f"{sum(a['total'] for a in analyses)} frames checked"]))

    # 6. audio vs video length
    if video_info is not None:
        expected = sum(a["total"] / f for a, f in zip(analyses, fps_list))
        v = video_info["video"]
        detail = [f"video {v:.3f}s, expected {expected:.3f}s"]
        ok = abs(v - expected) <= 1.5 / min(fps_list)
        if video_info["audio"] is None:
            results.append(_result("audio matches video length", ok, detail + ["no audio track (no voice files yet)"],
                                   status="PASS" if ok else "FAIL"))
        else:
            a = video_info["audio"]
            ok = ok and abs(a - v) <= max(1.0 / min(fps_list), 0.05)
            results.append(_result("audio matches video length", ok, detail + [f"audio {a:.3f}s"]))
    return results


def summary(results):
    return "FAIL" if any(r["status"] == "FAIL" for r in results) else "PASS"


def print_report(results, stream=print):
    for r in results:
        stream(f"  [{r['status']}] {r['name']}")
        for d in r["details"][:8]:
            stream(f"         {d}")
        if len(r["details"]) > 8:
            stream(f"         ... {len(r['details']) - 8} more")
    stream(f"  Overall: {summary(results)}")
