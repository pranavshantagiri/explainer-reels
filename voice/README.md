# voice/ — local narration (Kokoro TTS + faster-whisper word timings)

Free and fully local, running on the CPU only. You give it a script and get back
`narration.wav` plus `words.json`, which holds a timing for every word in the script
and is used to drive captions and animation cues.

## Setup (one time, about 1.1 GB venv + about 0.8 GB models)

Run these from the project root in Git Bash or PowerShell. `--native-tls` is needed on
this machine because something on it intercepts TLS, which makes uv's bundled
certificates fail with "UnknownIssuer".

```bash
uv venv .venv-voice --python 3.12          # kokoro/misaki do not support Python 3.13
uv pip install --native-tls --python .venv-voice/Scripts/python.exe -r voice/requirements.txt
# spaCy English model (misaki needs it for POS tags). It is installed from the official
# spaCy org on Hugging Face. The wheel must be renamed so that it carries a version:
mkdir -p models/wheels
curl -L -o models/wheels/en_core_web_sm-3.7.1-py3-none-any.whl \
  https://huggingface.co/spacy/en_core_web_sm/resolve/8fb6f8155286360bf5486fe399e2738d1df7ded2/en_core_web_sm-any-py3-none-any.whl
uv pip install --no-deps --python .venv-voice/Scripts/python.exe models/wheels/en_core_web_sm-3.7.1-py3-none-any.whl
```

The first run downloads the models into `models/` (git-ignored):

| model | where | size |
|---|---|---|
| Kokoro-82M v1.0 weights (`kokoro-v1_0.pth`) + config | `models/hf/` | 313 MB |
| each Kokoro voice pack (`voices/<name>.pt`) | `models/hf/` | 0.5 MB each |
| faster-whisper `small.en` (CTranslate2) | `models/whisper/` | 464 MB |
| spaCy `en_core_web_sm` 3.7.1 wheel | `models/wheels/` | 13 MB |

Nothing needs a system install. espeak-ng, which misaki uses as a fallback for words that
are not in its dictionary, comes bundled as a DLL in the `espeakng-loader` wheel.

### Why the venv is used via 8.3 short paths
The project folder is very deep (about 180 characters). Several DLLs in the venv
(PyAV, thinc, and the espeak data dir) end up longer than Windows' 260-character
`MAX_PATH`. They then fail with "The filename or extension is too long", even though
LongPathsEnabled=1. `narrate.py` handles this itself: it re-launches inside
`.venv-voice` through the venv's 8.3 short path (`...\VENV-V~1\Scripts\python.exe`).
So **any** Python can run it, `python voice/narrate.py ...` included. Don't run
`.venv-voice\Scripts\python.exe` on other scripts that import spaCy or faster-whisper
through the long path.

## Usage

```bash
python voice/narrate.py --text "Every time you unlock a door, ..." --out out/voice/lock
python voice/narrate.py --text-file scripts/lock.txt --out out/voice/lock --voice am_michael --speed 1.05
python voice/narrate.py --spec specs/gear_ratio.json [--voice af_heart] [--speed 1.0]
#   -> out/voice/gear_ratio/<scene_id>/narration.wav + words.json for every scene with "narration"
#      (the layout engine/spec.py reads; voice/speed may also come from spec "voice"/"voice_speed")
python voice/narrate.py --audition                 # 6 voices -> out/voice/audition/*.wav
python voice/narrate.py --audition --voices af_heart,af_bella --speed 1.1
python voice/test_narrate.py                       # end-to-end check (see below)
```

Options:
- `--voice` sets the voice (default `af_heart`). The first letter picks the accent: `a` is US and `b` is UK.
- `--speed` multiplies the speaking rate (default 1.0; 1.05–1.1 suits fast Reels).
- `--timing fused|whisper|kokoro` picks where word times come from (default `fused`, see below).
- `--whisper-model` sets the faster-whisper model (default `small.en`; `medium.en` is slower and only slightly better).
- `--force` regenerates even when the cache would be used.

Newlines in the script are treated as paragraph breaks and become a 0.25 s pause.

From Python, in any interpreter (outside the venv it runs itself in a subprocess):

```python
import importlib.util
spec = importlib.util.spec_from_file_location("narrate", "voice/narrate.py")
narrate = importlib.util.module_from_spec(spec); spec.loader.exec_module(narrate)
info = narrate.narrate("Some text.", "out/voice/demo", voice="af_heart", speed=1.0)
```

