# SceneCraft (working name): A Declarative 3D Explainer-Video Suite

> Text, data, or intent in. Narrated, consistent, editable 3D video out.
> Built on Blender, a tested block library, and an open scene spec. The LLM is a plugin, not the foundation.

---

## 1. Vision

**One-liner:** *Manim for 3D, with a voice, a brain you can swap, and a spec anyone can render.*

Most AI video tools are prompt roulette: you get one take, it morphs, the text is garbled, and you can't fix one word without re-rolling everything. This suite takes the opposite approach: **every video is a small, human-readable scene file**, rendered deterministically by a library of tested blocks. An LLM can write that file, a human can write it, or a script can generate it from data. All three produce the same kind of output.

**Core promises**
- Same look from shot to shot (no morphing or flicker)
- Crisp, readable text and equations
- Any length, any aspect ratio
- Editable, diffable, versionable, repeatable
- Free by default (Blender + local/open models); premium models are optional

---

## 2. The Key Reframe

The product is **not** "an AI video generator." It is three things stacked:

| Layer | What it is | Who benefits |
|---|---|---|
| **Spec (IR)** | An open, declarative JSON/YAML grammar for 3D explanations | Everyone; whoever owns the format owns the ecosystem |
| **Engine** | A Python library of tested blocks + a deterministic Blender renderer | Developers, researchers, plugin authors |
| **Front ends** | LLM prompt box, visual storyboard editor, CLI, notebook, API/MCP, data-driven templates | Each audience picks their own door |

The LLM is just one front end. This is what makes the audience much wider than "people who want AI videos."

---

## 3. Audiences (Who Uses the *Tool* Itself)

| Audience | What they feed it | What they get |
|---|---|---|
| **Researchers / grad students** | Simulation output (CFD, FEA, MD, robotics), paper results | Supplementary videos, talk visuals, "figures as code" for 3D |
| **Teachers & science communicators** | A syllabus or topic list | A consistent video series (anatomy, mechanisms, astronomy, geology) |
| **Developers & docs teams** | A repo, architecture file, release notes | Auto-rendered explainers in CI (a GitHub Action that outputs a video) |
| **ML engineers** | Model configs, training logs | 3D architecture, attention, and training-dynamics visuals |
| **Synthetic-data teams (CV)** | A randomized scene spec | Thousands of labeled images (same machinery, different output; this one can be paid) |
| **Filmmakers & game devs** | A script or rough idea | Previs, animatics, indie trailers |
| **Marketing & ops** | Template + spreadsheet | Hundreds of localized or personalized videos |
| **Architects & product designers** | Model files | Branded walkthroughs and turntables |
| **Data journalists** | A dataset | A 3D animated data story |
| **AI agents** | A structured storyboard via MCP/function call | A rendered video (the user is another program) |

**Recommended beachhead:** a group with structured input they already have (researchers with simulation output, or developers/docs via CI). Free-text-prompt users are the hardest to satisfy, so they are not the starting audience.

---

## 4. Architecture

```
 ┌────────────── FRONT ENDS ──────────────┐
 │ Prompt │ Storyboard UI │ CLI │ Notebook │
 │ Data+Template │ MCP/API │ Markdown     │
 └───────────────────┬────────────────────┘
                     ▼
            ┌─────────────────┐
            │  SCENE SPEC     │  (JSON/YAML, versioned, validated)
            └────────┬────────┘
     ┌───────────────┼────────────────┐
     ▼               ▼                ▼
 Voice/Audio     Block Library     Asset Library
 (TTS, timing)   (tested bpy)      (Poly Haven, Kenney, ...)
     └───────────────┼────────────────┘
                     ▼
            ┌─────────────────┐
            │ RENDER BACKEND  │  Blender (EEVEE/Cycles) now;
            │  (swappable)    │  three.js / Godot later
            └────────┬────────┘
                     ▼
        Assemble (ffmpeg/MoviePy) → MP4, GIF, glTF viewer,
        image sequence, labeled dataset, thumbnails, chapters
                     ▲
                     │
            ┌────────┴────────┐
            │  CRITIQUE LOOP  │  programmatic checks + vision model
            └─────────────────┘
```

