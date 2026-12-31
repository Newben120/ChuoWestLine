"""The cutting from Chikusa to Ozone: leaning retaining walls, fences and the road bridges above (REFERENCES L1; aerial view 2020,
photographs from the platform of Chikusa 2022-08)."""
import math

from mathutils import Matrix, Vector

from lib.sets import Set
from sets.lineside_kit import Land, fence, mossy, overbridge, railing, report, skewed, smooth, tone, tufts

START, END = 998.0, 2690.0                                              # walls
NEAR, FAR = 3.5, 5.0                                                    # foot of the wall from the middle of the track
LEAN = 0.40
FOOT = -0.95

# s, width along the track, angle, structure, railing, pavements (from, to, material), pipe, height of the girders
BRIDGES = [
    dict(s=1120.0, wide=35.4, angle=-14.1, rail='panel', deep=0.62, walks=[(-17.2, -11.6, 'paving_beige', 1), (11.8, 17.2, 'paving_beige', 1)]),
    dict(s=1099.6, wide=3.0, angle=-14.1, rail='pipe', deep=0.45),                                    # narrow one beside it, for pipes
    dict(s=1242.6, wide=7.1, angle=-22.6, rail='bars', deep=0.46, walks=[(-3.1, -1.7, 'paving_beige', 1), (1.7, 3.1, 'paving_beige', 1)], pipe=-1),
    dict(s=1370.4, wide=26.5, angle=-40.5, rail='panel', deep=0.62, walks=[(-12.8, -8.8, 'coping', 0.95), (8.8, 12.8, 'coping', 0.95)], pipe=1),
    dict(s=1473.8, wide=9.1, angle=-16.1, rail='bars', deep=0.5, kind='beam', walks=[(-4.1, -2.6, 'coping', 0.9)], pipe=-1),
    dict(s=1581.5, wide=6.9, angle=-20.0, rail='pipe', deep=0.46),
    dict(s=1671.8, wide=15.8, angle=-5.1, rail='bars', deep=0.55, walks=[(-7.5, -4.6, 'paving_red', 1), (4.6, 7.5, 'paving_red', 1)]),
    dict(s=1773.9, wide=9.0, angle=-19.1, rail='pipe', deep=0.5, kind='beam', walks=[(2.4, 4.1, 'coping', 0.9)]),
    dict(s=1871.4, wide=8.6, angle=4.1, rail='bars', deep=0.5, pipe=1, walks=[(2.2, 3.9, 'coping', 0.9)]),
    dict(s=1938.0, wide=6.7, angle=7.9, rail='pipe', deep=0.46),
    dict(s=2045.5, wide=9.0, angle=16.4, rail='bars', deep=0.5, kind='beam'),
    dict(s=2135.4, wide=8.7, angle=11.7, rail='pipe', deep=0.5, walks=[(2.3, 4.0, 'coping', 0.9)]),
    dict(s=2191.9, wide=6.6, angle=7.5, rail='bars', deep=0.46),
    dict(s=2242.5, wide=29.8, angle=5.6, rail='panel', deep=0.62, walks=[(-14.4, -10.4, 'paving_red', 1), (10.4, 14.4, 'paving_red', 1)]),
    dict(s=2219.8, wide=2.6, angle=5.6, rail='pipe', deep=0.45),
    dict(s=2406.2, wide=7.4, angle=0.4, rail='bars', deep=0.46, walks=[(1.2, 3.2, 'paving_green', 1)], pipe=-1),
]


