"""Join scene frame folders into one MP4 with ffmpeg: fades, burned captions, narration audio."""
import shutil
import subprocess
from pathlib import Path

FADE = 0.3


def build_command(scenes, video, work, captions_file=None, font_file=None):
    """scenes: [{"frames": dir, "fps", "count", "transition", "next_transition", "fade_color",
                 "audio": wav or None, "lead_in"}]"""
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for s in scenes:
        cmd += ["-framerate", str(s["fps"]), "-i", str(Path(s["frames"]) / "%05d.png")]
    audio_inputs = {}
    for i, s in enumerate(scenes):
        if s.get("audio"):
            audio_inputs[i] = len(scenes) + len(audio_inputs)
            cmd += ["-i", str(s["audio"])]
    parts = []
    for i, s in enumerate(scenes):
        dur = s["count"] / s["fps"]
        chain = f"[{i}:v]setpts=PTS-STARTPTS,format=rgb24"
        color = "0x" + s["fade_color"].lstrip("#")
        if s["transition"] == "fade":
            chain += f",fade=t=in:st=0:d={FADE}:color={color}"
        if s.get("next_transition") == "fade":
            chain += f",fade=t=out:st={max(0.0, dur - FADE):.3f}:d={FADE}:color={color}"
        parts.append(chain + f"[v{i}]")
    vcat = "".join(f"[v{i}]" for i in range(len(scenes))) + f"concat=n={len(scenes)}:v=1:a=0[vc]"
    parts.append(vcat)
    last = "[vc]"
    if captions_file:
        parts.append(f"{last}subtitles={Path(captions_file).name}:fontsdir=.[vs]")
        last = "[vs]"
    parts.append(f"{last}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[vout]")
    has_audio = bool(audio_inputs)
    if has_audio:
        for i, s in enumerate(scenes):
            dur = s["count"] / s["fps"]
            if i in audio_inputs:
                ms = int(round(s["lead_in"] * 1000))
                parts.append(f"[{audio_inputs[i]}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                             f"adelay={ms}:all=1,apad,atrim=0:{dur:.4f},asetpts=PTS-STARTPTS[a{i}]")
            else:
                parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur:.4f},aformat=sample_fmts=fltp[a{i}]")
        parts.append("".join(f"[a{i}]" for i in range(len(scenes))) + f"concat=n={len(scenes)}:v=0:a=1[aout]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[vout]"]
    if has_audio:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-crf", "16", "-preset", "slow",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(Path(video).resolve())]
    return cmd, has_audio


def assemble(scenes, video, work, captions_file=None, font_file=None):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    if font_file and Path(font_file).exists():
        shutil.copy(font_file, work / Path(font_file).name)
    cmd, has_audio = build_command(scenes, video, work, captions_file, font_file)
    subprocess.run(cmd, check=True, cwd=str(work))
    return has_audio


def probe(video):
    """{"video": seconds, "audio": seconds or None, "frames": n}"""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,nb_frames",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True).stdout
    info = {"video": None, "audio": None, "frames": None}
    for line in out.strip().splitlines():
        fields = line.split(",")
        if fields[0] == "video":
            info["video"] = float(fields[1])
            info["frames"] = int(fields[2]) if len(fields) > 2 and fields[2].isdigit() else None
        elif fields[0] == "audio":
            info["audio"] = float(fields[1])
    return info
