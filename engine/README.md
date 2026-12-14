# Explainer engine: spec reference

One JSON file (a **spec**) describes a whole Reel: scenes, narration, 3D parts, motion, camera,
labels and on-screen text. `render.py` validates it, renders each scene with Blender, adds
narration and captions with ffmpeg, then runs automatic checks.

Everything is free and local: Blender 4.5, ffmpeg, and the system Python (no extra packages).

## Commands

```
python render.py specs/hello.json --plan                 # what is cached, what will render, how long (renders nothing)
python render.py specs/hello.json --still intro:2.5      # one frame of scene "intro" at 2.5 s, plus quick text checks
python render.py specs/hello.json                        # draft quality: measure, ask y/N, render, assemble, check
python render.py specs/hello.json --quality standard     # final quality (1080x1920, 30 fps, EEVEE + ray tracing)
python render.py specs/hello.json --estimate             # time every quality (renders a few real frames per quality)
python render.py gears --quality draft                   # the older scene modules (scenes/*.py) still work

python -m engine.validate specs                          # validate every spec, print problems
python -m unittest                                       # all tests (set SKIP_BLENDER=1 to skip the Blender smoke test)
```

Options: `--quality draft|standard|high|max`, `--samples N`, `--fps N`, `--yes` (do not ask),
`--captions` / `--no-captions`, `--voice DIR` (folder holding `<scene>/narration.wav` + `words.json`; default `out/voice/<spec name>`).

| quality  | size      | fps | renderer                | measured here (per frame) |
|----------|-----------|-----|-------------------------|---------------------------|
| draft    | 540x960   | 15  | EEVEE                   | ~1.3-1.5 s                |
| standard | 1080x1920 | 30  | EEVEE + ray tracing     | ~18 s                     |
| high     | 1080x1920 | 30  | Cycles CPU, 64 samples  | ~98 s                     |
| max      | 1080x1920 | 30  | Cycles CPU, 256 samples | ~390 s (estimated)        |

A spec's `fps` applies to standard/high/max; draft stays at 15 fps unless you pass `--fps`.

### What a render produces

| file | what |
|---|---|
| `out/<spec>_<quality>.mp4` | the video (H.264, yuv420p, bt709, faststart; AAC narration if voice files exist) |
| `out/<spec>_<quality>.report.json` | PASS/FAIL checks, per-scene frame counts, cache folders, measured timings |
| `out/frames/<spec>/<scene>_<quality>_<hash>/` | cached frames, `timing.json`, `analysis.json` per scene |
| `out/stills/<spec>_<scene>_<sec>s_<quality>.png` | `--still` output |

### Caching (per scene)

Each scene has its own frame folder keyed by a hash of that scene's *resolved* content (parts,
motion, timing, camera, style), the engine code and the quality settings. Edit one scene and
only that scene re-renders; renders resume where they stopped; half-written or corrupt PNGs are
re-rendered. Not part of the key: spec title, `notes`, narration *audio* (only its word timings
matter), transitions and captions (both added by ffmpeg). Changing word timings (new audio)
re-renders the affected scene, because the animation is fitted to the voice. Turning captions
on or off re-frames scenes (the camera leaves room for them), so it re-renders too.
Old frame folders are not deleted automatically: delete `out/frames/` after a video is approved.

### Narration audio (from `voice/narrate.py`)

Per scene the engine looks for `out/voice/<spec>/<scene_id>/narration.wav` and `words.json`:

```json
{"duration": 3.42, "words": [{"word": "This", "start": 0.05, "end": 0.21}, ...]}
```

* **words.json present**: word cues use these times; scene length = 0.3 s lead-in + voice length + 0.6 s
  (or `duration` if that is longer); the wav is muxed in (delayed by the lead-in).
* **only narration.wav**: estimated word times are stretched to the audio length (a note is printed).
* **neither**: word times are estimated at ~2.6 words/s, the video is silent, a note is printed.

Captions (short phrases, max 3 words / 18 characters, inside the safe area) are burned in from
the same word times. Disable per spec with `"captions": false` or per run with `--no-captions`.

## Screen layout (9:16)

Normalised frame coordinates, y up from the bottom. Instagram covers the top 14 %, the bottom 22 %
and the right 12 %, so all text stays in the **safe area** x 0.04-0.88, y 0.22-0.86. Captions use
the bottom band of the safe area, titles the top band. The camera fits the parts into the remaining
**stage**; it shrinks the stage when a scene has a title, captions, labels or text under the parts.

## Spec file

