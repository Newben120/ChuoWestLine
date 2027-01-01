"""What the stations are made of. A station module gives the places, this module the things.

    S = Station('kasugai', '春日井', 11130, 11440)
    P = S.platform('1')                       edges come from data/section.json
    S.floor(P, 'east', ...); S.canopy(...); S.name_hang(...) ...
    S.save()

Places are (s, off): metres along the down track, metres to the left of it. Heights are above rail level; H is the platform.
"""
import json
import math
import os

from mathutils import Matrix, Vector

from lib.atlas import Atlas
from lib.kit import ROOT
from lib.sets import Set

from . import _station_art as art
from ._station_east import UP, flat, ibeam, ribs, slab, tone

SECTION = json.load(open(os.path.join(ROOT, 'data', 'section.json')))
H = SECTION['platformHeight']['value']
EDGE = 1.56
LAYOUT = {'east': 0, 'chikusa': 1, 'ozone': 2, 'shin': 3, 'kachigawa': 4}
FLOOR, END, BLOCKS, CONCRETE, DOTS, BARS, TREAD, TILES, SLATES, SLATES_BELOW = range(10)         # kinds of the drawn surfaces, see src/line/floor.js
LEVELS = (0, 1, 2)
DOORS = (3.7, 10.0, 16.3)                                               # middle of the doors behind the nose or the front end of a car


class Platform:
    def __init__(self, station, spec):
        self.S, self.spec, self.kind = station, spec, spec['kind']
        self.body, self.use = spec['body'], spec['use']
        self.tracks = spec['tracks']
        self.serves = spec['serves']

    def _beside(self, track, side, off, s):
        """Offset from the down track of a point beside another one."""
        st = self.S.st
        if track == 'down':
            return side * off
        x, _, z = st.down.at(s)[0]
        t = st.tracks[track]
        q, _ = t.nearest(x, z)
        (a, _, b), (tx, tz) = t.at(q)
        (_, _, _), (ux, uz) = st.down.at(s)
        turn = 1 if tx * ux + tz * uz > 0 else -1
        px, pz = a + tz * turn * side * off, b - tx * turn * side * off
        return (px - x) * uz - (pz - z) * ux

    def edges(self, s):
        """(off of the left edge, off of the right edge) seen toward Nakatsugawa; left is the larger."""
        p = self.spec
        if self.kind == 'island':
            return self._beside(p['tracks'][0], -1, EDGE, s), self._beside(p['tracks'][1], 1, EDGE, s)
        w = p.get('width', 6)
        if p.get('widths'):
            q = p['widths']
            for (a, u), (b, v) in zip(q, q[1:]):
                if s <= b:
                    w = u + (v - u) * min(1, max(0, (s - a) / ((b - a) or 1)))
                    break
            else:
                w = q[-1][1]
        if p['side'] == 'R':
            return self._beside(p['tracks'][0], -1, EDGE, s), self._beside(p['tracks'][0], -1, EDGE + w, s)
        return self._beside(p['tracks'][0], 1, EDGE + w, s), self._beside(p['tracks'][0], 1, EDGE, s)

    def rail(self, s):
        """Height of the platform's own track above the down track."""
        st = self.S.st
        x, y, z = st.down.at(s)[0]
        t = st.tracks[self.tracks[0]]
        return t.at(t.nearest(x, z)[0])[0][1] - y

    def top(self, s):
        return H + self.rail(s)

    def open(self):
        """(left side has a track, right side has one)"""
        return self.kind == 'island' or self.spec['side'] == 'R', self.kind == 'island' or self.spec['side'] == 'L'

    def mid(self, s, f=0.5):
        a, b = self.edges(s)
        return a + (b - a) * f


