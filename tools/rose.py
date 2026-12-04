"""Draws the glowing rose for the profile header as an animated sprite (numpy, scipy, Pillow).

    python tools/rose.py              -> assets/rose-sprite.webp  (FRAMES frames side by side)
    python tools/rose.py --preview    -> assets/rose-preview.png  (one frame, for a quick look)

How it is made
  1. Shape: the parametric "Python rose" surface (petals spiralling around the centre), seen from slightly above.
  2. Body: the surface is painted back to front as dark wine-black petals; a depth buffer remembers the front face.
  3. Light: ~140 000 points are scattered over the petals, only those on the visible face are kept. They glow
     brighter towards the petal rims and where the light catches, from deep crimson through rose to warm white.
  4. Stem and leaves: drawn the same way as green points along curves.
  5. Glow: the points are blurred in two sizes and added on top (bloom), sparkles drift upwards around the rose.
  6. Animation: every point twinkles on its own phase, a soft wave of light runs up through the bloom.
     All motions use whole cycles over the loop, so the last frame flows into the first.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent.parent
OUT, SS = 560, 2                    # frame size and supersampling
W = OUT * SS
FRAMES = 24
BG = np.array([0x19, 0x19, 0x1b], float) / 255
ELEV, AZIM, ZSTRETCH = 26, -60, 1.3
RNG = np.random.default_rng(7)


def rose_xyz(x, t):
    p = (np.pi / 2) * np.exp(-t / (8 * np.pi))
    u = 1 - (1 - np.mod(3.6 * t, 2 * np.pi) / np.pi) ** 4 / 2
    y = 2 * (x ** 2 - x) ** 2 * np.sin(p)
    r = u * (x * np.sin(p) + y * np.cos(p))
    return r * np.cos(t), r * np.sin(t), u * (x * np.cos(p) - y * np.sin(p)) * ZSTRETCH


T0, T1 = -2 * np.pi, 575 / 575 * 17 * np.pi - 2 * np.pi
a, e = np.radians(AZIM), np.radians(ELEV)
RIGHT = np.array([-np.sin(a), np.cos(a), 0.0])
UP = np.array([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)])
CAM = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
LIGHT = -0.45 * RIGHT + 0.65 * UP + 0.6 * CAM
LIGHT /= np.linalg.norm(LIGHT)
HALF = (LIGHT + CAM) / np.linalg.norm(LIGHT + CAM)
# bloom placement on the canvas: upper part, the stem uses the rest
SCALE = W * 0.30
CX, CY = W * 0.5, W * 0.37


def project(X, Y, Z):
    sx = X * RIGHT[0] + Y * RIGHT[1]
    sy = X * UP[0] + Y * UP[1] + Z * UP[2]
    depth = -(X * CAM[0] + Y * CAM[1] + Z * CAM[2])
    return CX + sx * SCALE, CY - sy * SCALE, depth


def normals(fn, x, t, h=1e-4):
    P = np.stack(fn(x, t), -1)
    du = np.stack(fn(np.clip(x + h, 0, 1), t), -1) - P
    dv = np.stack(fn(x, t + h), -1) - P
    n = np.cross(du, dv)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def body_and_depth():
    """Dark petals plus a depth buffer of the front face."""
    x, t = np.meshgrid(np.linspace(0, 1, 70), np.arange(T0, T1, 0.035))
    X, Y, Z = rose_xyz(x, t)
    px, py, dep = project(X, Y, Z)
    n = normals(rose_xyz, x, t)
    lam = np.abs((n * LIGHT).sum(-1))
    rim = (1 - np.abs((n * CAM).sum(-1))) ** 3
    shade = np.clip(0.05 + 0.55 * lam ** 2.5 + 0.3 * rim, 0, 1)
    lo, hi = np.array([10, 4, 7]), np.array([92, 30, 44])          # wine black -> deep wine
    body = Image.new("RGB", (W, W), tuple(int(v * 255) for v in BG))
    zbuf = Image.new("F", (W, W), 1e9)
    db, dz = ImageDraw.Draw(body), ImageDraw.Draw(zbuf)
    d = (dep[:-1, :-1] + dep[1:, :-1] + dep[:-1, 1:] + dep[1:, 1:]) / 4
    nx = x.shape[1]
    for flat in np.argsort(-d, axis=None):
        i, j = divmod(int(flat), nx - 1)
        poly = [(px[i, j], py[i, j]), (px[i, j + 1], py[i, j + 1]), (px[i + 1, j + 1], py[i + 1, j + 1]), (px[i + 1, j], py[i + 1, j])]
        c = tuple(int(v) for v in lo + (hi - lo) * shade[i, j])
        db.polygon(poly, fill=c, outline=c)
        dz.polygon(poly, fill=float(d[i, j]))
    return np.asarray(body, float) / 255, np.asarray(zbuf, float)


def petal_points(zbuf, n=140_000):
    x = 1 - RNG.random(n) ** 1.6                                    # more points towards the rims
    t = RNG.uniform(T0, T1, n)
    X, Y, Z = rose_xyz(x, t)
    px, py, dep = project(X, Y, Z)
    ix, iy = np.clip(px.astype(int), 0, W - 1), np.clip(py.astype(int), 0, W - 1)
    keep = dep <= zbuf[iy, ix] + 0.035
    nrm = normals(rose_xyz, x, t)
    lam = np.abs((nrm * LIGHT).sum(-1))
    spec = np.abs((nrm * HALF).sum(-1)) ** 30
    b = 0.10 + 0.9 * x ** 7 + 0.35 * lam ** 3 + 0.6 * spec                   # rims and highlights glow
    core = np.exp(-((px - CX) ** 2 + (py - (CY - 0.05 * SCALE)) ** 2) / (2 * (0.16 * SCALE) ** 2))
    b = b + 0.8 * core
    return px[keep], py[keep], b[keep], x[keep]


def stem_points(n=9000):
    """Stem as a gentle S-curve, two leaves with midrib and veins."""
    s = RNG.random(n)
    y0, y1 = CY + 0.42 * SCALE, W * 0.975
    sy = y0 + (y1 - y0) * s
    sx = CX + 0.06 * SCALE * np.sin(s * 2.6) - 0.03 * SCALE * s
    sx = sx + RNG.normal(0, 0.012 * SCALE, n)
    pts = [(sx, sy, 0.25 + 0.15 * RNG.random(n))]
    for side, at, size in ((-1, .40, .66), (1, .63, .58)):
        base_x = CX + 0.06 * SCALE * np.sin(at * 2.6) - 0.03 * SCALE * at
        base_y = y0 + (y1 - y0) * at
        m = 7000
        u = RNG.random(m)                                            # along the leaf
        v = RNG.uniform(-1, 1, m)                                    # across
        width = np.sin(np.pi * u ** 0.8) ** 1.2 * (1 - 0.25 * u)
        lx = u * size * SCALE
        bright = 0.12 + 0.55 * np.exp(-(v / 0.07) ** 2) + 0.45 * (np.abs(v) > 0.93)
        veins = np.abs(np.mod(u * 7 - np.abs(v) * 1.2, 1) - 0.5) < 0.05
        bright = bright + 0.3 * veins
        th = np.pi - 0.42 if side < 0 else 0.36                      # leaf points outwards and a little up
        ly = v * width * 0.17 * SCALE
        rx = lx * np.cos(th) - ly * np.sin(th)
        ry = -(lx * np.sin(th) + ly * np.cos(th)) + 0.12 * SCALE * u ** 2   # tip droops slightly
        pts.append((base_x + rx, base_y + ry, bright))
    px = np.concatenate([p[0] for p in pts])
    py = np.concatenate([p[1] for p in pts])
    b = np.concatenate([p[2] for p in pts])
    return px, py, b


def colour_petal(b):
    """deep crimson -> rose -> warm white"""
    stops = np.array([[0.30, 0.02, 0.08], [0.75, 0.10, 0.26], [1.00, 0.45, 0.58], [1.00, 0.92, 0.90]])
    pos = np.array([0.0, 0.45, 0.8, 1.25])
    return np.stack([np.interp(b, pos, stops[:, k]) for k in range(3)], -1)


def colour_leaf(b):
    stops = np.array([[0.02, 0.18, 0.10], [0.10, 0.50, 0.30], [0.55, 0.95, 0.72]])
    pos = np.array([0.0, 0.45, 1.0])
    return np.stack([np.interp(b, pos, stops[:, k]) for k in range(3)], -1)


def splat(buf, px, py, rgb):
    ix, iy = px.astype(int), py.astype(int)
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < W)
    for k in range(3):
        np.add.at(buf[..., k], (iy[ok], ix[ok]), rgb[ok, k])


def frames(n_frames=FRAMES):
    body, zbuf = body_and_depth()
    ppx, ppy, pb, _ = petal_points(zbuf)
    spx, spy, sb = stem_points()
    on_body = np.abs(body - BG).sum(-1) > 0.02
    vis = ~on_body[np.clip(spy.astype(int), 0, W - 1), np.clip(spx.astype(int), 0, W - 1)]
    spx, spy, sb = spx[vis], spy[vis], sb[vis]
    phase_p = RNG.random(ppx.size) * 2 * np.pi
    speed_p = RNG.integers(1, 3, ppx.size)
    phase_s = RNG.random(spx.size) * 2 * np.pi
    # sparkles: drift upwards and wrap, whole loop = one pass
    m = 320
    kx = RNG.uniform(0.12, 0.88, m) * W
    ky0 = RNG.random(m)
    ksz = RNG.random(m)
    top, bottom = CY - 0.85 * SCALE, CY + 0.9 * SCALE
    out = []
    for f in range(n_frames):
        tt = f / n_frames
        buf = np.zeros((W, W, 3))
        tw = 0.55 + 0.45 * np.sin(2 * np.pi * speed_p * tt + phase_p)
        wave_y = bottom - (bottom - top) * tt
        wave = 0.7 * np.exp(-((ppy - wave_y) / (0.14 * SCALE)) ** 2)
        b = pb * tw + wave * (0.3 + pb)
        splat(buf, ppx, ppy, colour_petal(b) * (0.18 + 0.30 * b)[:, None])
        tws = 0.6 + 0.4 * np.sin(2 * np.pi * tt + phase_s)
        splat(buf, spx, spy, colour_leaf(sb) * (0.14 * tws * (0.4 + sb))[:, None])
        ky = top + (bottom - top) * (1 - np.mod(ky0 + tt, 1))
        kb = (0.6 + 0.4 * np.sin(2 * np.pi * (2 * tt + ksz))) * (0.9 + 3.0 * ksz ** 6)
        spark = np.stack([np.full(m, 1.0), np.full(m, 0.80), np.full(m, 0.86)], -1) * kb[:, None]
        splat(buf, kx + 0.03 * SCALE * np.sin(2 * np.pi * (tt + ksz)), ky, spark)
        glow = buf + 1.1 * gaussian_filter(buf, (1.6 * SS, 1.6 * SS, 0)) + 2.2 * gaussian_filter(buf, (9 * SS, 9 * SS, 0))
        img = body + (1 - np.exp(-glow * 1.6))                      # soft tone mapping, light adds to the body
        img = np.clip(img, 0, 1)
        im = Image.fromarray((img * 255).astype(np.uint8), "RGB").resize((OUT, OUT), Image.LANCZOS)
        out.append(im)
        print(f"frame {f + 1}/{n_frames}", end="\r")
    print()
    return out


if __name__ == "__main__":
    if "--preview" in sys.argv:
        frames(1)[0].save(ROOT / "assets" / "rose-preview.png")
        print("preview written")
    else:
        fr = frames()
        sheet = Image.new("RGB", (OUT * len(fr), OUT))
        for i, im in enumerate(fr):
            sheet.paste(im, (i * OUT, 0))
        path = ROOT / "assets" / "rose-sprite.webp"
        sheet.save(path, "WEBP", quality=82, method=6)
        print("sprite written", sheet.size, path.stat().st_size, "bytes")
