"""Blender smoke test: a draft still of every block (out/test_stills/*.png + sheet.png).

Slow-ish (one Blender launch, ~1 minute). Skip with:  set SKIP_BLENDER=1
"""
import json
import os
import statistics
import subprocess
import unittest
from pathlib import Path

from engine import checks, layout, spec
from tests.helpers import ROOT

BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
OUT = ROOT / "out" / "test_stills"


def scene(sid, objects, animation=(), style="studio", camera=None, labels=(), text=(), duration=3.0, narration=None):
    s = {"id": sid, "duration": duration, "objects": list(objects), "animation": list(animation),
         "labels": list(labels), "text": list(text)}
    if camera:
        s["camera"] = camera
    if narration:
        s["narration"] = narration
    return {"spec_version": "0.1", "title": sid, "style": style, "captions": False, "scenes": [s]}


GEAR = {"id": "g", "block": "gear", "params": {"teeth": 24}}
CASES = [
    # name, spec, seconds  (together these use every block)
    ("gear_title", scene("gear_title", [GEAR], [{"block": "rotate", "target": "g", "rpm": 20}],
                         text=[{"id": "t", "block": "title", "text": "Gear + title"}]), 1.5),
    ("spring_compress_label", scene("spring_compress_label",
        [{"id": "s", "block": "spring", "params": {"turns": 9, "radius": 0.3, "wire": 0.05, "length": 1.6, "color": "primary"}}],
        [{"block": "compress", "target": "s", "ratio": 0.55, "at": 0.5, "duration": 1.0}], style="paper",
        labels=[{"id": "l", "text": "spring", "target": "s", "at": 0.2}]), 1.8),
    ("shaft_slide", scene("shaft_slide", [{"id": "a", "block": "shaft", "params": {"radius": 0.12, "length": 2, "axis": "x"}},
                                          {"id": "b", "block": "shaft", "params": {"radius": 0.2, "length": 0.4, "axis": "x", "color": "secondary"}, "place": {"inside": "a", "offset": [-0.6, 0, 0]}}],
        [{"block": "slide", "target": "b", "by": [1.2, 0, 0], "at": 0.3, "duration": 1.5}]), 1.2),
    ("housing_cutaway", scene("housing_cutaway",
        [{"id": "h", "block": "housing", "params": {"shape": "cylinder", "radius": 0.6, "length": 1.4, "axis": "x"}},
         {"id": "p", "block": "pin", "params": {"length": 0.7, "radius": 0.1, "color": "primary"}, "place": {"inside": "h"}}],
        [{"block": "cutaway", "target": "h", "at": 0.2, "duration": 1.0}], style="paper"), 2.0),
    ("pin_highlight", scene("pin_highlight",
        [{"id": "a", "block": "pin", "params": {"length": 1.0, "radius": 0.12, "ends": "point"}},
         {"id": "b", "block": "pin", "params": {"length": 0.8, "radius": 0.12, "ends": "flat"}, "place": {"right_of": "a", "gap": 0.3}}],
        [{"block": "highlight", "target": "a", "at": 0.5, "duration": 1.0, "pulses": 1}]), 1.0),
    ("profile_rotate_counter", scene("profile_rotate_counter",
        [{"id": "k", "block": "profile", "params": {"points": [[0, 0], [2, 0], [2, 0.2], [1.8, 0.35], [1.6, 0.2], [1.4, 0.4], [1.2, 0.2], [1, 0.5], [0, 0.5]],
                                                    "holes": [[[0.15, 0.15], [0.35, 0.15], [0.35, 0.35], [0.15, 0.35]]], "depth": 0.12, "color": "accent"}}],
        [{"block": "rotate", "target": "k", "degrees": 30, "at": 0.2, "duration": 2}], style="paper",
        text=[{"id": "n", "block": "counter", "value": {"from": 0, "to": 30}, "format": "{:.0f}", "suffix": " deg", "position": "lower"}]), 1.5),
    ("gear_drive_orbit", scene("gear_drive_orbit",
        [{"id": "big", "block": "gear", "params": {"teeth": 30}},
         {"id": "small", "block": "gear", "params": {"teeth": 12, "color": "secondary"}, "place": {"meshes_with": "big", "angle": 30}}],
        [{"block": "rotate", "target": "big", "turns": 0.5, "duration": 3},
         {"block": "gear_drive", "driver": "big", "target": "small"}], camera={"block": "orbit", "degrees": 40}), 1.5),
    ("explode_sway", scene("explode_sway",
        [{"id": "a", "block": "pin", "params": {"length": 0.6}},
         {"id": "b", "block": "spring", "params": {"turns": 5, "radius": 0.08, "wire": 0.025, "length": 0.4}, "place": {"above": "a", "gap": 0}},
         {"id": "c", "block": "pin", "params": {"length": 0.5, "color": "primary"}, "place": {"above": "b", "gap": 0}}],
        [{"block": "explode", "targets": ["a", "b", "c"], "axis": "z", "at": 0.3, "duration": 1.0}], style="paper",
        camera={"block": "sway", "degrees": 8}), 1.6),
    ("assemble_push_in", scene("assemble_push_in",
        [{"id": "a", "block": "gear", "params": {"teeth": 20, "hub": False}},
         {"id": "b", "block": "shaft", "params": {"radius": 0.16, "length": 1.2}}],
        [{"block": "assemble", "targets": ["b", "a"], "axis": "y", "distance": 1.0, "at": 0.2, "duration": 1.2}],
        camera={"block": "push_in", "amount": 0.7, "at": 0.5, "duration": 2}), 1.0),
]