class Station:
    def __init__(self, name, title, s0, s1, numbers, runs=True):
        """numbers: track number -> track; runs: the lower row of the boards is a running text (else the train after the next)."""
        self.numbers, self.runs = numbers, runs
        self.h = H                                                       # top of the platform one works on, above the down rail
        self.holes = []                                                  # openings in the ground
        self.st = Set(name, s0, s1)
        self.atlas = Atlas(2048)
        self.title = title
        self.spec = next(q for q in SECTION['stations'] if q['name'] == title)
        self.live = []                                                    # boards and clocks the page fills in
        self.blocks = []                                                  # what the visitor walks round: [s0, s1, off0, off1]
        art.notices(self.atlas)
        art.leaflets(self.atlas)
        art.clock(self.atlas)

    def platform(self, name):
        return Platform(self, next(p for p in self.spec['platforms'] if p['id'] == name))

    def block(self, s0, s1, off0, off1):
        self.blocks.append([round(v, 2) for v in (min(s0, s1), max(s0, s1), min(off0, off1), max(off0, off1))])

    def save(self, ao=1.6):
        self.atlas.pack()
        self.queue()
        self.st.save(self.atlas, ao=ao)
        path = os.path.join(ROOT, 'build', 'sets', f'{self.st.name}.json')
        info = json.load(open(path))
        info.update(blocks=self.blocks, live=self.live, station=self.title, numbers=self.numbers, runs=self.runs, holes=self.holes)
        json.dump(info, open(path, 'w'))

    # pictures are placed on the sheet last, so whatever needs their places waits
    def later(self, fn):
        self.__dict__.setdefault('waiting', []).append(fn)

    def queue(self):
        for fn in self.__dict__.get('waiting', []):
            fn()

    def picture(self, p, M, key, w, h, x=0.0, y=0.0, z=0.0, face=-1, mat='picture', shade=None, tilt=0.0):
        """Picture in the plane z of M; face -1: read by somebody who looks ahead (+z), 1: by somebody who looks back."""
        f = face
        q = [M @ Vector((x - f * w / 2, y - h / 2, z)), M @ Vector((x + f * w / 2, y - h / 2, z)), M @ Vector((x + f * w / 2, y + h / 2, z)), M @ Vector((x - f * w / 2, y + h / 2, z))]
        p.sheet(q, mat, self.atlas.rects[key], shade)

    # ------------------------------------------------------------ surfaces drawn by the page

    def strip(self, level, a, b, line_a, line_b, kind, layout=0, tone_=0.5, cover=0.0, step=4.0):
        """Surface between two lines; line(s) gives (off, up, d): d is the first number of the drawing (metres from the edge, or height)."""
        st = self.st
        pace = step * (1, 1.5, 4)[level]
        cuts = sorted({a, b, *(c for c in st._borders('down') if a + 0.3 < c < b - 0.3)})
        for u, v in zip(cuts, cuts[1:]):
            p = st.part(level, (u + v) / 2)
            n = max(1, round((v - u) / pace))
            rows = []
            for i in range(n + 1):
                s = u + (v - u) * i / n
                rows.append([(st.point(s, q[0], q[1]), (q[2], s - st.s0)) for q in (line_a(s), line_b(s))])
            for r0, r1 in zip(rows, rows[1:]):
                p.drawn([r0[1], r0[0], r1[0], r1[1]], (kind / 10, layout / 10, tone_, cover))

    def floor(self, P, layout, tone_=0.5, roofs=(), wall=BLOCKS, use=None, low=-0.75, inner=True, holes=()):
        """Top of a platform with its edges and the walls below. roofs: ranges under a roof; use: range with the yellow blocks; holes: (s0, s1, off0, off1) for stairs down."""
        a, b = P.body
        u0, u1 = use or P.use
        k = LAYOUT[layout]
        sides = P.open()
        cuts = sorted({a, b, u0, u1, *(q for r in roofs for q in r if a < q < b), *(q for h in holes for q in h[:2])})
        for level in LEVELS:
            for v0, v1 in zip(cuts, cuts[1:]):
                m = (v0 + v1) / 2
                cover = 1.0 if any(r[0] - 0.1 <= m <= r[1] + 0.1 for r in roofs) else 0.0
                kind = FLOOR if u0 <= m <= u1 else END
                hole = next((h for h in holes if h[0] <= m <= h[1]), None)
                W = 1.5
                inn = [W if q else 0.0 for q in sides]
                top = P.top
                L = lambda s: P.edges(s)[0]
                R = lambda s: P.edges(s)[1]
                if sides[0]:
                    self.strip(level, v0, v1, lambda s: (L(s) - W, top(s), W), lambda s: (L(s), top(s), 0.0), kind, k, tone_, cover)
                if sides[1]:
                    self.strip(level, v0, v1, lambda s: (R(s), top(s), 0.0), lambda s: (R(s) + W, top(s), W), kind, k, tone_, cover)
                mid = lambda s, o: 5.0 + (L(s) - o)                        # inside: 5 + metres from the left edge
                r_, l_ = (lambda s: R(s) + inn[1]), (lambda s: L(s) - inn[0])
                pieces = [(hole[3], None), (None, hole[2])] if hole else [(None, None)]
                for lo, hi in pieces:
                    A = (lambda s, lo=lo: r_(s) if lo is None else lo)
                    B = (lambda s, hi=hi: l_(s) if hi is None else hi)
                    self.strip(level, v0, v1, lambda s: (A(s), top(s), mid(s, A(s))), lambda s: (B(s), top(s), mid(s, B(s))), kind, k, tone_, cover)
        for side, on in ((0, sides[0]), (1, sides[1])):
            g = 1 if side == 0 else -1                                    # outward
            E = lambda s, i=side: P.edges(s)[i]
            deep, back = (0.16, 0.10) if on else (0.0, 0.0)
            for level in LEVELS:
                line = lambda o, h, d: (lambda s: (E(s) + g * o, P.top(s) + h, d))
                order = (lambda x, y: (y, x)) if g > 0 else (lambda x, y: (x, y))
                if on:
                    self.strip(level, a, b, *order(line(0, -deep, deep), line(0, 0, 0)), CONCRETE, k, 0.62)
                    if level < 2:
                        self.strip(level, a, b, *order(line(-back, -deep, 0.3), line(0, -deep, 0.2)), CONCRETE, k, 0.25)
                self.strip(level, a, b, *order(line(-back, low - H, H - low), line(-back, -deep, deep)), wall, k, 0.5)
        for s, d in ((a, -1), (b, 1)):                                     # the ends
            q0, q1 = P.edges(s)
            for level in LEVELS:
                p = self.st.part(level, s - d * 0.01)
                c = [((q, h), (P.top(s) - h, q)) for q, h in ((q0 if d < 0 else q1, low), (q1 if d < 0 else q0, low), (q1 if d < 0 else q0, P.top(s)), (q0 if d < 0 else q1, P.top(s)))]
                p.drawn([(self.st.point(s, *xy), uv) for xy, uv in c], (CONCRETE / 10, k / 10, 0.5, 0))

    def blocks_across(self, P, s, inner=1.24):
        """The row of yellow blocks across the platform where its use ends."""
        a, b = P.edges(s)
        st = self.st
        for level in (0, 1):
            y = P.top(s) + 0.006
            q = [st.point(s - 0.15, b + inner, y), st.point(s - 0.15, a - inner, y), st.point(s + 0.15, a - inner, y), st.point(s + 0.15, b + inner, y)]
            w = a - b - 2 * inner
            st.part(level, s).drawn([(q[3], (0.3, 0)), (q[2], (0.3, w)), (q[1], (0, w)), (q[0], (0, 0))], (DOTS / 10, 0, 0.5, 0))

    def guide(self, points, top, kind=BARS):
        """Row of guiding blocks along (s, off) points."""
        for (s0, o0), (s1, o1) in zip(points, points[1:]):
            for level in (0, 1):
                a, b = self.st.point(s0, o0, top + 0.006), self.st.point(s1, o1, top + 0.006)
                d = (b - a).normalized() * 0.15
                n = UP.cross(d).normalized() * 0.15
                a, b, long = a - d, b + d, (b - a).length + 0.3
                self.st.part(level, (s0 + s1) / 2).drawn([(a - n, (0, 0)), (b - n, (0, long)), (b + n, (0.3, long)), (a + n, (0.3, 0))], (kind / 10, 0, 0.5, 0))

    def doors(self, P, side, front, way, lines=2.0, start=1.55, cars=10, bent=0.0, places=None):
        """For every door of a train of ten cars: a numbered disc on the edge slab and two white lines behind the blocks. front: place (s) of the nose; way: 1 when the
        train looks toward Nakatsugawa. side 0: left edge. bent: the inner half of the lines turns aside by so many metres."""
        if 'd1' not in self.atlas.items:
            art.door_numbers(self.atlas)
        g = -1 if side == 0 else 1
        spots = places or [(3 * c + d + 1, front - way * (20 * c + DOORS[d])) for c in range(cars) for d in range(3)]
        spots = [(n, s) for n, s in spots if P.use[0] + 0.6 < s < P.use[1] - 0.6]
        self.live.append({'kind': 'doors', 'platform': P.spec['id'], 'side': side, 'places': [round(s, 2) for _, s in spots]})

        def go():
            for n, s in spots:
                p = self.st.part(0, s)
                M = self.st.frame(s, P.edges(s)[side], P.top(s) + 0.005)
                x, r = g * 0.66, 0.10
                # read by somebody who stands on the platform and looks at the track
                p.sheet([M @ Vector(q) for q in ((x + g * r, 0, g * r), (x + g * r, 0, -g * r), (x - g * r, 0, -g * r), (x - g * r, 0, g * r))], 'picture_cut', self.atlas.rects[f'd{n}'])
                if any(b[0] - 0.7 < s < b[1] + 0.7 and b[2] < P.edges(s)[side] + g * (start + 1) < b[3] for b in self.blocks):
                    continue
                for z in (-0.65, 0.65):
                    a, b = g * start, g * (start + lines / (2 if bent else 1))
                    c = lambda u, v, dz=0: [M @ Vector(q) for q in ((u, 0, z - 0.025), (v, 0, z + dz - 0.025), (v, 0, z + dz + 0.025), (u, 0, z + 0.025))][::(1 if v < u else -1)]
                    flat(p, c(a, b), 'line_white', 0.9 + 0.1 * tone(n, z))
                    if bent:
                        flat(p, c(b, g * (start + lines), bent), 'line_white')
        self.later(go)

    # ------------------------------------------------------------ roofs

    def canopy(self, spans, profile, cover='folded', mat='roof_sheet', under='steel_beige', steel='steel_beige', columns=(), fascia=0.18, beam=(0.22, 0.12), foot='base', column=0.26, purlins=3, light=(), pipe=0.5, thick=0.04, tie=None, arms=True, tops=None, half=False):
        """spans: [(s0, s1), ...] with one profile each or one for all; profile: [(off, up), ...] from left to right, the under side of the sheets.
        columns: [(s, off), ...]. cover: 'folded' (waves across the platform), 'slate' (small waves), 'flat'. light: offs of rows of lamps. tops: ranges that let light through."""
        st = self.st
        prof = profile if callable(profile) else (lambda s: profile)
        for s0, s1 in spans:
            for level in LEVELS:
                pace = 8.0 if level < 2 else 25.0
                cuts = sorted({s0, s1, *(c for c in st._borders('down') if s0 + 0.6 < c < s1 - 0.6)})
                for u, v in zip(cuts, cuts[1:]):
                    n = max(1, round((v - u) / pace))
                    for i in range(n):
                        a, b = u + (v - u) * i / n, u + (v - u) * (i + 1) / n
                        p = st.part(level, (a + b) / 2)
                        A, B = prof(a + 0.001), prof(b - 0.001)
                        clear = tops and any(t0 <= (a + b) / 2 <= t1 for t0, t1 in tops)
                        for (oa, ha), (ob, hb), (oc, hc), (od, hd) in zip(A, A[1:], B, B[1:]):
                            if oa > ob:                                      # the sheets look up when one goes from the right to the left
                                oa, ha, ob, hb, oc, hc, od, hd = ob, hb, oa, ha, od, hd, oc, hc
                            q0, q1 = st.point(a, oa, ha + thick), st.point(b, oc, hc + thick)      # outer line, along the track
                            lift = st.point(a, ob, hb + thick) - q0
                            pitch, depth = {'folded': (0.5, 0.15), 'slate': (0, 0), 'flat': (0.45, 0.025)}[cover]
                            top_mat, low_mat = ('membrane', 'membrane') if clear else (mat, under)
                            if clear and cover == 'slate':
                                flat(p, [q0, q1, st.point(b, od, hd + thick), st.point(a, ob, hb + thick)], 'membrane')
                                flat(p, [q0 - UP * 0.02, st.point(a, ob, hb + thick - 0.02), st.point(b, od, hd + thick - 0.02), q1 - UP * 0.02], 'membrane')
                            elif cover == 'slate':                           # the waves are drawn (src/line/floor.js)
                                c, d_ = st.point(b, od, hd + thick), st.point(a, ob, hb + thick)
                                w, x0, x1 = lift.length, a - s0, b - s0
                                p.drawn([(q0, (x0, 0)), (q1, (x1, 0)), (c, (x1, w)), (d_, (x0, w))], (SLATES / 10, 0, 0.5, 0))
                                g = UP * 0.02
                                p.drawn([(q0 - g, (x0, 0)), (d_ - g, (x0, w)), (c - g, (x1, w)), (q1 - g, (x1, 0))], (SLATES_BELOW / 10, 0, 0.5, 0))
                            elif level == 0 or (level == 1 and cover == 'folded'):
                                ribs(p, q0, q1, lift, top_mat, pitch if level == 0 else 1.0, depth, wide=0.28, slope=0.14, both=low_mat, lift_b=st.point(b, od, hd + thick) - q1)
                            else:
                                flat(p, [q0, q1, st.point(b, od, hd + thick), st.point(a, ob, hb + thick)], top_mat)
                                flat(p, [q0 - UP * 0.02, st.point(a, ob, hb + thick - 0.02), st.point(b, od, hd + thick - 0.02), q1 - UP * 0.02], low_mat, 0.8)
            for level in LEVELS:                                           # edge boards and what runs along
                if fascia:
                    for k in (0, -1):
                        g = 0.03 if k == 0 else -0.03
                        st.sweep(level, s0, s1, lambda s, k=k, g=g: (lambda q: [(q[0] + g, q[1] - 0.05), (q[0] - g * 0, q[1] - 0.05), (q[0] - g * 0, q[1] + fascia), (q[0] + g, q[1] + fascia)])(prof(min(max(s, s0 + 0.001), s1 - 0.001))[k]), steel, 8.0)
                if level < 2:
                    A = prof((s0 + s1) / 2)
                    for (oa, ha), (ob, hb) in zip(A, A[1:]):
                        for j in range(purlins):
                            f = (j + 0.5) / purlins
                            st.sweep(level, s0, s1, lambda s, f=f, k=A.index((oa, ha)): (lambda q, r: (lambda o, h: [(o - 0.03, h - 0.09), (o + 0.03, h - 0.09), (o + 0.03, h), (o - 0.03, h)])(q[0] + (r[0] - q[0]) * f, q[1] + (r[1] - q[1]) * f))(*prof(min(max(s, s0 + 0.001), s1 - 0.001))[k:k + 2]), steel, 8.0)
        inside = lambda s: any(a - 0.2 <= s <= b + 0.2 for a, b in spans)
        for n, (s, off) in enumerate(columns):
            self.column(s, off, prof, steel, column, beam, foot, pipe and n % 2 == 0, arms and inside(s), tie)
        if half:                                                           # beams between the columns as well
            at = sorted({s for s, _ in columns})
            for a, b in zip(at, at[1:]):
                s = (a + b) / 2
                if b - a < 14 and inside(s):
                    for level in (0, 1):
                        q, d, p = prof(s), st.frame(s, 0, 0), st.part(level, s)
                        for (oa, ha), (ob, hb) in zip(q, q[1:]):
                            ibeam(p, d @ Vector((oa, ha - beam[0] / 2 - 0.09, 0)), d @ Vector((ob, hb - beam[0] / 2 - 0.09, 0)), beam[0], beam[1], steel, plain=level > 0)
        for off in light:
            for s0, s1 in spans:
                n = max(1, round((s1 - s0) / 2.5))
                for i in range(n):
                    s = s0 + (s1 - s0) * (i + 0.5) / n
                    h = self.under(prof(s), off) - 0.20
                    p = st.part(0, s)
                    M = st.frame(s, off, h)
                    p.box((0, 0.03, 0), (0.09, 0.05, 1.3), 'steel_white', matrix=M)
                    p.rod(M @ Vector((0, -0.012, -0.6)), M @ Vector((0, -0.012, 0.6)), 0.016, 'glow_white', 8, shade=0.62)
                    p.rod(M @ Vector((0, 0.05, 0)), M @ Vector((0, 0.2, 0)), 0.012, steel, 5)
                for level in (1,):
                    st.sweep(level, s0, s1, lambda s, off=off: (lambda h: [(off - 0.04, h - 0.03), (off + 0.04, h - 0.03), (off + 0.04, h + 0.03), (off - 0.04, h + 0.03)])(self.under(prof(s), off) - 0.18), 'steel_white', 12.0)

    @staticmethod
    def under(q, off):
        """Height of a profile at an offset."""
        for (a, h), (b, k) in zip(q, q[1:]):
            if min(a, b) - 1e-6 <= off <= max(a, b) + 1e-6:
                return h + (k - h) * ((off - a) / ((b - a) or 1))
        return q[0][1] if abs(off - q[0][0]) < abs(off - q[-1][0]) else q[-1][1]

    def column(self, s, off, prof, steel, size, beam, foot, pipe, arms, tie=None):
        st = self.st
        q = prof(s)
        top = self.under(q, off)
        for level in LEVELS:
            p = st.part(level, s)
            M = st.frame(s, off, 0)
            low = self.h if foot != 'none' else -0.2
            if size > 0:
                ibeam(p, M @ Vector((0, low, 0)), M @ Vector((0, top - 0.05, 0)), size, size * 0.96, steel, M.to_3x3() @ Vector((1, 0, 0)), 0.014, 0.018, plain=level > 0)
            else:
                p.rod(M @ Vector((0, low, 0)), M @ Vector((0, top - 0.05, 0)), -size, steel, (24, 10, 5)[level])
            if arms and level < 2:
                for (oa, ha), (ob, hb) in zip(q, q[1:]):
                    d = st.frame(s, 0, 0)
                    ibeam(p, d @ Vector((oa, ha - beam[0] / 2 - 0.09, 0)), d @ Vector((ob, hb - beam[0] / 2 - 0.09, 0)), beam[0], beam[1], steel, plain=level > 0)
            if level == 0:
                w = abs(size) * (1.9 if size > 0 else 2.6)
                if foot == 'base':
                    p.box((0, self.h + 0.03, 0), (w, 0.07, w), 'concrete', bevel=0.012, matrix=M)
                elif foot == 'mortar':
                    p.box((0, self.h + 0.004, 0), (0.9, 0.012, 0.9), 'coping', matrix=M)
                if tie:                                                    # braces from the column to the beam
                    for g in (-1, 1):
                        a, b = M @ Vector((0, top - tie, 0)), M @ Vector((g * tie, self.under(q, off + g * tie) - beam[0] - 0.09, 0))
                        ibeam(p, a, b, 0.12, 0.1, steel)
                if pipe:
                    r, x = 0.055, abs(size) / 2 + 0.07
                    p.rod(M @ Vector((0, self.h, x)), M @ Vector((0, top - 0.12, x)), r, 'stainless', 12)
                    for h in (0.5, 1.7):
                        p.lathe([(r, -0.02), (r + 0.008, -0.02), (r + 0.008, 0.02), (r, 0.02)], M @ Vector((0, self.h + h, x)), UP, 'galvanized', 12)
        self.block(s - 0.25, s + 0.25, off - 0.25, off + 0.25)

    def band(self, s, off, size=0.27, button=False):
        """Yellow band on a column, with the emergency button."""
        for level in (0, 1):
            p = self.st.part(level, s)
            M = self.st.frame(s, off, self.h)
            p.box((0, 1.38, 0), (size + 0.012, 0.42, size + 0.012), 'plate_yellow', matrix=M)
            if button:
                for g in (-1, 1):
                    p.box((g * (size / 2 + 0.05), 1.38, 0), (0.09, 0.20, 0.15), 'plastic_red' if level else 'paint_white', matrix=M, bevel=0.01 if level == 0 else 0)
                    if level == 0:
                        p.lathe([(0, 0.03), (0.035, 0.026), (0.04, 0)], M @ Vector((g * (size / 2 + 0.095), 1.38, 0)), M.to_3x3() @ Vector((g, 0, 0)), 'plastic_red', 16)

    def lamp(self, s, off, up, hang=0.42):
        """Straight tube lamp along the track."""
        st = self.st
        p, M = st.part(0, s), st.frame(s, off, up)
        p.box((0, 0.03, 0), (0.08, 0.05, 1.27), 'steel_white', matrix=M)
        p.rod(M @ Vector((0, -0.014, -0.6)), M @ Vector((0, -0.014, 0.6)), 0.016, 'glow_white', 8, shade=0.62)
        for z in (-0.35, 0.35):
            p.rod(M @ Vector((0, 0.05, z)), M @ Vector((0, hang, z)), 0.008, 'galvanized', 5)
        st.part(1, s).box((0, 0, 0), (0.07, 0.07, 1.27), 'glow_white', matrix=M, shade=0.6)

    def number(self, s, off, up, n, turn=0.0):
        """Track number in a white box."""
        self.hung(s, off, up, 0.42, 0.42, 0.13, f'plate{n}', f'plate{n}', frame='paint_black', rods=0.35, turn=turn)

    def sos(self, s, off, up):
        self.hung(s, off, up, 0.56, 0.33, 0.02, 'sos', 'sos', frame='plate_white', rods=0.5, rim=0.005)

    # ------------------------------------------------------------ boards

    def hung(self, s, off, up, w, h, deep, front, back=None, frame='steel_brown', rods=0.6, turn=0.0, rim=0.02):
        """Box with pictures that hangs from the roof, across the track (turn=0) or along it (turn=90). up: middle of the box."""
        st = self.st
        for level in LEVELS:
            p = st.part(level, s)
            M = st.frame(s, off, up, turn=turn)
            p.box((0, 0, 0), (w + 2 * rim, h + 2 * rim, deep), frame, matrix=M, bevel=0.008 if level == 0 else 0)
            if level < 2:
                for x in (-w * 0.38, w * 0.38):
                    p.rod(M @ Vector((x, h / 2, 0)), M @ Vector((x, h / 2 + rods, 0)), 0.014, frame, 8 if level == 0 else 3)
        def go():
            for level in (0, 1):
                p = st.part(level, s)
                M = st.frame(s, off, up, turn=turn)
                if front:
                    self.picture(p, M, front, w, h, z=-deep / 2 - 0.004, face=-1)
                if back:
                    self.picture(p, M, back, w, h, z=deep / 2 + 0.004, face=1)
        self.later(go)

    def board(self, s, off, up, numbers, w=2.4, turn=0.0, faces=(-1, 1), clock=True, both=None, frame='steel_brown', rods=0.5):
        """Departure board across the platform. numbers: track numbers as read by somebody who looks ahead (toward Nakatsugawa), from left to right;
        two numbers have a clock between them. The page writes the trains on it (self.live)."""
        n = len(numbers)
        k = 0.78 / 190
        width = w * n + (0.62 * 0.78 if n > 1 and clock else 0)
        pix = round(width / k)
        for face in faces:
            q = numbers if face == -1 else numbers[::-1]
            key = 'board' + ''.join(q)
            if key not in self.atlas.items:
                art.train_board(self.atlas, key, [(t, [], None) for t in q], w=round(pix * 0.6), h=round(190 * 0.6), clock=n > 1 and clock, brown=(58, 42, 36))
        self.hung(s, off, up, width, 0.78, 0.26, 'board' + ''.join(numbers) if -1 in faces else None, 'board' + ''.join(numbers[::-1]) if 1 in faces else None, frame=frame, rods=rods, turn=turn)
        for face in faces:
            q = numbers if face == -1 else numbers[::-1]
            for i, t in enumerate(q):
                x = (i - (n - 1) / 2) * (width - w) / max(n - 1, 1)                # to the right as the reader sees it
                M = self.st.frame(s, off, up, turn=turn)
                c = [M @ Vector((-(-face) * u if False else face * u, v, face * 0.138)) for u, v in ((x - w * 0.485, -0.35), (x + w * 0.485, -0.35), (x + w * 0.485, 0.075), (x - w * 0.485, 0.075))]
                self.live.append({'kind': 'trains', 'number': t, 'at': [[round(e, 4) for e in v] for v in c]})
            if n > 1 and clock:
                self._clock_at(self.st.frame(s, off, up - 0.02, turn=turn), 0.0, 0.0, face, 0.138, 0.21)

    def _clock_at(self, M, x, y, face, z, r):
        c = [M @ Vector((face * (x + u), y + v, face * z)) for u, v in ((-r, -r), (r, -r), (r, r), (-r, r))]
        self.live.append({'kind': 'clock', 'at': [[round(e, 4) for e in v] for v in c]})

    def clock(self, s, off, up, size=0.62, turn=0.0):
        self.hung(s, off, up, size, size, 0.22, 'clock', 'clock', frame='paint_black', turn=turn)
        for face in (-1, 1):
            self._clock_at(self.st.frame(s, off, up, turn=turn), 0, 0, face, 0.118, size * 0.46)

    def name_hang(self, s, off, up, key='name', w=1.65):
        """Name sign along the track, read from both of its sides."""
        # turned to the left by 90 degrees the board looks to both sides: its "ahead" is then the left of the line
        self.hung(s, off, up, w, w / 2.3, 0.12, f'{key}+', f'{key}-', turn=90, rods=0.75)

    def name_stand(self, s, off, top=1.9, key='name', w=1.65, frame='steel_brown'):
        st, h = self.st, w / 2.3
        for level in LEVELS:
            p = st.part(level, s)
            M = st.frame(s, off, self.h, turn=90)
            p.box((0, top - h / 2, 0), (w, h, 0.05), 'plate_white', matrix=M)
            for x in (-1, 1):
                p.box((x * (w / 2 + 0.05), top / 2, 0), (0.09, top + 0.02, 0.09), frame, matrix=M, bevel=0.006 if level == 0 else 0)
        def go():
            for level in (0, 1):
                p, M = st.part(level, s), st.frame(s, off, self.h, turn=90)
                self.picture(p, M, f'{key}+', w, h, y=top - h / 2, z=-0.03, face=-1)
                self.picture(p, M, f'{key}-', w, h, y=top - h / 2, z=0.03, face=1)
        self.later(go)
        self.block(s - w / 2 - 0.1, s + w / 2 + 0.1, off - 0.12, off + 0.12)

    def stand(self, s, off, keys, back=None, w=0.72, h=1.05, top=1.85, turn=90, frame='steel_brown'):
        """Frame on two legs with posters side by side (timetables, maps)."""
        st, n = self.st, len(keys)
        W = n * (w + 0.06) + 0.04
        for level in LEVELS:
            p, M = st.part(level, s), st.frame(s, off, self.h, turn=turn)
            p.box((0, top - h / 2 - 0.05, 0), (W, h + 0.10, 0.07), frame, matrix=M, bevel=0.006 if level == 0 else 0)
            for x in (-1, 1):
                p.box((x * (W / 2 - 0.05), (top - h) / 2, 0), (0.07, top - h, 0.07), frame, matrix=M)
        keys = [k.rstrip('_') for k in keys]

        def go():
            for level in (0, 1):
                p, M = st.part(level, s), st.frame(s, off, self.h, turn=turn)
                for i, k in enumerate(keys):
                    x = ((n - 1) / 2 - i) * (w + 0.06)
                    self.picture(p, M, k, w, h, x=x, y=top - h / 2 - 0.05, z=-0.04, face=-1)
                    self.picture(p, M, (back or keys)[i], w, h, x=-x, y=top - h / 2 - 0.05, z=0.04, face=1)
        self.later(go)
        half = W / 2 + 0.05
        self.block(*((s - half, s + half, off - 0.15, off + 0.15) if turn % 180 else (s - 0.15, s + 0.15, off - half, off + half)))

    def poster(self, s, off, up, key, w, h, turn, z=0.0, levels=(0, 1), mat='picture'):
        """Picture on a wall; turn: direction of its back (0 = looks back along the line, 90 = looks to the right of the line)."""
        self.later(lambda: [self.picture(self.st.part(l, s), self.st.frame(s, off, up, turn=turn), key, w, h, z=z - 0.004, mat=mat) for l in levels])

    # ------------------------------------------------------------ things on the platform

    def hung_board(self, s, off, up, key, w, h, face, foot):
        """Advertisement on two posts beside the track. face: 1 = seen from the left, -1 = from the right."""
        t = -90 if face > 0 else 90
        M = self.st.frame(s, off, 0, turn=t)
        for level in (0, 1):
            p = self.st.part(level, s)
            p.box((0, up, 0.03), (w + 0.1, h + 0.1, 0.06), 'pole_grey', matrix=M)
            for x in (-w * 0.35, w * 0.35):
                p.box((x, (up + foot) / 2, 0.09), (0.09, up - foot + h * 0.4, 0.07), 'pole_grey', matrix=M)
        self.poster(s, off, up, key, w, h, t, z=-0.004)

    def bench(self, s, off, n=4, tone_='plastic_orange', double=False, turn=0.0, block=True):
        """Row of shell seats along the track; sits facing the right of the line (turn=180: the left)."""
        st = self.st
        for level in (0, 1):
            p = st.part(level, s)
            for back in ((0, 180) if double else (0,)):
                M = st.frame(s, off, self.h, turn=turn + back)
                for i in range(n):
                    z = (i - (n - 1) / 2) * 0.56
                    if level == 0:                                         # one shell: seat, bend, back
                        sect = [(0.021, 0.805, 0.60), (0.017, 0.79, 0.80), (0.008, 0.75, 0.95), (0.0, 0.68, 1), (0.015, 0.55, 1), (-0.02, 0.43, 0.97), (-0.09, 0.40, 0.97), (-0.25, 0.405, 1),
                                (-0.37, 0.424, 1), (-0.42, 0.424, 0.94), (-0.445, 0.412, 0.78)]      # x, height, width: round at its corners
                        rings = []
                        for x, y, w in sect:
                            x -= 0.08
                            bend = lambda k: max(0, abs(k) - 0.5) / 0.5
                            rings.append([M @ Vector((x - 0.028 * bend(k) ** 2, y + (0.02 * bend(k) ** 2 if y < 0.5 else 0), z + k * w * 0.235)) for k in (-1, -0.8, -0.5, 0, 0.5, 0.8, 1)])
                        p.loft(rings, tone_, 0.75, closed=False)               # from behind and below, then the side one sits on
                        p.loft([[v + (M.to_3x3() @ Vector((-0.012, 0.012, 0))) for v in reversed(r)] for r in rings], tone_, closed=False)
                    else:
                        p.box((-0.32, 0.42, z), (0.42, 0.03, 0.47), tone_, matrix=M)
                        p.box((-0.08, 0.62, z), (0.03, 0.36, 0.47), tone_, matrix=M)
                p.box((-0.28, 0.36, 0), (0.05, 0.05, n * 0.56), 'stainless', matrix=M)
            M = st.frame(s, off, self.h, turn=turn)
            for z in ((-n * 0.2, n * 0.2) if n > 1 else (0,)):
                p.box((-0.28 if not double else 0, 0.18, z), (0.05, 0.36, 0.05), 'stainless', matrix=M)
                p.box((-0.28 if not double else 0, 0.02, z), (0.5, 0.03, 0.08), 'stainless', matrix=M)
        if block:
            r = 0.62 if double else 0.55
            self.block(s - n * 0.28 - 0.1, s + n * 0.28 + 0.1, off - r, off + (r if double else 0.15) if turn == 0 else off + r)

    def machine(self, s, off, key, turn=90, tone_='steel_white', w=1.0, h=1.83, deep=0.72, block=True):
        """Drink machine; turn: direction of its back."""
        st = self.st
        for level in (0, 1):
            p, M = st.part(level, s), st.frame(s, off, self.h, turn=turn)
            p.box((0, h / 2 + 0.05, 0), (w, h, deep), tone_, matrix=M, bevel=0.015 if level == 0 else 0)
            p.box((0, 0.03, 0.02), (w * 0.96, 0.06, deep * 0.9), 'paint_black', matrix=M)
        self.later(lambda: [self.picture(self.st.part(l, s), self.st.frame(s, off, self.h, turn=turn), key, w * 0.985, h * 0.985, y=h / 2 + 0.05, z=-deep / 2 - 0.004) for l in (0, 1)])
        r = max(w, deep) / 2 + 0.05
        if block:
            self.block(s - r, s + r, off - r, off + r)

    def bins(self, s, off, turn=90, n=3):
        """Row of stainless bins with round and slotted openings."""
        st = self.st
        for level in (0, 1):
            p, M = st.part(level, s), st.frame(s, off, self.h, turn=turn)
            for i in range(n):
                x = (i - (n - 1) / 2) * 0.46
                p.box((x, 0.47, 0), (0.44, 0.92, 0.42), 'stainless', matrix=M, bevel=0.012 if level == 0 else 0)
                if level == 0:
                    if i % 2:
                        p.box((x, 0.76, -0.212), (0.30, 0.06, 0.006), 'paint_black', matrix=M)
                    else:
                        p.lathe([(0, 0.004), (0.075, 0.004), (0.085, 0)], M @ Vector((x, 0.76, -0.21)), M.to_3x3() @ Vector((0, 0, -1)), 'paint_black', 20)
                    p.box((x, 0.90, -0.213), (0.34, 0.07, 0.004), ('plastic_blue', 'mesh_green', 'plastic_red')[i % 3], matrix=M)
        self.block(s - n * 0.24, s + n * 0.24, off - 0.3, off + 0.3)

    def cabinet(self, s, off, w, h, deep, mat='steel_white', turn=90, up=0.0, block=True):
        for level in (0, 1):
            p, M = self.st.part(level, s), self.st.frame(s, off, self.h + up, turn=turn)
            p.box((0, h / 2, 0), (w, h, deep), mat, matrix=M, bevel=0.01 if level == 0 else 0)
            if level == 0:
                p.box((0, h / 2, -deep / 2 - 0.002), (w * 0.94, h * 0.95, 0.004), mat, matrix=M, shade=0.92)
                p.box((w * 0.40, h * 0.5, -deep / 2 - 0.012), (0.02, 0.12, 0.02), 'galvanized', matrix=M)
        if block:
            r = max(w, deep) / 2
            self.block(s - r, s + r, off - r, off + r)

    def extinguisher(self, s, off):
        p, M = self.st.part(0, s), self.st.frame(s, off, self.h)
        p.box((0, 0.42, 0), (0.24, 0.74, 0.2), 'plastic_red', matrix=M, bevel=0.012)
        p.box((0, 0.5, -0.102), (0.16, 0.4, 0.004), 'paint_white', matrix=M, shade=0.9)

    def speaker(self, s, off, up, ahead=1):
        p, M = self.st.part(0, s), self.st.frame(s, off, up)
        d = M.to_3x3() @ Vector((0, -0.15, ahead))
        p.lathe([(0.02, -0.10), (0.05, -0.06), (0.055, 0.02), (0.075, 0.09), (0.13, 0.16), (0.125, 0.16), (0.03, 0.05), (0, 0.05)], M @ Vector((0, -0.18, 0)), d, 'steel_white', 18)
        p.box((0, -0.05, 0), (0.03, 0.22, 0.03), 'galvanized', matrix=M)

    def camera(self, s, off, up, ahead=1):
        p, M = self.st.part(0, s), self.st.frame(s, off, up)
        p.box((0, -0.15, ahead * 0.06), (0.09, 0.09, 0.24), 'steel_white', matrix=M, bevel=0.01)
        p.lathe([(0, 0.01), (0.03, 0.008), (0.036, 0)], M @ Vector((0, -0.15, ahead * 0.18)), M.to_3x3() @ Vector((0, 0, ahead)), 'car_glass', 14)
        p.box((0, -0.05, 0), (0.03, 0.14, 0.03), 'steel_white', matrix=M)

    def monitor(self, s, off, up, face=1):
        """Screen for the conductor or driver, under the roof."""
        for level in (0, 1):
            p, M = self.st.part(level, s), self.st.frame(s, off, up)
            p.box((0, -0.45, 0), (0.52, 0.40, 0.30), 'steel_cream', matrix=M, bevel=0.012 if level == 0 else 0)
            p.box((0, -0.45, -face * 0.155), (0.40, 0.30, 0.01), 'car_glass', matrix=M)
            for x in (-0.2, 0.2):
                p.box((x, -0.12, 0), (0.03, 0.26, 0.03), 'steel_cream', matrix=M)

    def reaction(self, s, off, up, face=-1):
        """出発反応標識: hooded white lamp under the roof with its red plate."""
        for level in (0, 1):
            p, M = self.st.part(level, s), self.st.frame(s, off, up)
            d = M.to_3x3() @ Vector((0, 0, face))
            p.lathe([(0, 0), (0.10, 0), (0.10, 0.06), (0, 0.06)], M @ Vector((0, -0.42, 0)), d, 'paint_black', 18 if level == 0 else 8)
            p.lathe([(0, 0.012), (0.05, 0.006), (0.055, 0)], M @ Vector((0, -0.42, face * 0.062)), d, 'glow_white', 14, shade=0.5)
            p.box((0, -0.22, 0), (0.24, 0.12, 0.012), 'plastic_red', matrix=M)
            p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, -0.34, 0)), 0.014, 'pole_grey', 8 if level == 0 else 3)

    # ------------------------------------------------------------ walls, fences, stairs

    def railing(self, points, high=1.1, mat='stainless', bars=0.12, rails=2, r=0.021, posts=1.5, levels=(0, 1)):
        """Hand rail along points [(s, off, up)]: posts, rails, thin upright bars (bars=0: none)."""
        st = self.st
        for (s0, o0, h0), (s1, o1, h1) in zip(points, points[1:]):
            a, b = st.point(s0, o0, h0), st.point(s1, o1, h1)
            long = (b - a).length
            for level in levels:
                p = st.part(level, (s0 + s1) / 2)
                n = max(1, round(long / posts))
                for i in range(n + 1):
                    q = a.lerp(b, i / n)
                    p.rod(q, q + UP * high, r, mat, 10 if level == 0 else 3)
                for k in range(rails):
                    h = high * (1 - 0.32 * k)
                    p.rod(a + UP * h, b + UP * h, r, mat, 10 if level == 0 else 3)
                if bars and level == 0:
                    m = max(1, round(long / bars))
                    p.rod(a + UP * 0.08, b + UP * 0.08, r * 0.7, mat, 6)
                    for i in range(1, m):
                        q = a.lerp(b, i / m)
                        p.rod(q + UP * 0.08, q + UP * high, 0.007, mat, 4, caps=False)

    def panel(self, points, low, high, mat, thick=0.10, cap=None, shade=None, levels=LEVELS, sink=0.0):
        """Wall along points [(s, off)] between two heights (numbers or one pair for each point)."""
        st = self.st
        for i, ((s0, o0), (s1, o1)) in enumerate(zip(points, points[1:])):
            l0, l1 = (low[i], low[i + 1]) if isinstance(low, (list, tuple)) else (low, low)
            h0, h1 = (high[i], high[i + 1]) if isinstance(high, (list, tuple)) else (high, high)
            a, b = st.point(s0, o0, 0), st.point(s1, o1, 0)
            a, b = a - UP * a.y + UP * st.point(s0, o0, 0).y, b
            d = (b - a)
            n = UP.cross(Vector((d.x, 0, d.z)).normalized()) * thick / 2
            for level in levels:
                p = st.part(level, (s0 + s1) / 2)
                if mat == 'brick':                                          # drawn, see src/line/floor.js
                    for g in (1, -1):
                        q = [(a + n * g + UP * l0, (h0 - l0, 0)), (b + n * g + UP * l1, (h1 - l1, d.length)), (b + n * g + UP * h1, (0, d.length)), (a + n * g + UP * h0, (0, 0))]
                        p.drawn(q if g < 0 else q[::-1], (TILES / 10, 0.8, 0.5, 0.5))
                    for u, v0, v1 in ((a, l0, h0), (b, l1, h1)):
                        p.loft([[u - n + UP * v0, u + n + UP * v0], [u - n + UP * v1, u + n + UP * v1]], 'tile_brick', closed=False)
                        p.loft([[u + n + UP * v0, u - n + UP * v0], [u + n + UP * v1, u - n + UP * v1]], 'tile_brick', closed=False)
                else:
                    p.loft([[a - n + UP * l0, a + n + UP * l0, a + n + UP * h0, a - n + UP * h0], [b - n + UP * l1, b + n + UP * l1, b + n + UP * h1, b - n + UP * h1]], mat, shade)
                if cap and level < 2:
                    m = n * 1.25
                    p.loft([[a - m + UP * h0, a + m + UP * h0, a + m + UP * (h0 + 0.05), a - m + UP * (h0 + 0.05)], [b - m + UP * h1, b + m + UP * h1, b + m + UP * (h1 + 0.05), b - m + UP * (h1 + 0.05)]], cap)

    def stairs(self, s0, s1, off0, off1, h0, h1, mat='tile_grey', nose='paint_black', rails=True, walls=None, solid=True, tread=0.30, middle=False, levels=LEVELS):
        """Flight from (s0, h0) to (s1, h1), either way, between two offsets."""
        st = self.st
        n = max(2, round(abs(h1 - h0) / 0.165))
        d = 1 if s1 > s0 else -1
        run = (s1 - s0) / n
        up = (h1 - h0) / n
        mid = (off0 + off1) / 2
        w = abs(off1 - off0)
        for level in levels:
            if level == 0:
                for i in range(n):
                    s, y = s0 + run * (i + 0.5), h0 + up * (i + (1 if up > 0 else 0))
                    p, M = st.part(0, s), st.frame(s, mid, y)
                    deep = abs(run)
                    p.box((0, -0.09, 0), (w, 0.18, deep + 0.02), mat, matrix=M)
                    front = -d * (1 if up > 0 else -1)
                    p.box((0, 0.002, front * (deep / 2 - 0.025)), (w, 0.012, 0.05), nose, matrix=M)
            else:
                a, b = st.point(s0, mid, h0), st.point(s1, mid, h1)
                M = st.frame((s0 + s1) / 2, mid, (h0 + h1) / 2)
                x = M.to_3x3() @ Vector((w / 2, 0, 0))
                flat(st.part(level, (s0 + s1) / 2), [a + x * d, a - x * d, b - x * d, b + x * d], mat, both=True)
            if solid:                                                      # the sloping underside
                M = st.frame((s0 + s1) / 2, mid, 0)
                x = M.to_3x3() @ Vector((w / 2, 0, 0))
                a, b = st.point(s0, mid, h0) - UP * 0.42, st.point(s1, mid, h1) - UP * 0.42
                p = st.part(level, (s0 + s1) / 2)
                p.loft([[a - x, a + x, a + x + UP * 0.3, a - x + UP * 0.3], [b - x, b + x, b + x + UP * 0.3, b - x + UP * 0.3]], 'concrete')
        if rails:
            for o in ([off0 + 0.10 * (1 if off1 > off0 else -1), off1 - 0.10 * (1 if off1 > off0 else -1)] + ([mid] if middle else [])):
                for h in (0.72, 0.88):
                    for level in (0, 1):
                        p = st.part(level, (s0 + s1) / 2)
                        p.rod(st.point(s0, o, h0 + h), st.point(s1, o, h1 + h), 0.02, 'stainless', 10 if level == 0 else 3)
                k = max(1, round(abs(s1 - s0) / 1.4))
                for i in range(k + 1):
                    f = i / k
                    q = st.point(s0 + (s1 - s0) * f, o, h0 + (h1 - h0) * f)
                    st.part(0, s0 + (s1 - s0) * f).rod(q, q + UP * 0.88, 0.017, 'stainless', 8)

    def housing(self, points, o0, o1, start, wall='panel_white', roof='panel_grey', clear=2.75, sill=0.62, least=4.0, roofed=True, glass=True, frame='steel_white'):
        """Slanting case round a flight of stairs: panels to the hand rail, glass above, a sheet roof. points: [(s, height of the steps)]; start: where the glass begins."""
        st = self.st
        d = 1 if points[-1][0] > points[0][0] else -1
        lo, hi = min(o0, o1) - 0.12, max(o0, o1) + 0.12
        for o in (lo, hi):
            self.panel([(s, o) for s, _ in points], [h - 0.42 for _, h in points], [h + sill for _, h in points], wall, 0.10, 'aluminium')
            for level in ((0, 1) if glass else ()):
                for (a, h), (b, k) in zip(points, points[1:]):
                    p = st.part(level, (a + b) / 2)
                    n = max(1, round(abs(b - a) / 1.55))
                    for i in range(n):
                        q = [(a + (b - a) * t, h + (k - h) * t) for t in (i / n, (i + 1) / n)]
                        if (q[1][0] - start) * d < 0:
                            continue
                        top = [max(y + clear, least) for _, y in q]
                        flat(p, [st.point(q[0][0], o, q[0][1] + sill + 0.05), st.point(q[1][0], o, q[1][1] + sill + 0.05), st.point(q[1][0], o, top[1]), st.point(q[0][0], o, top[0])], 'glass')
                        p.rod(st.point(q[1][0], o, q[1][1] + sill), st.point(q[1][0], o, top[1]), 0.035, frame, 4)
        if not roofed:
            return
        line = [(s, max(h + clear, least)) for s, h in points if (s - start) * d > 0.3]
        first = next(((a, h, b, k) for (a, h), (b, k) in zip(points, points[1:]) if (b - start) * d > 0.3), None)
        if first:
            a, h, b, k = first
            line.insert(0, (start, max(h + (k - h) * (start - a) / (b - a) + clear, least)))
        for level in LEVELS:
            for (a, h), (b, k) in zip(line, line[1:]):
                p = st.part(level, (a + b) / 2)
                c = [st.point(a, lo - 0.25, h), st.point(b, lo - 0.25, k), st.point(b, hi + 0.25, k), st.point(a, hi + 0.25, h)]
                p.loft([[v - UP * 0.02 for v in c], [v + UP * 0.14 for v in c]], wall)
                if level < 2:
                    ribs(p, c[0] + UP * 0.15, c[1] + UP * 0.15, c[3] - c[0], roof, 0.42, 0.03) if d > 0 else ribs(p, c[1] + UP * 0.15, c[0] + UP * 0.15, c[3] - c[0], roof, 0.42, 0.03)
            for o in (lo - 0.2, hi + 0.2):
                y = line[0][1] + 0.14
                st.part(level, start).box((0, (self.h + y) / 2, 0), (0.16, y - self.h, 0.3), wall, matrix=st.frame(start + 0.1 * d, o, 0))

    def climb(self, s0, s1, o0, o1, h0, h1, rest=1.5, mat='tile_grey', **more):
        """Stairs with a landing half way. @returns the line of the steps for housing()"""
        d = 1 if s1 > s0 else -1
        run = (abs(s1 - s0) - rest) / 2
        a, b, half = s0 + d * run, s1 - d * run, (h0 + h1) / 2
        self.stairs(s0, a, o0, o1, h0, half, mat, **more)
        for level in LEVELS:
            slab(self.st, level, min(a, b), max(a, b), min(o0, o1), max(o0, o1), half - 0.3, half, mat)
        self.stairs(b, s1, o0, o1, half, h1, mat, **more)
        self.block(s0, s1, o0, o1)
        return [(s0, h0), (a, half), (b, half), (s1, h1)]

    def fixtures(self, columns, size=0.29, every=3, out=(0.62,), up=3.42, horn=3.95, shift=1):
        """What hangs on a row of columns: yellow bands with the emergency button, its plate, loudspeakers."""
        for i, (s, o) in enumerate(columns):
            if i % every == shift:
                self.band(s, o, size, True)
                for e in out:
                    self.sos(s, o + e, up)
            if i % 4 == 2:
                self.speaker(s + 0.4, o + (0.5 if out[0] > 0 else -0.5), horn, 1 if i % 8 == 2 else -1)

    def pit(self, P, s0, s1, o0, o1, mouth, parts, depth=4.7, wall='tile_pale', high=1.12, cap='stainless', run=8.6, glassy=False, back='ad1', parapet=None, shaft=None):
        """Way down through the platform. The opening lies between s0 and s1 and o0 and o1 (o0 > o1); mouth: -1 = one walks in from the Nagoya end, 1 = from the other.
        parts: [(kind, left, right)] with kind 'stairs', 'up' or 'down' (moving stairs, and the way they go). Give the returned hole to floor()."""
        st, h = self.st, self.h
        low = h - depth
        a, b = (s0, s1) if mouth < 0 else (s1, s0)                          # from the mouth inward
        d = 1 if b > a else -1
        t = 0.16
        parapet, shaft = parapet or wall, shaft or wall
        self.holes.append([[round(v, 3) for v in st.point(s, o, h - 0.02)] for s, o in ((s0, o0), (s0, o1), (s1, o1), (s1, o0))])
        end = b + d * 5.0                                                   # the passage goes on under the platform
        for level in LEVELS:
            # side walls below the floor, floor of the passage, its end and ceiling
            for o in (o0, o1):
                c = [(a, o, low), (end, o, low), (end, o, h), (a, o, h)]
                q = [st.point(*v) for v in c]
                flat(st.part(level, (a + b) / 2), q, shaft, 0.8, both=True)
            p = st.part(level, (a + b) / 2)
            m = (o0 + o1) / 2
            for q, mat, k in (([(a, o0, low), (a, o1, low), (end, o1, low), (end, o0, low)], 'tile_pit', 0.9), ([(end, o0, low), (end, o1, low), (end, o1, h), (end, o0, h)], 'room_dark', 1), ([(b, o0, h - 0.5), (b, o1, h - 0.5), (end, o1, h - 0.5), (end, o0, h - 0.5)], 'panel_white', 0.35)):
                flat(p, [st.point(*v) for v in q], mat, k, both=True)
            flat(p, [st.point(*v) for v in ((b, o0, h - 0.5), (b, o1, h - 0.5), (b, o1, h), (b, o0, h))], 'panel_white', 0.6, both=True)
        # parapet
        if glassy:                                                           # frosted glass in silver frames
            for (sa, oa), (sb, ob) in (((a, o0), (b, o0)), ((b, o0), (b, o1)), ((b, o1), (a, o1))):
                A, B = st.point(sa, oa, h), st.point(sb, ob, h)
                n = max(1, round((B - A).length / 1.2))
                for level in (0, 1):
                    p = st.part(level, (sa + sb) / 2)
                    for i in range(n + 1):
                        v = A.lerp(B, i / n)
                        p.rod(v, v + UP * (high + 0.05), 0.024, 'stainless', 8 if level == 0 else 4)
                    for y in (0.12, high):
                        p.rod(A + UP * y, B + UP * y, 0.022, 'stainless', 8 if level == 0 else 4)
                    flat(p, [A + UP * 0.14, B + UP * 0.14, B + UP * (high - 0.03), A + UP * (high - 0.03)], 'frosted', both=True)
        else:
            self.panel([(a, o0 + t / 2), (b, o0 + t / 2)], h - 0.3, h + high, parapet, t, cap)
            self.panel([(a, o1 - t / 2), (b, o1 - t / 2)], h - 0.3, h + high, parapet, t, cap)
            self.panel([(b + d * t / 2, o0 + t), (b + d * t / 2, o1 - t)], h - 0.3, h + high, parapet, t, cap)
            for o in (o0 + t / 2, o1 - t / 2):
                for level in (0, 1):
                    st.part(level, a).box((0, high / 2 + 0.02, 0), (t + 0.05, high + 0.06, t + 0.05), cap, matrix=st.frame(a, o, h))
        # flights
        edges = [q for _, *r in parts for q in r]
        for i, (kind, l, r) in enumerate(parts):
            if kind == 'stairs':
                self.stairs(a, a + d * run, l, r, h, low, 'tile_pit', solid=False)
            else:
                self.escalator(a + d * (run + 0.7), a - d * 0.4, (l + r) / 2, low, h, belt='plastic_blue' if kind == 'up' else 'plastic_red', wide=abs(l - r) - 0.06, block=False)
            if i:                                                           # wall between two flights
                o = l
                self.panel([(a + d * 0.1, o), (a + d * run, o), (b, o)], [h - 0.6, low, low], [h + 0.95, low + 1.1, low + 1.1], wall, 0.10, cap)
        g = 0.2
        self.block(s0 - g, s1 + g, o1 - g, o0 + g)
        if back:                                                            # picture on the wall one walks toward
            self.poster(b, (o0 + o1) / 2, low + 2.7, back, min(2.4, abs(o0 - o1) - 0.6), min(1.6, (abs(o0 - o1) - 0.6) / 1.5), 0 if d > 0 else 180, z=-0.02, levels=(0,))
        return s0, s1, o1, o0

    def escalator(self, s0, s1, off, h0, h1, wide=1.1, belt='rubber', side='paint_black', block=True):
        """Moving stairs from (s0, h0) up to (s1, h1)."""
        st = self.st
        d = 1 if s1 > s0 else -1
        flat_ = 1.2
        a, b = s0 + d * flat_, s1 - d * flat_
        self.stairs(a, b, off - 0.3, off + 0.3, h0, h1, 'aluminium', 'plate_yellow', rails=False)
        for level in LEVELS:
            for g in (-1, 1):
                o = off + g * (wide / 2 - 0.13)
                pts = [(s0, h0), (a, h0), (b, h1), (s1, h1)]
                for (u, y), (v, z) in zip(pts, pts[1:]):
                    p = st.part(level, (u + v) / 2)
                    M0, M1 = st.frame(u, o, y), st.frame(v, o, z)
                    ring = lambda M, x0, x1, y0, y1: [M @ Vector((x0, y0, 0)), M @ Vector((x1, y0, 0)), M @ Vector((x1, y1, 0)), M @ Vector((x0, y1, 0))]
                    p.loft([ring(M0, -0.12, 0.12, -0.45, 0.14), ring(M1, -0.12, 0.12, -0.45, 0.14)], 'stainless')
                    if level < 2:
                        p.loft([ring(M0, -0.012, 0.012, 0.14, 0.84), ring(M1, -0.012, 0.012, 0.14, 0.84)], side)
                        p.loft([ring(M0, -0.04, 0.04, 0.84, 0.90), ring(M1, -0.04, 0.04, 0.84, 0.90)], belt)
                if level == 0:
                    for q, y, e in ((s0, h0, -d), (s1, h1, d)):
                        M = st.frame(q, o, y + 0.52)
                        p = st.part(0, q)
                        arc = [(e * 0.36 * math.sin(math.pi * i / 8), 0.36 * math.cos(math.pi * i / 8)) for i in range(9)]
                        p.loft([[M @ Vector((x, v * k, u * k)) for x, k in ((-0.04, 0.92), (0.04, 0.92), (0.04, 1.06), (-0.04, 1.06))] for u, v in arc], belt)
                        p.loft([[M @ Vector((x, v * 0.92, u * 0.92)) for x in (-0.012, 0.012)] + [M @ Vector((0.012, 0, 0)), M @ Vector((-0.012, 0, 0))] for u, v in arc], side)
        if block:
            self.block(s0, s1, off - wide / 2, off + wide / 2)

    def lift(self, s0, s1, off0, off1, high, wall='panel_white', door=-1, window=None, roof=True):
        """Tower of an elevator; door: -1 toward Nagoya, 1 toward Nakatsugawa."""
        st = self.st
        mid, o = (s0 + s1) / 2, (off0 + off1) / 2
        L, W = s1 - s0, abs(off1 - off0)
        for level in LEVELS:
            p, M = st.part(level, mid), st.frame(mid, o, 0)
            p.box((0, (self.h + high) / 2, 0), (W, high - self.h, L), wall, matrix=M, bevel=0.02 if level == 0 else 0)
            if level < 2:
                z = door * (L / 2 + 0.012)
                p.box((0, self.h + 1.15, z), (1.5, 2.3, 0.05), 'stainless', matrix=M)
                for x in (-0.24, 0.24):
                    p.box((x, self.h + 1.05, z + door * 0.02), (0.44, 2.05, 0.03), 'aluminium', matrix=M)
                    p.box((x, self.h + 1.25, z + door * 0.04), (0.16, 1.2, 0.012), 'car_glass', matrix=M)
                p.box((-0.62 * -door, self.h + 1.05, z + door * 0.03), (0.12, 0.34, 0.03), 'steel_white', matrix=M)
            if level == 0:
                for q in range(1, int((high - self.h) / 2.4)):
                    p.box((0, self.h + 2.4 * q, 0), (W + 0.012, 0.02, L + 0.012), 'panel_grey', matrix=M, shade=0.6)
        self.block(s0, s1, off0, off1)

    def lounge(self, s0, s1, off0, off1, h=2.35, frame='stainless', base='steel_white', roofed=False, doors=(0,), seats='plastic_orange'):
        """Waiting room: panels up to the waist, glass above."""
        c = [(s0, off0), (s1, off0), (s1, off1), (s0, off1), (s0, off0)]
        st = self.st
        for (a, o), (b, q) in zip(c, c[1:]):
            A, B = st.point(a, o, self.h), st.point(b, q, self.h)
            long = (B - A).length
            n = max(1, round(long / 1.1))
            across = abs(b - a) < 0.1
            for level in (0, 1):
                p = st.part(level, (a + b) / 2)
                for i in range(n + 1):
                    v = A.lerp(B, i / n)
                    M = st.frame((a + b) / 2, 0, 0)
                    M = Matrix.Translation(v) @ M.to_3x3().to_4x4()
                    p.box((0, h / 2, 0), (0.05, h, 0.05), frame, matrix=M)
                for i in range(n):
                    u, v = A.lerp(B, i / n), A.lerp(B, (i + 1) / n)
                    gap = across and i == n // 2                           # the way in
                    if not gap:
                        flat(p, [u + UP * 0.06, v + UP * 0.06, v + UP * 0.86, u + UP * 0.86], base, both=True)
                    flat(p, [u + UP * (0.05 if gap else 0.90), v + UP * (0.05 if gap else 0.90), v + UP * (h - 0.05), u + UP * (h - 0.05)], 'glass')
                for y in (0.04, 0.88, h - 0.03):
                    p.box((0, 0, 0), (0.05, 0.05, long), frame, matrix=Matrix.Translation(A.lerp(B, 0.5) + UP * y) @ (B - A).to_track_quat('Z', 'Y').to_matrix().to_4x4())
        if roofed:
            M = st.frame((s0 + s1) / 2, (off0 + off1) / 2, self.h + h + 0.05)
            for level in LEVELS:
                st.part(level, (s0 + s1) / 2).box((0, 0, 0), (abs(off1 - off0) + 0.2, 0.1, abs(s1 - s0) + 0.2), base, matrix=M)
        n = int(abs(s1 - s0) / 0.62)
        self.bench((s0 + s1) / 2, max(off0, off1) - 0.25, n, seats, block=False)
        self.block(s0 - 0.05, s1 + 0.05, off0, off1)