class Walls:
    def __init__(self, st, land):
        self.st, self.land = st, land
        up, down = st.tracks['up'], st.down
        self.up = lambda s: -up.nearest(*down.at(s)[0][::2])[1]          # the other track lies to the right
        self.memo = {}

    def height(self, s, side):
        """Top of the wall: a little below the street behind it; next to the platform a bank of grass lies between."""
        k = (round(s, 1), side)
        if k not in self.memo:
            v = [self.land.at(u, 12.6 if side > 0 else self.up(u) - 10.6) for u in (s - 24, s - 16, s - 8, s, s + 8, s + 16, s + 24)]
            v = sorted(x for x in v if x == x)
            part = smooth([(1080, 0.62), (1104, 0.94)], s) if side > 0 else smooth([(1080, 0.74), (1104, 0.94)], s)
            self.memo[k] = max(-0.45, part * sum(v[2:-2]) / len(v[2:-2]) - 0.1)
        return self.memo[k]

    def _room(self, s, side):
        """How far out the wall can stand so that the ground of the page stays behind it."""
        k = (round(s / 5) * 5, side, 'room')
        if k not in self.memo:
            u, h = k[0], self.height(k[0], side)
            track = 0 if side > 0 else self.up(u)
            v = [FAR]
            for i in range(0, 16):
                o = 3.4 + 0.4 * i
                g = self.land.at(u, track + side * o)
                if g == g and g < h:
                    v.append(o - LEAN * (g + 0.06 - FOOT))
            self.memo[k] = min(v)
        return self.memo[k]

    def toe(self, s, side):
        k = (round(s, 1), side, 'toe')
        if k not in self.memo:
            low = [min(self._room(s + d + e, side) for e in (-10, -5, 0, 5, 10)) for d in (-15, -7, 0, 7, 15)]
            self.memo[k] = max(NEAR, sum(low) / 5)
        return self.memo[k] if side > 0 else self.up(s) - self.memo[k]

    def outline(self, s, side, level):
        """From far left to far right, as st.sweep wants it."""
        t, h = self.toe(s, side), self.height(s, side)
        top = t + side * LEAN * (h - FOOT)
        street = lambda o: self.land.at(s, o) + 0.05
        b1, b2 = top + side * 0.3, top + side * 2.2
        far = top + side * 6.0
        line = [(t, FOOT), (t + side * LEAN * 1.2, FOOT + 1.2) if h > 0.6 else (t + side * 0.01, FOOT + 0.01), (top, h), (top, h + 0.22), (b1, h + 0.22), (b1, h + 0.05), (b2, max(h + 0.12, street(b2))), (far, max(h - 0.4, street(far) - 0.1))]
        if level == 2:
            line = [line[0], line[3], line[6], line[7]]
        return line if side < 0 else line[::-1]


def walls(st, w):
    paint = mossy(st)
    for level, step in ((0, 2.0), (1, 5.0), (2, 8.0)):
        for side in (1, -1):
            def part(lo, hi, side=side, level=level):
                def make(s):
                    q = w.outline(s, side, level)
                    n = len(q)
                    return q[lo:hi] if side < 0 else q[n - hi:n - lo]
                return make
            kw = dict(step=step, closed=False)
            if level == 2:
                st.sweep(2, START, END, part(0, 2), 'wall_old', shade=paint, **kw)
                st.sweep(2, START, END, part(1, 4), 'grass' if side > 0 else 'asphalt', shade=1.0, **kw)
                continue
            st.sweep(level, START, END, part(0, 3), 'wall_old', shade=paint, **kw)
            st.sweep(level, START, END, part(2, 6), 'concrete', shade=0.62, **kw)
            st.sweep(level, START, END, part(5, 7), 'grass', shade=lambda v: 0.8 + 0.35 * math.sin(v.x * 0.8) * math.sin(v.z * 0.9), **kw)
            st.sweep(level, START, END, part(6, 8), 'grass' if side > 0 else 'asphalt', shade=1.0 if side > 0 else 1.2, **kw)
            # gutter for cables at the foot
            if side > 0:
                st.sweep(level, START, END, lambda s: [(w.toe(s, 1) - 0.02, -0.52), (w.toe(s, 1) - 0.42, -0.52), (w.toe(s, 1) - 0.42, -0.9)], 'concrete', shade=0.8, **kw)
            else:
                st.sweep(level, START, END, lambda s: [(w.toe(s, -1) + 0.42, -0.9), (w.toe(s, -1) + 0.42, -0.52), (w.toe(s, -1) + 0.02, -0.52)], 'concrete', shade=0.8, **kw)
    # joints, drains and weep holes
    for side in (1, -1):
        face = lambda s, h, lift=0.006: st.point(s, w.toe(s, side) + side * (LEAN * (h - FOOT) - lift), h)
        s = START + 3
        k = 0
        while s < END:
            h = w.height(s, side)
            if h > 0.8:
                for level, wide in ((0, 0.025), (1, 0.05)):
                    a, b = (s, s + wide) if side < 0 else (s + wide, s)
                    st.part(level, s).loft([[face(a, FOOT + 0.3), face(b, FOOT + 0.3)][::-1], [face(a, h), face(b, h)][::-1]], 'paint_black', shade=2.2, closed=False)
                if k % 5 == 2:                                          # channel for rain, lighter concrete
                    for level in (0, 1):
                        for u0, u1, l0, l1 in ((0.0, 0.42, 0.1, 0.1),):
                            a, b = (s + u0, s + u1) if side < 0 else (s + u1, s + u0)
                            p = st.part(level, s)
                            p.loft([[face(b, FOOT, l0), face(a, FOOT, l0)], [face(b, h, l0), face(a, h, l0)]], 'concrete', shade=0.85, closed=False)
                            for e, f in ((s + u0, 1), (s + u1, -1)):
                                pair = [[face(e, FOOT, l0), face(e, FOOT, 0)], [face(e, h, l0), face(e, h, 0)]]
                                p.loft(pair if (f * side) < 0 else [r[::-1] for r in pair], 'concrete', shade=0.7, closed=False)
                for j in range(1, 4):
                    for hh in (0.35, 2.1):
                        if hh < h - 0.6:
                            u = s + 2.5 * j
                            a, b = (u, u + 0.07) if side < 0 else (u + 0.07, u)
                            st.part(0, u).loft([[face(b, hh), face(a, hh)], [face(b, hh + 0.065), face(a, hh + 0.065)]], 'paint_black', shade=2.4, closed=False)
            s += 10.0
            k += 1