@unittest.skipIf(os.environ.get("SKIP_BLENDER") or not BLENDER.exists(), "Blender not available or SKIP_BLENDER set")
class BlenderSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(parents=True, exist_ok=True)
        items = [{"name": name, "scene": spec.resolve_spec(s)[0], "time": t} for name, s, t in CASES]
        job = OUT / "smoke_job.json"
        job.write_text(json.dumps({"items": items, "out": str(OUT), "fps": 15, "width": 270, "height": 480, "samples": 8}))
        proc = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1",
                               "-P", str(ROOT / "tests" / "blender_smoke.py"), "--", str(job)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode:
            raise RuntimeError("Blender smoke script failed:\n" + proc.stdout[-3000:] + proc.stderr[-2000:])
        cls.results = {r["name"]: r for r in json.loads((OUT / "results.json").read_text())}
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", str(OUT / f"{n}.png")] for n, _, _ in CASES), [])
                       + ["-filter_complex", "".join(f"[{i}:v]" for i in range(len(CASES))) + f"hstack=inputs={len(CASES)}",
                          str(OUT / "sheet.png")], check=False)

    def test_every_block_renders_something(self):
        for name, _, _ in CASES:
            with self.subTest(name):
                png = OUT / f"{name}.png"
                data = png.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                raw, w, h, _ = checks.read_region(png, (0, 0, 1, 1), 270, 480)
                lum = checks.luminances(raw[::7 * 3] if False else raw)
                self.assertGreater(statistics.pstdev(lum), 0.01, "image looks blank")

    def test_projection_matches_blender(self):
        for name, r in self.results.items():
            with self.subTest(name):
                self.assertLess(r["projection_error"], 2e-3)

    def test_part_sizes_match_solver(self):
        for name, r in self.results.items():
            for oid, s in r["sizes"].items():
                with self.subTest(f"{name}/{oid}"):
                    for b, e in zip(s["blender"], s["engine"]):
                        self.assertLessEqual(b, e * 1.06 + 0.01, f"{oid}: Blender {s['blender']} vs engine {s['engine']}")
                        self.assertGreaterEqual(b, e * 0.85 - 0.01, f"{oid}: Blender {s['blender']} vs engine {s['engine']}")

    def test_text_inside_safe_area(self):
        for name, r in self.results.items():
            for oid, rows in r["overlays"].items():
                for row in rows:
                    with self.subTest(f"{name}/{oid}"):
                        self.assertTrue(layout.inside(row[1:5]), row)


if __name__ == "__main__":
    unittest.main()
