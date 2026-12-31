"""Colours of the aerial view of 2020 (REFERENCES G4) at places of the world. Only numbers measured from it are kept, never the picture."""
import glob
import math
import os
import re

import numpy as np
from PIL import Image

import geo


class Ortho:
    def __init__(self, folder, x0, x1, z0, z1):
        self.folder = folder
        # place -> latitude and longitude as polynomials fitted over the section (error below a centimetre)
        la, lo = np.meshgrid(np.linspace(35.14, 35.31, 12), np.linspace(136.88, 137.12, 12))
        q = np.array([geo.world(*geo.en(a, b)) for a, b in zip(la.ravel(), lo.ravel())]) / 1e4
        self.fit = [np.linalg.lstsq(self.terms(q[:, 0], q[:, 1]), v.ravel(), rcond=None)[0] for v in (la, lo)]
        self.tiles = {}
        self.have = {tuple(map(int, re.findall(r'\d+', os.path.basename(f)))) for f in glob.glob(os.path.join(folder, '*.png')) if os.path.getsize(f) > 900}

    @staticmethod
    def terms(x, z):
        return np.stack([x ** i * z ** j for i in range(5) for j in range(5 - i)], 1)

    def tile(self, z, x, y):
        k = (z, x, y)
        if k not in self.tiles:
            self.tiles[k] = np.asarray(Image.open(os.path.join(self.folder, f'{z}-{x}-{y}.png')).convert('RGB')) if k in self.have else None
            if len(self.tiles) > 700:
                self.tiles.pop(next(iter(self.tiles)))
        return self.tiles[k]

    def colour(self, x, z, zoom=18):
        """RGB 0..255 of every place, NaN where there is no picture."""
        x, z = np.asarray(x, float).ravel(), np.asarray(z, float).ravel()
        t = self.terms(x / 1e4, z / 1e4)
        la, lo = t @ self.fit[0], t @ self.fit[1]
        out = np.full((len(x), 3), np.nan, np.float32)
        for level in ((18, 17) if zoom == 18 else (17,)):
            todo = np.isnan(out[:, 0])
            if not todo.any():
                break
            n = 2 ** level
            px = (lo + 180) / 360 * n
            py = (1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * n
            tx, ty = np.floor(px).astype(int), np.floor(py).astype(int)
            i, j = ((px - tx) * 256).astype(int), ((py - ty) * 256).astype(int)
            key = tx * 1000003 + ty
            for k in np.unique(key[todo]):
                m = todo & (key == k)
                a = self.tile(level, int(tx[m][0]), int(ty[m][0]))
                if a is None:
                    continue
                c = a[j[m], i[m]].astype(np.float32)
                c[c.min(1) > 253] = np.nan                       # blank parts of the survey
                out[m] = c
        return out
