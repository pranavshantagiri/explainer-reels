"""Turn a validated spec into fully resolved scenes: every default filled in, every relation
solved to coordinates, every word cue turned into seconds, and the camera framed.

The resolved scene is plain JSON; Blender only has to build and pose it. Same spec + same
word timings => same resolved scene => same frames.
"""
import copy
import hashlib
import json
import math
import wave
from pathlib import Path

from . import camera, layout, motion, relations, timing, validate
from .validate import SpecError

ENGINE = Path(__file__).resolve().parent
ROOT = ENGINE.parent
STYLES = ENGINE / "styles"

DEFAULT_DURATION = {"slide": 1.0, "explode": 1.0, "assemble": 1.0, "compress": 0.8,
                    "highlight": 1.2, "cutaway": 1.2}
LABEL_DEFAULT_AT = 0.3
MIN_TEXT = 1.6   # seconds a label/title stays up at least (the check needs 1.2)


def defaults(def_name):
    node = validate.schema()["$defs"][def_name]
    return {k: copy.deepcopy(v["default"]) for k, v in node.get("properties", {}).items() if "default" in v}


def load_style(style):
    name = style if isinstance(style, str) else style["pack"]
    data = json.loads((STYLES / f"{name}.json").read_text(encoding="utf-8"))
    if isinstance(style, dict):
        data["palette"].update(style.get("palette", {}))
    return data


def color(value, style):
    if isinstance(value, str) and value.startswith("#"):
        return value
    return style["palette"][value]


def voice_files(voice_dir, scene_id):
    folder = Path(voice_dir) / scene_id
    wav, words = folder / "narration.wav", folder / "words.json"
    return (wav if wav.exists() else None), (words if words.exists() else None)


def wav_seconds(path):
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError, OSError):
        return None


def narration_timing(scene, voice_dir):
    """Word times (relative to voice start), voice length, audio path, and a note if estimated."""
    text = scene.get("narration", "")
    if not text:
        return {"words": [], "duration": 0.0, "audio": None, "estimated": False, "note": None}
    wav, words_file = voice_files(voice_dir, scene["id"]) if voice_dir else (None, None)
    if words_file:
        data = timing.load_words(words_file)
        audio_len = wav_seconds(wav) if wav else None
        if audio_len:
            data["duration"] = audio_len
        note = None if wav else f"{words_file} has no narration.wav beside it; timing from words.json, no audio"
        return {**data, "audio": str(wav) if wav else None, "note": note}
    data = timing.estimate_words(text)
    note = "no voice files yet; word times estimated at 2.6 words/s"
    if wav:
        length = wav_seconds(wav)
        if length and data["duration"] > 0:  # stretch the estimate to the real audio length
            k = length / data["duration"]
            for w in data["words"]:
                w["start"], w["end"] = round(w["start"] * k, 3), round(w["end"] * k, 3)
            data["duration"] = length
            note = "narration.wav found but no words.json; word times estimated and stretched to the audio"
    return {**data, "audio": str(wav) if wav else None, "note": note}


def _vec(axis):
    if isinstance(axis, str):
        return {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}[axis]
    n = math.sqrt(sum(a * a for a in axis)) or 1.0
    return tuple(a / n for a in axis)


