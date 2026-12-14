"""Easing, narration word timing and time-reference resolution (pure Python)."""
import json
import math
import re
from pathlib import Path

WORDS_PER_SECOND = 2.6
LEAD_IN = 0.3        # seconds of picture before the voice starts
END_PAD = 0.6        # seconds held after the last word


# ---------------------------------------------------------------- easing
def _clamp(x):
    return 0.0 if x <= 0 else 1.0 if x >= 1 else x


def ease(name, x):
    x = _clamp(x)
    if name == "linear":
        return x
    if name == "in":
        return x * x * x
    if name == "out":
        return 1 - (1 - x) ** 3
    if name == "overshoot":
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
    if name == "sine":
        return 0.5 - 0.5 * math.cos(math.pi * x)
    # "smooth" (default): cubic ease in-out, zero speed at both ends
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


EASINGS = ["smooth", "in", "out", "linear", "overshoot", "sine"]


def ramp_integral(tau, duration, ramp_in, ramp_out):
    """Integral of a 0..1 speed profile that eases up over ramp_in and down over ramp_out.

    Speed follows smoothstep on the ramps (zero acceleration jumps are avoided at the ends).
    Returns the distance travelled (in 'full-speed seconds') after tau seconds.
    """
    if tau <= 0:
        return 0.0
    tau = min(tau, duration)
    a = min(ramp_in, duration / 2) if ramp_in > 0 else 0.0
    b = min(ramp_out, duration / 2) if ramp_out > 0 else 0.0
    dist = 0.0
    # ramp in
    if a > 0:
        u = min(tau, a) / a
        dist += a * (u ** 3 - u ** 4 / 2)
        if tau <= a:
            return dist
    # cruise
    cruise_end = duration - b
    dist += max(0.0, min(tau, cruise_end) - a)
    if tau <= cruise_end or b == 0:
        return dist
    u = (tau - cruise_end) / b
    return dist + b * (u - (u ** 3 - u ** 4 / 2))


# ---------------------------------------------------------------- words
def normalize(word):
    return re.sub(r"[^a-z0-9']+", "", word.lower().replace("\u2019", "'"))


def split_words(text):
    return [w for w in re.findall(r"\S+", text or "") if normalize(w)]


def estimate_words(text, rate=WORDS_PER_SECOND):
    """Word timings for narration that has no audio yet: ~2.6 words/s, longer pauses at punctuation."""
    t, out = 0.0, []
    for raw in split_words(text):
        length = (0.55 + 0.45 * min(len(normalize(raw)), 10) / 6) / rate
        out.append({"word": raw, "start": round(t, 3), "end": round(t + length * 0.9, 3)})
        t += length
        if raw[-1] in ",;:":
            t += 0.18
        elif raw[-1] in ".!?":
            t += 0.35
    duration = out[-1]["end"] if out else 0.0
    return {"duration": round(duration, 3), "words": out, "estimated": True}


def load_words(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    words = [{"word": str(w["word"]), "start": float(w["start"]), "end": float(w["end"])}
             for w in data.get("words", [])]
    duration = float(data.get("duration") or (words[-1]["end"] if words else 0.0))
    return {"duration": duration, "words": words, "estimated": False}


def find_phrase(words, phrase, occurrence=1):
    """Index of the first word of the n-th occurrence of phrase (multi-word allowed), or None."""
    target = [normalize(w) for w in phrase.split() if normalize(w)]
    if not target:
        return None
    norm = [normalize(w["word"]) for w in words]
    seen = 0
    for i in range(len(norm) - len(target) + 1):
        if all(_word_match(norm[i + k], target[k]) for k in range(len(target))):
            seen += 1
            if seen == occurrence:
                return i
    return None


def _word_match(spoken, wanted):
    if spoken == wanted:
        return True
    # tolerate plural / possessive forms: "spring" matches "springs", "spring's"
    for suffix in ("s", "es", "'s"):
        if spoken == wanted + suffix or wanted == spoken + suffix:
            return True
    return False


class TimingError(ValueError):
    pass


def resolve_time(ref, words, anims, duration, where, lead_in=LEAD_IN):
    """Turn a time reference into seconds from the start of the scene.

    ref: number | {"word": "spring", "offset": -0.2, "occurrence": 1, "edge": "start"}
         | {"after": "anim_id", "offset": 0} | {"with": "anim_id"} | {"from_end": 1.5}
    words: [{"word","start","end"}] relative to the voice start (lead_in is added here)
    anims: {id: (start, end)} of animations already resolved
    """
    if ref is None:
        return 0.0
    if isinstance(ref, (int, float)):
        return float(ref)
    offset = float(ref.get("offset", 0.0))
    if "word" in ref:
        idx = find_phrase(words, ref["word"], ref.get("occurrence", 1))
        if idx is None:
            spoken = " ".join(w["word"] for w in words) or "(no narration)"
            raise TimingError(f"{where}: the word cue \"{ref['word']}\" is not in the narration. "
                              f"Narration words: {spoken}")
        n = len([w for w in ref["word"].split() if normalize(w)])
        if ref.get("edge") == "end":
            t = words[idx + n - 1]["end"]
        else:
            t = words[idx]["start"]
        return max(0.0, t + lead_in + offset)
    if "after" in ref or "with" in ref:
        key = "after" if "after" in ref else "with"
        other = ref[key]
        if other not in anims:
            raise TimingError(f"{where}: \"{key}\": \"{other}\" does not name an earlier animation "
                              f"in this scene. Known: {', '.join(sorted(anims)) or 'none'}")
        start, end = anims[other]
        return max(0.0, (end if key == "after" else start) + offset)
    if "from_end" in ref:
        return max(0.0, duration - float(ref["from_end"]))
    raise TimingError(f"{where}: cannot read time {ref!r}")


def collect_refs(ref):
    """Animation ids a time reference depends on."""
    if isinstance(ref, dict):
        for key in ("after", "with"):
            if key in ref:
                return [ref[key]]
    return []
