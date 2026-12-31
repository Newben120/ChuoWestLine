"""Draws the walls and roofs of the town as height maps and packs them: public/world/surfaces.webp, a grid of squares that repeat.

red: light and dark (128 = as painted), green and blue: slope to the right and upward (128 = none). `metres` is the side of a square.
Sizes of tiles, boards and sheets are the usual ones of the trade.
"""
import json
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N, ACROSS = 512, 4
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'world')
rng = np.random.default_rng(11)
Y, X = np.mgrid[0:N, 0:N] / N
Y = 1 - Y - 1 / N                                                          # upward


def noise(scale, stretch=(1, 1)):
    a = gaussian_filter(rng.random((N, N)), (scale * stretch[1], scale * stretch[0]), mode='wrap')
    return (a - a.mean()) / a.std()


def line(u, n, w):
    """1 in n joints of width w (shares of the square) across u."""
    f = u * n % 1
    return np.exp(-(np.minimum(f, 1 - f) / n / w) ** 2)


def per(u, n, seed=0):
    """A value of its own for each of n strips."""
    return np.random.default_rng(seed).random(n)[np.floor(u * n).astype(int) % n]


def cells(u, v, nu, nv, seed=0, shift=0.0):
    j = np.floor(v * nv).astype(int) % nv
    i = np.floor((u + shift * j / nu) * nu).astype(int) % nu
    return np.random.default_rng(seed).random((nv, nu))[j, i]


SHEETS = {}


def sheet(name, metres, height, light, depth):
    """height in metres on a square of `metres`; light around 0."""
    h = height * depth
    step = metres / N
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * step)
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * step)
    SHEETS[name] = (metres, np.stack([light, np.clip(-gx, -1, 1), np.clip(-gy, -1, 1)], -1))


grain = noise(0.8)
dirt = noise(26, (0.6, 2.0))
# ---- walls
row = Y * 6                                                                # siding boards of 455 mm, a pattern of stones in three rows each
f = row % 1
block = cells(X, Y, 10, 18, 3, 0.37)
stone = line(Y, 18, 0.0016) + 0.8 * line(X + 0.037 * (np.floor(Y * 18) % 3), 10, 0.0012)
sheet('siding', 2.73, -np.minimum(stone, 1) * 0.004 - line(Y, 6, 0.0022) * 0.006 + grain * 0.0004, (block - 0.5) * 0.16 - np.minimum(stone, 1) * 0.13 - line(Y, 6, 0.002) * 0.2 + dirt * 0.02, 1)
rough = noise(1.4) * 0.6 + noise(3.2) * 0.4
sheet('mortar', 2.4, rough * 0.0011, rough * 0.03 + dirt * 0.022 + noise(9, (0.5, 5)) * 0.012, 1)
t = np.maximum(line(Y, 48, 0.0010), line(X, 24, 0.0010))                   # 95 x 45 mm tiles
sheet('tile', 2.4, -t * 0.0022, (cells(X, Y, 24, 48, 5) - 0.5) * 0.15 - t * 0.12 + dirt * 0.02, 1)
t = np.maximum(line(X, 5, 0.0016), line(Y, 1, 0.0018))                     # panels of 600 mm
sheet('alc', 3.0, -t * 0.006 + grain * 0.0005, -t * 0.22 + (per(X, 5, 2) - 0.5) * 0.05 + dirt * 0.022 + noise(12, (0.4, 6)) * 0.016, 1)
f = X * 20 % 1                                                             # ribs every 100 mm
rib = np.clip(np.minimum(f, 1 - f) * 7 - 1.1, 0, 1)
sheet('ribbed', 2.0, rib * 0.014, (rib - 0.6) * 0.10 + dirt * 0.035 + noise(5, (0.3, 9)) * 0.03, 1)
hole = np.zeros((N, N))
for a in (0.17, 0.5, 0.83):
    for b in (0.25, 0.75):
        hole = np.maximum(hole, np.exp(-(((X - a) ** 2 + (Y - b) ** 2) / 0.006 ** 2)))