def resolve_scene(spec, index, voice_dir=None, captions=None):
    raw = spec["scenes"][index]
    where = f"scenes[{index}]({raw['id']})"
    style = load_style(spec.get("style", "studio"))
    narr = narration_timing(raw, voice_dir)
    lead = timing.LEAD_IN if raw.get("narration") else 0.0
    spoken_end = lead + narr["duration"] if raw.get("narration") else 0.0
    duration = max(float(raw.get("duration", 0.0)), spoken_end + timing.END_PAD if raw.get("narration") else 0.0)
    words = narr["words"]
    # text that appears late still gets MIN_TEXT seconds on screen: hold the scene a little longer
    for kind in ("labels", "text"):
        for item in raw.get(kind, []):
            ref = item.get("at", LABEL_DEFAULT_AT if kind == "labels" else 0.0)
            if "until" in item or (isinstance(ref, dict) and ("after" in ref or "with" in ref or "from_end" in ref)):
                continue
            try:
                start = timing.resolve_time(ref, words, {}, duration, where, lead)
            except timing.TimingError as e:
                raise SpecError([str(e)])
            duration = max(duration, start + MIN_TEXT)

    # ---- objects
    objects = []
    for o in raw["objects"]:
        params = {**defaults(f"params_{o['block']}"), **(o.get("params") or {})}
        objects.append({"id": o["id"], "block": o["block"], "params": params, "place": o.get("place") or {}})
    try:
        placed = relations.solve(objects)
    except relations.PlacementError as e:
        raise SpecError([f"{where}: {e}"])
    for o in objects:
        p = placed[o["id"]]
        o["location"] = [round(v, 6) for v in p["location"]]
        o["half"] = [round(v, 6) for v in p["half"]]
        o["euler"] = list(relations.AXIS_EULER[o["params"].get("axis", "z")])
        o["color"] = color(o["params"]["color"], style)
        del o["place"]
    by_id = {o["id"]: o for o in objects}

    # ---- animations (resolve after/with references in dependency order)
    pending = list(enumerate(raw.get("animation", [])))
    resolved, spans = {}, {}
    for _ in range(len(pending) + 1):
        left = []
        for ai, a in pending:
            deps = timing.collect_refs(a.get("at"))
            if any(d not in spans for d in deps):
                left.append((ai, a))
                continue
            try:
                start = timing.resolve_time(a.get("at", 0), words, spans, duration, f"{where}.animation[{ai}].at", lead)
            except timing.TimingError as e:
                raise SpecError([str(e)])
            if start >= duration - 1e-6 and a["block"] != "gear_drive":
                raise SpecError([f"{where}.animation[{ai}]: starts at {start:.2f}s but the scene is only {duration:.2f}s long"])
            if a["block"] == "gear_drive":
                start, end = 0.0, duration
            elif "duration" in a:
                end = start + a["duration"]
            elif a["block"] == "rotate":
                end = duration
            else:
                end = start + DEFAULT_DURATION[a["block"]]
            resolved[ai] = (start, end)
            if a.get("id"):
                spans[a["id"]] = (start, end)
        pending = left
        if not pending:
            break
    if pending:
        raise SpecError([f"{where}.animation[{ai}]: \"after\"/\"with\" references form a loop" for ai, _ in pending])

    animations, links = [], []
    slide_pos = {}
    for ai, a in enumerate(raw.get("animation", [])):
        start, end = resolved[ai]
        b = a["block"]
        r = {**defaults(f"anim_{b}"), **a, "start": round(start, 4), "end": round(end, 4)}
        r.pop("at", None)
        r.pop("notes", None)
        r.setdefault("id", f"{b}_{ai}")
        r.setdefault("ease", "smooth")
        if b == "rotate":
            r.setdefault("rpm", None)
            r.setdefault("turns", None)
            if r["rpm"] is not None and "ramp_out" not in a:
                r["ramp_out"] = 0.0 if end >= duration - 1e-6 else 0.5
        elif b == "slide":
            o = by_id[a["target"]]
            pos = slide_pos.get(a["target"], list(o["location"]))
            delta = list(a["by"]) if "by" in a else [t - p for t, p in zip(a["to"], pos)]
            slide_pos[a["target"]] = [p + d for p, d in zip(pos, delta)]
            r["delta"] = delta
        elif b in ("explode", "assemble"):
            r["axis_vector"] = list(_vec(r["axis"]))
            if "distance" not in a:
                r["distance"] = round(0.6 * max(2 * max(by_id[t]["half"]) for t in a["targets"]), 4)
        elif b == "compress":
            rest = by_id[a["target"]]["params"]["length"]
            r["to_length"] = a.get("to_length", a.get("ratio", 1.0) * rest)
        elif b == "highlight":
            r["color"] = color(r["color"], style) if "color" in a else None
        elif b == "gear_drive":
            links.append(_link(by_id[a["driver"]], by_id[a["target"]], where))
        animations.append(r)
    # static meshing (no drive): still line the teeth up
    for o in raw["objects"]:
        m = (o.get("place") or {}).get("meshes_with")
        if m and not any({l["driver"], l["target"]} == {o["id"], m} for l in links):
            links.append(_link(by_id[m], by_id[o["id"]], where))
    links = _order_links(links, where)

    # ---- overlays
    labels, texts = [], []
    for li, l in enumerate(raw.get("labels", [])):
        item = {**defaults("label"), **l}
        item.pop("notes", None)
        item["start"], item["end"] = _span(l, words, spans, duration, lead, f"{where}.labels[{li}]", LABEL_DEFAULT_AT)
        item["color"] = color(item["color"], style)
        labels.append(item)
    for ti, t in enumerate(raw.get("text", [])):
        item = {**defaults("text"), **t}
        item.pop("notes", None)
        item["start"], item["end"] = _span(t, words, spans, duration, lead, f"{where}.text[{ti}]", 0.0)
        item.setdefault("size", "l" if t["block"] == "title" else "m")
        item.setdefault("position", "top" if t["block"] == "title" and "near" not in t else ("center" if "near" not in t else None))
        if "color" in item:
            item["color"] = color(item["color"], style)
        texts.append(item)

    scene = {"id": raw["id"], "index": index, "duration": round(duration, 4), "style": style,
             "objects": objects, "animations": animations, "links": links,
             "labels": labels, "texts": texts}
    for item in texts:  # counters of turns count from when they appear
        if item["block"] == "counter" and "turns" in item["value"]:
            st = motion.evaluate(scene, item["start"])
            item["spin0"] = {item["value"]["turns"]: st["objects"][item["value"]["turns"]]["spin"]}

    # ---- camera
    cam_raw = raw.get("camera") or {"block": "auto"}
    has_captions = bool(raw.get("narration")) and (captions if captions is not None else spec.get("captions", True))
    def pos_y(t):
        p = t.get("position")
        return p["y"] if isinstance(p, dict) else {"top": 1, "upper": 0.75, "center": 0.5, "lower": 0.25, "bottom": 0}.get(p, 0.5)
    has_title = any(t.get("position") is not None and pos_y(t) > 0.8 for t in texts)
    has_bottom = any(t["near"].get("side", "below") == "below" for t in texts if t.get("near")) or \
        any(t.get("position") is not None and pos_y(t) < 0.35 for t in texts)
    stage = layout.stage(has_title, has_captions, bool(labels), has_bottom)
    scene["camera"] = _camera(cam_raw, scene, stage, words, spans, duration, lead, where)
    scene["stage"] = stage
    scene["safe"] = layout.SAFE
    scene["transition"] = raw.get("transition", "cut")
    scene["narration"] = {"text": raw.get("narration", ""), "lead_in": lead, "words": words,
                          "voice_seconds": narr["duration"], "audio": narr["audio"],
                          "estimated": narr.get("estimated", False), "note": narr.get("note")}
    scene["checks"] = _cue_checks(raw, scene, words, spans, duration, lead, where)
    return scene


