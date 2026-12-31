"""Shared by the sets of the lineside: the ground of the page, retaining walls, fences, railings and road bridges over the line."""
import json
import math
import os
import random

import numpy as np
from mathutils import Matrix, Vector

from lib import kit, line

WORLD = os.path.join(kit.ROOT, 'public', 'world')


class Land:
    """Height of the ground of the page (public/world/ground.*), in metres above rail level of the down track."""

    def __init__(self, s0, s1, tracks):
        self.down = tracks['down']
        m = json.load(open(os.path.join(WORLD, 'ground.json')))
        data = open(os.path.join(WORLD, 'ground.bin'), 'rb').read()
        side, pad = m['chunk'], m['pad']
        way = np.array([self.down.at(s)[0] for s in np.arange(s0 - 100, s1 + 101, 20)])
        corners = []
        for c in m['chunks']:
            x, z = c['c'][0] * side, c['c'][1] * side
            if not ((way[:, 0] > x - 160) & (way[:, 0] < x + side + 160) & (way[:, 2] > z - 160) & (way[:, 2] < z + side + 160)).any():
                continue
            at, n = c['v']
            p = np.frombuffer(data, '<u2', n * 3, at).reshape(-1, 3) / 100 + [x - pad, -50, z - pad]
            i = np.frombuffer(data, '<u4' if n > 65535 else '<u2', c['i'][1], c['i'][0]).reshape(-1, 3)
            corners.append(p[i])
        self.t = np.concatenate(corners)
        self.lo, self.hi = self.t.min(1), self.t.max(1)
        self.seen = {}

    def world(self, x, z):
        k = np.where((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 2] <= z) & (self.hi[:, 2] >= z))[0]
        a, b, c = self.t[k, 0], self.t[k, 1], self.t[k, 2]
        x1, z1, x2, z2 = b[:, 0] - a[:, 0], b[:, 2] - a[:, 2], c[:, 0] - a[:, 0], c[:, 2] - a[:, 2]
        q = x1 * z2 - x2 * z1
        q = np.where(np.abs(q) < 1e-9, 1e-9, q)
        r = ((x - a[:, 0]) * z2 - x2 * (z - a[:, 2])) / q
        u = (x1 * (z - a[:, 2]) - (x - a[:, 0]) * z1) / q
        y = a[:, 1] + r * (b[:, 1] - a[:, 1]) + u * (c[:, 1] - a[:, 1])
        y = y[(r > -1e-3) & (u > -1e-3) & (r + u < 1.001)]
        return float(y.max()) if len(y) else float('nan')

    def at(self, s, off):
        k = (round(s, 2), round(off, 2))
        if k not in self.seen:
            x, _, z = self.down.beside(s, off)
            self.seen[k] = self.world(x, z) - self.down.at(s)[0][1]
        return self.seen[k]

    def mean(self, s, off, reach=12):
        v = [self.at(s + d, off) for d in np.linspace(-reach, reach, 5)]
        return float(np.nanmean(v))


def tone(*key):
    """A steady random number from 0 to 1 for a place."""
    return random.Random(hash(key) if all(isinstance(k, (int, float)) for k in key) else str(key)).random()


def smooth(points, s):
    """Even curve through [(s, value), ...]."""
    if s <= points[0][0]:
        return points[0][1]
    for (a, u), (b, v) in zip(points, points[1:]):
        if s <= b:
            f = (s - a) / (b - a)
            f = f * f * (3 - 2 * f)
            return u + (v - u) * f
    return points[-1][1]


def skewed(st, s, off=0.0, up=0.0, angle=0.0, track='down'):
    """x = metres to the left, y up, z = metres along the track; places farther left lie farther ahead by the angle (degrees)."""
    shear = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (math.tan(math.radians(angle)), 0, 1, 0), (0, 0, 0, 1)))
    return st.frame(s, off, up, track) @ shear


# ---- fences -----------------------------------------------------------------------------------------------------------

