"""West of Chikusa, seen from the trains and from far away: the viaduct to Tsurumai with the roads below it, the station of Tsurumai in outline, and the
Nagoya Expressway across it (aerial photograph of 2020; photographs of the platform 2023-01-21, of the east end 2017-03-04 and under the expressway 2018-09-24)."""
import math

import numpy as np
from mathutils import Vector

from lib import line
from lib.sets import Set, course
from sets.lineside_kit import Land, rain, report, swept
from sets.viaduct_kit import WALL, bank_end, deck, frames, girders, wall
from sets.viaducts import blocks

LEVELS = (0, 1, 2)
END = -1245.0
# roads below: (from, to, depth of the girders); the one at Tsurumai and the slanting one east of the expressway on steel
SPANS = [(-988, -964, 1.8), (-773, -757, 1.3), (-630, -600, 1.9), (-594, -551, 2.0), (-540, -511, 1.9), (-188, -165, 1.5), (88, 112, 1.5)]
STEEL = {-988, -188}
STATION = (-1190.0, -942.0)


def viaduct():
    a, b = END, 113.5
    st = Set('west', a, b)
    land = Land(a - 40, b + 40, st.tracks)
    up = lambda s: -st.tracks['up'].nearest(*st.down.at(s)[0][::2])[1]
    l, r = lambda s: WALL, lambda s: up(s) - WALL
    for off, out, seed in ((l, 1, 1), (r, -1, 2)):
        for u, v in ((a, STATION[0]), (STATION[1], b)):
            wall(st, LEVELS, u, v, off, out, high=0.85, seed=seed)
    deck(st, LEVELS, a, b, l, r)
    for u, v, deep in SPANS:
        girders(st, LEVELS, land, u, v, l, r, deep, steel='steel_brown' if u in STEEL else None)
    for u, v in blocks(a, b, SPANS, size=27.0):
        m = (u + v) / 2
        frames(st, LEVELS, land, u, v, [lambda s: l(s) - 1.3, lambda s: up(s) / 2, lambda s: r(s) + 1.3], bay=6.7, beam=min(-1.75, max(-2.35, land.at(m, 0) + 1.5)))
    bank_end(st, LEVELS, land, b - 0.1, -1, 9, -14)
    report(st)
    st.save(ao=1.6)