Inside `.venv-voice` (started through the short path), repeated `narrate()` calls keep
the models loaded, which saves about 30–40 s of start-up per call.

**Cache:** `words.json` stores `cache_key` = a hash of the text, voice, speed, timing mode,
whisper model, `narrate.py` and `pronunciations.json`. If the key matches the outputs
already on disk, they are reused right away.

## Output

`narration.wav` is mono, 24 kHz (Kokoro's native rate), 16-bit PCM. Leading and trailing
silence is cut to the speech, then exactly 0.15 s of digital silence is added at each end,
with 5 ms fades. The peak is normalised to -1 dBFS.

`words.json`:
```json
{
  "text": "...original script...", "voice": "af_heart", "speed": 1.0,
  "duration": 12.42, "sample_rate": 24000,
  "words": [{"word": "Every", "start": 0.15, "end": 0.40}, ...],
  "sentences": [{"text": "Every time you unlock a door, five tiny pins have to line up perfectly.", "start": 0.15, "end": 4.10}, ...],
  "alignment": {"words": 38, "exact": 38, "fuzzy": 0, "interpolated": 0,
                "matched_fraction": 1.0, "exact_fraction": 1.0, "whisper_model": "small.en",
                "timing": "fused", "whisper_transcript": "...",
                "kokoro_vs_whisper_start_diff_s": {"median": 0.045, "p90": 0.09, "max": 0.18, "n": 38}},
  "perf": {"tts_load_s": ..., "tts_synth_s": ..., "whisper_load_s": ..., "whisper_align_s": ...,
           "rtf_tts": ..., "rtf_total": ..., "peak_ram_mb": ...},
  "cache_key": "..."
}
```
`words[].word` always holds the **original script words**, with surrounding punctuation
removed, and they come in script order. Whisper's transcript is used only for timing.

### How the timings are made
1. faster-whisper (`small.en`, int8, CPU, beam 5, `word_timestamps=True`, with the script
   as `initial_prompt`) transcribes the rendered wav.
2. The whisper words are aligned to the script tokens with `difflib.SequenceMatcher` on
   normalised tokens (lower-case, alphanumerics only, digits spelled out). Exact
   matches take whisper's times. Same-length replacements are paired 1:1 ("fuzzy").
   Splits and merges ("shearline" against "shear line") share the span out by
   character length. Script words that whisper missed are interpolated between their
   neighbours. `alignment.matched_fraction` is (exact + fuzzy) / words.
3. Kokoro reports the duration of every phoneme it generated. These are aligned to the
   script in the same way. They give an independent cross-check
   (`kokoro_vs_whisper_start_diff_s`).
4. `fused` (the default): each word's start is the mean of whisper and Kokoro, and its
   end is the later of the two. Whisper often clips final /s/ and /d/; Kokoro's end
   includes the pause that follows.
5. In every mode the edges are then refined on a 10 ms energy envelope:
   - When there is a clear energy dip (at least 10 dB deep) within ±60 ms of a word's
     start, such as a stop closure or a breath, the word starts where that dip begins.
   - Starts are moved forward out of silence, and ends are moved back out of it.
     Silence means frames below -50 dB for starts and below -48 dB for ends, measured
     against the loudest frame.
   - A word never shrinks past its midpoint. The result is strictly monotonic with
     no overlaps.

## Pronunciations

`voice/pronunciations.json` is applied before synthesis. Matching is whole-word and
case-insensitive.
```json
{"pawl": {"phonemes": "pˈɔl"}, "involute": {"phonemes": "ˈɪnvəlˌut"}, "Kokoro": {"say": "Ko ko ro"}}
```
- `phonemes` uses misaki's phoneme set and becomes misaki's inline markup `[word](/phonemes/)`.
  Kokoro then reads exactly those phonemes. US set: `A`=ay, `I`=eye, `O`=oh, `W`=ow,
  `Y`=oy, `ʧ`=ch, `ʤ`=j, `ɹ`=r, `ɚ`=er, `ᵊ`=weak schwa. Mark stress with `ˈ` (primary)
  and `ˌ` (secondary) placed before the stressed vowel.
- `say` replaces the word with a respelling.

You can also put the markup straight into a script, as in `[lead](/lˈɛd/)`. Timings
still use the script word.

To find out what Kokoro will say, check misaki's default output. It already gets
*pawl* (`pˈɔl`), *involute* (`ˈɪnvəlˌut`) and *escapement* right. The example
entries make sure of these: *ratchet* gets a clear `ɪ` instead of `ə`, *tumbler*
`tˈʌmblɚ` loses the extra syllable of `tˈʌmbᵊləɹ`, and "Kokoro" is respelled. Add
entries only where you hear it go wrong.

## Voices

Grades from the Kokoro VOICES.md (an estimate of how much training data each voice had and how good it was):
`af_heart` A (default), `af_bella` A-, `af_nicole` B- (whispery, ASMR-like), `bf_emma` B-,
`am_michael` / `am_fenrir` / `am_puck` C+, `bm_george` / `bm_fable` C. The audition renders
`af_heart, af_bella, am_michael, am_fenrir, bf_emma, bm_george`.

## Licences

- **Kokoro-82M weights and voices**: Apache-2.0 (from the model card on hexgrad/Kokoro-82M).
  Commercial use is allowed. The card says the model was trained only on
  "permissive/non-copyrighted" audio, including synthetic audio from closed TTS
  providers. No English voice has an attribution requirement. A few Japanese voices
  (`jf_gongitsune`, `jf_nezumi`, `jf_tebukuro`) list CC BY source texts. The `kokoro` and
  `misaki` packages are Apache-2.0.
- **faster-whisper** (code) is MIT. **CTranslate2** is MIT. The **Systran/faster-whisper-small.en**
  weights are MIT on Hugging Face. They are converted from **openai/whisper-small.en**, which
  is listed as Apache-2.0 on HF (OpenAI's whisper code repo is MIT).
- **spaCy** and **en_core_web_sm** are MIT.
- **espeak-ng** (the DLL bundled in `espeakng-loader`) and **phonemizer-fork** are
  **GPL-3.0**. Running them locally to make audio puts no conditions on the audio. If
  you ever *redistribute* this venv or tool, GPL obligations apply to those parts.
- PyTorch is BSD-style. The other dependencies are permissive.

## Test results (2026-12-14, lock script, af_heart, fused timing)
- 12.42 s of audio. Alignment: 38/38 script words matched exactly, so matched_fraction is 1.0.
- Kokoro and whisper word starts differ by 45 ms (median), 92 ms (p90) and 175 ms (max).
- Timing (machine not idle): model load about 26 s, TTS 6.3 s (RTF 0.51), whisper 4.7 s,
  so RTF is 0.89 end-to-end excluding load. Peak RAM was about 1.8–2.0 GB (Windows peak working set).
- `test_narrate.py` passes every structural check, and 5 of 6 key-word cut tests:
  pins, key#2, shear line, jammed and turns. "key"#1 ("wrong key") fails the start-edge cut.
  Probing shows the /k/ starts at about 5.29–5.30 s and the timing says 5.31 s, about
  20 ms late, under one frame at 30 fps. Whisper hears "He leaves". The /k/ follows
  /ŋ/ with no separate closure, so this boundary is hard to place.
  - With whisper-only timings, 3/6 pass: final /s/ and /d/ are clipped ("turn", "jam").
  - With kokoro-only timings, 5/6 pass.
- Specs: `hello` has 1 scene (2.22 s, 8/8 words matched). `gear_ratio` has 2 scenes
  (5.38 s with 14/15 words matched, and 5.16 s with 17/17). Whisper wrote "thirty -six",
  so that word was interpolated. `engine.spec.load_and_resolve` picks up the audio and
  words with no estimate notes.

## Known issues / notes
- `av` 19 (PyAV) is incompatible with faster-whisper 1.2.1's `decode_audio`, which fails
  with `metadata_errors`. narrate.py decodes and resamples with ffmpeg and passes numpy
  to whisper, so PyAV is never used.
- `en_core_web_sm` 3.7.1 runs on spaCy 3.8 with a compatibility warning, which is
  suppressed. The HF mirror has no 3.8 build. The tags it produces were checked by hand.
- Start-up is slow: importing torch, transformers and spaCy and loading the models takes
  about 30–40 s on a cold run. For batches, call `narrate()` repeatedly inside one process.