### Pipeline steps
1. **Intent → Spec.** An LLM (or a human, or a script) produces the scene file: scenes, narration, on-screen text, objects, camera, mood.
2. **Voice first.** Generate narration per scene and measure clip lengths. **Audio sets timing; animation stretches to fit.**
3. **Spec → Blender.** The spec calls tested blocks (`add_title_text`, `orbit_camera`, `spawn_asset`, `lighting_preset`, `transition`). **The LLM never writes freeform `bpy`**; it only picks and parameterizes blocks. Failures return their error to the LLM for retry.
4. **Render headless.** `blender -b -P build_scene.py` (EEVEE for speed, Cycles for quality / headless cloud).
5. **Assemble.** Frames + voice + music + subtitles via ffmpeg/MoviePy.
6. **Critique and iterate** (see section 7).

---

## 5. The Scene Spec (the "Hello World")

The target: five lines in, a satisfying 10-second 3D clip out.

**Python hello world**
```python
from scenecraft import Scene

s = Scene(style="chalkboard", lang="en")
s.add("gear", teeth=24).spin(rpm=30)
s.say("This is a gear. Watch how it turns.")
s.render(quality="draft")
```

**Spec form (what the LLM or a UI emits)**
```json
{
  "spec_version": "0.1",
  "style": "chalkboard",
  "language": "en",
  "scenes": [
    {
      "id": "intro",
      "narration": "This is a gear. Watch how it turns.",
      "on_screen_text": ["How a Gear Works"],
      "objects": [{ "block": "gear", "params": { "teeth": 24 } }],
      "animation": [{ "block": "spin", "target": "gear", "rpm": 30 }],
      "camera": { "move": "orbit", "speed": 0.2 },
      "lighting": "studio",
      "transition": "fade"
    }
  ]
}
```

### Design principles for the spec
- **Small grammar, composable primitives** (Vega-Lite style) rather than hundreds of one-off features
- **Parametric** (`gear(teeth=24)`, OpenSCAD style): change a number, not a model
- **Versioned and validated** (JSON Schema), so bad specs fail early with clear messages
- **Style is a first-class parameter**: palette, fonts, lighting, and camera language reused across a series
- **Portable like Lottie**: lightweight players and alternative renderers can read the same file

---

## 6. Feature Suite

### 6.1 Authoring
- **Block library:** titles, shapes, charts, camera moves, lighting presets, transitions
- **Equation blocks:** LaTeX rendered as 3D text, animated term by term
- **Annotation primitives:** leader lines, callouts, highlight rings, exploded views, cutaways
- **Shot grammar:** named patterns (establishing, close-up, reveal, comparison) the LLM chooses from
- **Style packs:** "chalkboard physics," "neon tech," "clay stop-motion," shareable and sellable
- **Markdown-flavored authoring** (Slidev/Marp style) so non-programmers can write scenes
- **Animatic mode:** rough storyboard + audio in seconds, before any real render
- **Script-first visual editor:** edit the storyboard, re-render one scene, tweak and repeat

### 6.2 Brains (LLM layer) and Bring-Your-Own-Keys
The LLM layer is **pluggable**. Users choose how much intelligence to spend.

| Mode | Models | Cost | Best for |
|---|---|---|---|
| **Local / free** | Ollama models, free-tier APIs | Free | Drafts, privacy, offline |
| **BYOK / premium** | User supplies their own API keys (any major provider) | User's own API spend | Better scripts, smarter scene planning, sharper critique |
| **Hybrid** | Premium for planning + critique, local for bulk work | Balanced | Series and batch jobs |

**What premium models actually improve**
- Better **script structure and pacing**
- More accurate **block selection and parameters** (fewer retries)
- Stronger **vision critique** (catches unreadable text, off-frame subjects, narration mismatch)
- Better **asset retrieval and shot choices**

**A note on GPU cost:** API models run on the provider's hardware, so they reduce *local* GPU and CPU load for the thinking steps. Local GPU time is spent on **rendering** (Cycles, high resolution, many samples, more critique re-renders). So premium keys improve *quality and reliability of the plan*, and the GPU cost scales with the *render quality tier* you pick, not the model tier.

**Key handling (important)**
- Keys are stored locally via the OS keyring or environment variables, never in the scene spec, logs, or exported files
- Keys are never sent anywhere except the provider the user chose
- Redact keys in error traces and retry prompts
- A per-project spend cap and a running cost estimate before expensive jobs
- Provider-agnostic adapter interface so adding a new model is one small file

### 6.3 Audio and language
- TTS options: edge-tts (easy), Kokoro / Piper (local, open); premium voices via BYOK
- **Whisper word timestamps** so objects appear exactly as the word is spoken
- **One-click re-localization:** the scene stays fixed; narration and on-screen text swap per language; timing re-fits automatically
- Pronunciation dictionary for technical terms
- Music ducking under narration; automatic SFX on transitions
- Voice cloning for creators who want their own voice
- Subtitles and multi-language captions

