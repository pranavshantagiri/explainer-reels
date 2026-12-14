"""Spec validation: a compact JSON Schema checker (no dependencies) plus meaning checks.

Every problem comes back as "where: what is wrong (allowed values / hint)".

    python -m engine.validate specs/hello.json
"""
import difflib
import json
import re
import sys
from pathlib import Path

from . import timing

SCHEMA_PATH = Path(__file__).with_name("schema.json")
_SCHEMA = None


def schema():
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return _SCHEMA


class SpecError(ValueError):
    def __init__(self, problems):
        self.problems = problems
        super().__init__("\n".join(problems))


# ------------------------------------------------------------------ JSON Schema subset
TYPE_NAMES = {"object": "an object {...}", "array": "a list [...]", "string": "text in quotes",
              "number": "a number", "integer": "a whole number", "boolean": "true or false"}


def _type_ok(value, t):
    if t == "object":
        return isinstance(value, dict)
    if t == "array":
        return isinstance(value, list)
    if t == "string":
        return isinstance(value, str)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def _show(value):
    text = json.dumps(value)
    return text if len(text) <= 40 else text[:37] + "..."


def _suggest(word, options):
    close = difflib.get_close_matches(str(word), [str(o) for o in options], n=1, cutoff=0.6)
    return f" Did you mean \"{close[0]}\"?" if close else ""


def _resolve(node):
    while "$ref" in node:
        name = node["$ref"].split("/")[-1]
        extra = {k: v for k, v in node.items() if k != "$ref"}
        node = {**schema()["$defs"][name], **extra}
    return node


def _describe(branch):
    branch = _resolve(branch)
    if "title" in branch:
        title = branch["title"]
        if "enum" in branch:
            title += " (" + ", ".join(map(str, branch["enum"])) + ")"
        return title
    if "enum" in branch:
        return "one of " + ", ".join(map(str, branch["enum"]))
    if "type" in branch:
        return TYPE_NAMES.get(branch["type"], branch["type"])
    return "a valid value"


def check(value, node, path, errors):
    node = _resolve(node)
    if "const" in node and value != node["const"]:
        errors.append((path, f"must be {_show(node['const'])} (got {_show(value)})"))
        return
    if "enum" in node and value not in node["enum"]:
        allowed = ", ".join(map(str, node["enum"]))
        errors.append((path, f"{_show(value)} is not allowed.{_suggest(value, node['enum'])} Allowed: {allowed}"))
        return
    t = node.get("type")
    if t and not _type_ok(value, t):
        errors.append((path, f"must be {TYPE_NAMES.get(t, t)} (got {_show(value)})"))
        return
    for key in ("anyOf", "oneOf"):
        if key in node:
            _any_of(value, node[key], path, errors)
    for sub in node.get("allOf", []):
        if "if" in sub:
            trial = []
            check(value, sub["if"], path, trial)
            if not trial and "then" in sub:
                check(value, sub["then"], path, errors)
        else:
            check(value, sub, path, errors)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            errors.append((path, f"must be at least {node['minimum']} (got {value})"))
        if "maximum" in node and value > node["maximum"]:
            errors.append((path, f"must be at most {node['maximum']} (got {value})"))
        if "exclusiveMinimum" in node and value <= node["exclusiveMinimum"]:
            errors.append((path, f"must be more than {node['exclusiveMinimum']} (got {value})"))
    if isinstance(value, str):
        if "minLength" in node and len(value) < node["minLength"]:
            errors.append((path, "must not be empty" if node["minLength"] == 1 else f"needs at least {node['minLength']} characters"))
        if "maxLength" in node and len(value) > node["maxLength"]:
            errors.append((path, f"is too long ({len(value)} characters, at most {node['maxLength']} fit on screen)"))
        if "pattern" in node and not re.search(node["pattern"], value):
            hint = node.get("description") or ("expected " + node["title"] if "title" in node else f"pattern {node['pattern']}")
            errors.append((path, f"{_show(value)} is not valid: {hint}"))
    if isinstance(value, list):
        if "minItems" in node and len(value) < node["minItems"]:
            errors.append((path, f"needs at least {node['minItems']} item(s) (got {len(value)})"))
        if "maxItems" in node and len(value) > node["maxItems"]:
            errors.append((path, f"allows at most {node['maxItems']} item(s) (got {len(value)})"))
        if "items" in node:
            for i, item in enumerate(value):
                check(item, node["items"], path + [i], errors)
    if isinstance(value, dict):
        props = node.get("properties", {})
        for req in node.get("required", []):
            if req not in value:
                errors.append((path, f"is missing \"{req}\""))
        extra = node.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                check(item, props[key], path + [key], errors)
            elif extra is False:
                allowed = ", ".join(k for k in props if k != "block") or "(none)"
                errors.append((path + [key], f"unknown field \"{key}\".{_suggest(key, props)} Allowed here: {allowed}"))
            elif isinstance(extra, dict):
                check(item, extra, path + [key], errors)


