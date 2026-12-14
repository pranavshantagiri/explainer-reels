"""Camera maths (pure Python): projection, automatic framing into the safe area, and moves.

The camera looks at a centre point from yaw/pitch angles. Lens shift moves that centre to the
middle of the stage (the part of the safe area kept for 3D parts), so framing never puts parts
under Instagram's buttons.
"""
import math

from . import layout
from .timing import ease


def basis(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    forward = (-sy * cp, cy * cp, -sp)
    right = (cy, sy, 0.0)
    up = (right[1] * forward[2] - right[2] * forward[1],
          right[2] * forward[0] - right[0] * forward[2],
          right[0] * forward[1] - right[1] * forward[0])
    return forward, right, up


def euler(yaw, pitch):
    """Blender XYZ euler for a camera looking along basis(yaw, pitch).forward."""
    return (math.pi / 2 - pitch, 0.0, yaw)


def position(center, dist, yaw, pitch):
    f, _, _ = basis(yaw, pitch)
    return tuple(c - fi * dist for c, fi in zip(center, f))


def project(point, cam):
    """Normalised (x, y, depth) of a world point, matching Blender's world_to_camera_view."""
    f, r, u = basis(cam["yaw"], cam["pitch"])
    v = [p - c for p, c in zip(point, cam["pos"])]
    depth = sum(a * b for a, b in zip(v, f))
    if depth <= 1e-6:
        return (math.nan, math.nan, depth)
    k = cam["lens"] / layout.SENSOR
    x = sum(a * b for a, b in zip(v, r)) / depth * k
    y = sum(a * b for a, b in zip(v, u)) / depth * k
    return (0.5 + (x - cam["shift_x"]) / layout.ASPECT, 0.5 + y - cam["shift_y"], depth)


def corners(center, half):
    return [(center[0] + sx * half[0], center[1] + sy * half[1], center[2] + sz * half[2])
            for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def _bounds(points):
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return tuple((a + b) / 2 for a, b in zip(lo, hi)), max(b - a for a, b in zip(lo, hi))


def fit(points, yaw, pitch, lens, stage, padding=0.01, yaws=None):
    """Smallest camera distance at which every point lies inside the stage (shrunk by padding).

    Returns {"center", "dist", "shift_x", "shift_y"}. yaws: extra yaw angles that must also fit
    (for orbits and sways).
    """
    area = {"left": stage["left"] + padding, "right": stage["right"] - padding,
            "bottom": stage["bottom"] + padding, "top": stage["top"] - padding}
    points = sorted({tuple(round(c, 6) for c in p) for p in points})
    center, size = _bounds(points)
    yaws = list(yaws or []) or [yaw]
    sx = (area["left"] + area["right"]) / 2
    sy = (area["bottom"] + area["top"]) / 2
    shift_x, shift_y = (0.5 - sx) * layout.ASPECT, 0.5 - sy
    size = max(size, 1e-3)

    k = lens / layout.SENSOR
    frames = [basis(y, pitch) for y in yaws]
    # relative to the centre, so each projection is a few multiply-adds
    rel = [(p[0] - center[0], p[1] - center[1], p[2] - center[2]) for p in points]

    def boxes(dist):
        out = []
        for f, r, u in frames:
            x0 = y0 = math.inf
            x1 = y1 = -math.inf
            for vx, vy, vz in rel:
                depth = vx * f[0] + vy * f[1] + vz * f[2] + dist
                if depth <= 0.05 * size:
                    return None
                x = 0.5 + ((vx * r[0] + vy * r[1] + vz * r[2]) / depth * k - shift_x) / layout.ASPECT
                y = 0.5 + (vx * u[0] + vy * u[1] + vz * u[2]) / depth * k - shift_y
                x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            out.append((x0, y0, x1, y1))
        return out

    def fits(dist):
        bs = boxes(dist)
        return bs is not None and all(layout.inside(b, area, tol=0) for b in bs)

    dist = size
    for _ in range(3):
        lo, hi = size * 0.2, size * 400
        for _ in range(40):
            mid = math.sqrt(lo * hi)
            if fits(mid):
                hi = mid
            else:
                lo = mid
        dist = hi
        # re-centre: perspective makes the projected box sit off-centre
        bs = boxes(dist)
        x0 = min(b[0] for b in bs); x1 = max(b[2] for b in bs)
        y0 = min(b[1] for b in bs); y1 = max(b[3] for b in bs)
        shift_x += ((x0 + x1) / 2 - sx) * layout.ASPECT
        shift_y += (y0 + y1) / 2 - sy
    lo, hi = size * 0.2, size * 400
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        if fits(mid):
            hi = mid
        else:
            lo = mid
    return {"center": list(center), "dist": hi, "shift_x": shift_x, "shift_y": shift_y}


def at(t, cam):
    """Camera pose at scene time t. cam is the resolved camera block from spec.resolve."""
    yaw, pitch = math.radians(cam["yaw"]), math.radians(cam["pitch"])
    center, dist = cam["center"], cam["dist"]
    D = max(cam["duration"], 1e-6)
    block = cam["block"]
    if block == "orbit":
        yaw += math.radians(cam["degrees"]) * (ease("sine", t / D) - 0.5)
    elif block == "sway":
        period = cam.get("period") or D
        yaw += math.radians(cam["degrees"]) * math.sin(2 * math.pi * t / period)
    elif block == "push_in":
        k = ease(cam["ease"], (t - cam["start"]) / max(cam["end"] - cam["start"], 1e-6))
        center = [a + (b - a) * k for a, b in zip(center, cam["to_center"])]
        dist = dist + (cam["to_dist"] - dist) * k
    return {"pos": position(center, dist, yaw, pitch), "euler": euler(yaw, pitch),
            "yaw": yaw, "pitch": pitch, "lens": cam["lens"],
            "shift_x": cam["shift_x"], "shift_y": cam["shift_y"]}


def yaw_samples(cam, n=9):
    """Yaw angles (radians) the camera passes through, for fitting."""
    base = math.radians(cam["yaw"])
    if cam["block"] in ("orbit", "sway"):
        span = math.radians(cam["degrees"]) * (0.5 if cam["block"] == "orbit" else 1.0)
        return [base - span + 2 * span * i / (n - 1) for i in range(n)]
    return [base]