def fence(st, level, place, a, b, high=1.2, post='paint_grey', wire='galvanized', pitch=2.0, wires=3, bars=0):
    """Posts and rails from s = a to b; place(s) gives (off, up) of the foot. bars: upright bars per metre (level 0)."""
    n = max(1, round((b - a) / (pitch if level < 2 else 25)))
    at = [a + (b - a) * i / n for i in range(n + 1)]
    foot = [st.point(s, *place(s)) for s in at]
    up = Vector((0, 1, 0))
    if level == 2:
        return
    r = 0.03 if level == 0 else 0.04
    for i, (s, p) in enumerate(zip(at, foot)):
        st.part(level, s).rod(p - up * 0.1, p + up * high, r, post, 6 if level == 0 else 3, caps=level == 0)
        if i == n:
            break
        q = foot[i + 1]
        part = st.part(level, s)
        part.rod(p + up * (high - 0.03), q + up * (high - 0.03), r * 0.8, post, 4 if level == 0 else 3, caps=False)
        if level == 0:
            for k in range(wires):
                h = 0.08 + (high - 0.2) * k / max(1, wires - 0.0)
                part.rod(p + up * h, q + up * h, 0.008 if not bars else 0.018, wire, 3, caps=False)
            m = round((q - p).length * bars)
            for k in range(1, m):
                c = p.lerp(q, k / m)
                part.rod(c + up * 0.08, c + up * (high - 0.04), 0.011, wire, 3, caps=False)


def railing(p, M, level, x0, x1, z, y, kind, high=1.1):
    """Railing of a bridge along x at z in the frame M. kind: bars, panel, pipe, wall."""
    long = x1 - x0
    mid = (x0 + x1) / 2
    at = lambda x, h: M @ Vector((x, y + h, z))
    if kind == 'wall':
        p.box((mid, y + high / 2, z), (long, high, 0.2), 'concrete', shade=0.9, matrix=M)
        return
    mat = {'bars': 'galvanized', 'panel': 'steel_white', 'pipe': 'steel_white', 'green': 'rail_green'}[kind]
    if level == 2:
        if kind == 'panel':
            p.box((mid, y + high / 2, z), (long, high, 0.05), mat, matrix=M)
        return
    n = max(1, round(long / 2.0))
    if kind == 'panel':
        for i in range(n):
            u = x0 + long * (i + 0.5) / n
            p.box((u, y + high * 0.47, z), (long / n - 0.06, high * 0.86, 0.035), mat, shade=0.82 + 0.12 * tone(round(u, 1), z), matrix=M)
    for i in range(n + 1):
        u = x0 + long * i / n
        p.box((u, y + high / 2, z), (0.07, high, 0.09), mat, shade=0.9, matrix=M)
    p.rod(at(x0, high), at(x1, high), 0.045, mat, 6 if level == 0 else 4)
    if kind in ('bars', 'green'):
        p.rod(at(x0, 0.12), at(x1, 0.12), 0.025, mat, 4, caps=False)
        m = round(long * (7.5 if level == 0 else 2))
        for i in range(1, m):
            u = x0 + long * i / m
            p.rod(at(u, 0.12), at(u, high), 0.012 if level == 0 else 0.022, mat, 4 if level == 0 else 3, caps=False)
    if kind == 'pipe':
        for h in (0.35, 0.72):
            p.rod(at(x0, h), at(x1, h), 0.03, mat, 5 if level == 0 else 3, caps=False)


# ---- road bridges over the line ---------------------------------------------------------------------------------------

STAIN = lambda v: 0.80 + 0.16 * math.sin(v.x * 1.3 + v.z * 0.9) * math.sin(v.y * 2.1 + v.x * 0.4)