def _span(item, words, spans, duration, lead, where, default_at):
    try:
        start = timing.resolve_time(item.get("at", default_at), words, spans, duration, where + ".at", lead)
        end = timing.resolve_time(item["until"], words, spans, duration, where + ".until", lead) if "until" in item else duration
    except timing.TimingError as e:
        raise SpecError([str(e)])
    if start >= duration:
        raise SpecError([f"{where}: appears at {start:.2f}s but the scene is only {duration:.2f}s long"])
    if end <= start:
        raise SpecError([f"{where}: \"until\" ({end:.2f}s) is not after \"at\" ({start:.2f}s)"])
    return round(start, 4), round(min(end, duration), 4)


def _link(driver, target, where):
    pa, pb = driver["params"], target["params"]
    if not relations.gears_touching(pa, driver["location"], pb, target["location"]):
        raise SpecError([f"{where}: gears \"{driver['id']}\" and \"{target['id']}\" are not placed so their teeth mesh; "
                         f"place one with {{\"meshes_with\": \"{driver['id']}\"}}"])
    delta = [b - a for a, b in zip(driver["location"], target["location"])]
    return {"driver": driver["id"], "target": target["id"], "teeth_driver": pa["teeth"],
            "teeth_target": pb["teeth"], "phi": relations.plane_angle(delta, pa["axis"])}


def _order_links(links, where):
    ordered, done = [], set()
    targets = {l["target"] for l in links}
    for _ in range(len(links) + 1):
        for l in links:
            if l in ordered:
                continue
            if l["driver"] not in targets or l["driver"] in done:
                ordered.append(l)
                done.add(l["target"])
    if len(ordered) != len(links):
        raise SpecError([f"{where}: gear drives form a loop"])
    return ordered


