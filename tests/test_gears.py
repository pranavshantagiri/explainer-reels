import math
import unittest

from engine import gearmath, motion, spec
from tests.helpers import load


class GearMath(unittest.TestCase):
    def test_tooth_centred_on_zero(self):
        pts = gearmath.outline(20, 0.1)
        # outline is symmetric about the x axis: mirror of every point is (nearly) another point
        for x, y in pts[:40]:
            self.assertTrue(min(math.hypot(x - a, -y - b) for a, b in pts) < 1e-9)
        tip = max(math.hypot(x, y) for x, y in pts)
        self.assertAlmostEqual(tip, gearmath.tip_radius(20, 0.1), places=9)

    def test_ratio(self):
        for zd, zf in ((36, 18), (12, 30), (17, 23)):
            a = gearmath.follower_angle(0.0, zd, zf, 0.4)
            b = gearmath.follower_angle(1.0, zd, zf, 0.4)
            self.assertAlmostEqual(b - a, -zd / zf)

    def test_tooth_meets_gap_at_contact(self):
        """At the contact point, the driver's tooth phase plus the follower's equals half a pitch."""
        for zd, zf in ((36, 18), (13, 29), (24, 24)):
            for phi in (0.0, 0.7, math.pi / 2, 2.5):
                for theta in (0.0, 0.123, 1.0, 5.0):
                    f = gearmath.follower_angle(theta, zd, zf, phi)
                    pd = gearmath.tooth_phase(phi, theta, zd)
                    pf = gearmath.tooth_phase(phi + math.pi, f, zf)
                    self.assertAlmostEqual((pd + pf) % 1.0, 0.5, places=9, msg=(zd, zf, phi, theta))

    def test_spec_drive_turns_twice(self):
        scene = spec.resolve_spec(load("gear_ratio.json"))[1]
        anim = next(a for a in scene["animations"] if a["block"] == "rotate")
        before = motion.evaluate(scene, anim["start"])["objects"]
        after = motion.evaluate(scene, anim["end"])["objects"]
        big = after["big"]["spin"] - before["big"]["spin"]
        small = after["small"]["spin"] - before["small"]["spin"]
        self.assertAlmostEqual(abs(big), 2 * math.pi, places=6)
        self.assertAlmostEqual(small / big, -2.0, places=6)

    def test_counters_show_turns(self):
        scene = spec.resolve_spec(load("gear_ratio.json"))[1]
        st = motion.evaluate(scene, scene["duration"])
        self.assertAlmostEqual(st["overlays"]["big_turns"]["value"], 1.0, places=6)
        self.assertAlmostEqual(st["overlays"]["small_turns"]["value"], 2.0, places=6)


class Motion(unittest.TestCase):
    def test_deterministic(self):
        scene = spec.resolve_spec(load("gear_ratio.json"))[0]
        self.assertEqual(motion.evaluate(scene, 2.345), motion.evaluate(scene, 2.345))

    def test_smooth_start(self):
        scene = spec.resolve_spec(load("hello.json"))[0]
        a = motion.evaluate(scene, 0.0)["objects"]["gear"]["spin"]
        b = motion.evaluate(scene, 1 / 30)["objects"]["gear"]["spin"]
        c = motion.evaluate(scene, 2.0)["objects"]["gear"]["spin"]
        d = motion.evaluate(scene, 2.0 + 1 / 30)["objects"]["gear"]["spin"]
        self.assertLess(abs(b - a), abs(d - c) * 0.1)  # eases in, no jump to full speed


if __name__ == "__main__":
    unittest.main()