def overbridge(st, s, wide, angle=0.0, left=4.7, right=-8.6, bottom=5.6, deep=0.5, kind='frame', rail='bars', high=1.1,
               walks=(), ends=None, ramp=12.0, ground=(None, None), pipe=0, piers=(), levels=(0, 1, 2), land=None, plate=None):
    """A road over the line at s, `wide` metres along the track, turned by `angle`; the walls stand at `left` and `right`.
    kind: frame (concrete, haunched corners), beam (concrete girders), steel (green plate girders).
    walks: [(from, to, material, shade)] pavements across the width in metres from the middle along the track."""
    x0, x1 = ends or (right - 3.4, left + 3.4)
    top = bottom + deep
    slab = {'frame': deep, 'beam': 0.22, 'steel': 0.2}[kind]
    w = wide / 2
    long, mid = x1 - x0, (x0 + x1) / 2
    for level in levels:
        p = st.part(level, s)
        M = skewed(st, s, 0, 0, angle)
        # walls that carry it
        for face, out in ((left, 1), (right, -1)):
            if face is None:
                continue
            far = x1 if out > 0 else x0
            p.box(((face + far) / 2, (bottom - 0.9) / 2, 0), (abs(far - face), bottom + 0.9, wide), 'concrete', shade=lambda v: STAIN(v) * 0.62, matrix=M)
            if kind == 'frame' and level < 2:
                h = 0.75
                outline = [(face, bottom - h), (face, bottom), (face - out * h, bottom)]
                p.loft([[M @ Vector((x, y, z)) for x, y in outline] for z in (-w, w)], 'concrete', shade=0.6)
            elif level == 0:
                p.box((face + out * 0.3, bottom - 0.02, 0), (0.9, 0.12, wide), 'concrete', shade=0.7, matrix=M)
        for x in piers:
            n = max(2, round(wide / 6))
            for i in range(n):
                z = -w + 0.8 + (wide - 1.6) * i / (n - 1)
                p.rod(M @ Vector((x, -0.9, z)), M @ Vector((x, bottom - 0.4, z)), 0.38, 'concrete', 12 if level == 0 else 6, shade=0.72, caps=False)
            p.box((x, bottom - 0.25, 0), (0.9, 0.5, wide), 'concrete', shade=0.7, matrix=M)
        # deck
        p.box((mid, top - slab / 2, 0), (long, slab, wide), 'concrete', shade=lambda v: STAIN(v) * 0.8, matrix=M)
        if kind == 'beam' and level < 2:
            n = max(2, round(wide / (1.5 if level == 0 else 2.6)))
            for i in range(n):
                z = -w + 0.3 + (wide - 0.6) * i / (n - 1)
                p.box((mid, bottom + (deep - slab) / 2, z), (long, deep - slab, 0.42), 'concrete', shade=0.7, matrix=M)
        if kind == 'steel' and level < 2:
            n = max(2, round(wide / (2.2 if level == 0 else 4.4)))
            for i in range(n):
                z = -w + 0.35 + (wide - 0.7) * i / (n - 1)
                d = deep - slab
                p.box((mid, bottom + d / 2, z), (long, d, 0.02 if level == 0 else 0.08), 'rail_green', matrix=M)
                p.box((mid, bottom + 0.015, z), (long, 0.03, 0.36), 'rail_green', shade=0.9, matrix=M)
                if level == 0 and i in (0, n - 1):
                    for k in range(1, round(long / 1.5)):
                        u = x0 + 1.5 * k
                        for d2 in (-0.09, 0.09):
                            p.box((u, bottom + d / 2, z + d2), (0.014, d - 0.06, 0.16), 'rail_green', shade=0.95, matrix=M)
            if level == 0:
                for u in np.arange(x0 + 2.5, x1 - 1, 5.0):
                    p.box((float(u), bottom + 0.45, 0), (0.12, 0.3, wide - 0.8), 'rail_green', shade=0.85, matrix=M)
        elif kind == 'steel':
            for z in (-w + 0.35, w - 0.35):
                p.box((mid, bottom + (deep - slab) / 2, z), (long, deep - slab, 0.1), 'rail_green', matrix=M)
        # kerbs with their railings, road and pavements
        for side in (-1, 1):
            z = side * (w - 0.18)
            p.box((mid, top + 0.1, z), (long, 0.42 if level < 2 else 0.5, 0.36), 'coping', shade=lambda v: STAIN(v) * 0.86, matrix=M)
            railing(p, M, level, x0, x1, z, top + 0.31, rail, high)
            if plate and level < 2:                                      # shields above the wires
                for xc in plate:
                    p.box((xc, top + 0.31 + high / 2, side * (w + 0.06)), (3.4, high + 0.3, 0.03), 'steel_white', shade=0.8, matrix=M)
            if pipe and side == pipe and level < 2:
                p.rod(M @ Vector((x0, bottom + 0.3, side * (w + 0.28))), M @ Vector((x1, bottom + 0.3, side * (w + 0.28))), 0.14, 'paint_grey', 10 if level == 0 else 5)
        p.box((mid, top + 0.03, 0), (long, 0.06, wide - 0.72), 'asphalt', shade=1.15, matrix=M)
        for a, b, mat, k in walks:
            p.box((mid, top + 0.09, (a + b) / 2), (long, 0.18, b - a), mat, shade=k, matrix=M)
        # the road comes down to the ground on both sides
        for x, out, g in ((x1, 1, ground[1]), (x0, -1, ground[0])):
            y1 = g if g is not None else land.at(s + math.tan(math.radians(angle)) * (x + out * ramp), x + out * ramp)
            y1 = min(y1 + 0.04, top + 0.06)
            q = lambda u, y, z: M @ Vector((u, y, z))
            far = x + out * ramp
            low = y1 - 1.2
            for z0, z1, mat, k, lift in [(-w + 0.36, w - 0.36, 'asphalt', 1.15, 0.0)] + [(a, b, m, k2, 0.12) for a, b, m, k2 in walks]:
                rings = [[q(u, y, z) for z in ((z0, z1) if out > 0 else (z1, z0))] for u, y in ((x, top + 0.06 + lift), (x + out * ramp * 0.5, (top + 0.06 + y1) / 2 + 0.12 + lift), (far, y1 + lift * 0.4))]
                p.loft([list(r) for r in rings], mat, shade=k, closed=False)
            for z, flip in ((-w, 1), (w, -1)):                           # its sides
                rows = [(x, top + 0.3), (x + out * ramp * 0.5, (top + 0.06 + y1) / 2 + 0.3), (far, y1 + 0.1)]
                a = [q(u, y, z) for u, y in rows]
                b = [q(u, min(low, y - 0.9), z) for u, y in rows]
                order = (a, b) if (flip * out) > 0 else (b, a)
                p.loft([[m, n] for m, n in zip(*order)], 'concrete', shade=0.75, closed=False)


