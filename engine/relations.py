"""Part sizes and the spatial-relation solver (pure Python).

Authors place parts with relations ("right_of": "big", "gap": 0.2) instead of coordinates.
World axes: X right, Y away from the default camera (depth), Z up.
Every part is built centred on its own origin, with its main axis along local Z;
"axis" turns local Z to world x, y or z.
"""
import math

from . import gearmath

AXIS_EULER = {"z": (0.0, 0.0, 0.0), "y": (math.pi / 2, 0.0, 0.0), "x": (0.0, math.pi / 2, 0.0)}
RELATIONS = ["at", "left_of", "right_of", "above", "below", "in_front_of", "behind",
             "on_top_of", "inside", "meshes_with"]


class PlacementError(ValueError):
    pass


def local_half_extents(block, p):
    """Half size of a part along its local x, y, z (z = the part's axis)."""
    if block == "gear":
        r = gearmath.tip_radius(p["teeth"], p["module"])
        hub = p["thickness"] * 1.1 if p["hub"] else p["thickness"] / 2
        return (r, r, max(p["thickness"] / 2, hub))
    if block == "spring":
        r = p["radius"] + p["wire"] / 2
        return (r, r, p["length"] / 2 + p["wire"] / 2)
    if block in ("shaft", "pin"):
        return (p["radius"], p["radius"], p["length"] / 2)
    if block == "housing":
        if p["shape"] == "cylinder":
            return (p["radius"], p["radius"], p["length"] / 2)
        w, d, h = p["size"]
        return (w / 2, h / 2, d / 2)  # box: local z is depth so axis "y" (default) faces the camera
    if block == "profile":
        xs = [q[0] for q in p["points"]]
        ys = [q[1] for q in p["points"]]
        return ((max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2, p["depth"] / 2 + p["bevel"])
    raise PlacementError(f"unknown part block {block}")


def to_world(vec, axis):
    """Map a local vector to world for a part whose local Z points along axis."""
    x, y, z = vec
    if axis == "y":
        return (x, -z, y)
    if axis == "x":
        return (z, y, -x)
    return (x, y, z)


def to_local(vec, axis):
    x, y, z = vec
    if axis == "y":
        return (x, z, -y)
    if axis == "x":
        return (-z, y, x)
    return (x, y, z)


def world_half_extents(block, p):
    return tuple(abs(c) for c in to_world(local_half_extents(block, p), p.get("axis", "z")))


def plane_angle(delta, axis):
    """Direction (radians) of a world displacement inside the plane of a part with that axis."""
    lx, ly, _ = to_local(delta, axis)
    return math.atan2(ly, lx)


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def solve(objects):
    """objects: [{"id", "block", "params", "place"}] with defaults applied.

    Returns {id: {"location": (x,y,z), "half": (hx,hy,hz), "mesh": {...} or None}}.
    Raises PlacementError with a readable message on bad references or loops.
    """
    by_id = {o["id"]: o for o in objects}
    solved, visiting = {}, set()

    def place(oid, chain):
        if oid in solved:
            return solved[oid]
        if oid in visiting:
            raise PlacementError("placement loop: " + " -> ".join(chain + [oid]))
        visiting.add(oid)
        obj = by_id[oid]
        half = world_half_extents(obj["block"], obj["params"])
        rule = obj.get("place") or {}
        kind = next((k for k in RELATIONS if k in rule), None)
        loc, mesh = (0.0, 0.0, 0.0), None
        if kind == "at":
            loc = tuple(float(v) for v in rule["at"])
        elif kind:
            ref = rule[kind]
            if ref not in by_id:
                raise PlacementError(f"object \"{oid}\": \"{kind}\": \"{ref}\" is not an object in this scene. "
                                     f"Objects: {', '.join(by_id)}")
            if ref == oid:
                raise PlacementError(f"object \"{oid}\" cannot be placed relative to itself")
            other = place(ref, chain + [oid])
            o_loc, o_half = other["location"], other["half"]
            gap = float(rule.get("gap", 0.0 if kind == "on_top_of" else 0.1))
            if kind == "right_of":
                loc = (o_loc[0] + o_half[0] + gap + half[0], o_loc[1], o_loc[2])
            elif kind == "left_of":
                loc = (o_loc[0] - o_half[0] - gap - half[0], o_loc[1], o_loc[2])
            elif kind in ("above", "on_top_of"):
                loc = (o_loc[0], o_loc[1], o_loc[2] + o_half[2] + gap + half[2])
            elif kind == "below":
                loc = (o_loc[0], o_loc[1], o_loc[2] - o_half[2] - gap - half[2])
            elif kind == "behind":
                loc = (o_loc[0], o_loc[1] + o_half[1] + gap + half[1], o_loc[2])
            elif kind == "in_front_of":
                loc = (o_loc[0], o_loc[1] - o_half[1] - gap - half[1], o_loc[2])
            elif kind == "inside":
                loc = o_loc
            elif kind == "meshes_with":
                mesh = mesh_placement(obj, by_id[ref], o_loc, rule)
                loc = mesh["location"]
        loc = _add(loc, tuple(float(v) for v in rule.get("offset", (0, 0, 0))))
        visiting.discard(oid)
        solved[oid] = {"location": loc, "half": half, "mesh": mesh}
        return solved[oid]

    for o in objects:
        place(o["id"], [])
    return solved


def mesh_placement(obj, other, other_loc, rule):
    a, b = obj["params"], other["params"]
    oid, ref = obj["id"], other["id"]
    if obj["block"] != "gear" or other["block"] != "gear":
        raise PlacementError(f"object \"{oid}\": \"meshes_with\" needs two gears "
                             f"(got {obj['block']} and {other['block']})")
    if abs(a["module"] - b["module"]) > 1e-9:
        raise PlacementError(f"gears \"{oid}\" (module {a['module']}) and \"{ref}\" (module {b['module']}) "
                             f"cannot mesh: teeth must have the same size, so give both the same \"module\"")
    if a["axis"] != b["axis"]:
        raise PlacementError(f"gears \"{oid}\" (axis {a['axis']}) and \"{ref}\" (axis {b['axis']}) "
                             f"cannot mesh: give both the same \"axis\"")
    angle = math.radians(float(rule.get("angle", 0.0)))
    dist = gearmath.center_distance(a["teeth"], b["teeth"], a["module"])
    local = (dist * math.cos(angle), dist * math.sin(angle), 0.0)
    loc = _add(other_loc, to_world(local, a["axis"]))
    return {"with": ref, "phi": angle, "location": loc}


def gears_touching(pa, la, pb, lb, tol=1e-6):
    """True if two gears are placed exactly at meshing distance in the same plane."""
    if pa["axis"] != pb["axis"] or abs(pa["module"] - pb["module"]) > tol:
        return False
    delta = tuple(y - x for x, y in zip(la, lb))
    local = to_local(delta, pa["axis"])
    planar = math.hypot(local[0], local[1])
    return abs(local[2]) < 1e-6 and abs(planar - gearmath.center_distance(pa["teeth"], pb["teeth"], pa["module"])) < 1e-6