def _any_of(value, branches, path, errors):
    results = []
    for b in branches:
        trial = []
        check(value, b, path, trial)
        if not trial:
            return
        results.append((b, trial))
    # an object that has the required key of exactly one branch: report that branch's details
    if isinstance(value, dict):
        keyed = [(b, e) for b, e in results
                 if _resolve(b).get("required") and all(k in value for k in _resolve(b)["required"])]
        if len(keyed) == 1:
            errors.extend(keyed[0][1])
            return
    for b, e in results:  # a near-miss of a named option ("primery") gets the "did you mean"
        node = _resolve(b)
        if "enum" in node and isinstance(value, str) and _suggest(value, node["enum"]):
            errors.extend(e)
            return
    same_type = [(b, e) for b, e in results if _type_ok(value, _resolve(b).get("type", "")) and "enum" not in _resolve(b)]
    if len(same_type) == 1 and not isinstance(value, dict):
        errors.extend(same_type[0][1])
        return
    options = "; ".join(_describe(b) for b in branches)
    errors.append((path, f"{_show(value)} is not valid. Use one of: {options}"))


# ------------------------------------------------------------------ meaning checks
def _ids(items):
    return [i.get("id") for i in items if isinstance(i, dict) and i.get("id")]


def semantic(spec):
    errors = []
    seen_scenes = set()
    for si, scene in enumerate(spec["scenes"]):
        sp = ["scenes", si]
        if scene["id"] in seen_scenes:
            errors.append((sp + ["id"], f"scene id \"{scene['id']}\" is used twice; scene ids must be unique"))
        seen_scenes.add(scene["id"])
        if not scene.get("narration") and "duration" not in scene:
            errors.append((sp, "needs \"duration\" (seconds) because it has no \"narration\""))
        objects = scene.get("objects", [])
        if not objects:
            errors.append((sp, "is missing \"objects\" (at least one part to show)"))
        obj = {o["id"]: o for o in objects}
        anims = scene.get("animation", [])
        all_ids = _ids(objects) + _ids(anims) + _ids(scene.get("labels", [])) + _ids(scene.get("text", []))
        for dup in sorted({i for i in all_ids if all_ids.count(i) > 1}):
            errors.append((sp, f"id \"{dup}\" is used more than once in this scene; ids must be unique"))
        words = [timing.normalize(w) for w in timing.split_words(scene.get("narration", ""))]
        narration_words = timing.split_words(scene.get("narration", ""))

        def need_obj(ref, where, kinds=None):
            if ref not in obj:
                errors.append((where, f"\"{ref}\" is not an object in this scene.{_suggest(ref, obj)} "
                                      f"Objects: {', '.join(obj) or '(none)'}"))
                return None
            if kinds and obj[ref]["block"] not in kinds:
                errors.append((where, f"\"{ref}\" is a {obj[ref]['block']}, but this needs a {' or '.join(kinds)}"))
                return None
            return obj[ref]

        def check_time(ref, where):
            if isinstance(ref, dict) and "word" in ref:
                fake = [{"word": w, "start": 0, "end": 0} for w in narration_words]
                if timing.find_phrase(fake, ref["word"], ref.get("occurrence", 1)) is None:
                    errors.append((where, f"word cue \"{ref['word']}\" is not in this scene's narration"
                                          + (f" (occurrence {ref['occurrence']})" if ref.get("occurrence", 1) > 1 else "")
                                          + f". Narration: \"{scene.get('narration', '')}\""))
            if isinstance(ref, dict) and ("after" in ref or "with" in ref):
                other = ref.get("after", ref.get("with"))
                if other not in _ids(anims):
                    errors.append((where, f"\"{other}\" is not the id of an animation in this scene.{_suggest(other, _ids(anims))} "
                                          "Animation ids: " + (', '.join(_ids(anims)) or '(none; add "id" to an animation)')))

        for oi, o in enumerate(objects):
            op = sp + ["objects", oi]
            place = o.get("place") or {}
            kinds = [k for k in ("at", "left_of", "right_of", "above", "below", "in_front_of", "behind",
                                 "on_top_of", "inside", "meshes_with") if k in place]
            if len(kinds) > 1:
                errors.append((op + ["place"], f"give one relation, not {len(kinds)} ({', '.join(kinds)}); use \"offset\" to nudge"))
            if place and not kinds and ("gap" in place or "angle" in place):
                errors.append((op + ["place"], "has gap/angle but no relation such as \"right_of\""))
            for k in kinds:
                if k != "at":
                    need_obj(place[k], op + ["place", k])
            if "angle" in place and "meshes_with" not in place:
                errors.append((op + ["place", "angle"], "\"angle\" only applies to \"meshes_with\""))
            params = o.get("params") or {}
            if o["block"] == "gear":
                teeth, module = params.get("teeth", 24), params.get("module", 0.1)
                root = module * teeth / 2 - 1.25 * module
                if params.get("bore", 0.16) >= root * 0.85:
                    errors.append((op + ["params", "bore"], f"is too big for a {teeth}-tooth gear of module {module}: "
                                                            f"keep it under {root * 0.85:.3f}"))
            if o["block"] == "spring":
                turns, wire, length = params.get("turns", 8), params.get("wire", 0.04), params.get("length", 1.2)
                if (turns + 1.5) * wire > length:
                    errors.append((op + ["params"], f"spring is longer than its free length when solid: "
                                                    f"{turns} turns of {wire} wire need length > {(turns + 1.5) * wire:.3f}"))
            if o["block"] == "profile":
                pts = params.get("points", [])
                if pts and len({tuple(p) for p in pts}) < 3:
                    errors.append((op + ["params", "points"], "needs at least 3 different points"))

        rotating = set()
        drives = []
        for ai, a in enumerate(anims):
            ap = sp + ["animation", ai]
            b = a["block"]
            for key in ("at",):
                if key in a:
                    check_time(a[key], ap + [key])
            if b in ("rotate", "slide", "compress", "highlight", "cutaway"):
                o = need_obj(a["target"], ap + ["target"],
                             {"compress": ["spring"], "cutaway": ["housing"]}.get(b))
                if b == "rotate":
                    given = [k for k in ("rpm", "turns", "degrees") if k in a]
                    if len(given) != 1:
                        errors.append((ap, f"give exactly one of rpm, turns, degrees (got {', '.join(given) or 'none'})"))
                    if "rpm" not in a and "ramp_in" in a:
                        errors.append((ap + ["ramp_in"], "only applies with \"rpm\""))
                    rotating.add(a["target"])
                if b == "slide" and ("to" in a) == ("by" in a):
                    errors.append((ap, "give exactly one of \"to\" (position) or \"by\" (offset)"))
                if b == "compress":
                    if ("ratio" in a) == ("to_length" in a):
                        errors.append((ap, "give exactly one of \"ratio\" or \"to_length\""))
                    elif o:
                        p = o.get("params") or {}
                        solid = (p.get("turns", 8) + 1.5) * p.get("wire", 0.04)
                        new = a.get("to_length", a.get("ratio", 1) * p.get("length", 1.2))
                        if new < solid:
                            errors.append((ap, f"compresses the spring to {new:.3f}, shorter than its solid length {solid:.3f}"))
                        if p.get("compressible") is False:
                            errors.append((ap + ["target"], f"spring \"{a['target']}\" has compressible: false"))
                if b == "cutaway" and o and (o.get("params") or {}).get("hollow") is False:
                    errors.append((ap + ["target"], f"housing \"{a['target']}\" is not hollow, so a cutaway shows nothing inside"))
            if b in ("explode", "assemble"):
                for ti, t in enumerate(a["targets"]):
                    need_obj(t, ap + ["targets", ti])
                if b == "explode" and "hold" in a and "duration" not in a:
                    pass
            if b == "gear_drive":
                d = need_obj(a["driver"], ap + ["driver"], ["gear"])
                f = need_obj(a["target"], ap + ["target"], ["gear"])
                if d and f:
                    if a["driver"] == a["target"]:
                        errors.append((ap, "a gear cannot drive itself"))
                    drives.append((a["driver"], a["target"], ap))
        # meshed gears must be driven consistently
        driven = {t for _, t, _ in drives}
        for _, t, ap in drives:
            if t in rotating:
                errors.append((ap + ["target"], f"gear \"{t}\" is driven by another gear, so it must not have its own rotate"))
        if len(driven) != len(drives):
            errors.append((sp + ["animation"], "a gear is the target of two gear_drive blocks"))
        for oi, o in enumerate(objects):
            m = (o.get("place") or {}).get("meshes_with")
            if not m or m not in obj:
                continue
            pair = {o["id"], m}
            linked = any({d, t} == pair for d, t, _ in drives)
            if not linked and (pair & rotating or pair & driven):
                mover = sorted(pair & (rotating | driven))[0]
                other = (pair - {mover}).pop()
                errors.append((sp + ["objects", oi, "place", "meshes_with"],
                               f"gears \"{o['id']}\" and \"{m}\" mesh, but \"{mover}\" turns on its own and \"{other}\" "
                               f"would jam. Add {{\"block\": \"gear_drive\", \"driver\": \"{mover}\", \"target\": \"{other}\"}}"))

        cam = scene.get("camera") or {}
        for key in ("targets", "to"):
            for ti, t in enumerate(cam.get(key, [])):
                need_obj(t, sp + ["camera", key, ti])
        if "at" in cam:
            check_time(cam["at"], sp + ["camera", "at"])
        for li, label in enumerate(scene.get("labels", [])):
            lp = sp + ["labels", li]
            need_obj(label["target"], lp + ["target"])
            for key in ("at", "until"):
                if key in label:
                    check_time(label[key], lp + [key])
        for ti, item in enumerate(scene.get("text", [])):
            tp = sp + ["text", ti]
            if item["block"] == "counter" and "value" not in item:
                errors.append((tp, "a counter needs \"value\": {\"turns\": \"gear_id\"} or {\"from\": 0, \"to\": 10}"))
            if item["block"] != "counter" and "text" not in item:
                errors.append((tp, f"a {item['block']} needs \"text\""))
            if item["block"] == "counter" and isinstance(item.get("value"), dict) and "turns" in item["value"]:
                need_obj(item["value"]["turns"], tp + ["value", "turns"])
            if "near" in item:
                need_obj(item["near"]["object"], tp + ["near", "object"])
                if "position" in item:
                    errors.append((tp, "give \"position\" or \"near\", not both"))
            if "format" in item:
                try:
                    item["format"].format(1.5)
                except (ValueError, IndexError, KeyError):
                    errors.append((tp + ["format"], f"{_show(item['format'])} is not a valid number format; try \"{{:.2f}}\" or \"{{:.0f}}\""))
            for key in ("at", "until"):
                if key in item:
                    check_time(item[key], tp + [key])
    return errors


