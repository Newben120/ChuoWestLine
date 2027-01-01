"""Roads that cross over the line between Kasugai and Jinryo (notes/lineside.md 3.5): the four-lane flyover at s 10877, the road at s 12922 and the narrow
bridge over the whole depot at s 13598. Courses from the map of GSI, widths and joints from the aerial photograph of 2020, heights and beams 推定."""
import math

import numpy as np
from mathutils import Vector

from lib import line
from lib.sets import Set, course
from sets.lineside_kit import Land, rain, railing, report, swept

LEVELS = (0, 1, 2)
ROADS = [
    # name, at s, course, half width, clear height of the girders, depth, piers wanted at (off), fill beyond (off right, off left), gradient, kind, railing
    dict(name='over_10877', s=10877, half=8.1, clear=5.75, deep=1.45,
         piers=(-88, -68, -47, -25, 12, 30, 50), fill=(-108, 69), fall=0.058, kind='beam', rail='pipe', lanes=(-4.0, 0.0, 4.0), walk=(5.4, 7.8)),
    dict(name='over_12922', s=12922, half=5.4, clear=7.3, deep=1.25,
         piers=(-88, -64, -38, -13, 18, 43, 66, 90, 114), fill=(-112, 136), fall=0.062, kind='beam', rail='bars', lanes=(0.0,), walk=(3.1, 5.1)),
    dict(name='over_13598', s=13598, half=3.1, clear=6.5, deep=0.95,
         piers=(-50, -32, -12, 21, 40, 62, 84, 106, 128, 150, 172), fill=(-57, 190), fall=0.07, kind='steel', rail='net', lanes=(), walk=None),
]


def way_of(tracks, land, q):
    down = tracks['down']
    P = np.array([down.beside(s, o)[::2] for s, o in course(q['name'])])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.arange(0, far[-1], 1.0)
    k = np.hanning(21)
    k /= k.sum()
    soft = lambda v: np.convolve(np.pad(v, 10, mode='reflect', reflect_type='odd'), k, mode='valid')
    x, z = (soft(np.interp(t, far, P[:, i]))[::4] for i in (0, 1))
    here = down.at(q['s'])[0]
    d = np.hypot(np.diff(x), np.diff(z))
    along = np.concatenate([[0], np.cumsum(d)])
    n = int(np.argmin((x - here[0]) ** 2 + (z - here[2]) ** 2))
    top = here[1] + q['clear'] + q['deep'] + 0.28
    flat = (22.0, 40.0)                                                  # level over the tracks, longer toward the depot
    y = []
    for i in range(len(x)):
        u = along[i] - along[n]
        r = max(0.0, abs(u) - (flat[1] if u > 0 and q['s'] > 12000 else flat[0]))
        drop = q['fall'] * (r - 9 * (1 - math.exp(-r / 9)))
        g = land.world(x[i], z[i])
        y.append(max(top - drop, (g if g == g else here[1] - 1.5) + 0.12))
    y = np.convolve(np.pad(y, 3, mode='edge'), np.ones(7) / 7, mode='valid')
    return line.Track({'id': 'down', 'length': float(along[-1]), 'kind': 'road', 'bridges': [], 'x': list(x), 'y': [float(v) for v in y], 'z': list(z)}), float(along[n])


