"""Draws the profile picture: a flat "S." in the profile palette, the period in the accent blue.

    python tools/avatar.py      -> assets/avatar.png (800 x 800)

Needs Segoe UI Semibold (Windows) and Pillow.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
S, K = 800, 4                      # output size, supersampling
BG, FG, ACCENT = "#19191b", "#ededed", "#6fb9e2"
FONT = "C:/Windows/Fonts/seguisb.ttf"


def render() -> Image.Image:
    im = Image.new("RGB", (S * K, S * K), BG)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 470 * K)
    box = d.textbbox((0, 0), "S", font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    x = (S * K - tw - 110 * K) / 2 - box[0]   # leave room for the period so the pair sits centred
    y = (S * K - th) / 2 - box[1]
    d.text((x, y), "S", font=f, fill=FG)
    cx, cy, r = x + box[2] + 52 * K, y + box[3] - 34 * K, 34 * K
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ACCENT)
    return im.resize((S, S), Image.LANCZOS)


if __name__ == "__main__":
    render().save(ROOT / "assets" / "avatar.png", optimize=True)
    print("avatar written")