```json
{
  "spec_version": "0.1",
  "title": "How a Gear Works",
  "style": "studio",
  "scenes": [
    {
      "id": "intro",
      "narration": "This is a gear. Watch how it turns.",
      "duration": 6,
      "objects":   [{ "id": "gear", "block": "gear", "params": { "teeth": 24 } }],
      "animation": [{ "id": "spin", "block": "rotate", "target": "gear", "rpm": 30 },
                    { "block": "highlight", "target": "gear", "at": { "word": "gear" } }],
      "camera":    { "block": "orbit", "degrees": 30, "pitch": 14 },
      "text":      [{ "id": "title", "block": "title", "text": "How a Gear Works" }],
      "transition": "fade"
    }
  ]
}
```

### Top level

| field | type | default | notes |
|---|---|---|---|
| `spec_version` | `"0.1"` | **required** | |
| `title` | string | **required** | |
| `description` | string | | |
| `style` | `"studio"` / `"paper"` or `{"pack": "studio", "palette": {"primary": "#ff8800"}}` | `"studio"` | style pack, optionally with palette overrides |
| `aspect` | `"9:16"` | `"9:16"` | only 9:16 for now |
| `fps` | integer 12-60 | quality's fps | final frame rate (not draft) |
| `language` | string | `"en"` | |
| `captions` | boolean | `true` | burn captions from the narration |
| `scenes` | list (1-20) | **required** | |

### Scene

| field | type | default | notes |
|---|---|---|---|
| `id` | id (`a-z`, `0-9`, `_`) | **required** | also the voice folder name |
| `narration` | string | | what the voice says in this scene |
| `duration` | seconds | from narration | required without narration; with narration it is a minimum |
| `objects` | list of parts | **required** | |
| `animation` | list of motion / explanation blocks | `[]` | |
| `camera` | camera block | `{"block": "auto"}` | |
| `labels` | list of labels | `[]` | text with a leader line to a part |
| `text` | list of titles / text / counters | `[]` | |
| `transition` | `cut` / `fade` | `cut` | how this scene starts (fade = 0.3 s through the background colour) |
| `notes` | string | | ignored by the engine |

A scene is held a little longer when a label or title is cued so late that it would be on screen
for less than 1.6 s.

### Times (`at`, `until`)

Any time can be seconds from the scene start, or tied to the narration or another animation:

| form | meaning |
|---|---|
| `2.5` | 2.5 s after the scene starts |
| `{"word": "spring"}` | when the voice says "spring" (also matches "springs", "spring's") |
| `{"word": "shear line", "offset": -0.2}` | 0.2 s before the phrase "shear line" starts |
| `{"word": "pin", "occurrence": 2}` | the second time "pin" is said |
| `{"word": "pin", "edge": "end"}` | when the word ends |
| `{"after": "open", "offset": 0.3}` | 0.3 s after animation `open` ends (give that animation an `id`) |
| `{"with": "open"}` | when animation `open` starts |
| `{"from_end": 1.5}` | 1.5 s before the scene ends |

Word cues are checked against the narration text before anything renders.

### Placement (`place` on an object)

Give **one** relation; the engine computes coordinates from the parts' sizes. World axes:
x right, y away from the camera, z up.

| relation | meaning |
|---|---|
| `"at": [x, y, z]` | absolute centre |
| `"left_of"` / `"right_of"`: id | beside it along x, `gap` apart (default 0.1), centres aligned |
| `"above"` / `"below"`: id | along z, `gap` apart (default 0.1) |
| `"on_top_of"`: id | above with `gap` 0 (touching) |
| `"in_front_of"` / `"behind"`: id | along y (toward / away from the camera) |
| `"inside"`: id | same centre (use `offset` to move it within) |
| `"meshes_with"`: gear id, `"angle"`: degrees | gears only: exact meshing distance in the direction `angle` (0 right, 90 up), teeth lined up |
| `"offset": [dx, dy, dz]` | added after any relation |

Example: `{"id": "small", "block": "gear", "params": {"teeth": 18}, "place": {"meshes_with": "big", "angle": 90}}`

### Colours

A palette name (`primary`, `secondary`, `accent`, `metal`, `housing`, `dark`, `light`) taken from
the style pack, or a hex colour `"#rrggbb"`.

## Parts (`objects[].block`)

Every part is centred on its own origin with its main axis along `axis`. Sizes are in scene units
(a 24-tooth gear with module 0.1 is 2.4 across); the camera frames whatever size you use.

#### `gear`
involute spur gear

