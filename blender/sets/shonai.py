"""庄内川橋梁: eight spans of three through plate girders, the middle one between the tracks, and the two short girders over the levee road beside it.
Spans, piers and girders are read from the aerial photograph of 2020 (notes/lineside.md 3.1); there is no photograph from the ground, so depth and details are 推定."""
import math
import random

from mathutils import Vector

from lib.sets import Set
from sets.lineside_kit import Land, rain, report, swept

PIERS = [6563, 6595.5, 6628, 6660.5, 6692.5, 6725, 6757]
ENDS = [6530.2, *PIERS, 6780.0]
ROAD = (6804.0, 6820.4)
LEVELS = (0, 1, 2)
TOP, FOOT = 1.18, -1.42                                                  # of the girders, from rail level
SIDE = 2.78                                                              # from the outer tracks to the webs


def painted(seed):
    """Old pale paint: dull toward the foot, rust running down from the edges and the heads of the stiffeners."""
    def k(v):
        d = min(1.0, max(0.0, (TOP - v.y) / (TOP - FOOT)))
        n = 0.5 + 0.5 * math.sin(v.x * 0.83 + v.z * 1.31 + seed) * math.sin(v.y * 1.7 + v.x * 0.29)
        m = random.Random(round(v.x * 3) * 131 + round(v.z * 3)).random()
        r = max(0.0, m - 0.72) * 1.5 * (0.35 + 0.65 * d)
        g = 0.93 - 0.20 * d * n - 0.05 * m
        return (g, g * (0.99 - 0.30 * r), g * (0.965 - 0.52 * r))
    return k


def girder(st, level, a, b, off, wide, sides, seed):
    """A plate girder from s = a to b at off(s); sides: where the knees stand (+1 left, -1 right), the other side has plain stiffeners."""
    a, b = a + 0.07, b - 0.07
    mid = (a + b) / 2
    p = st.part(level, mid)
    M = st.frame(mid, off(mid), 0)
    long = b - a
    k = painted(seed)
    if level == 2:
        p.box((0, (TOP + FOOT) / 2, 0), (0.3, TOP - FOOT, long), 'steel_white', shade=0.86, matrix=M)
        p.box((0, TOP, 0), (wide, 0.06, long), 'steel_white', shade=0.95, matrix=M)
        return
    n = max(2, round(long / 1.3))
    web = n if level == 0 else n // 3
    ys = [FOOT, -0.9, -0.2, 0.5, TOP] if level == 0 else [FOOT, TOP]
    for x in (1, -1):                                                    # two faces, so that stains can differ
        rings = [[M @ Vector((x * 0.012, y, -long / 2 + long * i / web)) for y in (ys if x < 0 else ys[::-1])] for i in range(web + 1)]
        p.loft(rings, 'steel_white', shade=k, closed=False)
    for y, w, t in ((TOP + 0.02, wide, 0.045), (TOP - 0.03, wide * 0.8, 0.03), (FOOT, wide, 0.05)):
        if level and t == 0.03:
            continue
        p.box((0, y, 0), (w, t, long), 'steel_white', shade=k, matrix=M)
    for i in range(n + 1):
        z = -long / 2 + 0.05 + (long - 0.1) * i / n
        for x in (1, -1):
            if x in sides and i % 2 == 0:                                # knee: a triangle that holds the girder upright on the floor beam
                foot, head = 0.58 if wide < 0.6 else 0.5, 0.1
                c = [(0, -0.7), (foot, -0.7), (foot - 0.05, -0.55), (head, TOP - 0.16), (0, TOP - 0.05)]
                for face in (1, -1):
                    q = [M @ Vector((x * u, y, z + face * 0.008)) for u, y in c]
                    p.loft([[q[0], q[1], q[2]], [q[4], q[3], q[3]]] if face * x < 0 else [[q[2], q[1], q[0]], [q[3], q[3], q[4]]], 'steel_white', shade=k, closed=False)
                if level == 0:
                    u = [M @ Vector((x * (foot - 0.05), -0.55, z + e)) for e in (-0.06, 0.06)] + [M @ Vector((x * head, TOP - 0.16, z + e)) for e in (-0.06, 0.06)]
                    p.loft([u[:2], u[2:]] if x > 0 else [u[1::-1], u[:1:-1]], 'steel_white', shade=k, closed=False)
            elif level == 0 or (i % 2 == 0 and x not in sides):
                p.box((x * 0.085, (TOP + FOOT) / 2, z), (0.15, TOP - FOOT - 0.06, 0.014), 'steel_white', shade=k, matrix=M)
    if level == 0:                                                       # splice plates with their bolts
        for z in (-long * 0.2, long * 0.2):
            for x in (1, -1):
                p.box((x * 0.02, (TOP + FOOT) / 2, z), (0.018, TOP - FOOT - 0.22, 0.34), 'steel_white', shade=0.84, matrix=M)
                for y in range(9):
                    for e in (-0.11, -0.05, 0.05, 0.11):
                        p.box((x * 0.033, FOOT + 0.25 + y * 0.262, z + e), (0.014, 0.026, 0.026), 'steel_white', shade=0.7, matrix=M)