# ------------------------------------------------------------------ public API
def format_path(path, spec):
    """scenes[0](intro).objects[1](small).params.teeth"""
    out, node = "", spec
    for part in path:
        if isinstance(part, int):
            out += f"[{part}]"
            node = node[part] if isinstance(node, list) and part < len(node) else None
            if isinstance(node, dict) and isinstance(node.get("id"), str):
                out += f"({node['id']})"
        else:
            out += ("." if out else "") + str(part)
            node = node.get(part) if isinstance(node, dict) else None
    return out or "(top level)"


def validate(spec):
    """Raise SpecError listing every problem, or return None if the spec is good."""
    errors = []
    check(spec, schema(), [], errors)
    if not errors:
        errors = semantic(spec)
    if errors:
        seen, lines = set(), []
        for path, msg in errors:
            line = f"{format_path(path, spec)}: {msg}"
            if line not in seen:
                seen.add(line)
                lines.append(line)
        raise SpecError(lines)


def load(path):
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise SpecError([f"{path}: cannot read file ({e.strerror})"])
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        line = text.splitlines()[e.lineno - 1] if e.lineno <= len(text.splitlines()) else ""
        raise SpecError([f"{path.name} line {e.lineno}, column {e.colno}: not valid JSON ({e.msg})\n    {line.strip()}"])


def main(argv):
    status = 0
    for name in argv or ["specs"]:
        paths = sorted(Path(name).glob("*.json")) if Path(name).is_dir() else [Path(name)]
        for p in paths:
            try:
                validate(load(p))
                print(f"OK    {p}")
            except SpecError as e:
                status = 1
                print(f"ERROR {p}")
                for line in e.problems:
                    print(f"  - {line}")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