def tsurumai():
    """Two platforms at the sides, 249 m, roofs of white steel over their west half; nobody gets off here."""
    a, b = STATION
    st = Set('tsurumai', a, b)
    land = Land(a - 40, b + 40, st.tracks)
    up = lambda s: -st.tracks['up'].nearest(*st.down.at(s)[0][::2])[1]
    H, FAR = 1.1, 6.6
    for d, o in ((1, lambda s: 0.0), (-1, up)):
        x = lambda s, v, d=d, o=o: o(s) + d * v
        turn = lambda q, d=d: q if d > 0 else q[::-1]
        for level in LEVELS:
            pace = (4.0, 8.0, 20.0)[level]
            swept(st, level, a, b, lambda s: turn([(x(s, FAR), H), (x(s, 1.95), H), (x(s, 1.56), H)]), 'concrete', pace, 1.15)
            swept(st, level, a, b, lambda s: turn([(x(s, 1.56), H), (x(s, 1.56), H - 0.3), (x(s, 1.9), H - 0.3), (x(s, 1.9), -0.9)]), 'concrete', pace, 0.62)
            swept(st, level, a, b, lambda s: turn([(x(s, FAR + 0.2), H + 1.15), (x(s, FAR + 0.2), -2.2)]), 'concrete', pace, 0.9)
            swept(st, level, a, b, lambda s: turn([(x(s, FAR), H), (x(s, FAR), H + 1.15)]), 'concrete', pace, 0.95)
            swept(st, level, a, b, lambda s: turn([(x(s, FAR), H + 1.15), (x(s, FAR + 0.2), H + 1.15)][::-1]), 'concrete', pace, 0.8)
            swept(st, level, a, b, lambda s: turn([(x(s, 3.0), -1.6), (x(s, FAR + 0.2), -2.2)]), 'concrete', pace, 0.5)
            if level < 2:
                swept(st, level, a, b, lambda s: turn([(x(s, 2.75), H + 0.008), (x(s, 2.45), H + 0.008)]), 'tactile', pace, 1.0)
            # roofs: a sheet that falls to the back, on a row of posts
            for u, v, near in ((a + 0.5, -1062.0, 1.5), (-981.0, -962.0, 2.2)):
                swept(st, level, u, v, lambda s: turn([(x(s, FAR), H + 2.95), (x(s, near), H + 3.55)]), 'roof_sheet', pace, 1.0)
                swept(st, level, u, v, lambda s: turn([(x(s, near), H + 3.47), (x(s, FAR), H + 2.87)]), 'steel_white', pace, 0.85)
                swept(st, level, u, v, lambda s: turn([(x(s, near), H + 3.6), (x(s, near), H + 3.32)]), 'steel_white', pace, 0.95)
                n = round((v - u) / 6.7)
                for i in range(n + 1):
                    s = u + 0.3 + (v - u - 0.6) * i / n
                    if level == 2 and i % 2:
                        continue
                    p, M = st.part(level, s), st.frame(s, 0, 0)
                    p.box((x(s, 4.9), H + 1.5, 0), (0.2, 3.1, 0.2), 'steel_brown', matrix=M)
                    if level < 2:
                        p.rod(M @ Vector((x(s, 4.9), H + 2.95, 0)), M @ Vector((x(s, near + 0.1), H + 3.4, 0)), 0.07, 'steel_white', 5, caps=False)
    for level in LEVELS:                                                 # the ends of the platforms
        for d, o in ((1, lambda s: 0.0), (-1, up)):
            for s in (a + 0.1, b - 0.1):
                st.part(level, s).box((o(s) + d * (FAR + 1.56) / 2, (H - 1.9) / 2 - 0.02, 0), (FAR - 1.5, H + 1.9, 0.2), 'concrete', shade=0.85, matrix=st.frame(s, 0, 0))
    for level in (0, 1):                                                 # the trusses from roof to roof, over the tracks
        for i in range(14):
            s = -1154.0 + 6.7 * i
            p, M = st.part(level, s), st.frame(s, 0, 0)
            ends = [1.5, up(s) - 1.5]
            lo, hi = [], []
            n = 6
            for k in range(n + 1):
                f = k / n
                o = ends[0] + (ends[1] - ends[0]) * f
                lift = 1.0 * 4 * f * (1 - f)
                lo.append(M @ Vector((o, H + 3.5 + lift, 0)))
                hi.append(M @ Vector((o, H + 4.0 + lift, 0)))
            for q in (lo, hi):
                for e, f in zip(q, q[1:]):
                    p.rod(e, f, 0.045, 'steel_white', 5 if level == 0 else 3, caps=False)
            for k in range(n):
                p.rod(lo[k], hi[k + 1] if k % 2 else hi[k], 0.03, 'steel_white', 4 if level == 0 else 3, caps=False)
    for level in (0, 1):
        for d, o in ((1, lambda s: 0.0), (-1, up)):                      # lamps and name boards
            for s in range(-1050, -945, 17):
                p, M = st.part(level, s), st.frame(s, o(s) + d * 5.6, H)
                p.box((0, 1.9, 0), (0.1, 3.8, 0.1), 'steel_brown', matrix=M)
                p.box((-d * 0.35, 3.75, 0), (0.8, 0.1, 0.16), 'steel_brown', matrix=M)
                if s % 2 == 0:
                    p.box((-d * 0.1, 1.5, 2.2), (0.08, 0.55, 1.3), 'panel_white', matrix=M)
    report(st)
    st.save(ao=1.4)


def road(down, points, here, clear, deep):
    """A road above the line as a track of its own: even steps along a smooth curve, highest over the railway."""
    P = np.array([down.beside(s, o)[::2] for s, o in points])
    far = [0.0, *np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, far[-1], 1.0)
    x, z = (np.interp(t, far, P[:, i]) for i in (0, 1))
    k = np.hanning(61)
    k /= k.sum()
    soft = lambda v: np.convolve(np.pad(v, 30, mode='reflect', reflect_type='odd'), k, mode='valid')
    x, z = soft(x)[::5], soft(z)[::5]
    q = down.at(here)[0]
    n = int(np.argmin((x - q[0]) ** 2 + (z - q[2]) ** 2))
    y = np.full(len(x), q[1] + clear + deep + 0.25) - 0.000006 * ((np.arange(len(x)) - n) * 5.0) ** 2
    length = float(np.linalg.norm(np.diff(np.stack([x, z], 1), axis=0), axis=1).sum())
    return line.Track({'id': 'down', 'length': length, 'kind': 'road', 'bridges': [], 'x': list(x), 'y': list(y), 'z': list(z)}), n * length / (len(x) - 1)


