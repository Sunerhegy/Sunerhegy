"""Draws the black rose for the profile header: a parametric rose surface, shaded with numpy and Pillow.

    python tools/rose.py        -> assets/rose.png (transparent, cropped)

The surface is the well-known parametric "Python rose". It is rendered with a small painter's algorithm
(quads sorted back to front), two-sided lighting, a thin sheen at grazing angles and a soft highlight.
Petal rims get a faint light line so the black petals read on both GitHub themes.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SIZE, K = 640, 4                   # output size before cropping, supersampling
DARK, HIGH, EDGE = "#040405", "#7d7d86", "#e6e6ea"
ELEV, AZIM, ZSTRETCH = 28, -60, 1.3


def surface(nx: int = 60, dt: float = 0.25):
    x, t = np.meshgrid(np.linspace(0, 1, nx), np.arange(0, 575.5, dt) / 575 * 17 * np.pi - 2 * np.pi)
    p = (np.pi / 2) * np.exp(-t / (8 * np.pi))
    u = 1 - (1 - np.mod(3.6 * t, 2 * np.pi) / np.pi) ** 4 / 2
    y = 2 * (x ** 2 - x) ** 2 * np.sin(p)
    r = u * (x * np.sin(p) + y * np.cos(p))
    return r * np.cos(t), r * np.sin(t), u * (x * np.cos(p) - y * np.sin(p))


def rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def render() -> Image.Image:
    X, Y, Z = surface()
    Z = Z * ZSTRETCH
    a, e = np.radians(AZIM), np.radians(ELEV)
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.array([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)])
    cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    sx = X * right[0] + Y * right[1]
    sy = X * up[0] + Y * up[1] + Z * up[2]
    depth = -(X * cam[0] + Y * cam[1] + Z * cam[2])          # larger = farther away

    P = np.stack([X, Y, Z], -1)
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    light = -0.45 * right + 0.65 * up + 0.6 * cam
    light /= np.linalg.norm(light)
    half = (light + cam) / np.linalg.norm(light + cam)
    lam = np.abs((n * light).sum(-1))                         # petals are lit from both sides
    rim = (1 - np.abs((n * cam).sum(-1))) ** 3
    spec = np.abs((n * half).sum(-1)) ** 40
    shade = np.clip(0.06 + 0.7 * lam ** 3 + 0.35 * rim + 0.5 * spec, 0, 1)

    W = SIZE * K
    sc = 0.88 * W / max(sx.max() - sx.min(), sy.max() - sy.min())
    px = W / 2 + (sx - (sx.min() + sx.max()) / 2) * sc
    py = W / 2 - (sy - (sy.min() + sy.max()) / 2) * sc
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lo, hi, edge = rgb(DARK), rgb(HIGH), tuple(int(v) for v in rgb(EDGE)) + (55,)
    nt, nx = X.shape
    dep = (depth[:-1, :-1] + depth[1:, :-1] + depth[:-1, 1:] + depth[1:, 1:]) / 4
    for flat in np.argsort(-dep, axis=None):
        i, j = divmod(int(flat), nx - 1)
        c = tuple(int(v) for v in lo + (hi - lo) * (shade[i, j] + shade[i + 1, j + 1]) / 2) + (255,)
        poly = [(px[i, j], py[i, j]), (px[i, j + 1], py[i, j + 1]), (px[i + 1, j + 1], py[i + 1, j + 1]), (px[i + 1, j], py[i + 1, j])]
        d.polygon(poly, fill=c, outline=c)
        if j == nx - 2:                                       # petal rim
            d.line([poly[1], poly[2]], fill=edge, width=K)
    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    return im.crop(im.getbbox())


if __name__ == "__main__":
    out = ROOT / "assets" / "rose.png"
    img = render()
    img.save(out, optimize=True)
    print("rose written", img.size, out.stat().st_size, "bytes")