# ---- viaducts ---------------------------------------------------------------------------------------------------------

def swept(st, levels, a, b, outline, mat, step=4.0, shade=1.0, way=None, s=None):
    """Like Set.sweep for open outlines, with shade(s, i): i counts the corners of the outline (a list, or a function of s).
    way: a Way to follow instead of the down track, all of it in the cell of s."""
    make = outline if callable(outline) else lambda _: outline
    for level in (levels if isinstance(levels, (tuple, list)) else (levels,)):
        pace = step * (1, 1, 3)[level]
        cuts = [a, b] if way else sorted({a, b, *(c for c in st._borders('down') if a + 0.5 < c < b - 0.5)})
        for u, v in zip(cuts, cuts[1:]):
            n = max(1, round((v - u) / pace))
            at = [u + (v - u) * i / n for i in range(n + 1)]
            rows = [make(x) for x in at]
            k = [shade(x, i) if callable(shade) else shade for x, r in zip(at, rows) for i in range(len(r))]
            k = iter(k)
            point = way.at if way else st.point
            st.part(level, s if s is not None else (u + v) / 2).loft([[point(x, o, h) for o, h in r] for x, r in zip(at, rows)], mat, lambda _: next(k), closed=False)


def rain(seed=0, dark=0.52):
    """Concrete under the rain: a dark edge on top and streaks below it. For swept(): corner 0.. of a wall from top to bottom."""
    def at(s, down):                                                     # down: 0 at the top, 1 at the bottom
        q = random.Random(round(s * 4) * 7 + seed).random()
        streak = max(0.0, q - 0.45) * 1.3
        broad = 0.5 + 0.5 * math.sin(s * 0.21 + seed) * math.sin(s * 0.063 + 2 * seed)
        k = 0.96 - (1 - dark) * (0.45 + 0.55 * broad) * max(0.0, 1 - down * 1.3) - 0.28 * streak * (1 - 0.55 * down)
        return (k, k * 0.985, k * 0.955)
    return at