def clear(a, b):
    """Stretches of the line between the bridges, for the fences."""
    cuts = sorted((q['s'] - q['wide'] / 2, q['s'] + q['wide'] / 2, q['angle']) for q in BRIDGES)
    return cuts


def fences(st, w):
    for side in (1, -1):
        off = lambda s: w.toe(s, side) + side * LEAN * (w.height(s, side) - FOOT) + side * 0.15
        edges = []
        for q in BRIDGES:
            c = q['s'] + math.tan(math.radians(q['angle'])) * (7.0 if side > 0 else -10.5)
            edges.append((c - q['wide'] / 2 - 0.1, c + q['wide'] / 2 + 0.1))
        edges.sort()
        at = START
        for a, b in [*edges, (END, END)]:
            if a - at > 3:
                for level in (0, 1):
                    fence(st, level, lambda s: (off(s), w.height(s, side) + 0.22), at, a, high=1.25)
            at = max(at, b)


def build():
    st = Set('cutting', 660.0, 2720.0)
    land = Land(st.s0, st.s1, st.tracks)
    w = Walls(st, land)
    walls(st, w)
    fences(st, w)
    for q in BRIDGES:
        q = dict(q)
        s = q.pop('s')
        half = q['wide'] / 2
        left = min(w.toe(u, 1) for u in (s - half, s, s + half)) - 0.12
        right = max(w.toe(u, -1) for u in (s - half, s, s + half)) + 0.12
        overbridge(st, s, q.pop('wide'), q.pop('angle'), left=left, right=right, land=land, ends=(right - 3.6, left + 3.6), **q)
    tufts(st, 0, START, END, lambda s: (w.toe(s, 1) - 0.8, -0.72), each=0.7, high=0.8, seed=3)
    tufts(st, 0, START, END, lambda s: (w.toe(s, -1) + 0.75, -0.72), each=1.3, high=0.6, seed=4)
    # between the tracks: old ballast and the lids of a cable duct
    for level in (0, 1, 2):
        st.sweep(level, START - 4, 1096, lambda s: [(-1.9, -0.5), (w.up(s) + 1.9, -0.5)], 'ballast_old', shade=lambda v: 0.85 + 0.3 * math.sin(v.x * 3.1) * math.sin(v.z * 2.3), closed=False, step=3)
    for level in (0, 1):
        st.sweep(level, START - 4, 1096, lambda s: [(w.up(s) / 2 + 0.2, -0.48), (w.up(s) / 2 + 0.2, -0.36), (w.up(s) / 2 - 0.2, -0.36), (w.up(s) / 2 - 0.2, -0.48)], 'concrete', shade=0.8, closed=False, step=3)
    west(st, land, w)
    report(st)
    check(st, land, w)
    st.save(ao=1.6)