def floor(st, level, a, b, left, right):
    """Steel floor under the ballast, on beams from girder to girder."""
    swept(st, level, a + 0.05, b - 0.05, lambda s: [(left(s) - 0.02, -0.74), (right(s) + 0.02, -0.74)], 'ballast_old', shade=0.9)
    swept(st, level, a + 0.05, b - 0.05, lambda s: [(right(s), -0.95), (left(s), -0.95)], 'steel_rusty', shade=0.75)
    if level == 2:
        return
    n = round((b - a) / 2.6)
    for i in range(n + 1):
        s = a + 0.2 + (b - a - 0.4) * i / n
        l, r = left(s), right(s)
        M = st.frame(s, (l + r) / 2, 0)
        p = st.part(level, (a + b) / 2)
        p.box((0, -1.13, 0), (l - r, 0.36, 0.02 if level == 0 else 0.1), 'steel_white', shade=0.66, matrix=M)
        if level == 0:
            p.box((0, -1.32, 0), (l - r, 0.02, 0.24), 'steel_white', shade=0.6, matrix=M)
    for o in (0.28, 0.72):                                               # stringers
        for s0, s1 in ((a + 0.1, b - 0.1),):
            swept(st, level, s0, s1, lambda s, o=o: (lambda x: [(x + 0.06, -0.95), (x + 0.06, -1.22), (x - 0.06, -1.22), (x - 0.06, -0.95)])(right(s) + (left(s) - right(s)) * o), 'steel_white', shade=0.6)


def pier(st, level, land, s, left, right, mast=True):
    """Concrete wall with round ends, a wider head, and arms that carry the masts of the overhead line."""
    p = st.part(level, s)
    l, r = left + 0.55, right - 0.55
    M = st.frame(s, (l + r) / 2, 0)
    half = (l - r) / 2
    foot = min(land.at(s, o) for o in (l, (l + r) / 2, r)) - 1.2
    top = FOOT - 0.22
    n = 8 if level == 0 else 4 if level == 1 else 2
    def ring(y, t, grow=0.0):
        arc = [math.pi * i / n - math.pi / 2 for i in range(n + 1)]
        q = [(half - t + math.cos(w) * (t + grow) + 0, math.sin(w) * (t + grow)) for w in arc]
        q += [(-x, -z) for x, z in q]
        return [M @ Vector((x, y, -z)) for x, z in q]
    stain = rain(round(s), 0.55)
    shade = lambda v: stain(v.x * 0.6 + v.z, min(1, max(0, (top - v.y) / 4)))
    steps = [top - 0.9, top - 1.6, top - 2.6, top - 4, foot] if level == 0 else [top - 0.9, foot]
    p.loft([ring(y, 0.95 + (top - y) * 0.02) for y in steps], 'concrete', shade=shade, caps=False)
    p.loft([ring(top, 1.12), ring(top - 0.7, 1.12), ring(top - 0.95, 0.96)], 'concrete', shade=shade)
    if level == 2:
        return
    low = land.at(s, (l + r) / 2)
    if low < -8:                                                         # dark and green where the water stands
        for h, g, m in ((0.7, 0.006, 'wall_old'), (0.25, 0.012, 'grass')):
            p.loft([ring(low + h, 0.95 + (top - low) * 0.02, g), ring(low - 0.3, 0.95 + (top - low) * 0.02, g)], m, shade=0.9, caps=False)
    for o in (left, (left + right) / 2, right):                          # bearings
        for d in (-0.45, 0.45):
            p.box((o - (l + r) / 2, top + 0.09, d), (0.5, 0.2, 0.42), 'rust', shade=0.9, matrix=M)
    if mast:
        for x, g in ((half, 1), (-half, -1)):
            c = [(x - g * 0.9, top - 1.5), (x + g * 1.25, top - 0.55), (x + g * 1.25, top), (x - g * 0.9, top)]
            if g < 0:
                c.reverse()
            p.loft([[M @ Vector((u, y, z)) for u, y in c] for z in (-0.5, 0.5)], 'concrete', shade=shade)


