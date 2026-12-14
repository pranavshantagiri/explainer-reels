import json
import tempfile
import unittest
from pathlib import Path

from engine import spec, timing
from tests.helpers import gear_spec


class Words(unittest.TestCase):
    def test_estimate_rate(self):
        text = " ".join(["word"] * 26)
        est = timing.estimate_words(text)
        self.assertAlmostEqual(len(est["words"]) / est["duration"], timing.WORDS_PER_SECOND, delta=0.5)
        self.assertTrue(est["estimated"])

    def test_punctuation_adds_pause(self):
        a = timing.estimate_words("one two three four")
        b = timing.estimate_words("one two. three four")
        self.assertGreater(b["words"][2]["start"], a["words"][2]["start"] + 0.3)

    def test_phrase_and_plural_matching(self):
        words = timing.estimate_words("The springs push the key pins up to the shear line.")["words"]
        self.assertEqual(timing.find_phrase(words, "spring"), 1)
        self.assertEqual(timing.find_phrase(words, "shear line"), 9)
        self.assertEqual(timing.find_phrase(words, "the", occurrence=3), 8)
        self.assertIsNone(timing.find_phrase(words, "lever"))

    def test_resolve_word_offset_edge(self):
        words = [{"word": "a", "start": 0.0, "end": 0.3}, {"word": "shear", "start": 1.0, "end": 1.3},
                 {"word": "line", "start": 1.35, "end": 1.7}]
        r = lambda ref: timing.resolve_time(ref, words, {}, 5.0, "x", lead_in=0.5)
        self.assertAlmostEqual(r({"word": "shear line"}), 1.5)
        self.assertAlmostEqual(r({"word": "shear line", "offset": -0.2}), 1.3)
        self.assertAlmostEqual(r({"word": "shear line", "edge": "end"}), 2.2)
        self.assertAlmostEqual(r(2.25), 2.25)
        self.assertAlmostEqual(r({"from_end": 1}), 4.0)

    def test_after_and_with(self):
        spans = {"open": (1.0, 2.5)}
        self.assertEqual(timing.resolve_time({"after": "open", "offset": 0.5}, [], spans, 9, "x"), 3.0)
        self.assertEqual(timing.resolve_time({"with": "open"}, [], spans, 9, "x"), 1.0)
        with self.assertRaises(timing.TimingError):
            timing.resolve_time({"after": "close"}, [], spans, 9, "x")

    def test_missing_word_message_lists_narration(self):
        words = timing.estimate_words("Watch it turn")["words"]
        with self.assertRaises(timing.TimingError) as ctx:
            timing.resolve_time({"word": "spin"}, words, {}, 5, "scenes[0].labels[0].at")
        self.assertIn("Watch it turn", str(ctx.exception))

    def test_ramp_is_smooth_and_complete(self):
        # distance after a full rpm run equals cruise time + half of each ramp
        d = timing.ramp_integral(10, 10, 1.0, 2.0)
        self.assertAlmostEqual(d, 10 - 0.5 - 1.0)
        # speed starts at zero: tiny distance in the first instant
        self.assertLess(timing.ramp_integral(0.01, 10, 1.0, 0), 1e-5)
        # monotonic
        vals = [timing.ramp_integral(t / 10, 10, 1.0, 2.0) for t in range(101)]
        self.assertTrue(all(b >= a for a, b in zip(vals, vals[1:])))

    def test_easing_ends(self):
        for name in timing.EASINGS:
            self.assertAlmostEqual(timing.ease(name, 0), 0, places=6)
            self.assertAlmostEqual(timing.ease(name, 1), 1, places=6)


class AudioTiming(unittest.TestCase):
    def test_words_json_sets_scene_length_and_cues(self):
        s = gear_spec(labels=[{"id": "l", "text": "gear", "target": "g", "at": {"word": "gear"}}])
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "intro"
            folder.mkdir()
            words = [{"word": w, "start": i * 0.5, "end": i * 0.5 + 0.4}
                     for i, w in enumerate("This is a gear. Watch how the spring turns.".split())]
            (folder / "words.json").write_text(json.dumps({"duration": 4.2, "words": words}))
            scene = spec.resolve_spec(s, voice_dir=d)[0]
        self.assertFalse(scene["narration"]["estimated"])
        self.assertAlmostEqual(scene["duration"], timing.LEAD_IN + 4.2 + timing.END_PAD)
        label = scene["labels"][0]
        self.assertAlmostEqual(label["start"], timing.LEAD_IN + 3 * 0.5)

    def test_without_audio_estimates(self):
        scene = spec.resolve_spec(gear_spec())[0]
        self.assertTrue(scene["narration"]["estimated"])
        self.assertIn("estimated", scene["narration"]["note"])
        self.assertGreater(scene["duration"], 2.0)

    def test_duration_is_a_minimum(self):
        scene = spec.resolve_spec(gear_spec(duration=12))[0]
        self.assertEqual(scene["duration"], 12)

    def test_late_text_extends_scene(self):
        s = gear_spec(labels=[{"id": "l", "text": "turns", "target": "g", "at": {"word": "turns"}}])
        scene = spec.resolve_spec(s)[0]
        self.assertGreaterEqual(scene["duration"] - scene["labels"][0]["start"], 1.2)


if __name__ == "__main__":
    unittest.main()
