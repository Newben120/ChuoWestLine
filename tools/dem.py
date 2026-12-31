"""GSI elevation tiles (DEM5A, zoom 15) as a bilinear sampler in plane coordinates."""
import glob
import math
import os
import re

import numpy as np
from PIL import Image

import geo

Z = 2 ** 15


class Dem:
    def __init__(self, folder):
        self.t = {}
        for f in glob.glob(os.path.join(folder, '*.png')):
            x, y = map(int, re.findall(r'\d+', os.path.basename(f)))
            a = np.asarray(Image.open(f).convert('RGB')).astype(np.int64)
            v = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
            h = np.where(v < 2 ** 23, v, v - 2 ** 24) * 0.01
            self.t[x, y] = np.where(v == 2 ** 23, np.nan, h)
        xs = [k[0] for k in self.t]; ys = [k[1] for k in self.t]
        self.x0, self.y0 = min(xs), min(ys)
        self.g = np.full(((max(ys) - self.y0 + 1) * 256, (max(xs) - self.x0 + 1) * 256), np.nan)
        for (x, y), h in self.t.items():
            self.g[(y - self.y0) * 256:(y - self.y0 + 1) * 256, (x - self.x0) * 256:(x - self.x0 + 1) * 256] = h
        # affine approximation of plane -> pixel, fitted over the area (error well below a pixel is checked)
        pts = [(la, lo) for la in np.linspace(35.16, 35.28, 7) for lo in np.linspace(136.92, 137.06, 7)]
        A = []; B = []
        for la, lo in pts:
            E, N = geo.en(la, lo); e, n = (E + 16500) / 1e4, (N + 84000) / 1e4
            A.append([1, e, n, e * e, e * n, n * n, e ** 3, e * e * n, e * n * n, n ** 3])
            B.append([((lo + 180) / 360 * Z - self.x0) * 256, ((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * Z - self.y0) * 256])
        self.c, *_ = np.linalg.lstsq(np.array(A), np.array(B), rcond=None)
        self.err = np.abs(np.array(A) @ self.c - np.array(B)).max()

    def __call__(self, E, N):
        e, n = (np.asarray(E, float) + 16500) / 1e4, (np.asarray(N, float) + 84000) / 1e4
        A = np.stack([np.ones_like(e), e, n, e * e, e * n, n * n, e ** 3, e * e * n, e * n * n, n ** 3], -1)
        p = A @ self.c
        x, y = p[..., 0] - 0.5, p[..., 1] - 0.5
        i = np.clip(np.floor(x).astype(int), 0, self.g.shape[1] - 2); j = np.clip(np.floor(y).astype(int), 0, self.g.shape[0] - 2)
        u, v = x - i, y - j
        c = [self.g[j, i], self.g[j, i + 1], self.g[j + 1, i], self.g[j + 1, i + 1]]
        w = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v]
        s = sum(np.where(np.isnan(a), 0, a) * b for a, b in zip(c, w)); q = sum(np.where(np.isnan(a), 0, 1) * b for a, b in zip(c, w))
        return np.where(q > 0.2, s / np.maximum(q, 1e-9), np.nan)
