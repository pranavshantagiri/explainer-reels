# Explainer Reels

Short vertical "how does that work" videos in 3D, made from a text file on a normal laptop. No paid tools, no AI video.

<img src="docs/gears.webp" alt="A big orange gear turning a small teal one, under the question: Which one spins faster?" width="300">

**Unfinished.** The engine and the voice work, and there's one gears example. I haven't finished a full Reel with it yet.

## How it works

1. You write one JSON file: scenes, narration, 3D parts, movement, camera and labels.
2. [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) reads the script out loud, and Whisper works out when each word is said.
3. Blender renders the frames, so a part can move as its name is spoken.
4. FFmpeg puts the pictures, voice and captions together.
5. Checks look for blank frames, unreadable text and labels hidden under Instagram's buttons.

Change one scene and only that scene renders again. That matters, because at full quality a frame takes about 18 seconds on my laptop.

## Try it

You need Python, FFmpeg and Blender 4.5. The Blender path is at the top of `render.py`, set for Windows.

```
python render.py specs/gear_ratio.json --still meet:3.5
python render.py specs/gear_ratio.json --quality draft
```

The first makes one picture. The second makes a rough video. Both go in `out/`.

[Writing a spec](engine/README.md) · [the voice](voice/README.md) · [research for the next videos](research)
