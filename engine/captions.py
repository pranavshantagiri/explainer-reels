"""Short-phrase captions from word timings, written as an ASS subtitle file for ffmpeg."""
import re

from . import layout

MAX_WORDS = 3
MAX_CHARS = 18


def phrases(words):
    """[(start, end, text)] from [{"word","start","end"}] (times in video seconds)."""
    groups, cur = [], []
    for w in words:
        text = w["word"]
        trial = " ".join(x["word"] for x in cur + [w])
        if cur and (len(cur) >= MAX_WORDS or len(trial) > MAX_CHARS):
            groups.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.,;:!?]$", text):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        start = g[0]["start"]
        end = g[-1]["end"] + 0.25
        if i + 1 < len(groups):
            nxt = groups[i + 1][0]["start"]
            end = nxt if nxt - g[-1]["end"] < 0.6 else end
            end = min(end, nxt)
        text = " ".join(x["word"] for x in g)
        text = re.sub(r"[.,;:]+$", "", text)
        out.append((round(start, 3), round(max(end, start + 0.3), 3), text))
    return out


def _ass_color(hex_color, alpha=0):
    h = hex_color.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def _ts(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def geometry(style):
    """Font size and margins (pixels at 1080x1920) used by the ASS style and the safe-area check."""
    cap = style["captions"]
    size = round(cap["size"] * 1920)
    return {"size": size, "margin_l": round(layout.SAFE["left"] * 1080) + 12,
            "margin_r": round((1 - layout.SAFE["right"]) * 1080) + 12,
            "margin_v": round(layout.CAPTION_BAND[0] * 1920)}


def box(text, style):
    """Estimated normalised box (x0, y0, x1, y1) of one caption line (y up)."""
    g = geometry(style)
    width = 0.56 * g["size"] * len(text) / 1080
    cx = (g["margin_l"] + (1080 - g["margin_r"])) / 2 / 1080
    y0 = g["margin_v"] / 1920
    return (cx - width / 2, y0, cx + width / 2, y0 + 1.25 * g["size"] / 1920)


def write_ass(path, items, style):
    cap = style["captions"]
    g = geometry(style)
    lines = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2",
        "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{cap['font']},{g['size']},{_ass_color(cap['color'])},{_ass_color(cap['color'])},"
        f"{_ass_color(cap['outline'])},{_ass_color(cap['outline'], 0x60)},-1,0,0,0,100,100,0,0,1,6,0,2,"
        f"{g['margin_l']},{g['margin_r']},{g['margin_v']},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for start, end, text in items:
        safe = text.replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{{\\fad(70,0)}}{safe}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
