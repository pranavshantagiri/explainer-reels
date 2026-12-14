import argparse
import copy
import tempfile
import unittest
import zlib
import struct
from pathlib import Path

import render
from engine import spec
from tests.helpers import load


def args(**kw):
    return argparse.Namespace(**{"samples": None, "fps": None, **kw})


def keys(spec_dict, quality="draft", a=None):
    scenes = spec.resolve_spec(spec_dict)
    return [j["key"] for j in render.spec_jobs(Path("gear_ratio.json"), quality, a or args(), scenes, spec_dict)]


class CacheKeys(unittest.TestCase):
    def setUp(self):
        self.base = load("gear_ratio.json")
        self.k0 = keys(self.base)

    def test_stable(self):
        self.assertEqual(self.k0, keys(copy.deepcopy(self.base)))

    def test_editing_one_scene_rerenders_only_it(self):
        s = copy.deepcopy(self.base)
        s["scenes"][1]["text"][0]["text"] = "One in. Two out."
        k = keys(s)
        self.assertEqual(k[0], self.k0[0])
        self.assertNotEqual(k[1], self.k0[1])

    def test_new_narration_timing_rerenders_that_scene(self):
        s = copy.deepcopy(self.base)
        s["scenes"][0]["narration"] = "Two gears, locked together. The big one has thirty-six teeth. The small one, eighteen."
        k = keys(s)
        self.assertNotEqual(k[0], self.k0[0])
        self.assertEqual(k[1], self.k0[1])

    def test_notes_do_not_rerender(self):
        s = copy.deepcopy(self.base)
        s["scenes"][0]["notes"] = "check the tooth count"
        s["title"] = "A new title"
        self.assertEqual(keys(s), self.k0)

    def test_style_and_quality_rerender_everything(self):
        s = copy.deepcopy(self.base)
        s["style"] = "paper"
        k = keys(s)
        self.assertTrue(all(a != b for a, b in zip(k, self.k0)))
        k = keys(self.base, "standard")
        self.assertTrue(all(a != b for a, b in zip(k, self.k0)))
        k = keys(self.base, a=args(samples=4))
        self.assertTrue(all(a != b for a, b in zip(k, self.k0)))


def png_bytes(w=4, h=4):
    raw = b"".join(b"\x00" + b"\x80\x40\x20" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class PngIntegrity(unittest.TestCase):
    def test_complete_truncated_zeroed(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            good, cut, zero = d / "00000.png", d / "00001.png", d / "00002.png"
            data = png_bytes()
            good.write_bytes(data)
            cut.write_bytes(data[:-10])
            zero.write_bytes(b"\x00" * len(data))
            self.assertTrue(render.complete_png(good))
            self.assertFalse(render.complete_png(cut))
            self.assertFalse(render.complete_png(zero))
            self.assertFalse(render.complete_png(d / "nope.png"))
            job = {"total": 4, "out": str(d)}
            self.assertEqual(render.missing(job), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()


class Fingerprint(unittest.TestCase):
    def test_covers_everything_blender_imports(self):
        """Code that runs inside Blender must be in the cache key, or stale frames could be reused."""
        import re
        engine = render.ROOT / "engine"
        todo = list((engine / "bl").glob("*.py")) + [engine / f for f in render.BLENDER_CODE]
        seen = set()
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            for names in re.findall(r"^from \.\.?(?:\w+)? import ([\w, ]+)|^from \.\.?(\w+) import", f.read_text(), re.M):
                for n in re.split(r"[ ,]+", " ".join(names)):
                    if n and (engine / f"{n}.py").exists():
                        todo.append(engine / f"{n}.py")
        needed = {p.name for p in seen if p.parent == engine}
        self.assertLessEqual(needed, set(render.BLENDER_CODE))
