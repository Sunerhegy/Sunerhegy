"""Draws the profile picture: a signal head with one lit lamp above a track, in the profile's graphite palette.

    python tools/avatar.py      -> assets/avatar.png (1024 x 1024) and assets/avatar.svg
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BG, HOUSING, LINE, UNLIT, ACCENT = "#19191b", "#141415", "#333336", "#2a2a2d", "#6fb9e2"
S = 1024


def svg() -> str:
    ticks = "".join(f'<line x1="{x}" y1="740" x2="{x}" y2="764" stroke="{LINE}" stroke-width="10" stroke-linecap="round"/>'
                    for x in range(192, 833, 128))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">
  <rect width="{S}" height="{S}" fill="{BG}"/>
  <line x1="512" y1="600" x2="512" y2="752" stroke="{LINE}" stroke-width="22" stroke-linecap="round"/>
  <rect x="392" y="208" width="240" height="400" rx="120" fill="{HOUSING}" stroke="#ededed" stroke-opacity=".1" stroke-width="6"/>
  <circle cx="512" cy="328" r="68" fill="{UNLIT}"/>
  <circle cx="512" cy="488" r="68" fill="{ACCENT}"/>
  <line x1="160" y1="752" x2="864" y2="752" stroke="{LINE}" stroke-width="12" stroke-linecap="round"/>
  {ticks}
</svg>
"""


def png() -> Image.Image:
    k = 4  # supersampling for smooth edges
    im = Image.new("RGB", (S * k, S * k), BG)
    d = ImageDraw.Draw(im)
    z = lambda *v: [x * k for x in v]
    d.line(z(512, 600, 512, 752), fill=LINE, width=22 * k)
    d.rounded_rectangle(z(392, 208, 632, 608), radius=120 * k, fill=HOUSING, outline="#2e2e31", width=6 * k)
    d.ellipse(z(444, 260, 580, 396), fill=UNLIT)
    d.ellipse(z(444, 420, 580, 556), fill=ACCENT)
    d.line(z(160, 752, 864, 752), fill=LINE, width=12 * k)
    for x in range(192, 833, 128):
        d.line(z(x, 740, x, 764), fill=LINE, width=10 * k)
    return im.resize((S, S), Image.LANCZOS)


if __name__ == "__main__":
    (ROOT / "assets" / "avatar.svg").write_text(svg(), encoding="utf-8", newline="\n")
    png().save(ROOT / "assets" / "avatar.png", optimize=True)
    print("avatar written")
