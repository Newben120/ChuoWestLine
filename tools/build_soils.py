"""Draws what lies on the ground: public/world/soils.webp, a grid of squares that repeat, in their own colours.

`metres` is the side of a square; all of them divide 400, so that the squares of the map meet without a seam.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N, ACROSS = 512, 4
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'world')
rng = np.random.default_rng(4)
Y, X = np.mgrid[0:N, 0:N] / N
SHEETS = {}


def noise(scale, stretch=(1, 1)):
    a = gaussian_filter(rng.random((N, N)), (scale * stretch[1], scale * stretch[0]), mode='wrap')
    return (a - a.mean()) / a.std()


def paint(rgb, light):
    return np.asarray(rgb, float) * (1 + light[..., None])


def grains(count, sizes):
    """Nearest stone: its number, how near its edge is (0..1), light from its slope."""
    p = rng.random((count, 2))
    big = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    d, k = cKDTree(big).query(np.stack([X.ravel(), Y.ravel()], 1), k=2)
    edge = ((d[:, 1] - d[:, 0]) * math.sqrt(count)).reshape(N, N)
    own = (k[:, 0] % count).reshape(N, N)
    away = np.stack([X.ravel(), Y.ravel()], 1) - big[k[:, 0]]
    slope = (away @ np.array([-0.6, -0.8]) * math.sqrt(count)).reshape(N, N)
    return own, np.clip(edge / 0.5, 0, 1), slope


# asphalt some years old: grey stones in darker bitumen
own, edge, _ = grains(26000, 0)
tone = rng.normal(0, 0.16, 26000)[own]
SHEETS['asphalt'] = (2.0, paint((104, 103, 100), tone * edge - 0.12 * (1 - edge) + 0.025 * noise(30) + 0.02 * noise(9)))
# concrete of yards: trowelled, with joints every two metres and stains
joint = np.exp(-(np.minimum(X, 1 - X) / 0.0022) ** 2) + np.exp(-(np.minimum(Y, 1 - Y) / 0.0022) ** 2)
SHEETS['paving'] = (4.0, paint((158, 154, 145), 0.035 * noise(40) + 0.03 * noise(8) + 0.02 * noise(1) - 0.35 * np.minimum(joint, 1)))
# gravel
own, edge, slope = grains(3600, 0)
c = np.array([(142, 137, 128), (118, 114, 108), (156, 146, 130), (128, 118, 104)])[rng.integers(0, 4, 3600)[own]]
SHEETS['gravel'] = (1.6, c * (0.56 + 0.44 * np.sqrt(edge) + 0.16 * slope * edge)[..., None])
# bare soil with small stones
own, edge, slope = grains(9000, 0)
stone = (rng.random(9000) < 0.10)[own] * edge
SHEETS['soil'] = (2.5, paint((136, 118, 92), 0.07 * noise(26) + 0.07 * noise(5) + 0.05 * noise(1)) * (1 + 0.30 * stone[..., None]))


def blades(count, length, width, colours, back, spread=1.0, lean=None):
    """Leaves of grass seen from above, thrown one over another, dark at the bottom of the heap."""
    k = 2
    im = Image.new('RGB', (N * k, N * k), back)
    d = ImageDraw.Draw(im)
    for n in range(count):
        x, y = rng.random(2) * N * k
        a = rng.random() * 2 * math.pi if lean is None else lean + rng.normal(0, 0.5)
        l = length * (0.5 + rng.random()) * k
        bend = rng.normal(0, 0.5)
        depth = 0.45 + 0.55 * n / count
        c = np.array(colours[rng.integers(len(colours))]) * depth * rng.uniform(0.82, 1.15)
        pts = [(x, y), (x + math.cos(a) * l * 0.5, y + math.sin(a) * l * 0.5), (x + math.cos(a + bend) * l, y + math.sin(a + bend) * l)]
        for ox in (-N * k, 0, N * k):
            for oy in (-N * k, 0, N * k):
                q = [(px + ox, py + oy) for px, py in pts]
                if max(p[0] for p in q) < 0 or min(p[0] for p in q) > N * k or max(p[1] for p in q) < 0 or min(p[1] for p in q) > N * k:
                    continue
                d.line(q, fill=tuple(int(min(255, v)) for v in c), width=max(1, round(width * k * rng.uniform(0.6, 1.3))))
    return np.asarray(im.resize((N, N), Image.BOX)).astype(float)


SHEETS['grass'] = (2.0, blades(15000, 15, 1.2, [(98, 124, 52), (112, 134, 60), (84, 110, 46), (138, 142, 78)], (48, 56, 28)) * (1 + 0.05 * noise(30))[..., None])
SHEETS['weeds'] = (3.2, blades(9000, 22, 2.6, [(92, 122, 44), (76, 108, 40), (116, 138, 58), (150, 146, 90), (70, 98, 44)], (38, 46, 24)) * (1 + 0.12 * noise(28))[..., None])
# rice in June: rows 30 cm apart over shallow water
row = np.exp(-((np.abs(X * 8 % 1 - 0.5)) / 0.20) ** 2) * np.clip(0.75 + 0.35 * noise(3, (1, 1.6)), 0, 1.2)
green = blades(9000, 13, 1.5, [(104, 142, 56), (120, 156, 66), (92, 130, 50)], (60, 84, 40))
mud = paint((84, 86, 74), 0.05 * noise(20))
SHEETS['rice'] = (2.5, mud * (1 - np.clip(row, 0, 1))[..., None] + green * np.clip(row, 0, 1)[..., None])
row = np.exp(-((np.abs(X * 4 % 1 - 0.5)) / 0.24) ** 2) * np.clip(0.55 + 0.6 * noise(9), 0, 1)
leafy = blades(5200, 15, 4.2, [(82, 122, 46), (98, 138, 58), (72, 106, 44)], (62, 72, 38))
soil = SHEETS['soil'][1] * (0.80 + 0.12 * np.sin(X * 8 * math.pi))[..., None]
SHEETS['crop'] = (2.5, soil * (1 - row)[..., None] + leafy * row[..., None])

names = list(SHEETS)
img = np.zeros((-(-len(names) // ACROSS) * N, ACROSS * N, 3), np.uint8)
for i, k in enumerate(names):
    y, x = i // ACROSS * N, i % ACROSS * N
    img[y:y + N, x:x + N] = np.clip(np.round(SHEETS[k][1]), 0, 255)
Image.fromarray(img).save(os.path.join(OUT, 'soils.webp'), quality=80, method=6)
json.dump({'size': N, 'across': ACROSS, 'sheets': [{'name': k, 'metres': SHEETS[k][0]} for k in names]}, open(os.path.join(OUT, 'soils.json'), 'w'), separators=(',', ':'))
Image.fromarray(img).resize((1200, 600)).save(os.path.join(OUT, '..', '..', 'research', 'so.png'))