def west(st, land, w):
    """The two wide steel bridges at Chikusa: Hirokoji-dori and Nishiki-dori, which comes down to the ground on the left."""
    overbridge(st, 689.0, 32.7, -34.1, left=5.4, right=-18.2, bottom=5.6, deep=1.05, kind='steel', rail='panel', land=land, ends=(-21.5, 8.6),
               piers=(-4.8,), ramp=14, walks=[(-15.9, -11.4, 'paving_beige', 1), (11.4, 15.9, 'paving_beige', 1)], pipe=1)
    s, wide, angle, top = 805.4, 23.7, -30.4, 6.9
    k = math.tan(math.radians(angle))
    walks = [(-11.4, -7.6, 'coping', 0.95), (7.6, 11.4, 'coping', 0.95)]
    overbridge(st, s, wide, angle, left=None, right=-17.4, bottom=5.6, deep=1.3, kind='steel', rail='bars', land=land, ends=(-20.8, 5.6), piers=(5.2,), walks=walks, ground=(None, top - 0.6))
    far, low = 112.0, 0.8                                                # the deck falls evenly from the track to the street
    fall = (low - top) / (far - 5.6)
    n = 6
    for i in range(n):
        a, b = 5.6 + (far - 5.6) * i / n, 5.6 + (far - 5.6) * (i + 1) / n
        mid, long, u = (a + b) / 2, b - a, s + (a + b) / 2 * k
        h = top + fall * (a - 5.6)
        for level in (0, 1, 2):
            p = st.part(level, u)
            M = skewed(st, s, 0, 0, angle) @ Matrix(((1, 0, 0, 0), (fall, 1, 0, top - fall * 5.6), (0, 0, 1, 0), (0, 0, 0, 1)))
            p.box((mid, -0.1, 0), (long, 0.3, wide), 'concrete', shade=0.7, matrix=M)
            p.box((mid, 0.03, 0), (long, 0.06, wide - 0.72), 'asphalt', shade=1.15, matrix=M)
            for z0, z1, mat, shade in walks:
                p.box((mid, 0.09, (z0 + z1) / 2), (long, 0.18, z1 - z0), mat, shade=shade, matrix=M)
            for side in (-1, 1):
                p.box((mid, 0.1, side * (wide / 2 - 0.18)), (long, 0.42, 0.36), 'coping', shade=0.8, matrix=M)
                railing(p, M, level, a, b, side * (wide / 2 - 0.18), 0.31, 'bars')
            if h > 3.4:
                for z in (-10.2, -5.1, 0, 5.1, 10.2) if level < 2 else (-10.2, 10.2):
                    p.box((mid, -0.7, z), (long, 0.95, 0.05 if level == 0 else 0.1), 'rail_green', matrix=M)
                    if level < 2:
                        p.box((mid, -1.16, z), (long, 0.03, 0.34), 'rail_green', shade=0.9, matrix=M)
                N = skewed(st, s, 0, 0, angle)
                e = top + fall * (b - 5.6)
                for z in (-9.6, -3.2, 3.2, 9.6):
                    p.rod(N @ Vector((b, -1.2, z)), N @ Vector((b, e - 1.5, z)), 0.4, 'concrete', 10 if level == 0 else 5, shade=0.75, caps=False)
                p.box((b, e - 1.55, 0), (1.0, 0.7, wide - 1.5), 'concrete', shade=0.7, matrix=N)
            else:                                                        # a bank between walls
                p.box((mid, -2.0, 0), (long, 3.9, wide - 0.1), 'concrete', shade=lambda v: 0.72, matrix=M)


def check(st, land, w):
    """The ground of the page must stay behind the walls."""
    bad = 0
    for s in range(int(START) + 5, int(END), 9):
        for side in (1, -1):
            q = w.outline(s, side, 0)
            q = q if side < 0 else q[::-1]
            for off in (3.9, 4.4, 5, 5.5, 6, 6.5, 7, 8, 9, 10):
                o = side * off + (0 if side > 0 else w.up(s))
                g = land.at(s, o)
                y = None
                for (a, u), (b, v) in zip(q, q[1:]):
                    if abs(b - a) > 1e-6 and min(a, b) <= o <= max(a, b):
                        y = u + (v - u) * (o - a) / (b - a)
                y = -0.6 if y is None and o * side < w.toe(s, side) * side else y
                if y is not None and g > y + 0.12:
                    bad += 1
                    if bad < 25:
                        print('  ground above the wall', s, side, off, round(g, 2), round(y, 2), 'top', round(w.height(s, side), 2))
    print('  places where the ground shows:', bad)
