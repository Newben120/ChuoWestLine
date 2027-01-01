"""The tracks of data/route.json for the modelling scripts: the same curves as src/line/track.js.

World axes: x east, y up (rail level), z south, metres.
"""
import json
import math
import os

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def _curve(a, i, f):
    n = len(a)
    v = lambda k: 2 * a[0] - a[1] if k < 0 else 2 * a[n - 1] - a[n - 2] if k >= n else a[k]
    p0, p1, p2, p3 = v(i - 1), a[i], a[i + 1], v(i + 2)
    c1, c2, c3 = (p2 - p0) / 2, p0 - 2.5 * p1 + 2 * p2 - 0.5 * p3, (p3 - p0) / 2 + 1.5 * (p1 - p2)
    return p1 + f * (c1 + f * (c2 + f * c3)), c1 + f * (2 * c2 + 3 * f * c3)


class Track:
    def __init__(self, d):
        self.id, self.start, self.length, self.kind, self.bridges = d['id'], d.get('start', 0), d['length'], d['kind'], d['bridges']
        self.x, self.y, self.z = d['x'], d['y'], d['z']
        self.n = len(self.x)
        self.step = (self.length - self.start) / (self.n - 1)
        self.xz = np.stack([self.x, self.z], 1)

    def at(self, s):
        """((x, y, z), (tx, tz)): place and level direction toward the end of the track."""
        u = min(max((s - self.start) / self.step, 0), self.n - 1)
        i = min(int(u), self.n - 2)
        f = u - i
        (x, dx), (y, _), (z, dz) = _curve(self.x, i, f), _curve(self.y, i, f), _curve(self.z, i, f)
        l = math.hypot(dx, dz)
        return (x, y, z), (dx / l, dz / l)

    def beside(self, s, off=0.0, up=0.0):
        """Point `off` metres to the left (toward Nakatsugawa for 'down' and 'up'), `up` above rail level."""
        (x, y, z), (tx, tz) = self.at(s)
        return x + tz * off, y + up, z - tx * off

    def nearest(self, x, z):
        """(s, distance)"""
        k = int(np.argmin(((self.xz - (x, z)) ** 2).sum(1)))
        s = self.start + k * self.step
        for _ in range(3):
            (px, _, pz), (tx, tz) = self.at(s)
            s = min(max(s + (x - px) * tx + (z - pz) * tz, self.start), self.length)
        (px, _, pz), _ = self.at(s)
        return s, math.hypot(px - x, pz - z)


def load():
    r = json.load(open(os.path.join(ROOT, 'data', 'route.json')))
    return {t['id']: Track(t) for t in r['tracks']}


def section():
    return json.load(open(os.path.join(ROOT, 'data', 'section.json')))