def side_rail(st, levels, a, b, off, kind, step=10.0):
    s = a
    n = max(1, round((b - a) / step))
    for i in range(n):
        u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        m = (u + v) / 2
        M = st.frame(m, off(m), 0)
        g = (st.point(v, 0, 0).y - st.point(u, 0, 0).y) / (v - u)
        from mathutils import Matrix
        tilt = Matrix(((0, 0, 1, 0), (g, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))                            # railing() runs along x
        for level in levels:
            p = st.part(level, m)
            if kind == 'net':                                            # steel fence as high as a man with a pale band at the foot
                if level < 2:
                    L = v - u
                    for k in range(5):
                        p.rod(M @ tilt @ Vector((-L / 2 + L * k / 5, 0.2, 0)), M @ tilt @ Vector((-L / 2 + L * k / 5, 2.1, 0)), 0.035, 'steel_pale', 5 if level == 0 else 3)
                    for h in (0.75, 2.05):
                        p.rod(M @ tilt @ Vector((-L / 2, h, 0)), M @ tilt @ Vector((L / 2, h, 0)), 0.03, 'steel_pale', 4, caps=False)
                    if level == 0:
                        for k in range(round(L / 0.14)):
                            x = -L / 2 + 0.14 * k
                            p.rod(M @ tilt @ Vector((x, 0.75, 0)), M @ tilt @ Vector((x, 2.05, 0)), 0.006, 'galvanized', 3, caps=False)
                p.box((0, 0.48, 0), (0.05, 0.5, v - u), 'roof_mint', shade=0.9, matrix=M)
            else:
                railing(p, M @ tilt, level, -(v - u) / 2, (v - u) / 2, 0.0, 0.3, kind, 1.0)


def road(q):
    tracks = line.load()
    down = tracks['down']
    near = Land(q['s'] - 120, q['s'] + 120, tracks)
    way, here = way_of(tracks, near, q)
    st = Set(q['name'], 0, way.length, {'down': way})
    land = Land(0, way.length, {'down': way})
    w = q['half']
    low = -0.28 - q['deep']
    place = lambda o: here + o                                           # the courses cross the line almost at right angles
    f0, f1 = place(q['fill'][0]), place(q['fill'][1])

    def free(t):
        """Nearest place for a pier that leaves every track its room."""
        for d in sorted(np.arange(-9, 9.1, 0.5), key=abs):
            if not f0 + 5 < t + d < f1 - 5:
                continue
            x, _, z = way.at(t + d)[0]
            if min(k.nearest(x, z)[1] for k in tracks.values()) > 3.0:
                return t + d
        return None
    piers = [p for p in (free(place(o)) for o in q['piers']) if p]
    cuts = [f0, *piers, f1]
    concrete = q['kind'] == 'beam'
    mat = 'concrete' if concrete else 'steel_pale'
    for level in LEVELS:
        pace = (3.0, 6.0, 8.0)[level]
        stain = rain(round(q['s']), 0.55)
        swept(st, level, 0, way.length, [(w - 0.3, 0), (-w + 0.3, 0)], 'asphalt', pace, 1.2)
        for g in (1, -1):                                                # kerb, its outer face, the fill under the ramps
            k = [(g * w, -0.42), (g * w, 0.02), (g * w, 0.32), (g * (w - 0.34), 0.32), (g * (w - 0.34), 0.0)]
            swept(st, level, 0, way.length, k if g > 0 else k[::-1], 'coping', pace, (lambda s, i, g=g: (stain(s, 1.0), stain(s, 0.6), 0.9, 0.95, 0.85)[i if g > 0 else 4 - i]))
            for u, v in ((0, f0), (f1, way.length)):
                o = lambda s: [(g * (w - 0.1), min(land.at(s, g * w) - 0.5, -0.5)), (g * (w - 0.1), -0.2)]
                swept(st, level, u, v, (o if g > 0 else lambda s: o(s)[::-1]), 'concrete', pace, lambda s, i, g=g: stain(s, 1.0 if (i == 0) == (g > 0) else 0.1))
            side_rail(st, (level,), 0, way.length, lambda s: g * (w - 0.17), q['rail'])
        # underside and beams
        swept(st, level, f0, f1, [(-w, -0.42), (-w + 0.9, -0.5), (w - 0.9, -0.5), (w, -0.42)], 'concrete', pace, 0.55)
        n = max(2, round(w * 2 / (2.0 if concrete else 1.9))) if level < 2 else 2
        for i in range(n):
            x = (-w + 0.9) + (2 * w - 1.8) * i / (n - 1)
            for u, v in zip(cuts, cuts[1:]):
                if concrete:
                    swept(st, level, u + 0.05, v - 0.05, [(x + 0.24, -0.45), (x + 0.24, low), (x - 0.24, low), (x - 0.24, -0.45)][::1], mat, pace * 1.4, lambda s, i: (0.74, 0.68, 0.6, 0.68)[i])
                else:
                    swept(st, level, u + 0.05, v - 0.05, [(x + 0.01, -0.45), (x + 0.01, low)][::-1], mat, pace * 1.4, 0.85)
                    swept(st, level, u + 0.05, v - 0.05, [(x - 0.01, low), (x - 0.01, -0.45)][::-1], mat, pace * 1.4, 0.85)
                    swept(st, level, u + 0.05, v - 0.05, [(x - 0.17, low), (x + 0.17, low)], mat, pace * 1.4, 0.7)
                    if level == 0:
                        for j in range(round((v - u) / 1.6) + 1):
                            s = u + 0.2 + (v - u - 0.4) * j / round((v - u) / 1.6)
                            st.part(0, s).box((0, (low - 0.45) / 2, 0), (0.26, -0.5 - low, 0.012), mat, shade=0.9, matrix=st.frame(s, x, 0))
        if level < 2:
            for u, v in zip(cuts, cuts[1:]):                             # cross beams
                m = max(2, round((v - u) / 8))
                for j in range(m + 1):
                    s = u + 0.4 + (v - u - 0.8) * j / m
                    st.part(level, s).box((0, (low - 0.3) / 2, 0), (2 * w - 2.0, -0.55 - low, 0.22 if concrete else 0.04), mat, shade=0.6, matrix=st.frame(s, 0, 0))
        for s in piers:
            M, p = st.frame(s, 0, 0), st.part(level, s)
            shade = lambda v: stain(v.x * 0.8 + v.z * 0.5, min(1, max(0, (low - 0.15 - v.y) / 4)))
            p.box((0, low - 0.72, 0), (2 * w - 1.0, 1.1, 1.3), 'concrete', shade=shade, matrix=M)
            posts = (-0.55, 0.55) if w > 4 else (0.0,)
            for x in posts:
                foot = land.at(s, x * w) - 0.6
                p.lathe([(0.62, 0), (0.62, low - 1.25 - foot)], M @ Vector((x * w, foot, 0)), (0, 1, 0), 'concrete', (16, 8, 4)[level], shade=0.84)
            if level == 0:
                for i in range(n):
                    p.box(((-w + 0.9) + (2 * w - 1.8) * i / (n - 1), low - 0.08, 0), (0.45, 0.16, 0.9), 'paint_black', matrix=M)
        for s, d in ((f0, 1), (f1, -1)):                                 # abutments
            foot = land.at(s, 0) - 0.6
            st.part(level, s).box((0, (foot + low) / 2, -d * 0.5), (2 * w - 0.2, low - foot, 1.2), 'concrete', shade=0.72, matrix=st.frame(s, 0, 0))
            st.part(level, s).box((0, (low - 0.3) / 2, -d * 0.9), (2 * w - 0.2, -low - 0.3, 0.4), 'concrete', shade=0.66, matrix=st.frame(s, 0, 0))
        if level < 2:                                                   # joints, lines on the road, pavement
            for s in cuts:
                st.part(level, s).box((0, 0.004, 0), (2 * w - 0.7, 0.012, 0.3), 'concrete', shade=0.8, matrix=st.frame(s, 0, 0))
            for x in q['lanes']:
                if x == 0:
                    swept(st, level, 0, way.length, [(x + 0.08, 0.008), (x - 0.08, 0.008)], 'paint_white', 5.0, 0.9)
                else:
                    s = 2.0
                    while s < way.length - 6:
                        swept(st, level, s, s + 5, [(x + 0.07, 0.008), (x - 0.07, 0.008)], 'paint_white', 5.0, 0.9)
                        s += 10
            if q['walk']:
                a, b = q['walk']
                swept(st, level, 0, way.length, [(b, 0.16), (a, 0.16), (a, 0.0)], 'asphalt', 5.0, lambda s, i: (1.7, 1.7, 1.2)[i])
        for t in range(0, 1):                                           # shields above the wires
            for k in ('down', 'up'):
                o = -down.nearest(*tracks[k].at(tracks[k].nearest(*down.at(q['s'])[0][::2])[0])[0][::2])[1] if k == 'up' else 0.0
                for g in (1, -1):
                    st.part(level, here).box((g * (w + 0.06), 0.9, 0), (0.03, 1.5, 3.2), 'steel_white', shade=0.82, matrix=st.frame(here + o, 0, 0))
    for level, cell in list(st.parts):
        x, _, z = way.at(min((cell + 0.5) * st.cell, way.length))[0]
        if level == 0 and down.nearest(x, z)[1] > 105:
            del st.parts[level, cell]
    report(st)
    print(f"  piers {[round(p - here, 1) for p in piers]}")
    st.save(ao=1.6)


def build():
    for q in ROADS:
        road(q)
