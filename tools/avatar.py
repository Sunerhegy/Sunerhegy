"""Renders the profile picture: one lit signal lamp, close up.

The same lamp that marks every public project in the profile header, drawn as a real object:
a graphite housing with a hood, a stepped glass lens lit from behind in the profile accent,
a soft spill of light on the housing and a glass reflection.

    python tools/avatar.py      -> assets/avatar.png (800 x 800)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 800           # output size
K = 2             # supersampling
N = S * K
C = N / 2         # centre


def hexrgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255


def smooth(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    return a * (1 - t[..., None]) + b * t[..., None]


def disk(r: np.ndarray, radius: float, soft: float = 1.5 * K) -> np.ndarray:
    """Antialiased coverage of a disk."""
    return 1 - smooth(radius - soft, radius + soft, r)


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(sigma)), dtype=np.float64) / 255


def render() -> Image.Image:
    y, x = np.mgrid[0:N, 0:N].astype(np.float64) + 0.5
    dx, dy = x - C, y - C
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    light = (-(dx + dy) / np.sqrt(2)) / N  # > 0 towards the top left, where the light comes from
    rim_light = 0.5 + 0.5 * np.cos(ang + 3 * np.pi / 4)  # 1 at the top left

    R_HOUSE, R_GROOVE, R_LENS = 0.405 * N, 0.318 * N, 0.272 * N

    # Background: graphite, slightly lighter in the middle
    img = mix(hexrgb("#1d1d20"), hexrgb("#0e0e10"), np.clip(r / (0.72 * N), 0, 1) ** 1.4)

    # Housing shadow on the background
    shadow = blur(disk(np.hypot(dx - 0.012 * N, dy - 0.03 * N), R_HOUSE), 18 * K)
    img *= (1 - 0.55 * shadow)[..., None]

    # Housing: dark metal, lit from the top left, with a rim
    house = disk(r, R_HOUSE)
    metal = hexrgb("#131315")[None, None, :] + (0.11 * light)[..., None]
    rim_t = smooth(R_HOUSE - 7 * K, R_HOUSE - 1.5 * K, r) * (1 - smooth(R_HOUSE - 1.5 * K, R_HOUSE + 1.5 * K, r))
    metal = metal + (rim_t * (0.03 + 0.17 * rim_light ** 2))[..., None]
    img = mix(img, metal, house)

    # Groove around the lens: a recess, lit edge at the bottom right inside
    groove = disk(r, R_GROOVE) * (1 - disk(r, R_LENS + 2 * K))
    g_col = hexrgb("#09090a")[None, None, :] + (0.06 * (1 - rim_light) ** 3
                                                 * smooth(R_GROOVE - 6 * K, R_GROOVE, r))[..., None]
    img = mix(img, g_col, groove)

    # Lens: lit glass, bright core, fine fresnel rings, darker edge
    t = np.clip(r / R_LENS, 0, 1)
    core, mid, edge = hexrgb("#f2fbff"), hexrgb("#6fb9e2"), hexrgb("#174f73")
    lens = np.where((t < 0.34)[..., None], mix(core, mid, smooth(0.0, 0.34, t) ** 0.8), mix(mid, edge, smooth(0.34, 1.0, t)))
    phase = (t * 9.0) % 1.0
    ring_on = smooth(0.12, 0.22, t)
    steps = 1 + ring_on * (0.07 * (phase - 0.5) + 0.08 * np.exp(-((phase - 0.97) / 0.03) ** 2))
    lens = lens * steps[..., None]
    lens = lens * (1 + 0.018 * np.cos(ang * 72) * smooth(0.3, 0.9, t))[..., None]
    lens_cov = disk(r, R_LENS)

    # Hood: a visor over the top of the lens; its outer edge is a circle shifted upwards, so it tapers to nothing
    hood_c = np.hypot(dx, dy + 0.055 * N)
    hood = disk(hood_c, R_LENS + 0.032 * N) * smooth(R_LENS - 0.5 * K, R_LENS + 1.5 * K, r)
    # its shadow on the upper lens
    hood_shadow = blur(disk(np.hypot(dx, dy + 0.035 * N), R_LENS + 0.03 * N) * (1 - disk(np.hypot(dx, dy - 0.05 * N), R_LENS, 8 * K)), 7 * K)
    lens = lens * (1 - 0.5 * hood_shadow * lens_cov)[..., None]
    img = mix(img, lens, lens_cov)

    # Light spill on the housing and a halo around the glass
    lum = blur(lens_cov * (1 - 0.55 * t), 42 * K)
    spill = (1 - lens_cov) * lum * (1 - 0.85 * hood)
    img = img + (hexrgb("#6fb9e2") * 0.6)[None, None, :] * (spill * np.where(house > 0.5, 1.0, 0.4))[..., None]

    lip = hood * (1 - smooth(R_LENS + 0.5 * K, R_LENS + 5 * K, r))
    h_col = hexrgb("#0b0b0c")[None, None, :] + (0.06 * light)[..., None]
    h_edge = hood * (1 - disk(hood_c, R_LENS + 0.032 * N - 4 * K)) * (0.05 + 0.16 * rim_light ** 2)
    h_col = h_col + h_edge[..., None] + (lip * 0.3)[..., None] * hexrgb("#bfe4f7")[None, None, :]
    img = mix(img, h_col, hood)

    # Bloom: the bright core bleeds a little over everything
    glow = blur(lens_cov * smooth(0.6, 0.0, t), 26 * K)
    img = 1 - (1 - img) * (1 - (hexrgb("#9ad2f0") * 0.22)[None, None, :] * glow[..., None])
    halo = (1 - lens_cov) * blur(lens_cov, 7 * K) * (1 - hood)
    img = img + (hexrgb("#9ad2f0") * 0.3)[None, None, :] * halo[..., None]

    # Glass reflection: a soft window at the top left of the lens, a thin arc at the bottom right
    rx, ry = dx + 0.1 * N, dy + 0.105 * N
    c, s = np.cos(np.radians(45)), np.sin(np.radians(45))
    u, v = (rx * c - ry * s) / (0.075 * N), (rx * s + ry * c) / (0.03 * N)
    spec = np.exp(-(u * u + v * v) ** 1.5 * 1.2) * lens_cov
    img = img + 0.22 * spec[..., None]
    arc = np.exp(-((r - R_LENS * 0.93) / (2.0 * K)) ** 2) * smooth(0.2, 0.95, np.cos(ang - np.pi / 4)) * lens_cov
    img = img + 0.14 * arc[..., None]

    # Grain against banding
    rng = np.random.default_rng(7)
    img = img + rng.uniform(-0.5, 0.5, img.shape) / 255

    out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    return out.resize((S, S), Image.LANCZOS)


if __name__ == "__main__":
    render().save(ROOT / "assets" / "avatar.png", optimize=True)
    print("avatar written")
