"""Draws the black rose for the profile header: it grows out of the ground, blooms, then keeps glowing.

    python tools/rose.py              -> assets/rose-grow.webp  (GROW frames, COLS per row, played once)
                                         assets/rose-loop.webp  (LOOP frames in one row, played forever)
    python tools/rose.py --preview    -> assets/rose-preview.png (contact sheet of the growth, for a quick look)

How it is made
  1. Shape: the parametric "Python rose" surface (petals spiralling around the centre), seen from slightly above.
     A bloom value per petal ring folds the petals up into a slim bud or lets them open outwards.
     Outer rings open first, inner rings follow, eased with smoothstep (idea from particle-rose, MIT).
  2. Body: ~500 000 points on the surface give a depth buffer and the near-black petal body.
  3. Light: ~140 000 points glow on the visible face only, mostly along the petal rims:
     black petals with deep crimson accents and a few warm highlights.
  4. Stem and leaves: green points along curves; the stem rises out of the ground carrying the bud,
     the leaves unfurl when the tip has passed them.
  5. Glow: the points are blurred in two sizes and added on top (bloom), sparkles drift upwards.
  6. Time runs on one clock: the last growth frame is the first loop frame, the loop closes on itself.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, gaussian_filter

ROOT = Path(__file__).resolve().parent.parent
OUT, SS = 440, 2                    # frame size and supersampling
W = OUT * SS
GROW, LOOP, COLS = 48, 24, 8        # growth frames (played once), loop frames, columns of the growth sheet
BG = np.array([0x19, 0x19, 0x1b], float) / 255
ELEV, AZIM, ZSTRETCH = 26, -60, 1.3
RNG = np.random.default_rng(7)

T0, T1 = -2 * np.pi, 15 * np.pi
a, e = np.radians(AZIM), np.radians(ELEV)
RIGHT = np.array([-np.sin(a), np.cos(a), 0.0])
UP = np.array([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)])
CAM = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
LIGHT = -0.45 * RIGHT + 0.65 * UP + 0.6 * CAM
LIGHT /= np.linalg.norm(LIGHT)
HALF = (LIGHT + CAM) / np.linalg.norm(LIGHT + CAM)
SCALE = W * 0.265                   # full bloom size
CX, CY = W * 0.5, W * 0.40          # where the bloom sits when fully grown
GROUND = W * 0.975


def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def rose_xyz(x, t, o):
    """o = openness per point: 0 = closed bud, 1 = open rose."""
    p = (np.pi / 2) * np.exp(-t / (8 * np.pi)) * (0.14 + 0.86 * o)
    u = 1 - (1 - np.mod(3.6 * t, 2 * np.pi) / np.pi) ** 4 / 2
    y = 2 * (x ** 2 - x) ** 2 * np.sin(p)
    r = u * (x * np.sin(p) + y * np.cos(p))
    return r * np.cos(t), r * np.sin(t), u * (x * np.cos(p) - y * np.sin(p)) * ZSTRETCH


def normals(x, t, o, h=1e-4):
    P = np.stack(rose_xyz(x, t, o), -1)
    du = np.stack(rose_xyz(np.clip(x + h, 0, 1), t, o), -1) - P
    dv = np.stack(rose_xyz(x, t + h, o), -1) - P
    n = np.cross(du, dv)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def openness(t, bloom):
    ring = (t - T0) / (T1 - T0)                         # 0 = outermost ring, 1 = centre
    return smooth((bloom * 1.55 - 0.55 * ring) / 1.0)


def stem_xy(s):
    """s = 0 at the bloom, 1 at the ground."""
    return CX + 0.06 * SCALE * np.sin(s * 2.6) - 0.03 * SCALE * s, CY + (GROUND - CY) * s


def project(X, Y, Z, base, size):
    sx = X * RIGHT[0] + Y * RIGHT[1]
    sy = X * UP[0] + Y * UP[1] + Z * UP[2]
    depth = -(X * CAM[0] + Y * CAM[1] + Z * CAM[2])
    return base[0] + sx * SCALE * size, base[1] - sy * SCALE * size, depth


# fixed samples, the same points move through every frame
BX, BT = RNG.random(500_000), RNG.uniform(T0, T1, 500_000)            # body
PX_, PT = 1 - RNG.random(140_000) ** 1.6, RNG.uniform(T0, T1, 140_000)  # glow, more towards the rims
PHASE_P, SPEED_P = RNG.random(PX_.size) * 2 * np.pi, RNG.integers(1, 3, PX_.size)
STEM_S = RNG.random(9000)
STEM_J = RNG.normal(0, 0.012 * SCALE, STEM_S.size)
LEAVES = []
for side, at, size in ((-1, .525, .66), (1, .707, .58)):
    m = 7000
    LEAVES.append((side, at, size, RNG.random(m), RNG.uniform(-1, 1, m)))
PHASE_S = RNG.random(STEM_S.size + sum(len(l[3]) for l in LEAVES)) * 2 * np.pi
M = 320                                                                # sparkles
KX, KY0, KSZ = RNG.uniform(0.12, 0.88, M) * W, RNG.random(M), RNG.random(M)
G = 1400                                                               # soil glints on the ground
GX = CX + RNG.normal(0, 0.55, G) * SCALE
GY = GROUND - np.abs(RNG.normal(0, 0.035, G)) * SCALE
GB, GPH = RNG.random(G) ** 3, RNG.random(G) * 2 * np.pi


def body_and_depth(bloom, base, size):
    """Near-black petals plus a depth buffer of the front face, at half resolution."""
    o = openness(BT, bloom)
    X, Y, Z = rose_xyz(BX, BT, o)
    px, py, dep = project(X, Y, Z, base, size)
    R = W // 2
    ix, iy = (px / 2).astype(int), (py / 2).astype(int)
    ok = (ix >= 0) & (ix < R) & (iy >= 0) & (iy < R)
    ix, iy, dep, o_ok = ix[ok], iy[ok], dep[ok], o[ok]
    n = normals(BX[ok], BT[ok], o_ok)
    lam = np.abs((n * LIGHT).sum(-1))
    rim = (1 - np.abs((n * CAM).sum(-1))) ** 3
    shade = np.clip(0.04 + 0.55 * lam ** 2.5 + 0.3 * rim, 0, 1)
    pix = iy * R + ix
    order = np.lexsort((dep, pix))
    first = order[np.r_[True, pix[order][1:] != pix[order][:-1]]]
    zb = np.full(R * R, 1e9)
    sh = np.zeros(R * R)
    cov = np.zeros(R * R, bool)
    zb[pix[first]], sh[pix[first]], cov[pix[first]] = dep[first], shade[first], True
    zb, sh, cov = zb.reshape(R, R), sh.reshape(R, R), cov.reshape(R, R)
    filled = binary_closing(cov, iterations=1) | cov
    covf = np.maximum(gaussian_filter(cov.astype(float), 0.8), 1e-6)
    shf = gaussian_filter(sh * cov, 0.8) / covf
    zfill = gaussian_filter(np.where(cov, zb, 0), 0.8) / covf
    zb = np.where(cov, zb, zfill)
    zb[~filled] = 1e9
    lo, hi = np.array([5, 4, 5]) / 255, np.array([26, 17, 20]) / 255     # black, a faint wine tone where the light falls
    col = lo + (hi - lo) * shf[..., None]
    alpha = gaussian_filter(filled.astype(float), 0.6)[..., None]
    body = BG * (1 - alpha) + col * alpha
    body = np.asarray(Image.fromarray((body * 255).astype(np.uint8)).resize((W, W), Image.BILINEAR), float) / 255
    mask = np.asarray(Image.fromarray(filled.astype(np.uint8) * 255).resize((W, W), Image.BILINEAR)) > 127
    return body, zb, mask


def petal_points(zb, bloom, base, size):
    o = openness(PT, bloom)
    X, Y, Z = rose_xyz(PX_, PT, o)
    px, py, dep = project(X, Y, Z, base, size)
    R = W // 2
    ix, iy = np.clip((px / 2).astype(int), 0, R - 1), np.clip((py / 2).astype(int), 0, R - 1)
    keep = dep <= zb[iy, ix] + 0.04
    nrm = normals(PX_, PT, o)
    lam = np.abs((nrm * LIGHT).sum(-1))
    spec = np.abs((nrm * HALF).sum(-1)) ** 30
    b = 0.9 * PX_ ** 10 + 0.12 * lam ** 3 + 0.45 * spec                 # only the rims carry the colour
    core = np.exp(-((px - base[0]) ** 2 + (py - (base[1] - 0.45 * SCALE * size)) ** 2) / (2 * (0.14 * SCALE * size) ** 2))
    b = b + 0.2 * core * bloom
    return px, py, b, keep


def stem_points(h):
    """Stem visible from the ground up to height h, leaves unfurl once the tip has passed them."""
    tip = 1 - h
    s = STEM_S
    vis = s >= tip
    sx, sy = stem_xy(s)
    pts = [(sx + STEM_J, sy, 0.25 + 0.15 * (PHASE_S[:s.size] / (2 * np.pi)), vis)]
    for side, at, size, u, v in LEAVES:
        g = smooth((h - (1 - at)) / 0.22)
        bx, by = stem_xy(at)
        width = np.sin(np.pi * u ** 0.8) ** 1.2 * (1 - 0.25 * u) * (0.25 + 0.75 * g)
        lx = u * size * SCALE * g
        bright = 0.12 + 0.55 * np.exp(-(v / 0.07) ** 2) + 0.45 * (np.abs(v) > 0.93)
        bright = bright + 0.3 * (np.abs(np.mod(u * 7 - np.abs(v) * 1.2, 1) - 0.5) < 0.05)
        th = (np.pi - 0.42 if side < 0 else 0.36) + side * (1 - g) * 0.9    # starts upright, opens outwards
        ly = v * width * 0.17 * SCALE
        rx = lx * np.cos(th) - ly * np.sin(th)
        ry = -(lx * np.sin(th) + ly * np.cos(th)) + 0.12 * SCALE * u ** 2 * g
        pts.append((bx + rx, by + ry, bright, np.full(u.size, g > 0.01)))
    return tuple(np.concatenate([p[k] for p in pts]) for k in range(4))


def colour_petal(b):
    """black -> deep crimson -> rose -> warm white (only the brightest rims)"""
    stops = np.array([[0.06, 0.04, 0.05], [0.42, 0.04, 0.10], [0.85, 0.18, 0.28], [1.00, 0.78, 0.76]])
    pos = np.array([0.0, 0.45, 0.85, 1.3])
    return np.stack([np.interp(b, pos, stops[:, k]) for k in range(3)], -1)


def colour_leaf(b):
    stops = np.array([[0.02, 0.14, 0.08], [0.08, 0.40, 0.24], [0.45, 0.85, 0.62]])
    pos = np.array([0.0, 0.45, 1.0])
    return np.stack([np.interp(b, pos, stops[:, k]) for k in range(3)], -1)


def splat(buf, px, py, rgb):
    ix, iy = px.astype(int), py.astype(int)
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < W)
    for k in range(3):
        np.add.at(buf[..., k], (iy[ok], ix[ok]), rgb[ok, k])


def frame(k: int) -> Image.Image:
    """k < GROW: growth, k >= GROW: the loop. tt is one clock for both, so the seam is invisible."""
    tt = (k - GROW) / LOOP
    g = min(k / (GROW - 1), 1.0)
    h = smooth(g / 0.5)
    bloom = smooth((g - 0.36) / 0.64)
    size = 0.28 + 0.72 * smooth((g - 0.12) / 0.78)
    base = stem_xy(1 - h)
    show = smooth(g / 0.06)
    buf = np.zeros((W, W, 3))
    body, zb, mask = body_and_depth(bloom, base, size)
    body = BG + (body - BG) * show
    ppx, ppy, pb, keep = petal_points(zb, bloom, base, size)
    tw = 0.55 + 0.45 * np.sin(2 * np.pi * SPEED_P * tt + PHASE_P)
    top, bottom = CY - 0.85 * SCALE, CY + 0.9 * SCALE
    wave = 0.0
    if k >= GROW:                                       # light wave only in the loop, it enters and leaves off the bloom
        wave_y = bottom + 0.3 * SCALE - (bottom - top + 0.6 * SCALE) * tt
        wave = 0.6 * np.exp(-((ppy - wave_y) / (0.14 * SCALE)) ** 2)
    b = (pb * tw + wave * (0.25 + pb))[keep]
    dens = size ** 2                                    # same points on a smaller bud would glow too bright
    splat(buf, ppx[keep], ppy[keep], colour_petal(b) * ((0.012 + 0.36 * b) * show * dens)[:, None])
    spx, spy, sb, svis = stem_points(h)
    vis = svis & ~mask[np.clip(spy.astype(int), 0, W - 1), np.clip(spx.astype(int), 0, W - 1)]
    tws = 0.6 + 0.4 * np.sin(2 * np.pi * tt + PHASE_S)
    splat(buf, spx[vis], spy[vis], colour_leaf(sb[vis]) * (0.085 * tws[vis] * (0.4 + sb[vis]))[:, None])
    gl = (0.5 + 0.5 * np.sin(2 * np.pi * tt + GPH)) * (0.05 + 0.5 * GB)
    splat(buf, GX, GY, np.stack([gl * 0.9, gl * 0.45, gl * 0.40], -1))
    ky = top + (bottom - top) * (1 - np.mod(KY0 + tt, 1))
    kb = (0.6 + 0.4 * np.sin(2 * np.pi * (2 * tt + KSZ))) * (0.6 + 2.4 * KSZ ** 6) * bloom
    spark = np.stack([np.full(M, 1.0), np.full(M, 0.72), np.full(M, 0.76)], -1) * kb[:, None]
    splat(buf, KX + 0.03 * SCALE * np.sin(2 * np.pi * (tt + KSZ)), ky, spark)
    glow = buf + 1.1 * gaussian_filter(buf, (1.6 * SS, 1.6 * SS, 0)) + 1.2 * gaussian_filter(buf, (9 * SS, 9 * SS, 0))
    img = np.clip(body + (1 - np.exp(-glow * 1.6)), 0, 1)
    return Image.fromarray((img * 255).astype(np.uint8), "RGB").resize((OUT, OUT), Image.LANCZOS)


if __name__ == "__main__":
    assets = ROOT / "assets"
    if "--preview" in sys.argv:
        picks = [0, 6, 12, 18, 24, 30, 36, 47, GROW + 8]
        sheet = Image.new("RGB", (OUT * len(picks), OUT))
        for i, k in enumerate(picks):
            sheet.paste(frame(k), (i * OUT, 0))
        sheet.save(assets / "rose-preview.png")
        print("preview written")
    else:
        rows = -(-GROW // COLS)
        grow = Image.new("RGB", (OUT * COLS, OUT * rows), tuple(int(v * 255) for v in BG))
        for k in range(GROW):
            grow.paste(frame(k), ((k % COLS) * OUT, (k // COLS) * OUT))
            print(f"grow {k + 1}/{GROW}", end="\r")
        loop = Image.new("RGB", (OUT * LOOP, OUT))
        for k in range(LOOP):
            loop.paste(frame(GROW + k), (k * OUT, 0))
            print(f"loop {k + 1}/{LOOP}   ", end="\r")
        print()
        for name, im in (("rose-grow.webp", grow), ("rose-loop.webp", loop)):
            im.save(assets / name, "WEBP", quality=80, method=6)
            print(name, im.size, (assets / name).stat().st_size, "bytes")