def expressway(name, here, half, xs, clear=6.3, deep=2.3):
    """A deck on green plate girders; round white piers under a green head."""
    down = line.load()['down']
    way, mid = road(down, course(name), here, clear, deep)
    st = Set(name, 0, way.length, {'down': way})
    near = Land(-760, -430, {'down': down})
    low = -deep - 0.25

    def ground(s, off):
        x, y, z = way.beside(s, off)
        g = near.world(x, z)
        return (g if g == g else 7.6) - y
    piers = [mid - 26.0, mid + 26.0]
    while piers[0] > 45:
        piers.insert(0, piers[0] - 40.0)
    while piers[-1] < way.length - 45:
        piers.append(piers[-1] + 40.0)
    ends = [0.0, *piers, way.length]
    G = 'bridge_green'
    for level in LEVELS:
        pace = (4.0, 8.0, 20.0)[level]
        L = way.length
        swept(st, level, 0, L, [(half, 0.0), (-half, 0.0)], 'asphalt', pace, 1.15)
        swept(st, level, 0, L, [(-half, -0.28), (-half + 1.3, -0.45), (half - 1.3, -0.45), (half, -0.28)], 'concrete', pace, lambda s, i: (0.62, 0.45, 0.45, 0.62)[i])
        for d in (1, -1):
            turn = lambda q: q if d > 0 else q[::-1]
            e = d * half
            stain = rain(4 + d, 0.66)
            swept(st, level, 0, L, turn([(e, 1.0), (e, 0.0)]), 'concrete', pace, 0.85)
            swept(st, level, 0, L, turn([(e + d * 0.24, -0.34), (e + d * 0.24, 0.3), (e + d * 0.24, 1.0)]), 'concrete', pace, lambda s, i: stain(s, ((1, 0.5, 0) if d > 0 else (0, 0.5, 1))[i]))
            swept(st, level, 0, L, turn([(e + d * 0.24, 1.0), (e, 1.0)]), 'concrete', pace, 0.8)
            for q, k in ((turn([(e + d * 0.1, 2.9), (e + d * 0.1, 1.0)]), 1.0), (turn([(e + d * 0.16, 1.0), (e + d * 0.16, 2.9)]), 0.92)):
                swept(st, level, 0, L, q, 'panel_grey', pace, k)
        if half > 6:                                                     # the barrier in the middle
            swept(st, level, 0, L, [(0.3, 0.0), (0.12, 0.9), (-0.12, 0.9), (-0.3, 0.0)][::-1], 'concrete', pace, 0.95)
        for x in xs if level < 2 else (xs[0], xs[-1]):
            for u, v in zip(ends, ends[1:]):
                for q, k in (([(x + 0.01, low), (x + 0.01, -0.44)], 0.95), ([(x - 0.01, -0.44), (x - 0.01, low)], 0.95), ([(x - 0.26, low), (x + 0.26, low)], 0.7), ([(x + 0.26, low + 0.035), (x - 0.26, low + 0.035)], 1.05)):
                    swept(st, level, u + 0.06, v - 0.06, q, G, pace * 1.3, k)
                if level == 0 and abs(x) > half - 2:
                    n = round((v - u) / 2.0)
                    for j in range(n + 1):
                        s = u + 0.15 + (v - u - 0.3) * j / n
                        st.part(level, s).box((math.copysign(0.09, x), (low - 0.44) / 2, 0), (0.15, -0.5 - low, 0.014), G, shade=0.9, matrix=st.frame(s, x, 0))
        for s in piers:
            legs = (0.0,) if half < 6 else (half * 0.52, -half * 0.52)
            p, M, head = st.part(level, s), st.frame(s, 0, 0), low - 0.2
            hw = half - 1.0
            p.loft([[M @ Vector((x, y, z)) for x, y in [(-hw, head), (-hw, head - 1.0), (-hw + 1.2, head - 1.7), (hw - 1.2, head - 1.7), (hw, head - 1.0), (hw, head)]] for z in (-0.9, 0.9)], G, shade=0.95)
            for x in legs:
                p.box((x, (head - 1.7 + ground(s, x) - 0.6) / 2, 0), (1.9, head - 1.7 - ground(s, x) + 0.6, 1.9), 'steel_white', shade=lambda v: 0.9 - 0.06 * max(0, math.sin(v.y * 0.8 + s)), matrix=M)
    for level, cell in list(st.parts):                                   # seen from the trains only, so the near levels end early
        if abs((cell + 0.5) * st.cell - mid) > (80, 300, 1e9)[level]:
            del st.parts[level, cell]
    report(st)
    st.save(ao=1.6)


def build():
    viaduct()
    tsurumai()
    expressway('wakamiya', -572, 10.2, (8.8, 4.4, 0.0, -4.4, -8.8))
    expressway('wakamiya_ramp', -589, 3.9, (2.6, -2.6))