t = np.maximum(line(X, 2, 0.0014), line(Y, 1, 0.0016))
sheet('concrete', 1.8, -hole * 0.012 - t * 0.003 + noise(2) * 0.0004, -hole * 0.4 - t * 0.12 + dirt * 0.03 + noise(14, (0.5, 5)) * 0.025 + noise(2) * 0.015, 1)
b = per(X, 12, 8)
sheet('board', 1.8, -line(X, 12, 0.0022) * 0.006 + noise(1.2, (0.4, 14)) * 0.0007, (b - 0.5) * 0.25 - line(X, 12, 0.002) * 0.4 + noise(1.2, (0.4, 14)) * 0.05, 1)
shift = np.floor(Y * 28) % 2 * 0.5
t = np.maximum(line(Y, 28, 0.0020), line(X + shift / 9, 9, 0.0020))
sheet('brick', 2.0, -t * 0.005 + grain * 0.0006, (cells(X + shift / 9, Y, 9, 28, 9) - 0.5) * 0.3 + t * 0.10 + dirt * 0.02, 1)
# ---- roofs: up is up the slope
n, m = 9, 8                                                                # interlocking kawara, 265 mm wide, 235 mm to the row
u, v = X * n % 1, Y * m % 1
wave = np.where(u < 0.62, -np.sin(np.pi * u / 0.62) * 0.020, np.sin(np.pi * (u - 0.62) / 0.38) * 0.030)
lap = (1 - v) * 0.022
sheet('kawara', 2.4, wave + lap, (cells(X, Y, n, m, 4) - 0.5) * 0.10 - np.exp(-(v / 0.10) ** 2) * 0.42 - np.exp(-((u - 0.62) / 0.05) ** 2) * 0.12 + dirt * 0.02, 0.9)
m = 11
v = Y * m % 1
half = np.floor(Y * m) % 2 * 0.5
sheet('slate', 2.0, (1 - v) * 0.006 - line(X + half / 4, 4, 0.0012) * 0.004, (cells(X + half / 4, Y, 16, m, 6) - 0.5) * 0.14 - np.exp(-(v / 0.09) ** 2) * 0.34 - line(X + half / 4, 4, 0.0012) * 0.2 + dirt * 0.05 + grain * 0.02, 1)
s = line(X, 5, 0.0050)
sheet('seam', 2.1, s * 0.028, s * 0.12 - line(X + 0.012, 5, 0.004) * 0.25 + noise(7, (0.4, 7)) * 0.035 + dirt * 0.03, 1)
f = X * 8 % 1
rib = np.clip(np.minimum(f, 1 - f) * 5 - 0.7, 0, 1)
sheet('folded', 4.0, rib * 0.10, (rib - 0.5) * 0.30 + dirt * 0.05 + noise(6, (0.4, 9)) * 0.05, 0.6)
t = np.maximum(line(X, 4, 0.0018), line(Y, 1, 0.0018))
sheet('flat', 4.0, -t * 0.004 + noise(2) * 0.0008, -t * 0.12 + noise(34) * 0.09 + noise(9) * 0.05 + grain * 0.02, 1)
n, m = 8, 7
u, v = X * n % 1, Y * m % 1
half = 0
wave = -np.cos(2 * np.pi * u) * 0.018
sheet('tiles', 2.4, wave + (1 - v) * 0.020, (cells(X, Y, n, m, 14) - 0.5) * 0.34 - np.exp(-(v / 0.11) ** 2) * 0.40 - np.exp(-(np.minimum(u, 1 - u) / 0.07) ** 2) * 0.18, 0.9)

# ---- walls of gardens
shift = np.floor(Y * 10) % 2 * 0.5                                         # blocks of 390 x 190 mm
t = np.maximum(line(Y, 10, 0.0030), line(X + shift / 5, 5, 0.0030))
sheet('block', 2.0, -t * 0.006 + noise(1) * 0.0007, (cells(X + shift / 5, Y, 5, 10, 21) - 0.5) * 0.14 - t * 0.14 + dirt * 0.05 + noise(1) * 0.03, 1)
leaves = np.zeros((N, N))
for r, k in ((5, 1.0), (2.4, 0.7)):
    leaves += noise(r) * k
sheet('hedge', 1.6, leaves * 0.012, np.clip(leaves * 0.30, -0.62, 0.6), 1)

names = list(SHEETS)
rows = -(-len(names) // ACROSS)
img = np.full((rows * N, ACROSS * N, 3), 128, np.uint8)
for i, k in enumerate(names):
    a = SHEETS[k][1].copy()
    a[..., 0] -= a[..., 0].mean()
    y, x = i // ACROSS * N, i % ACROSS * N
    img[y:y + N, x:x + N] = np.clip(np.round(a * [127, 127, 127] + 128), 0, 255)
Image.fromarray(img).save(os.path.join(OUT, 'surfaces.webp'), quality=82, method=6)
json.dump({'size': N, 'across': ACROSS, 'sheets': [{'name': k, 'metres': SHEETS[k][0]} for k in names]}, open(os.path.join(OUT, 'surfaces.json'), 'w'), separators=(',', ':'))
Image.fromarray(img[..., :1].repeat(3, 2)).resize((900, 900 * rows // ACROSS)).save(os.path.join(OUT, '..', '..', 'research', 'su.png'))