### 6.4 Pipeline
- **Incremental rendering with caching:** hash each scene, re-render only what changed (the biggest quality-of-life feature)
- **`plan` / `apply`** (Terraform style): preview what will change before re-rendering
- Distributed or cloud-GPU rendering split by scene
- Project versions and branches to compare styles or narrations
- **Continuity checker:** palette, fonts, camera heights consistent across scenes
- Multi-aspect output from one script: 16:9, 9:16, 1:1 with camera re-framing
- CI mode: render videos from a repo on every push

### 6.5 Data importers (each is a new user community)
Molecules (PDB), terrain and maps (GIS/DEM), medical scans (DICOM), CAD (STEP/STL), robotics logs, graph/network data, CSV/DataFrames, simulation outputs (NumPy, SciPy, OpenFOAM, ROS).

### 6.6 Outputs
MP4, GIF, image sequences, **glTF/three.js interactive viewer**, labeled synthetic datasets, auto thumbnails, chapter markers, descriptions, and quiz/pause-point overlays for education.

### 6.7 Integration surfaces
- **Python library** (human-first, LLM-optional)
- **CLI**
- **Jupyter magic** (`%%scene`) with in-cell preview
- **MCP server / function-call API** so agents can call `render_video(storyboard)`
- **GitHub Action** and embeddable code fence for READMEs and docs (Mermaid-style distribution)
- **Blender add-on** for users already living in Blender
- **Data mode:** `render(template, dataframe)` for batch jobs

### 6.8 Plugin ecosystem
Block packs published by the community: chemistry (molecules, reactions), circuits, anatomy, astronomy, mechanical, data-viz. Each pack brings its own community without you building it. A scene-recipe sharing site ("Gists for scenes") with one-click remix.

---

## 7. Self-Improvement Loop

1. Render a few still frames per scene (fast, low samples)
2. **Programmatic checks first** (cheap and reliable):
   - Text bounding box inside frame
   - Contrast ratio of text vs background
   - Subject visible and not occluded
   - Minimum on-screen time for text (readable duration)
   - Narration length vs animation length
3. **Vision-model critique second:** does it match the narration, is the subject framed well, is anything confusing?
4. Model returns **spec patches** (not raw code); apply and re-render
5. Stop when checks pass or after N tries (N set by quality tier)

---

## 8. Quality Tiers

| | **Draft** | **Standard** | **High** |
|---|---|---|---|
| Resolution | 720p | 1080p | 1440p+ |
| Renderer | EEVEE, low samples | EEVEE | Cycles |
| Critique passes | 0 | 1-2 | 3-5 |
| Assets | Primitives only | Free model library | Detailed models + HDRI |
| Voice | Fast TTS | Better voice | Best voice + music |
| LLM tier (typical) | Local | Local or hybrid | Premium (BYOK) recommended |
| Speed | Seconds | Minutes | Slow |

Render tier and LLM tier are **independent dials**: you can pair a premium planner with Draft renders to iterate on story cheaply, then upgrade only the renderer for the final.

---

## 9. Parallels to Learn From

| Parallel | Lesson to borrow |
|---|---|
| **Manim** | A programmable engine finds audiences you didn't plan for; notebook support drives adoption |
| **Mermaid / Graphviz** | Be embeddable everywhere (READMEs, docs, Notion) |
| **Remotion** | Video as a function of data; templating for batch |
| **Vega-Lite** | A tiny declarative grammar beats a giant feature list |
| **OpenSCAD** | Parametric, diffable models |
| **Terraform / Docker** | Declarative spec, reproducible builds, plan/apply |
| **Typst / LaTeX / Pandoc** | One source, many outputs; themes and templates |
| **Slidev / Marp** | Markdown authoring for non-programmers |
| **Lottie** | Open spec + portable players |
| **Shotstack / Creatomate** | Proof people pay for JSON-to-video (all 2D, so 3D is open) |
| **PhET / GeoGebra / Desmos** | Teachers adopt what is free, embeddable, and curriculum-aligned |
| **Houdini / Geometry Nodes** | Procedural variety as a backend for blocks |
| **Kubrick, SceneCraft, LL3M** (research) | Multi-agent and vision-feedback loops for LLM-driven Blender work |
| **BlenderMCP** | Interactive Blender control by AI; this suite is the repeatable, one-shot counterpart |

