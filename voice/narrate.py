"""Local narration for explainer Reels: Kokoro-82M TTS + faster-whisper word timings.

CLI:
    python voice/narrate.py --text "..." --out out/voice/<name> [--voice af_heart] [--speed 1.0]
    python voice/narrate.py --text-file script.txt --out out/voice/<name>
    python voice/narrate.py --spec specs/<name>.json [--voice af_heart]   # -> out/voice/<name>/<scene_id>/
    python voice/narrate.py --audition

Any Python can launch this file: it re-runs itself inside .venv-voice (via the
Windows 8.3 short path, because some DLLs in the venv exceed MAX_PATH when this
project lives in a deep folder).

Python:
    from voice.narrate import narrate          # or importlib on the file path
    info = narrate("Some text", "out/voice/demo", voice="af_heart", speed=1.0)

Outputs in the out folder: narration.wav (mono 24 kHz PCM16, peak -1 dBFS,
0.15 s silence at each end) and words.json (see voice/README.md).
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VENV = ROOT / ".venv-voice"
VENV_PY = VENV / "Scripts" / "python.exe" if os.name == "nt" else VENV / "bin" / "python"

SAMPLE_RATE = 24000          # Kokoro native rate
EDGE_PAD_S = 0.15            # silence kept at both ends
PEAK_DBFS = -1.0
DEFAULT_VOICE = "af_heart"
DEFAULT_WHISPER = "small.en"
KOKORO_REPO = "hexgrad/Kokoro-82M"
AUDITION_VOICES = ["af_heart", "af_bella", "am_michael", "am_fenrir", "bf_emma", "bm_george"]
AUDITION_TEXT = ("Every time you turn a key, five tiny brass pins slide up "
                 "to the shear line, and the lock finally turns.")


# --------------------------------------------------------------------------- bootstrap
def _short_path(p: Path | str) -> str:
    """Windows 8.3 short path (falls back to the long path)."""
    p = str(p)
    if os.name != "nt":
        return p
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(p, buf, 1024)
    return buf.value if 0 < n < 1024 else p


def _in_venv() -> bool:
    try:
        return VENV.exists() and os.path.samefile(sys.prefix, VENV)
    except OSError:
        return False


def _needs_reexec() -> bool:
    if os.environ.get("VOICE_NARRATE_CHILD") == "1":
        return False
    if not _in_venv():
        return True
    # inside the venv but via a long path -> DLL loads can fail (MAX_PATH)
    return os.name == "nt" and len(sys.prefix) > 120


def _run_in_venv(argv: list[str]) -> int:
    if not VENV_PY.exists():
        sys.exit(f"[narrate] {VENV_PY} not found - run the setup in voice/README.md first")
    env = dict(os.environ, VOICE_NARRATE_CHILD="1", PYTHONIOENCODING="utf-8")
    cmd = [_short_path(VENV_PY), _short_path(Path(__file__).resolve()), *argv]
    return subprocess.call(cmd, env=env)


# --------------------------------------------------------------------------- helpers
def _paths():
    root = Path(_short_path(ROOT)) if os.name == "nt" else ROOT
    return root, root / "models"


def _file_sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


def cache_key(text: str, voice: str, speed: float, whisper_model: str, timing: str = "fused") -> str:
    blob = json.dumps({
        "text": text, "voice": voice, "speed": round(float(speed), 4),
        "whisper": whisper_model, "timing": timing,
        "code": _file_sha(Path(__file__).resolve()),
        "pron": _file_sha(HERE / "pronunciations.json"),
    }, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def load_pronunciations() -> dict:
    p = HERE / "pronunciations.json"
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def apply_pronunciations(text: str, pron: dict) -> str:
    """Rewrite words into misaki markup: [word](/phonemes/) or a respelling."""
    for word in sorted(pron, key=len, reverse=True):
        rule = pron[word]
        if isinstance(rule, str):
            rule = {"say": rule}
        pat = re.compile(r"(?<![\w\[])" + re.escape(word) + r"(?![\w\]])", re.IGNORECASE)
        if "phonemes" in rule:
            ph = rule["phonemes"].strip("/")
            text = pat.sub(lambda m: f"[{m.group(0)}](/{ph}/)", text)
        elif "say" in rule:
            text = pat.sub(rule["say"], text)
    return text


_PUNCT_EDGE = re.compile(r"^[^\w]+|[^\w%]+$", re.UNICODE)


def script_words(text: str) -> list[dict]:
    """Original script words with char offsets (punctuation trimmed from edges)."""
    out = []
    for m in re.finditer(r"\S+", text):
        tok = m.group(0)
        word = _PUNCT_EDGE.sub("", tok)
        if not word:
            continue
        lead = len(tok) - len(tok.lstrip("\"'([{<“‘-—–…*"))
        out.append({"word": word, "char": m.start() + lead})
    return out


def _num_words(s: str) -> str:
    try:
        from num2words import num2words
        return num2words(int(s)) if s.isdigit() else num2words(float(s))
    except Exception:
        return s


def norm(w: str) -> str:
    w = w.lower().replace("’", "'")
    if re.fullmatch(r"\d+(\.\d+)?", w):
        w = _num_words(w)
    return re.sub(r"[^a-z0-9]", "", w)


def align(script: list[dict], hyp: list[tuple[str, float, float]]):
    """Give every script word a (start, end) from hypothesis words.

    Returns (times, stats). times[i] = [start, end] for script word i.
    """
    s_norm = [norm(w["word"]) for w in script]
    h_norm = [norm(h[0]) for h in hyp]
    times: list = [None] * len(script)
    kind = ["interp"] * len(script)
    sm = difflib.SequenceMatcher(None, s_norm, h_norm, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = [hyp[j1 + k][1], hyp[j1 + k][2]]
                kind[i1 + k] = "exact"
        elif op == "replace":
            if i2 - i1 == j2 - j1:
                for k in range(i2 - i1):
                    times[i1 + k] = [hyp[j1 + k][1], hyp[j1 + k][2]]
                    r = difflib.SequenceMatcher(None, s_norm[i1 + k], h_norm[j1 + k]).ratio()
                    kind[i1 + k] = "fuzzy" if r >= 0.5 else "interp"
            else:  # spread the hyp span over the script words by length
                t0, t1 = hyp[j1][1], hyp[j2 - 1][2]
                wts = [len(s_norm[i]) + 1 for i in range(i1, i2)]
                tot, acc = sum(wts), 0.0
                for k, i in enumerate(range(i1, i2)):
                    a = t0 + (t1 - t0) * acc / tot
                    acc += wts[k]
                    times[i] = [a, t0 + (t1 - t0) * acc / tot]
    # interpolate words without timing between known neighbours
    n = len(script)
    i = 0
    while i < n:
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < n and times[j] is None:
            j += 1
        wts = [len(s_norm[k]) + 1 for k in range(i, j)]
        per_char = 0.065
        left = times[i - 1][1] if i > 0 else None
        right = times[j][0] if j < n else None
        if left is None and right is None:
            left, right = 0.0, sum(wts) * per_char
        elif left is None:
            left = max(0.0, right - sum(wts) * per_char)
        elif right is None:
            right = left + sum(wts) * per_char
        tot, acc = sum(wts), 0.0
        for k in range(i, j):
            a = left + (right - left) * acc / tot
            acc += wts[k - i]
            times[k] = [a, left + (right - left) * acc / tot]
        i = j
    _monotonic(times)  # enforce monotonic, non-overlapping timings
    stats = {
        "words": n,
        "exact": kind.count("exact"),
        "fuzzy": kind.count("fuzzy"),
        "interpolated": kind.count("interp"),
        "matched_fraction": round((kind.count("exact") + kind.count("fuzzy")) / max(n, 1), 4),
        "exact_fraction": round(kind.count("exact") / max(n, 1), 4),
    }
    return times, kind, stats


def snap_to_voice(times: list, audio, sr: int = SAMPLE_RATE, start_db: float = -50.0,
                  end_db: float = -48.0):
    """Refine word edges with a 10 ms energy envelope (dB re. loudest frame):
    1. in connected speech, move a start to a clear energy dip (stop closure,
       breath) within +-60 ms of the estimate - to where the dip begins;
    2. move starts forward / ends backward out of silence (whisper puts the first
       word at 0.0 s and lets sentence-final words run into the pause).
    A word never shrinks past its midpoint; the result stays monotonic."""
    import numpy as np
    win = int(0.01 * sr)
    n = len(audio) // win
    rms = np.sqrt(np.mean(audio[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / (float(np.max(rms)) or 1.0))
    # word boundaries inside connected speech: if there is a clear energy dip
    # (stop closure, breath) within +-60 ms of the estimate, start the word there
    for k, t in enumerate(times):
        c = int(round(t[0] / 0.01))
        lo, hi = max(0, c - 6), min(n - 1, c + 6)
        if hi - lo < 4:
            continue
        seg = db[lo:hi + 1]
        m = lo + int(np.argmin(seg))
        floor = db[m]
        while m - 1 >= lo and db[m - 1] <= floor + 12:  # start of the dip = closure onset
            m -= 1
        if m - 1 < lo:  # not a dip between two sounds (e.g. silence before the word)
            continue
        cand = m * 0.01
        prev = times[k - 1][0] + 0.03 if k else 0.0
        if seg.max() - seg.min() >= 10 and db[m] < -20 and prev < cand < (t[0] + t[1]) / 2:
            t[0] = cand
    for t in times:
        a, b = int(t[0] / 0.01), min(int(np.ceil(t[1] / 0.01)), n)
        if b <= a:
            continue
        mid = (t[0] + t[1]) / 2
        on = np.where(db[a:b] > start_db)[0]
        off = np.where(db[a:b] > end_db)[0]
        if len(on):
            t[0] = min(max(t[0], (a + on[0]) * 0.01 - 0.01), mid)
        if len(off):
            t[1] = max(min(t[1], (a + off[-1] + 1) * 0.01 + 0.01), mid + 0.01)
    return _monotonic(times)


def _monotonic(times: list) -> list:
    n = len(times)
    for k in range(n):
        if k > 0:
            times[k][0] = max(times[k][0], times[k - 1][0] + 0.01)
        times[k][1] = max(times[k][1], times[k][0] + 0.02)
    for k in range(n - 1):
        times[k][1] = min(times[k][1], times[k + 1][0])
    return times


def fuse_timings(wt: list, wkinds: list, kt: list, kkinds: list) -> list:
    """Whisper's DTW word starts and Kokoro's duration-predictor starts are each
    ~+-50 ms; average them. Whisper tends to end words early (drops final s/d) and
    Kokoro's ends include the following pause, so take the later end and let
    snap_to_voice() trim it back to where the energy stops."""
    out = []
    for i in range(len(wt)):
        w_ok, k_ok = wkinds[i] in ("exact", "fuzzy"), kkinds[i] == "exact"
        if w_ok and k_ok:
            out.append([(wt[i][0] + kt[i][0]) / 2, max(wt[i][1], kt[i][1])])
        elif k_ok:
            out.append(list(kt[i]))
        else:
            out.append(list(wt[i]))
    return _monotonic(out)


def sentence_spans(text: str) -> list[tuple[int, int, str]]:
    spans, start = [], 0
    for m in re.finditer(r"[.!?…]+[\"'”’)\]]*(\s+|$)|\n\s*\n", text):
        seg = text[start:m.end()].strip()
        if seg:
            spans.append((start, m.end(), seg))
        start = m.end()
    if text[start:].strip():
        spans.append((start, len(text), text[start:].strip()))
    return spans


# --------------------------------------------------------------------------- engines
_STATE: dict = {}


def _setup_env():
    if _STATE.get("env"):
        return
    root, models = _paths()
    os.environ.setdefault("HF_HOME", str(models / "hf"))
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    try:  # use the Windows certificate store (needed behind TLS-inspecting AV/proxies)
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass
    import warnings
    warnings.filterwarnings("ignore")
    import logging
    logging.getLogger("kokoro").setLevel(logging.ERROR)
    _patch_espeak()
    _STATE["env"] = True


def _patch_espeak():
    """espeak-ng (misaki's OOV fallback) has a ~160-char data-path buffer, and
    phonemizer .resolve()s the path back to its long form. Hand it the 8.3 path."""
    try:
        import pathlib
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        short = pathlib.Path(_short_path(espeakng_loader.get_data_path()))

        def data_path(self):
            self._data_path = short
            return short
        EspeakWrapper.data_path = property(data_path)
    except Exception as e:  # fallback only affects out-of-dictionary words
        print(f"[narrate] warning: espeak fallback patch failed: {e}", file=sys.stderr)


def _pipeline(lang: str):
    _setup_env()
    pipes = _STATE.setdefault("pipes", {})
    if lang not in pipes:
        from kokoro import KModel, KPipeline
        if "kmodel" not in _STATE:
            _STATE["kmodel"] = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
        pipes[lang] = KPipeline(lang_code=lang, repo_id=KOKORO_REPO, model=_STATE["kmodel"])
    return pipes[lang]


def _whisper(name: str):
    _setup_env()
    if _STATE.get("whisper_name") != name:
        from faster_whisper import WhisperModel
        _, models = _paths()
        threads = int(os.environ.get("VOICE_WHISPER_THREADS", "4"))
        _STATE["whisper"] = WhisperModel(name, device="cpu", compute_type="int8",
                                         cpu_threads=threads,
                                         download_root=str(models / "whisper"))
        _STATE["whisper_name"] = name
    return _STATE["whisper"]


def synthesize(text: str, voice: str, speed: float):
    """Return (float32 mono audio @24k, kokoro token timings [(text, start, end)])."""
    import numpy as np
    pipe = _pipeline(voice[0])
    chunks, toks, offset = [], [], 0
    for r in pipe(apply_pronunciations(text, load_pronunciations()), voice=voice,
                  speed=speed, split_pattern=r"\n+"):
        if r.audio is None:
            continue
        a = r.audio.detach().cpu().numpy().astype(np.float32)
        for t in (r.tokens or []):
            if getattr(t, "start_ts", None) is not None and t.end_ts is not None:
                toks.append((t.text, offset / SAMPLE_RATE + t.start_ts,
                             offset / SAMPLE_RATE + t.end_ts))
        chunks.append(a)
        offset += len(a)
        # short natural pause between newline-separated paragraphs
        gap = np.zeros(int(0.25 * SAMPLE_RATE), dtype=np.float32)
        chunks.append(gap)
        offset += len(gap)
    if not chunks:
        raise RuntimeError("Kokoro produced no audio (empty text?)")
    return np.concatenate(chunks[:-1]), toks


def finish_audio(audio, sr: int = SAMPLE_RATE):
    """Trim leading/trailing silence, pad EDGE_PAD_S each side, peak-normalise.

    Returns (audio, shift_seconds) where shift = new_time - old_time.
    """
    import numpy as np
    peak = float(np.max(np.abs(audio))) or 1.0
    win = int(0.01 * sr)
    n = len(audio) // win
    rms = np.sqrt(np.mean(audio[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    thr = peak * 10 ** (-45 / 20)
    voiced = np.where(rms > thr)[0]
    if len(voiced) == 0:
        s, e = 0, len(audio)
    else:
        guard = int(0.02 * sr)  # keep soft consonant onsets / releases
        s = max(0, voiced[0] * win - guard)
        e = min(len(audio), (voiced[-1] + 1) * win + guard)
    core = audio[s:e].astype(np.float32).copy()
    fade = min(int(0.005 * sr), len(core) // 4)
    if fade:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        core[:fade] *= ramp
        core[-fade:] *= ramp[::-1]
    pad = np.zeros(int(EDGE_PAD_S * sr), dtype=np.float32)
    out = np.concatenate([pad, core, pad])
    out *= (10 ** (PEAK_DBFS / 20)) / (float(np.max(np.abs(out))) or 1.0)
    return out, EDGE_PAD_S - s / sr


def transcribe_words(wav_path: str, whisper_model: str, prompt: str | None):
    import numpy as np
    model = _whisper(whisper_model)
    # decode/resample with ffmpeg ourselves: faster-whisper's PyAV path breaks with av>=15
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", wav_path, "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio16 = np.frombuffer(pcm, dtype=np.float32).copy()
    segs, _ = model.transcribe(audio16, language="en", beam_size=5, word_timestamps=True,
                               condition_on_previous_text=False, initial_prompt=prompt,
                               vad_filter=False)
    words = []
    for seg in segs:
        for w in (seg.words or []):
            words.append((w.word.strip(), float(w.start), float(w.end)))
    return words


def _peak_ram_mb() -> float | None:
    try:
        import psutil
        mi = psutil.Process().memory_info()
        return round(getattr(mi, "peak_wset", mi.rss) / 2**20, 1)
    except Exception:
        return None


# --------------------------------------------------------------------------- main API
def narrate(text: str, out_dir: str | Path, voice: str = DEFAULT_VOICE, speed: float = 1.0,
            whisper_model: str = DEFAULT_WHISPER, timing: str = "fused", force: bool = False,
            verbose: bool = True) -> dict:
    """Synthesize `text` into out_dir/narration.wav + out_dir/words.json; returns words.json dict."""
    text = text.strip()
    out = Path(out_dir)
    if not out.is_absolute():
        out = Path.cwd() / out
    out.mkdir(parents=True, exist_ok=True)
    wav_p, json_p = out / "narration.wav", out / "words.json"
    key = cache_key(text, voice, speed, whisper_model, timing)
    if not force and wav_p.exists() and json_p.exists():
        try:
            old = json.loads(json_p.read_text(encoding="utf-8"))
            if old.get("cache_key") == key:
                if verbose:
                    print(f"[narrate] cache hit ({key}) -> {out}")
                return old
        except Exception:
            pass

    if _needs_reexec():  # imported from a python without the voice libs
        argv = ["--text", text, "--out", str(out), "--voice", voice, "--speed", str(speed),
                "--whisper-model", whisper_model, "--timing", timing] + (["--force"] if force else [])
        if _run_in_venv(argv) != 0:
            raise RuntimeError("narrate subprocess failed")
        return json.loads(json_p.read_text(encoding="utf-8"))

    import numpy as np
    import soundfile as sf
    timings = {}
    t0 = time.perf_counter()
    _pipeline(voice[0])
    timings["tts_load_s"] = round(time.perf_counter() - t0, 2)
    t0 = time.perf_counter()
    raw, ktoks = synthesize(text, voice, speed)
    timings["tts_synth_s"] = round(time.perf_counter() - t0, 2)
    audio, shift = finish_audio(raw)
    sf.write(str(wav_p), audio, SAMPLE_RATE, subtype="PCM_16")
    duration = len(audio) / SAMPLE_RATE

    t0 = time.perf_counter()
    _whisper(whisper_model)
    timings["whisper_load_s"] = round(time.perf_counter() - t0, 2)
    t0 = time.perf_counter()
    hyp = transcribe_words(_short_path(wav_p), whisper_model, prompt=text)
    timings["whisper_align_s"] = round(time.perf_counter() - t0, 2)

    sw = script_words(text)
    times, kinds, stats = align(sw, hyp)

    # Kokoro's own duration-predictor timings (these drove the synthesis itself)
    kt = [(t, a + shift, b + shift) for t, a, b in ktoks if norm(t)]
    ktimes, kkinds = (align(sw, kt)[:2]) if kt else (None, None)
    diag = {}
    if ktimes:
        d = [abs(times[i][0] - ktimes[i][0]) for i in range(len(sw))
             if kinds[i] == "exact" and kkinds[i] == "exact"]
        if d:
            diag = {"kokoro_vs_whisper_start_diff_s": {
                "median": round(float(np.median(d)), 3), "p90": round(float(np.percentile(d, 90)), 3),
                "max": round(float(np.max(d)), 3), "n": len(d)}}
    if timing == "kokoro" and ktimes:
        times = [list(t) for t in ktimes]
    elif timing == "fused" and ktimes:
        times = fuse_timings(times, kinds, ktimes, kkinds)
    times = snap_to_voice(times, audio)
    words = [{"word": w["word"], "start": round(t[0], 3), "end": round(min(t[1], duration), 3)}
             for w, t in zip(sw, times)]

    sentences = []
    for a, b, seg in sentence_spans(text):
        idx = [i for i, w in enumerate(sw) if a <= w["char"] < b]
        if idx:
            sentences.append({"text": seg, "start": words[idx[0]]["start"],
                              "end": words[idx[-1]]["end"]})

    synth_total = timings["tts_synth_s"] + timings["whisper_align_s"]
    info = {
        "text": text, "voice": voice, "speed": speed,
        "duration": round(duration, 3), "sample_rate": SAMPLE_RATE,
        "words": words, "sentences": sentences,
        "alignment": {**stats, "whisper_model": whisper_model, "timing": timing,
                      "whisper_transcript": " ".join(h[0] for h in hyp), **diag},
        "perf": {**timings, "rtf_tts": round(timings["tts_synth_s"] / duration, 3),
                 "rtf_total": round(synth_total / duration, 3), "peak_ram_mb": _peak_ram_mb()},
        "cache_key": key,
    }
    json_p.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    if verbose:
        a = info["alignment"]
        print(f"[narrate] {wav_p}  {duration:.2f}s  voice={voice} speed={speed}")
        print(f"[narrate] alignment: {a['exact']}/{a['words']} exact, {a['fuzzy']} fuzzy, "
              f"{a['interpolated']} interpolated -> matched {a['matched_fraction']:.1%}")
        if diag:
            print(f"[narrate] kokoro-vs-whisper start diff: {diag['kokoro_vs_whisper_start_diff_s']}")
        print(f"[narrate] perf: {info['perf']}")
    return info


def audition(out_dir: str | Path = "out/voice/audition", text: str = AUDITION_TEXT,
             voices: list[str] | None = None, speed: float = 1.0) -> list[dict]:
    import soundfile as sf
    out = Path(out_dir)
    if not out.is_absolute():
        out = Path.cwd() / out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for v in voices or AUDITION_VOICES:
        t0 = time.perf_counter()
        raw, _ = synthesize(text, v, speed)
        audio, _ = finish_audio(raw)
        p = out / f"{v}.wav"
        sf.write(str(p), audio, SAMPLE_RATE, subtype="PCM_16")
        rows.append({"voice": v, "file": str(p), "duration": round(len(audio) / SAMPLE_RATE, 2),
                     "gen_s": round(time.perf_counter() - t0, 2)})
    (out / "audition.txt").write_text(text + "\n", encoding="utf-8")
    print(f'Audition sentence: "{text}"')
    accent = {"a": "US", "b": "UK"}
    for r in rows:
        v = r["voice"]
        g = "female" if v[1] == "f" else "male"
        print(f"  {v:<11} {accent.get(v[0], '?')} {g:<6} {r['duration']:>5.2f}s  {r['file']}")
    return rows


def narrate_spec(spec_path: str | Path, voice: str | None = None, speed: float | None = None,
                 out_root: str | Path | None = None, whisper_model: str = DEFAULT_WHISPER,
                 timing: str = "fused", force: bool = False) -> dict:
    """Narrate every scene's "narration" into out/voice/<spec name>/<scene id>/.

    Voice/speed: argument > spec["voice"] / spec["voice_speed"] > defaults."""
    spec_path = Path(spec_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    voice = voice or spec.get("voice") or DEFAULT_VOICE
    speed = float(speed if speed is not None else spec.get("voice_speed", 1.0))
    root = Path(out_root) if out_root else Path("out") / "voice" / spec_path.stem
    results = {}
    for scene in spec.get("scenes", []):
        text = (scene.get("narration") or "").strip()
        if not text:
            print(f"[narrate] scene {scene.get('id')}: no narration, skipped")
            continue
        print(f"[narrate] scene {scene['id']}: {text[:70]}{'...' if len(text) > 70 else ''}")
        results[scene["id"]] = narrate(text, root / scene["id"], voice=voice, speed=speed,
                                       whisper_model=whisper_model, timing=timing, force=force)
    total = sum(r["duration"] for r in results.values())
    print(f"[narrate] spec {spec_path.stem}: {len(results)} scenes, {total:.2f}s of voice -> {root}")
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--text")
    src.add_argument("--text-file")
    src.add_argument("--spec", help="specs/<name>.json: narrate every scene into out/voice/<name>/<scene_id>/")
    src.add_argument("--audition", action="store_true",
                     help="render a test sentence with several voices into out/voice/audition/")
    ap.add_argument("--out", help="output folder, e.g. out/voice/lock (with --spec: root, default out/voice/<spec name>)")
    ap.add_argument("--voice", default=None, help=f"default {DEFAULT_VOICE} (or the spec's \"voice\")")
    ap.add_argument("--speed", type=float, default=None, help="default 1.0 (or the spec's \"voice_speed\")")
    ap.add_argument("--whisper-model", default=DEFAULT_WHISPER)
    ap.add_argument("--timing", default="fused", choices=["fused", "whisper", "kokoro"],
                    help="word-timing source (default fused: whisper+kokoro starts, energy-trimmed)")
    ap.add_argument("--voices", help="comma list for --audition")
    ap.add_argument("--force", action="store_true", help="ignore cache")
    args = ap.parse_args(argv)

    if args.audition:
        vs = args.voices.split(",") if args.voices else None
        audition(args.out or "out/voice/audition", voices=vs, speed=args.speed or 1.0)
        return 0
    if args.spec:
        narrate_spec(args.spec, voice=args.voice, speed=args.speed, out_root=args.out,
                     whisper_model=args.whisper_model, timing=args.timing, force=args.force)
        return 0
    if args.text is None and args.text_file is None:
        ap.error("one of --text / --text-file / --audition is required")
    if not args.out:
        ap.error("--out is required")
    text = args.text if args.text is not None else Path(args.text_file).read_text(encoding="utf-8")
    narrate(text, args.out, voice=args.voice or DEFAULT_VOICE, speed=args.speed or 1.0,
            whisper_model=args.whisper_model, timing=args.timing, force=args.force)
    return 0


if __name__ == "__main__":
    if _needs_reexec():
        sys.exit(_run_in_venv(sys.argv[1:]))
    sys.exit(main())