def abutment(st, level, land, s, ahead, left, right):
    """ahead: +1 when the bridge lies ahead of it."""
    p = st.part(level, s)
    l, r = left + 0.8, right - 0.8
    M = st.frame(s, (l + r) / 2, 0)
    half = (l - r) / 2
    foot = -7.0
    stain = rain(round(s), 0.5)
    shade = lambda v: stain(v.x * 0.7 + v.z, min(1, max(0, (FOOT - v.y) / 4)))
    p.box((0, (foot + FOOT - 0.2) / 2, -ahead * 0.1), (half * 2, FOOT - 0.2 - foot, 1.9), 'concrete', shade=shade, matrix=M)
    p.box((0, (FOOT - 0.3 - 0.35) / 2 - 0.4, -ahead * 0.85), (half * 2, 1.5, 0.4), 'concrete', shade=0.8, matrix=M)
    for x, g in ((half, 1), (-half, -1)):                                # wing walls keep the bank off the girders
        c = [(0.1, foot), (0.1, 0.12), (4.6, 0.12), (4.6, -2.2)]
        side = lambda u, y, e: M @ Vector((x + e, y, -ahead * u))
        rings = [[side(u, y, e) for u, y in c] for e in ((-0.3, 0.1) if ahead > 0 else (0.1, -0.3))]
        p.loft(rings, 'concrete', shade=lambda v: stain(v.x + v.z, min(1, max(0, (0.12 - v.y) / 4))))


def build():
    st = Set('shonai', 6524.0, 6826.0)
    land = Land(6500, 6850, st.tracks)
    up = lambda s: -st.tracks['up'].nearest(*st.down.at(s)[0][::2])[1]
    left, right, middle = lambda s: SIDE, lambda s: up(s) - SIDE, lambda s: up(s) / 2
    for level in LEVELS:
        for i, (a, b) in enumerate(zip(ENDS, ENDS[1:])):
            girder(st, level, a, b, left, 0.5, (-1,), i * 3)
            girder(st, level, a, b, middle, 0.62, (1, -1), i * 3 + 1)
            girder(st, level, a, b, right, 0.5, (1,), i * 3 + 2)
            floor(st, level, a, b, left, right)
        for s in PIERS:
            pier(st, level, land, s, left(s), right(s))
        for s, d in ((ENDS[0], 1), (ENDS[-1], -1)):
            abutment(st, level, land, s, d, left(s), right(s))
        # over the levee road: one deck girder bridge for each track
        for off in (lambda s: 0.0, up):
            a, b = ROAD
            m = (a + b) / 2
            p, M = st.part(level, m), st.frame(m, off(m), 0)
            long = b - a - 0.1
            k = painted(40)
            for x in (-0.9, 0.9):
                p.box((x, -1.42, 0), (0.03 if level < 2 else 0.2, 1.05, long), 'steel_white', shade=k, matrix=M)
                for y in (-0.92, -1.94):
                    p.box((x, y, 0), (0.36, 0.04, long), 'steel_white', shade=k, matrix=M)
                if level == 0:
                    for i in range(13):
                        for g in (1, -1):
                            p.box((x + g * 0.08, -1.42, -long / 2 + 0.08 + (long - 0.16) * i / 12), (0.13, 1.0, 0.014), 'steel_white', shade=k, matrix=M)
            p.box((0, -0.84, 0), (4.1, 0.12, long), 'steel_white', shade=0.72, matrix=M)
            for x in (-2.0, 2.0):                                        # upstands that hold the ballast
                p.box((x, -0.56, 0), (0.06, 0.66, long), 'steel_white', shade=k, matrix=M)
            if level < 2:
                g = 1 if off(m) == 0 else -1
                p.box((g * 2.45, -0.5, 0), (0.8, 0.04, long), 'steel_rusty', shade=0.9, matrix=M)
                for h in (0.1, 0.62):
                    p.rod(M @ Vector((g * 2.83, h, -long / 2)), M @ Vector((g * 2.83, h, long / 2)), 0.025, 'steel_white', 5)
                for i in range(10):
                    p.box((g * 2.83, 0.05, -long / 2 + 0.05 + (long - 0.1) * i / 9), (0.05, 1.14, 0.05), 'steel_white', shade=k, matrix=M)
            for s, d in ((a, 1), (b, -1)):
                q, N = st.part(level, m), st.frame(s, off(s), 0)
                stain = rain(7, 0.5)
                q.box((0, -4.7, -d * 0.55), (4.6, 5.3, 1.5), 'concrete', shade=lambda v: stain(v.x + v.z, min(1, max(0, (-2.05 - v.y) / 4))), matrix=N)
                q.box((0, -1.25, -d * 1.0), (4.6, 1.7, 0.5), 'concrete', shade=0.8, matrix=N)
    report(st)
    st.save(ao=1.6)