class Way:
    """A line of its own, given as [(metres ahead, metres left), ...] in the frame of the down track at S; up from its rail level there."""

    def __init__(self, st, S, points, up=0.0, bend=True):
        F = st.frame(S, 0, 0)
        P = [Vector((o, 0, z)) for z, o in points]
        if bend and len(P) > 2:                                          # round the corners
            Q = [P[0]]
            for p0, p1, p2, p3 in zip([P[0] * 2 - P[1]] + P[:-2], P[:-1], P[1:], P[2:] + [P[-1] * 2 - P[-2]]):
                for i in range(1, 7):
                    t = i / 6
                    Q.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            P = Q
        self.p, self.up = [F @ p for p in P], up
        self.d = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.d.append(self.d[-1] + (b - a).length)
        self.length = self.d[-1]

    def frame(self, t, off=0.0, up=0.0):
        t = min(max(t, 0.0), self.length)
        i = next((i for i in range(len(self.d) - 1) if t <= self.d[i + 1]), len(self.d) - 2)
        a, b = self.p[i], self.p[i + 1]
        d = (b - a).normalized()
        p = a.lerp(b, (t - self.d[i]) / (self.d[i + 1] - self.d[i])) + Vector((d.z, 0, -d.x)) * off + Vector((0, self.up + up, 0))
        return Matrix(((d.z, 0, d.x, p.x), (0, 1, 0, p.y), (-d.x, 0, d.z, p.z), (0, 0, 0, 1)))

    def at(self, t, off=0.0, up=0.0):
        return self.frame(t, off, up).translation

    def near(self, point):
        """Distance along the way of the place nearest to a point of the set."""
        best = min(range(len(self.p)), key=lambda i: (self.p[i].xz - Vector(point).xz).length)
        return self.d[best]


# ---- retaining walls --------------------------------------------------------------------------------------------------

def mossy(st, seed=0):
    """Dark concrete, lighter at the top, green at the foot and in patches."""
    def shade(v):
        n = math.sin(v.x * 0.31 + v.z * 0.23 + seed) * math.sin(v.x * 0.11 - v.z * 0.17)
        m = max(0.0, 0.5 * n + 0.25 * math.sin(v.y * 1.9 + v.x * 0.7 + v.z * 0.5))
        k = 1.05 + 0.18 * math.sin(v.x * 0.9 + v.z * 0.8)
        return (k * (1 - 0.32 * m), k * (1 - 0.10 * m), k * (1 - 0.48 * m))
    return shade


def tufts(st, level, a, b, place, each=0.8, high=0.55, seed=1):
    """Weeds: a few blades every `each` metres; place(s) gives (off, up)."""
    if level:
        return
    r = random.Random(seed)
    s = a
    while s < b:
        s += each * (0.4 + 1.2 * r.random())
        if s > b:
            break
        off, up = place(s)
        c = st.point(s, off + 0.25 * (r.random() - 0.5), up)
        p = st.part(level, s)
        k = 0.7 + 0.6 * r.random()
        for _ in range(3):
            t, l = r.random() * 6.28, high * (0.5 + 0.8 * r.random())
            d = Vector((math.cos(t), 0, math.sin(t)))
            e = Vector((-d.z, 0, d.x)) * 0.034
            tip = c + d * l * (0.15 + 0.5 * r.random()) + Vector((0, l, 0))
            for x in (1, -1):
                p.loft([[c - e * x, c + e * x], [tip - e * x * 0.15, tip + e * x * 0.15]], 'weed', shade=k, closed=False)


def report(st):
    """Cells above the limits of SETS.md."""
    most = [0, 0, 0]
    for (level, cell), p in st.parts.items():
        n = sum(len(f.verts) - 2 for f in p.bm.faces)
        most[level] = max(most[level], n)
    print(f'  {st.name}: most triangles in a cell {most} (limits 25000, 5000, 400)')
