"""Evaluate a resolved scene at time t (pure Python, deterministic).

Blender applies the returned state each frame; tests and the camera fitter use it directly.
"""
import math

from . import gearmath
from .timing import ease, ramp_integral

FADE = 0.25      # text fade in/out seconds
POP = 0.35       # text scale-in seconds


def _progress(anim, t):
    span = max(anim["end"] - anim["start"], 1e-6)
    return (t - anim["start"]) / span


def rotation_angle(anim, t):
    """Signed angle (radians) a rotate block has added by time t."""
    sign = -1.0 if anim["direction"] == "cw" else 1.0
    if anim.get("rpm") is not None:
        w = anim["rpm"] * 2 * math.pi / 60
        dist = ramp_integral(t - anim["start"], anim["end"] - anim["start"], anim["ramp_in"], anim["ramp_out"])
        return sign * w * dist
    total = anim["turns"] * 2 * math.pi if anim.get("turns") is not None else math.radians(anim["degrees"])
    return sign * total * ease(anim["ease"], _progress(anim, t))


def explode_offsets(anim, t, half_of):
    """{id: (dx,dy,dz)} for an explode/assemble block at time t."""
    ids = anim["targets"]
    axis = anim["axis_vector"]
    if anim["block"] == "explode":
        k = ease(anim["ease"], _progress(anim, t))
        if anim.get("hold") is not None:  # come back together after holding
            back = {**anim, "start": anim["end"] + anim["hold"], "end": anim["end"] + anim["hold"] + (anim["end"] - anim["start"])}
            k -= ease(anim["ease"], _progress(back, t))
    else:
        k = 1 - ease(anim["ease"], _progress(anim, t))
    n = len(ids)
    out = {}
    for i, oid in enumerate(ids):
        idx = i - (n - 1) / 2 if anim["from"] == "center" else i
        out[oid] = tuple(a * anim["distance"] * idx * k for a in axis)
    return out


def spring_length(anim, t, rest):
    target = anim["to_length"]
    k = ease(anim["ease"], _progress(anim, t))
    if anim.get("hold") is not None:
        back = {**anim, "start": anim["end"] + anim["hold"], "end": anim["end"] + anim["hold"] + (anim["end"] - anim["start"])}
        k -= ease(anim["ease"], _progress(back, t))
    return rest + (target - rest) * k


def highlight_level(anim, t):
    p = _progress(anim, t)
    if p <= 0 or p >= 1:
        return 0.0
    pulses = anim["pulses"]
    wave = math.sin(math.pi * pulses * p) ** 2
    envelope = ease("smooth", min(1.0, p * 4)) * ease("smooth", min(1.0, (1 - p) * 4))
    return wave * envelope


def overlay_state(item, t, duration):
    """alpha and scale for a label or text."""
    start, end = item["start"], item["end"]
    if t < start - 1e-9 or t > end + 1e-9:
        return 0.0, 1.0
    alpha = ease("out", (t - start) / FADE) if start > 1e-6 else 1.0
    if end < duration - 1e-6:
        alpha = min(alpha, ease("in", (end - t) / FADE) if t > end - FADE else 1.0)
    scale = 0.9 + 0.1 * ease("overshoot", (t - start) / POP) if start > 1e-6 else 1.0
    return alpha, scale


def evaluate(scene, t):
    objects = {o["id"]: o for o in scene["objects"]}
    state = {}
    for oid, o in objects.items():
        rest = o["params"].get("length") if o["block"] == "spring" else None
        state[oid] = {"offset": [0.0, 0.0, 0.0], "spin": math.radians(o["params"].get("angle", 0.0)),
                      "scale": 1.0, "length": rest, "glow": 0.0, "glow_color": None, "cut": 0.0}

    for a in scene["animations"]:
        b = a["block"]
        if b == "rotate":
            state[a["target"]]["spin"] += rotation_angle(a, t)
        elif b == "slide":
            k = ease(a["ease"], _progress(a, t))
            off = state[a["target"]]["offset"]
            for i in range(3):
                off[i] += a["delta"][i] * k
        elif b in ("explode", "assemble"):
            for oid, d in explode_offsets(a, t, None).items():
                for i in range(3):
                    state[oid]["offset"][i] += d[i]
        elif b == "compress":
            st = state[a["target"]]
            st["length"] = spring_length(a, t, objects[a["target"]]["params"]["length"]) if t >= a["start"] else st["length"]
        elif b == "highlight":
            level = highlight_level(a, t)
            st = state[a["target"]]
            if level > st["glow"]:
                st["glow"], st["glow_color"] = level, a["color"]
            st["scale"] *= 1 + 0.035 * level
        elif b == "cutaway":
            st = state[a["target"]]
            st["cut"] = max(st["cut"], ease(a["ease"], _progress(a, t)))

    # meshing gears: followers are positioned by their driver (in dependency order)
    for link in scene.get("links", []):
        d, f = link["driver"], link["target"]
        state[f]["spin"] = gearmath.follower_angle(state[d]["spin"], link["teeth_driver"],
                                                   link["teeth_target"], link["phi"])

    duration = scene["duration"]
    overlays = {}
    for item in scene["labels"] + scene["texts"]:
        alpha, scale = overlay_state(item, t, duration)
        value = None
        if item.get("block") == "counter":
            value = counter_value(item, t, state, objects)
        overlays[item["id"]] = {"alpha": alpha, "scale": scale, "value": value}
    return {"objects": state, "overlays": overlays}


def counter_value(item, t, state, objects):
    src = item["value"]
    if "turns" in src:
        oid = src["turns"]
        base = math.radians(objects[oid]["params"].get("angle", 0.0))
        start_spin = item.get("spin0", {}).get(oid, base)
        return abs(state[oid]["spin"] - start_spin) / (2 * math.pi)
    k = ease(src.get("ease", "smooth"), (t - item["start"]) / max(src.get("duration", item["end"] - item["start"]), 1e-6))
    return src["from"] + (src["to"] - src["from"]) * k


def format_counter(item, value):
    try:
        body = item["format"].format(value)
    except (ValueError, IndexError, KeyError):
        body = f"{value:.2f}"
    return item.get("prefix", "") + body + item.get("suffix", "")


def location(obj, st):
    return tuple(obj["location"][i] + st["offset"][i] for i in range(3))
