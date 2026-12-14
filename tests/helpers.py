import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    return json.loads((ROOT / "specs" / name).read_text(encoding="utf-8"))


def gear_spec(**scene_overrides):
    """A small valid spec to mutate in tests."""
    spec = {
        "spec_version": "0.1", "title": "t",
        "scenes": [{
            "id": "intro", "narration": "This is a gear. Watch how the spring turns.",
            "objects": [{"id": "g", "block": "gear", "params": {"teeth": 24}}],
            "animation": [{"id": "spin", "block": "rotate", "target": "g", "rpm": 30}],
        }],
    }
    spec["scenes"][0].update(scene_overrides)
    return copy.deepcopy(spec)
