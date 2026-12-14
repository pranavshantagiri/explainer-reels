"""Screen layout for 9:16 Reels, in normalised frame coordinates (0..1, y measured UP from the bottom).

Instagram covers the top ~14% (header), the bottom ~22% (caption, buttons) and the right ~12%
(like/comment/share column). Everything readable must stay inside SAFE.
"""
ASPECT = 9 / 16           # width / height
SENSOR = 36.0             # mm, fitted to the frame height

SAFE = {"left": 0.04, "right": 0.88, "bottom": 0.22, "top": 0.86}

CAPTION_BAND = (0.225, 0.295)   # captions live at the bottom of the safe area
TITLE_BAND = (0.765, 0.855)     # titles live at the top of the safe area


def stage(has_title, has_captions, has_labels, has_bottom_text=False):
    """Region the camera fits the parts into, leaving room for text."""
    # Parts are not text: they may come close to the edges, so the subject reads big on a phone.
    left, right = SAFE["left"], SAFE["right"]
    bottom = (CAPTION_BAND[1] + 0.01) if has_captions else SAFE["bottom"]
    if has_bottom_text:
        bottom += 0.065
    top = (TITLE_BAND[0] - 0.01) if has_title else SAFE["top"]
    if has_labels:  # leave a narrow column for labels beside the parts
        left, right = left + 0.05, right - 0.05
    return {"left": left, "right": right, "bottom": bottom, "top": top}


def inside(box, area=None, tol=0.002):
    """box = (x0, y0, x1, y1) normalised. True if fully inside area (default SAFE)."""
    a = area or SAFE
    return (box[0] >= a["left"] - tol and box[2] <= a["right"] + tol
            and box[1] >= a["bottom"] - tol and box[3] <= a["top"] + tol)


def named_position(name):
    """Centre (x, y) for text placed by name."""
    cx = (SAFE["left"] + SAFE["right"]) / 2
    return {
        "top": (cx, (TITLE_BAND[0] + TITLE_BAND[1]) / 2),
        "upper": (cx, 0.70),
        "center": (cx, 0.54),
        "lower": (cx, 0.38),
        "bottom": (cx, CAPTION_BAND[1] + 0.06),
    }[name]