---

## 10. Niches and Directions

**Output-side niches (who watches the videos)**
- 3D science/engineering explainers in **Indian languages** (Kannada, Tamil, Hindi, Telugu)
- Exam-prep visuals (JEE / NEET / GATE)
- Product showcase videos for small sellers
- CAD/engineering walkthroughs (STEP in, narrated exploded view out)
- Data stories, kids' stylized stories, museum/school/temple explainers, real-estate walkthroughs

**Tool-side directions (who uses the tool)**
- "Figures as code" for science (reproducible 3D figures and video supplements)
- Docs and CI explainers for developers
- Synthetic data generation for computer vision
- Previs for indie games and film
- Digital-twin and safety/compliance training videos
- Auto-generated Blender tutorials from command logs
- **A benchmark/eval for agents:** can a model produce a correct 3D explainer from a spec?

**Wilder bets**
- Interactive glTF output where viewers rotate the scene while narration plays
- "Explain my paper / PDF / codebase" in 3D
- Live classroom mode (type a question, get a 30-second visual)
- Accessibility outputs: simplified visuals, audio description, sign-language variants
- Personalized depth and language per learner

---

## 11. Roadmap

| Phase | Goal | Notes |
|---|---|---|
| **0** | Define spec v0.1 + JSON Schema | Keep it tiny; write the hello world first |
| **1: MVP** | Hand-written spec (3 scenes) → bpy builds 3D text, shapes, camera move → render → edge-tts → ffmpeg | No LLM yet. This is already the core product |
| **2** | LLM generates the spec from a prompt (local first) | Pluggable provider interface |
| **3** | Expand block library; plug in free assets (Poly Haven, Kenney) | Add asset tagging + retrieval |
| **4** | Error-retry loop, Whisper subtitles and word-sync, music | Reliability phase |
| **5** | BYOK premium adapters, spend caps, key security | Quality ceiling goes up |
| **6** | Critique loop (programmatic + vision) + quality tiers | Self-improvement |
| **7** | Incremental caching, plan/apply, storyboard editor | Daily-use polish |
| **8** | Pick a beachhead: importers, notebook/CI integration, plugin API | Go deep on one audience |
| **9** | Open the spec: second renderer (three.js), pack marketplace | Ecosystem phase |

**Validation tip:** post five Shorts made with the Phase 1 MVP before building anything fancy. Real reactions will tell you which audience pulls hardest.

---

## 12. Risks and Watch-Outs

- **Blender versions differ** (2.8 vs 4.x): pin one version and test against it
- **EEVEE needs a graphics context:** headless cloud GPUs (e.g. Colab) are fiddly; Cycles works headless more easily
- **Render time:** 60 s at 30 fps = 1800 frames. Use 720p drafts on weak hardware
- **LLM limits:** it can't model complex objects (characters, creatures); that needs a curated asset library, so retrieval beats generation
- **Won't look photoreal by default:** lean into stylized looks
- **Asset licences:** check before publishing (Poly Haven is CC0; verify Sketchfab per model)
- **API key safety:** keyring storage, redaction, spend caps (see 6.2)
- **Scope creep:** this suite is large; the spec + engine + Phase 1 must stand alone before anything else is added
- **Spec churn:** version the spec from day one so early users aren't broken by changes

---

## 13. Tech Stack Summary

| Area | Choice |
|---|---|
| 3D | Blender (`bpy`), EEVEE / Cycles |
| LLM | Local via Ollama; free-tier APIs; BYOK premium via provider adapters |
| Vision critique | Any vision-capable model (local or BYOK) |
| Voice | edge-tts, Kokoro, Piper; premium via BYOK |
| Timing / subtitles | Whisper word timestamps |
| Assets | Poly Haven, Kenney, Sketchfab (free licences) |
| Assembly | ffmpeg / MoviePy |
| Validation | JSON Schema |
| Packaging | Python package, CLI, Jupyter magic, MCP server, GitHub Action, Blender add-on |

---

## 14. Open Decisions

1. **Beachhead audience:** researchers, docs/CI developers, or Indian-language educators?
2. **Goal:** product with users/revenue, your own content channel with the tool as a secret weapon, or open-source/portfolio?
3. **Spec format:** JSON, YAML, or a small DSL with a Python API on top?
4. **Name and licence:** permissive open core vs. paid add-ons (style packs, premium importers, hosted rendering)?
5. **First plugin pack:** which domain (physics, chemistry, data-viz, engineering) best proves the block-library idea?
