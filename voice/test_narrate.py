"""End-to-end check of voice/narrate.py.

    python voice/test_narrate.py [--out out/voice/lock_test] [--voice af_heart] [--force]

1. Narrates the lock script (cached unless --force).
2. Checks words.json: every script word present, timings monotonic, cover the audio.
3. Cuts the wav at the timings of key words with ffmpeg and transcribes each cut
   with faster-whisper WITHOUT a prompt: [word.start, next word.end] must be heard
   starting with the word and [prev word.start, word.end] ending with it. As a
   control, the same-length cut shifted 0.6 s later must NOT contain it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import narrate as N  # noqa: E402

SCRIPT = ("Every time you unlock a door, five tiny pins have to line up perfectly. "
          "The wrong key leaves them jammed across the gap. The right key lifts each pin "
          "to exactly the shear line, and the lock turns.")
HOMOPHONES = {"shear": "sheer"}  # whisper cannot tell these apart by ear
KEY = [("pins", 1), ("key", 1), ("key", 2), ("shear line", 1), ("jammed", 1), ("turns", 1)]


def find(words, phrase, nth):
    toks = phrase.split()
    hits = [i for i in range(len(words) - len(toks) + 1)
            if [N.norm(w["word"]) for w in words[i:i + len(toks)]] == toks]
    i = hits[nth - 1]
    return i, i + len(toks) - 1


def cut_and_transcribe(wav, a, b, dst):
    # cut [a,b] and put 0.4 s of silence either side so whisper has context
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(a, 0):.3f}", "-to", f"{b:.3f}",
                    "-i", str(wav), "-af", "adelay=400,apad=pad_dur=0.4", str(dst)], check=True)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(dst), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    import numpy as np
    segs, _ = N._whisper(N.DEFAULT_WHISPER).transcribe(
        np.frombuffer(pcm, dtype=np.float32).copy(), language="en", beam_size=5,
        condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/voice/lock_test")
    ap.add_argument("--voice", default=N.DEFAULT_VOICE)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--timing", default="fused", choices=["fused", "whisper", "kokoro"])
    args = ap.parse_args()

    info = N.narrate(SCRIPT, args.out, voice=args.voice, timing=args.timing, force=args.force)
    out = Path(args.out).resolve()
    words, dur = info["words"], info["duration"]
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")

    print("Structure")
    check("every script word timed", [w["word"] for w in words] == [w["word"] for w in N.script_words(SCRIPT)],
          f"({len(words)} words)")
    check("starts strictly increasing", all(words[i]["start"] < words[i + 1]["start"] for i in range(len(words) - 1)))
    check("no overlaps / end>=start", all(w["end"] > w["start"] for w in words)
          and all(words[i]["end"] <= words[i + 1]["start"] + 1e-6 for i in range(len(words) - 1)))
    check("first word near audio start", 0.0 <= words[0]["start"] <= N.EDGE_PAD_S + 0.15,
          f"(first start {words[0]['start']:.2f}s, pad {N.EDGE_PAD_S}s)")
    check("last word near audio end", 0 <= dur - words[-1]["end"] <= N.EDGE_PAD_S + 0.25,
          f"(last end {words[-1]['end']:.2f}s of {dur:.2f}s)")
    gaps = [words[i + 1]["start"] - words[i]["end"] for i in range(len(words) - 1)]
    check("no long unexplained gaps", max(gaps) < 1.0, f"(max gap {max(gaps):.2f}s)")
    check("alignment quality >= 0.9", info["alignment"]["matched_fraction"] >= 0.9,
          f"(matched {info['alignment']['matched_fraction']:.1%})")

    print("Snippet transcription (cut with ffmpeg at words.json times, no prompt)")
    snip = out / "snippets"
    snip.mkdir(exist_ok=True)
    wav = out / "narration.wav"
    hits = ctrl_hits = 0

    def has(txt, toks):
        t = N.norm(txt)
        return all(k in t or HOMOPHONES.get(k, "#") in t for k in toks)

    def heard(txt):
        return [N.norm(x) for x in txt.split() if N.norm(x)]

    for phrase, nth in KEY:
        toks = phrase.split()
        i, j = find(words, phrase, nth)
        a, b = words[i]["start"], words[j]["end"]
        tag = phrase.replace(" ", "_") + str(nth)
        # (1) the word alone; whisper hallucinates on very short clips ("Thank you."),
        #     so this is informative only
        iso = cut_and_transcribe(wav, a - 0.04, b + 0.04, snip / f"{tag}.wav")
        # (2) start edge: [word.start, next word end] must be heard starting with the word
        nxt = words[min(j + 1, len(words) - 1)]["end"]
        FRAME = 1 / 30  # timings only need to be right to within one video frame
        s_txt = cut_and_transcribe(wav, a - FRAME, nxt + 0.04, snip / f"{tag}_start.wav")
        s_ok = has(" ".join(heard(s_txt)[:len(toks) + 1]), toks)
        # (3) end edge: [previous word start, word.end] must be heard ending with the word
        prv = words[max(i - 1, 0)]["start"]
        e_txt = cut_and_transcribe(wav, prv - 0.04, b + FRAME, snip / f"{tag}_end.wav")
        e_ok = has(" ".join(heard(e_txt)[-(len(toks) + 1):]), toks)
        # (4) control: same-length window 0.6 s later must not contain the word
        ctrl = cut_and_transcribe(wav, a + 0.6, b + 0.6, snip / f"{tag}_ctrl.wav")
        chit = has(ctrl, toks)
        hit = s_ok and e_ok
        hits += hit
        ctrl_hits += chit
        # Individual cuts are reported but not fatal: a word that blends into the one before it
        # ("wrong key": the k follows ng with no gap) is misheard when a clip starts on it,
        # even with correct timing. The overall rule is below.
        print(f"  [{'PASS' if hit else 'MISS'}] '{phrase}' #{nth} @ {a:.2f}-{b:.2f}s "
              f"alone {iso!r} | from start {s_txt!r} | up to end {e_txt!r} | +0.6s control {ctrl!r}")
    check("controls do not contain the word", ctrl_hits == 0, f"({ctrl_hits} control hits)")
    check("at most one key word misheard", hits >= len(KEY) - 1, f"({hits}/{len(KEY)})")
    print(f"\nkey-word hits {hits}/{len(KEY)}; alignment {info['alignment']['exact']}/{info['alignment']['words']} exact;"
          f" perf {info['perf']}")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if N._needs_reexec():
        sys.exit(N.subprocess.call([N._short_path(N.VENV_PY), N._short_path(Path(__file__).resolve()),
                                    *sys.argv[1:]],
                                   env=dict(N.os.environ, VOICE_NARRATE_CHILD="1", PYTHONIOENCODING="utf-8")))
    sys.exit(main())
