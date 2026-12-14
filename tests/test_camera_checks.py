import math
import unittest

from engine import camera, captions, checks, layout, spec
from tests.helpers import load


class CameraFit(unittest.TestCase):
    def test_fit_keeps_parts_in_stage(self):
        pts = camera.corners((0, 0, 1), (2, 0.2, 1))
        stage = layout.stage(True, True, False)
        for yaw in (-30, 0, 25):
            for pitch in (0, 15, 40):
                f = camera.fit(pts, math.radians(yaw), math.radians(pitch), 50, stage, 0.0)
                cam = {"yaw": math.radians(yaw), "pitch": math.radians(pitch), "lens": 50,
                       "shift_x": f["shift_x"], "shift_y": f["shift_y"],
                       "pos": camera.position(f["center"], f["dist"], math.radians(yaw), math.radians(pitch))}
                pr = [camera.project(p, cam) for p in pts]
                box = (min(p[0] for p in pr), min(p[1] for p in pr), max(p[0] for p in pr), max(p[1] for p in pr))
                self.assertTrue(layout.inside(box, stage, tol=1e-3), (yaw, pitch, box))
                # tight: touches the stage on at least one side
                gaps = [box[0] - stage["left"], stage["right"] - box[2], box[1] - stage["bottom"], stage["top"] - box[3]]
                self.assertLess(min(gaps), 0.01)

    def test_shared_objects_frame_the_same(self):
        a, b = spec.resolve_spec(load("gear_ratio.json"))
        self.assertAlmostEqual(a["camera"]["dist"], b["camera"]["dist"], places=6)

    def test_push_in_ends_closer(self):
        s = load("hello.json")
        s["scenes"][0]["camera"] = {"block": "push_in", "amount": 0.6, "at": 1, "duration": 2}
        cam = spec.resolve_spec(s)[0]["camera"]
        start, end = camera.at(0.5, cam), camera.at(5.0, cam)
        d = lambda c: math.dist(c["pos"], cam["center"])
        self.assertAlmostEqual(d(end) / d(start), 0.6, places=3)


class CaptionsAndChecks(unittest.TestCase):
    def test_phrases_are_short_and_cover_speech(self):
        words = [{"word": w, "start": i * 0.4, "end": i * 0.4 + 0.3}
                 for i, w in enumerate("Turn the big gear once, and the small gear turns twice.".split())]
        ph = captions.phrases(words)
        self.assertTrue(all(len(t) <= captions.MAX_CHARS for _, _, t in ph))
        self.assertTrue(all(len(t.split()) <= captions.MAX_WORDS for _, _, t in ph))
        self.assertEqual(" ".join(t for _, _, t in ph).replace(",", ""), "Turn the big gear once and the small gear turns twice.".replace(".", ""))
        for (s0, e0, _), (s1, _, _) in zip(ph, ph[1:]):
            self.assertLessEqual(e0, s1 + 1e-9)

    def test_caption_box_inside_safe_area(self):
        style = spec.load_style("studio")
        self.assertTrue(layout.inside(captions.box("x" * captions.MAX_CHARS, style)))

    def test_contrast_ratio(self):
        self.assertAlmostEqual(checks.contrast_ratio(1.0, 0.0), 21.0)
        self.assertAlmostEqual(checks.contrast_ratio(0.2, 0.2), 1.0)

    def test_safe_area_check_flags_offenders(self):
        sc = {"id": "s", "labels": [], "texts": []}
        an = {"overlays": {"ok": [[0, 0.3, 0.4, 0.6, 0.5, 1.0]], "bad": [[3, 0.7, 0.4, 0.95, 0.5, 1.0]]},
              "anchors": {}, "cues": [], "total": 1, "width": 540, "height": 960}
        res = checks.run([sc], [an], ["."], [15], still=True)
        safe = res[0]
        self.assertEqual(safe["status"], "FAIL")
        self.assertIn("s/bad", safe["details"][0])
        self.assertEqual(len(safe["details"]), 1)


if __name__ == "__main__":
    unittest.main()
