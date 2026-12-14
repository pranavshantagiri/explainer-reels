import math
import unittest

from engine import gearmath, relations, spec


def obj(oid, block, place=None, **params):
    return {"id": oid, "block": block, "params": {**spec.defaults(f"params_{block}"), **params}, "place": place or {}}


class Relations(unittest.TestCase):
    def solve(self, *objs):
        return relations.solve(list(objs))

    def test_right_of_and_left_of_use_sizes_and_gap(self):
        out = self.solve(obj("a", "shaft", radius=0.1, length=1, axis="z"),
                         obj("b", "shaft", {"right_of": "a", "gap": 0.2}, radius=0.3, length=1, axis="z"),
                         obj("c", "shaft", {"left_of": "a", "gap": 0.0}, radius=0.05, length=1, axis="z"))
        self.assertAlmostEqual(out["b"]["location"][0], 0.1 + 0.2 + 0.3)
        self.assertAlmostEqual(out["c"]["location"][0], -0.1 - 0.05)
        self.assertEqual(out["b"]["location"][1:], (0.0, 0.0))

    def test_above_below_on_top_of(self):
        out = self.solve(obj("box", "housing", size=[1, 1, 2]),
                         obj("pin", "pin", {"on_top_of": "box"}, length=0.4),
                         obj("sp", "spring", {"below": "box", "gap": 0.1}, length=0.6, wire=0.04))
        self.assertAlmostEqual(out["pin"]["location"][2], 1.0 + 0.2)
        self.assertAlmostEqual(out["sp"]["location"][2], -1.0 - 0.1 - (0.3 + 0.02))

    def test_axis_changes_extents(self):
        self.assertEqual(relations.world_half_extents("shaft", {"radius": 0.1, "length": 2, "axis": "x"}), (1.0, 0.1, 0.1))
        self.assertEqual(relations.world_half_extents("shaft", {"radius": 0.1, "length": 2, "axis": "y"}), (0.1, 1.0, 0.1))
        self.assertEqual(relations.world_half_extents("shaft", {"radius": 0.1, "length": 2, "axis": "z"}), (0.1, 0.1, 1.0))

    def test_inside_with_offset(self):
        out = self.solve(obj("case", "housing", {"at": [1, 2, 3]}), obj("p", "pin", {"inside": "case", "offset": [0.1, 0, 0]}))
        self.assertEqual(out["p"]["location"], (1.1, 2.0, 3.0))

    def test_meshes_with_distance_and_angle(self):
        out = self.solve(obj("big", "gear", teeth=36), obj("small", "gear", {"meshes_with": "big", "angle": 90}, teeth=18))
        x, y, z = out["small"]["location"]
        self.assertAlmostEqual(math.hypot(x, z), gearmath.center_distance(36, 18, 0.1))
        self.assertAlmostEqual(x, 0.0, places=9)
        self.assertGreater(z, 0)  # 90 degrees = up, for gears facing the camera (axis y)

    def test_meshing_needs_same_module(self):
        with self.assertRaises(relations.PlacementError) as ctx:
            self.solve(obj("a", "gear", teeth=20), obj("b", "gear", {"meshes_with": "a"}, teeth=10, module=0.2))
        self.assertIn("same \"module\"", str(ctx.exception))

    def test_loop_is_reported(self):
        with self.assertRaises(relations.PlacementError) as ctx:
            self.solve(obj("a", "pin", {"above": "b"}), obj("b", "pin", {"above": "a"}))
        self.assertIn("placement loop", str(ctx.exception))

    def test_chain_resolves_in_any_order(self):
        out = self.solve(obj("c", "pin", {"above": "b", "gap": 0}, length=1),
                         obj("b", "pin", {"above": "a", "gap": 0}, length=1),
                         obj("a", "pin", {"at": [0, 0, 0]}, length=1))
        self.assertAlmostEqual(out["c"]["location"][2], 2.0)

    def test_local_world_roundtrip(self):
        for axis in "xyz":
            v = (0.3, -1.2, 2.5)
            self.assertEqual(tuple(round(a, 9) for a in relations.to_local(relations.to_world(v, axis), axis)), v)


if __name__ == "__main__":
    unittest.main()
