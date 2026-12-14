import json
import tempfile
import unittest
from pathlib import Path

from engine import validate
from engine.validate import SpecError
from tests.helpers import ROOT, gear_spec, load


def problems(spec):
    try:
        validate.validate(spec)
    except SpecError as e:
        return "\n".join(e.problems)
    return ""


class GoodSpecs(unittest.TestCase):
    def test_shipped_specs_are_valid(self):
        for path in sorted((ROOT / "specs").glob("*.json")):
            with self.subTest(path.name):
                self.assertEqual(problems(json.loads(path.read_text(encoding="utf-8"))), "")

    def test_fixture_is_valid(self):
        spec = json.loads((ROOT / "tests" / "fixtures" / "all_blocks.json").read_text(encoding="utf-8"))
        self.assertEqual(problems(spec), "")

    def test_minimal(self):
        self.assertEqual(problems(gear_spec()), "")


class BadSpecs(unittest.TestCase):
    def assertProblem(self, spec, *fragments):
        text = problems(spec)
        self.assertTrue(text, "expected a problem")
        for f in fragments:
            self.assertIn(f, text)

    def test_unknown_block_suggests(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["block"] = "gaer"
        self.assertProblem(s, "scenes[0](intro).objects[0](g).block", 'Did you mean "gear"?', "Allowed: gear, spring")

    def test_number_range(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["teeth"] = 3
        self.assertProblem(s, "objects[0](g).params.teeth", "must be at least 6 (got 3)")

    def test_wrong_type(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["teeth"] = "many"
        self.assertProblem(s, "params.teeth", "must be a whole number")

    def test_unknown_field_suggests(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"] = {"tooth": 20}
        self.assertProblem(s, 'unknown field "tooth"', 'Did you mean "teeth"?', "Allowed here: teeth, module")

    def test_unknown_animation_field(self):
        s = gear_spec()
        s["scenes"][0]["animation"][0]["speed"] = 3
        self.assertProblem(s, "animation[0](spin).speed", 'unknown field "speed"')

    def test_missing_duration_without_narration(self):
        s = gear_spec()
        del s["scenes"][0]["narration"]
        self.assertProblem(s, "needs \"duration\"")

    def test_word_cue_not_in_narration(self):
        s = gear_spec(labels=[{"id": "l", "text": "x", "target": "g", "at": {"word": "lever"}}])
        self.assertProblem(s, "labels[0](l).at", 'word cue "lever" is not in this scene\'s narration')

    def test_bad_target(self):
        s = gear_spec()
        s["scenes"][0]["animation"][0]["target"] = "gg"
        self.assertProblem(s, '"gg" is not an object in this scene', 'Did you mean "g"?')

    def test_meshing_needs_drive(self):
        s = gear_spec()
        s["scenes"][0]["objects"].append({"id": "b", "block": "gear", "params": {"teeth": 12}, "place": {"meshes_with": "g"}})
        self.assertProblem(s, '"block": "gear_drive", "driver": "g", "target": "b"')

    def test_bad_colour(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["color"] = "#zz0000"
        self.assertProblem(s, "params.color", 'expected a hex colour like "#ff8800"')

    def test_palette_typo(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["color"] = "primery"
        self.assertProblem(s, 'Did you mean "primary"?')

    def test_colour_wrong_kind(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["color"] = 5
        self.assertProblem(s, "Use one of", "a palette name (primary")

    def test_bad_time_reference(self):
        s = gear_spec()
        s["scenes"][0]["animation"].append({"block": "highlight", "target": "g", "at": {"after": "spinn"}})
        self.assertProblem(s, '"spinn" is not the id of an animation', 'Did you mean "spin"?')

    def test_time_reference_shape(self):
        s = gear_spec()
        s["scenes"][0]["animation"].append({"block": "highlight", "target": "g", "at": {"word": "gear", "ofset": 1}})
        self.assertProblem(s, 'unknown field "ofset"', 'Did you mean "offset"?')

    def test_rotate_needs_one_speed(self):
        s = gear_spec()
        s["scenes"][0]["animation"][0]["turns"] = 2
        self.assertProblem(s, "give exactly one of rpm, turns, degrees")

    def test_compress_target_must_be_spring(self):
        s = gear_spec()
        s["scenes"][0]["animation"].append({"block": "compress", "target": "g", "ratio": 0.5})
        self.assertProblem(s, '"g" is a gear, but this needs a spring')

    def test_version(self):
        s = gear_spec()
        s["spec_version"] = "0.2"
        self.assertProblem(s, "spec_version: must be \"0.1\"")

    def test_two_relations(self):
        s = gear_spec()
        s["scenes"][0]["objects"].append({"id": "p", "block": "pin", "place": {"left_of": "g", "above": "g"}})
        self.assertProblem(s, "give one relation, not 2")

    def test_json_syntax_error_has_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "broken.json"
            p.write_text('{\n  "title": "x",\n  "scenes": [\n}\n', encoding="utf-8")
            with self.assertRaises(SpecError) as ctx:
                validate.load(p)
            self.assertIn("line 4", ctx.exception.problems[0])

    def test_every_problem_is_reported(self):
        s = gear_spec()
        s["scenes"][0]["objects"][0]["params"]["teeth"] = 3
        s["scenes"][0]["objects"][0]["params"]["module"] = -1
        text = problems(s)
        self.assertIn("teeth", text)
        self.assertIn("module", text)


if __name__ == "__main__":
    unittest.main()