def object_boxes(scene, ids, samples=24):
    """World corner points of the given objects over the whole scene (for framing)."""
    times = [scene["duration"] * i / samples for i in range(samples + 1)]
    for a in scene["animations"]:
        times += [a["start"], a["end"]]
    pts = []
    objs = {o["id"]: o for o in scene["objects"]}
    for t in sorted(set(times)):
        st = motion.evaluate(scene, min(t, scene["duration"]))["objects"]
        for oid in ids:
            pts += camera.corners(motion.location(objs[oid], st[oid]), objs[oid]["half"])
    return pts


def _camera(raw, scene, stage, words, spans, duration, lead, where):
    cam = {**defaults("camera"), **raw}
    cam["block"] = "static" if cam["block"] == "auto" else cam["block"]
    cam.setdefault("degrees", 24.0 if cam["block"] == "orbit" else 6.0)
    cam["duration"] = duration
    targets = cam.get("targets") or [o["id"] for o in scene["objects"]]
    yaws = camera.yaw_samples(cam)
    pts = object_boxes(scene, targets)
    fitted = camera.fit(pts, math.radians(cam["yaw"]), math.radians(cam["pitch"]), cam["lens"], stage,
                        cam["padding"], yaws)
    cam.update(fitted)
    if cam["block"] == "push_in":
        try:
            start = timing.resolve_time(raw.get("at", 0.0), words, spans, duration, where + ".camera.at", lead)
        except timing.TimingError as e:
            raise SpecError([str(e)])
        cam["start"] = start
        cam["end"] = min(duration, start + raw.get("duration", duration - start))
        cam.setdefault("ease", "smooth")
        if raw.get("to"):
            end_fit = camera.fit(object_boxes(scene, raw["to"]), math.radians(cam["yaw"]), math.radians(cam["pitch"]),
                                 cam["lens"], stage, cam["padding"])
            # keep the lens shift of the wide shot; move the aim point instead
            cam["to_center"], cam["to_dist"] = end_fit["center"], end_fit["dist"]
        else:
            cam["to_center"], cam["to_dist"] = fitted["center"], fitted["dist"] * cam["amount"]
    cam.pop("at", None)
    cam["targets"] = targets
    return cam


def _cue_checks(raw, scene, words, spans, duration, lead, where):
    """Moments when a part is named: it must be on screen then."""
    out = []

    def add(ref, ids, what):
        if isinstance(ref, dict) and "word" in ref:
            t = timing.resolve_time(ref, words, spans, duration, where, lead)
            for oid in ids:
                out.append({"time": round(t, 4), "object": oid, "cue": ref["word"], "what": what})

    for i, a in enumerate(raw.get("animation", [])):
        ids = a.get("targets") or ([a["target"]] if "target" in a else [])
        add(a.get("at"), ids, f"animation[{i}] {a['block']}")
    for i, l in enumerate(raw.get("labels", [])):
        add(l.get("at"), [l["target"]], f"label {l['id']}")
    return out


def frame_hash_payload(scene):
    """The parts of a resolved scene that change pixels (narration text and audio do not)."""
    return {k: v for k, v in scene.items() if k not in ("narration", "checks", "transition", "index")}


def scene_hash(scene, extra=b""):
    data = json.dumps(frame_hash_payload(scene), sort_keys=True, separators=(",", ":")).encode() + extra
    return hashlib.sha256(data).hexdigest()


def load_and_resolve(path, voice_dir=None, captions=None):
    """Validate a spec file and resolve every scene. Raises SpecError with readable lines.

    voice_dir holds <scene_id>/narration.wav + words.json (default out/voice/<spec name>)."""
    path = Path(path)
    spec = validate.load(path)
    validate.validate(spec)
    voice_dir = Path(voice_dir) if voice_dir else ROOT / "out" / "voice" / path.stem
    scenes = [resolve_scene(spec, i, voice_dir, captions) for i in range(len(spec["scenes"]))]
    return spec, scenes


def resolve_spec(spec, voice_dir=None, captions=None):
    """Validate and resolve an in-memory spec dict (used by tests and tools)."""
    validate.validate(spec)
    return [resolve_scene(spec, i, voice_dir, captions) for i in range(len(spec["scenes"]))]