| param | type / allowed | default | notes |
|---|---|---|---|
| `teeth` | integer (>= 6, <= 200) | 24 | number of teeth |
| `module` | number (>= 0.02, <= 1) | 0.1 | tooth size; meshing gears need the same module. Pitch diameter = module x teeth |
| `thickness` | number (>= 0.02, <= 2) | 0.3 | face width (front to back) |
| `bore` | number (>= 0.01, <= 1) | 0.16 | radius of the hub/axle |
| `hub` | boolean | true | show a steel axle through the centre |
| `marker` | boolean | true | white dot near the rim so turns are countable |
| `color` | colour | "primary" |  |
| `axis` | `x` / `y` / `z` | "y" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |
| `angle` | number | 0 | starting rotation in degrees |

#### `spring`
helical compression spring with closed ends

| param | type / allowed | default | notes |
|---|---|---|---|
| `turns` | number (>= 1, <= 60) | 8 | number of coils |
| `radius` | number (>= 0.01, <= 5) | 0.25 | coil radius (to the wire centre) |
| `wire` | number (>= 0.003, <= 0.5) | 0.04 | wire diameter |
| `length` | number (>= 0.05, <= 20) | 1.2 | free (uncompressed) length |
| `compressible` | boolean | true | allow compress animations |
| `fixed_end` | `bottom` / `top` / `center` | "bottom" | end that stays put when compressed (along the axis) |
| `color` | colour | "metal" |  |
| `axis` | `x` / `y` / `z` | "z" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |

#### `shaft`
cylinder / shaft / axle

| param | type / allowed | default | notes |
|---|---|---|---|
| `radius` | number (>= 0.005, <= 5) | 0.08 |  |
| `length` | number (>= 0.02, <= 50) | 1.0 |  |
| `bevel` | number (>= 0, <= 0.5) | 0.012 | edge rounding |
| `color` | colour | "metal" |  |
| `axis` | `x` / `y` / `z` | "y" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |
| `angle` | number | 0 |  |

#### `housing`
rounded box or tube that holds other parts

| param | type / allowed | default | notes |
|---|---|---|---|
| `shape` | `box` / `cylinder` | "box" |  |
| `size` | [x, y, z] | [1.2, 1.0, 1.2] | box only: [width, depth, height] |
| `radius` | number (>= 0.01, <= 10) | 0.5 | cylinder only: outer radius |
| `length` | number (>= 0.02, <= 50) | 1.2 | cylinder only: length along the axis |
| `corner` | number (>= 0, <= 1) | 0.06 | edge rounding radius |
| `hollow` | boolean | true | give it walls so a cutaway shows the inside |
| `wall` | number (>= 0.005, <= 1) | 0.05 | wall thickness when hollow |
| `color` | colour | "housing" |  |
| `axis` | `x` / `y` / `z` | "y" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |

#### `pin`
pin with rounded ends (lock pins, rivets, plungers)

| param | type / allowed | default | notes |
|---|---|---|---|
| `radius` | number (>= 0.005, <= 5) | 0.06 |  |
| `length` | number (>= 0.02, <= 20) | 0.6 |  |
| `ends` | `round` / `point` / `flat` | "round" | shape of the top end (bottom is always round) |
| `color` | colour | "secondary" |  |
| `axis` | `x` / `y` / `z` | "z" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |
| `angle` | number | 0 |  |

#### `profile`
any flat 2D outline extruded into a solid (key blank, lever, cam)

| param | type / allowed | default | notes |
|---|---|---|---|
| `points` | array |  | outline [[x, y], ...] in the part's plane |
| `holes` | array | [] | inner outlines cut through the part |
| `depth` | number (>= 0.005, <= 20) | 0.15 | extrusion thickness |
| `bevel` | number (>= 0, <= 0.5) | 0.01 |  |
| `color` | colour | "primary" |  |
| `axis` | `x` / `y` / `z` | "y" | direction of the part's main axis: x (left-right), y (toward/away from camera), z (up) |
| `angle` | number | 0 |  |


## Motion and explanation blocks (`animation[]`)

Every timed block takes `at` (time, default 0), `duration` (seconds) and `ease`
(`smooth` default, `in`, `out`, `linear`, `overshoot`, `sine`). Default durations: rotate until the
scene ends, slide/explode/assemble 1.0 s, compress 0.8 s, highlight 1.2 s, cutaway 1.2 s.
All motion starts and stops smoothly; rpm rotations ease up to speed over `ramp_in`.
Give a block an `id` to refer to it from `{"after": ...}` / `{"with": ...}`.

#### `rotate`
spin a part about its axis (give one of rpm, turns, degrees)

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `target` | object id | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `rpm` | number (>= -2000, <= 2000) |  | steady speed; eases up over ramp_in |
| `turns` | number |  | exact number of turns over the duration |
| `degrees` | number |  | exact angle over the duration |
| `direction` | `cw` / `ccw` | "cw" | as seen looking at the part's axis |
| `ramp_in` | number (>= 0, <= 10) | 0.5 | rpm only: seconds to reach full speed |
| `ramp_out` | number (>= 0, <= 10) |  | rpm only: seconds to stop (default: 0.5, or keep spinning if it runs to the scene end) |

#### `slide`
move a part (give to or by)

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `target` | object id | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `to` | [x, y, z] |  | absolute centre position |
| `by` | [x, y, z] |  | move by this offset |

#### `explode`
move a group of parts apart along an axis

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `targets` | [object ids] | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `axis` | `x` / `y` / `z` or [x, y, z] | "x" |  |
| `distance` | number (>= 0) |  | extra spacing between neighbouring parts (default: the biggest part's size x 0.6) |
| `from` | `center` / `first` | "center" |  |
| `hold` | number (>= 0) |  | if set, parts come back together after holding this many seconds |

#### `assemble`
parts start spread apart and come together

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `targets` | [object ids] | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `axis` | `x` / `y` / `z` or [x, y, z] | "x" |  |
| `distance` | number (>= 0) |  |  |
| `from` | `center` / `first` | "center" |  |

#### `compress`
squash a spring (give ratio or to_length)

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `target` | object id | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `ratio` | number (>= 0.05, <= 1) |  | new length / free length |
| `to_length` | number (> 0) |  | new length |
| `hold` | number (>= 0) |  | if set, the spring springs back after holding this many seconds |

#### `gear_drive`
target gear follows the driver gear with the right speed ratio and tooth phase

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `driver` | object id | **required** |  |
| `target` | object id | **required** |  |

#### `highlight`
glow pulse on a part to point it out

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `target` | object id | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `pulses` | integer (>= 1, <= 8) | 2 |  |
| `color` | colour |  | glow colour (default: the part's own colour, brightened) |

#### `cutaway`
slice the front off a housing to show the inside

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id |  |  |
| `target` | object id | **required** |  |
| `at` | time |  | when it starts (default 0) |
| `duration` | number (> 0, <= 120) |  |  |
| `ease` | ease |  |  |
| `from` | `left` / `right` / `top` | "right" | side the cut sweeps in from |
| `depth` | number (>= 0.1, <= 1) | 0.55 | fraction of the housing (from the camera side) that is cut away |

Gears placed with `meshes_with` always have their teeth lined up. If either one turns, add a
`gear_drive` (the validator tells you which one is missing). Drives can chain (A drives B drives C).

## Labels (`labels[]`)

A short text on a plate with a leader line and dot pointing at a part. Labels always face the
camera, sit on the side of the part with more room (or `side`), avoid each other, and stay inside
the safe area. The leader follows the part as it moves; the line draws on when the label appears.

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id | **required** |  |
| `text` | string | **required** |  |
| `target` | object id | **required** |  |
| `at` | time |  |  |
| `until` | time |  |  |
| `side` | `auto` / `left` / `right` / `top` / `bottom` | "auto" |  |
| `color` | colour | "accent" |  |


## Titles, text and counters (`text[]`)

`title` (large, top of the safe area by default), `text` (medium, centre by default) and `counter`
(a number that changes over time).

| param | type / allowed | default | notes |
|---|---|---|---|
| `id` | id | **required** |  |
| `block` | `title` / `text` / `counter` | **required** |  |
| `text` | string |  |  |
| `at` | time |  |  |
| `until` | time |  |  |
| `position` | `top` / `upper` / `center` / `lower` / `bottom` or object |  |  |
| `near` | object |  |  |
| `size` | `s` / `m` / `l` |  | default: l for title, m otherwise |
| `color` | colour |  |  |
| `value` | object or object |  |  |
| `format` | string | "{:.2f}" | Python format for counters |
| `prefix` | string | "" |  |
| `suffix` | string | "" |  |


* `position`: `top`, `upper`, `center`, `lower`, `bottom`, or `{"x": 0..1, "y": 0..1}` inside the safe area.
* `near`: `{"object": "big", "side": "below" | "above" | "left" | "right"}` places the text next to a part.
* `value` (counters): `{"turns": "gear_id"}` shows how many turns the part has made since the counter
  appeared; `{"from": 0, "to": 10, "duration": 2, "ease": "smooth"}` counts between two numbers.
* Text fades in and pops slightly; it fades out at `until`. `\n` makes a new line. Titles that are too
  wide are shrunk to fit the safe area.

## Camera (`camera`)

The camera always frames its `targets` (default: all parts, over the whole scene including
exploded and moving positions) into the stage, using lens shift so the parts sit in the middle of
the safe area, not the middle of the frame.

| block | what it does |
|---|---|
| `auto` / `static` | fixed framing |
| `orbit` | turns `degrees` (default 24) around the parts over the scene, easing in and out |
| `sway` | gentle side-to-side, amplitude `degrees` (default 6), one swing per `period` (default the scene) |
| `push_in` | from the full framing to `to` (parts) or to `amount` x the distance, starting `at`, over `duration` |

| param | type / allowed | default | notes |
|---|---|---|---|
| `targets` | [object ids] |  | objects to frame (default: all) |
| `yaw` | number (>= -180, <= 180) | -20 | degrees around the vertical; + looks from the right |
| `pitch` | number (>= -60, <= 80) | 16 | degrees looking down |
| `lens` | number (>= 18, <= 200) | 60 | focal length in mm (36 mm sensor across the frame height) |
| `padding` | number (>= 0, <= 0.2) | 0.02 | extra margin, fraction of the frame |
| `degrees` | number (>= 0, <= 360) |  | orbit: total sweep (default 24); sway: amplitude (default 6) |
| `period` | number (> 0) |  | sway: seconds per swing (default: scene length) |
| `to` | [object ids] |  | push_in: objects to end framed on |
| `amount` | number (>= 0.1, <= 1) | 0.7 | push_in without 'to': final distance factor |
| `at` | time |  |  |
| `duration` | number (> 0) |  |  |
| `ease` | ease |  |  |


Between scenes the camera cuts (or fades, with `transition: "fade"`). Scenes that show the same
parts with the same text layout get identical framing, so a cut between them does not jump.

## Style packs (`engine/styles/*.json`)

| pack | look |
|---|---|
| `studio` | dark navy backdrop, saturated amber/teal plastic with a clear coat, steel axles, white glowing text, label plates in dark navy, AgX Medium High Contrast |
| `paper` | light blueprint paper with a faint grid, ink-navy / coral parts, dark text on white label tags, Standard view transform |

A pack defines the palette, materials, fonts and sizes for titles/labels/captions, the three-light
rig (key/fill/rim directions and power), the colour management and the backdrop. Copy a pack to
make a new one, then add its name to `style_name` in `engine/schema.json`.

## Automatic checks (after every render)

| check | how | pass when |
|---|---|---|
| text inside safe area | Blender projects every label/title/counter bounding box on every frame; captions from font metrics | all boxes inside the safe area; leader dots on screen |
| text on screen >= 1.2 s | frames where the text is at least half visible | every text item >= 1.2 s |
| text contrast | pixels sampled from the rendered frame in the middle of each text's time on screen: text vs. its plate (labels) or vs. a ring just outside it (titles) | WCAG ratio >= 4.5:1 for labels and small text, >= 3:1 for large text |
| named part visible at its word cue | at each word-cued animation/label, the target's projected box and 48 rays from the camera to points on the part | >= 90 % in frame and >= 25 % of rays reach it unblocked |
| no blank frames | tiny greyscale thumbnails of every frame | no frame with almost no variation |
| audio matches video | ffprobe | video length = frames / fps (+-1.5 frames); audio within one frame of it |

The report is printed as PASS/FAIL lines and saved next to the video as `.report.json`.
`--still` runs the safe-area and contrast checks on its one frame.

## Python layout

| module | role |
|---|---|
| `engine/schema.json` | JSON Schema of spec v0.1 (also usable by editors) |
| `engine/validate.py` | schema checker with readable messages + meaning checks (ids, targets, word cues, gear drives) |
| `engine/spec.py` | fills defaults, solves placement, resolves times, fits the camera: a fully resolved scene |
| `engine/relations.py`, `gearmath.py`, `timing.py`, `motion.py`, `camera.py`, `layout.py` | pure-Python maths, unit tested |
| `engine/bl/` | Blender side: parts, materials, overlays (text/labels), scene build and analysis |
| `engine/captions.py`, `assemble.py`, `checks.py` | captions (ASS), ffmpeg assembly, checks |
| `blender_worker.py` | runs inside Blender for scene modules and specs |

## Known limits (v0.1)

* One style per spec; 9:16 only; captions in one language.
* Parts turn only about their own axis (`axis` x/y/z plus `angle`); no free 3D rotation yet.
* Cutaways remove the camera-facing side of a housing; they assume the camera looks roughly along +y (|yaw| < 45 degrees).
* Relations align centres; use `offset` for anything else. No collision checking.
* Contrast is measured on one frame per text item; the visibility check tests the moment of the cue only.
