"""Buildings and structures that catch the eye from the line (notes/lineside.md 5.1): the white tiled hall at Ozone, the shop with the winding ramps and the
amusement hall at Shin-Moriyama, the gas holders, the brewery's plant, Nagoya Dome and the towers round Nagoya station.
Plans from P1, G3 and the aerial photograph G4; looks from photographs where there are any, the rest estimates (KNOWN_ISSUES.md)."""
import math
import os
import sys

from mathutils import Matrix, Vector

from lib import kit, line
from lib.atlas import Atlas, text
from lib.sets import Set
from sets._station_east import flat
from sets.lineside_kit import rain, report

sys.path.append(os.path.join(kit.ROOT, 'tools'))
LEVELS = (0, 1, 2)
UP = Vector((0, 1, 0))


def times(k, v):
    return tuple(k * x for x in v) if isinstance(v, (tuple, list)) else k * v


class Block:
    """A plan given by (s, off) corners in any order round it; draws walls that face outward."""

    def __init__(self, st, ring):
        self.st = st
        self.P = [st.point(s, o, 0) for s, o in ring]
        base = self.P[0].y
        for p in self.P:
            p.y = base                                                   # one level for the whole building
        self.s = [s for s, _ in ring]
        if sum(a.x * b.z - b.x * a.z for a, b in zip(self.P, self.P[1:] + self.P[:1])) > 0:
            self.P.reverse()
            self.s.reverse()
        self.n = len(self.P)

    def edges(self, inset=0.0):
        for i in range(self.n):
            a, b = self.P[i], self.P[(i + 1) % self.n]
            out = (b - a).cross(UP).normalized()
            yield i, a - out * inset, b - out * inset, self.s[i], self.s[(i + 1) % self.n]

    def wall(self, level, y0, y1, mat, shade=None, inset=0.0, only=None, long=22.0):
        for i, a, b, sa, sb in self.edges(inset):
            if only is not None and i not in only:
                continue
            n = max(1, round((b - a).length / long))
            for k in range(n):
                u, v = a.lerp(b, k / n), a.lerp(b, (k + 1) / n)
                flat(self.st.part(level, sa + (sb - sa) * (k + 0.5) / n), [u + UP * y0, v + UP * y0, v + UP * y1, u + UP * y1], mat, shade)

    def cap(self, level, y, mat, shade=1.0, down=False, inset=0.0):
        """For plans of four corners."""
        q = [p.copy() for p in self.P]
        c = sum(q, Vector()) / len(q)
        q = [p + (c - p).normalized() * inset + UP * y for p in q]
        s = sum(self.s) / self.n
        for i in range(1, len(q) - 1):
            t = [q[0], q[i], q[i + 1]] if not down else [q[0], q[i + 1], q[i]]
            flat(self.st.part(level, s), [t[0], t[1], t[2], t[2]], mat, shade)

    def frame(self, i):
        """Plane of wall i: x to the reader's right from its left end, z outward."""
        a, b = self.P[i], self.P[(i + 1) % self.n]
        d = (b - a).normalized()
        out = d.cross(UP).normalized()
        M = Matrix(((d.x, 0, out.x, 0), (0, 1, 0, 0), (d.z, 0, out.z, 0), (0, 0, 0, 1)))
        M.translation = a
        return M, (b - a).length

    def facing(self, s, off):
        """Number of the wall that looks toward a place beside the line."""
        q = self.st.point(s, off, 0)
        c = sum(self.P, Vector()) / self.n
        return max(range(self.n), key=lambda i: (lambda M, l: (M.col[2].to_3d().dot((q - c).normalized())) * min(1, l / 6))(*self.frame(i)))


def decks(st, level, block, base, floors, first, pitch, last=None, columns=8.0):
    """Open parking floors: pale parapets, dark gaps with columns."""
    stain = rain(block.n + 7, 0.3)
    paint = lambda v: times(1.12, stain(v.x * 0.6 + v.z * 0.6, 0.35))
    for k in range(floors + 1):
        y = base + first + pitch * k
        block.wall(level, y - 0.35, y + 1.0, 'panel_grey', (lambda v: times(1.45, stain(v.x * 0.6 + v.z * 0.6, 0.35))), long=14 if level < 2 else 40)
        if k < floors:
            block.wall(level, y + 1.0, y + pitch - 0.35, 'room_dark', 1.0, inset=0.0 if level == 2 else 1.1)
            if level < 2:
                block.cap(level, y + pitch - 0.36, 'concrete', 0.3, down=True)
                for i, a, b, sa, sb in block.edges(0.5):
                    n = max(1, round((b - a).length / columns))
                    for j in range(n + 1):
                        p = a.lerp(b, j / n)
                        st.part(level, sa + (sb - sa) * j / n).box(p + UP * (y + pitch / 2 + 0.3), (0.55, pitch - 1.3, 0.55), 'concrete', shade=0.7)
    return base + first + pitch * floors


def rounded(s0, s1, o0, o1, r, n):
    """Rounded rectangle as (s, off), n points a corner."""
    out = []
    for cs, co, a0 in ((s1 - r, o1 - r, 0), (s0 + r, o1 - r, 90), (s0 + r, o0 + r, 180), (s1 - r, o0 + r, 270)):
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            out.append((cs + r * math.cos(a), co + r * math.sin(a)))
    return out


def spiral(st, level, outline, wide, base, top, turns, turn0=0.0):
    """Ramp that winds up inside an outline."""
    n = len(outline)
    c = (sum(s for s, _ in outline) / n, sum(o for _, o in outline) / n)
    ring = [st.point(s, o, 0) for s, o in outline]
    flat_y = ring[0].y
    for p in ring:
        p.y = flat_y
    mid = st.point(*c, 0)
    length = [0.0]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        length.append(length[-1] + (b - a).length)
    norm = []
    for i in range(n):
        d = (ring[(i + 1) % n] - ring[i - 1]).normalized()
        out = d.cross(UP).normalized()
        norm.append(out if out.dot(ring[i] - mid) > 0 else -out)
    at = lambda i: ring[i % n] + UP * (base + (top - base) * ((i // n) + length[i % n] / length[-1]) / turns)
    sq = lambda i: outline[i % n][0]
    for i in range(int(n * turns)):
        a, b = at(i), at(i + 1)
        ia, ib = a - norm[i % n] * wide, b - norm[(i + 1) % n] * wide
        p = st.part(level, sq(i))
        face = (a, b) if (b - a).cross(UP).dot(norm[i % n]) > 0 else (b, a)
        inner = (ib, ia) if face[0] is a else (ia, ib)
        flat(p, [face[0] - UP * 0.4, face[1] - UP * 0.4, face[1] + UP * 1.0, face[0] + UP * 1.0], 'panel_grey', 1.5, both=level < 2)
        if level == 2:
            continue
        flat(p, [inner[0] - UP * 0.4, inner[1] - UP * 0.4, inner[1] + UP * 1.0, inner[0] + UP * 1.0], 'panel_grey', 1.0, both=True)
        under = [face[0] - UP * 0.38, (inner[1] if face[0] is a else inner[1]) - UP * 0.38, inner[0] - UP * 0.38, face[1] - UP * 0.38]
        flat(p, under, 'concrete', 0.42, both=True)
    for i in range(0, n, 2 if level == 0 else 4):
        for e in (0.7, wide - 0.5):
            q = ring[i] - norm[i] * e
            if level < 2:
                st.part(level, sq(i)).box(q + UP * (base + (top - base) / 2), (0.5, top - base, 0.5), 'concrete', shade=0.7)
    if level == 2:                                                       # dark core
        core = Block(st, rounded(min(s for s, _ in outline) + 1.5, max(s for s, _ in outline) - 1.5, min(o for _, o in outline) + 1.5, max(o for _, o in outline) - 1.5, 3, 2))
        core.wall(2, base, top - 0.5, 'room_dark', 1.3, long=99)


def sign(p, M, x, y, w, h, art, name, deep=0.15):
    at = lambda a, b, c=0.0: M @ Vector((x + a, y + b, c))
    p.box((x + w / 2, y + h / 2, deep / 2), (w, h, deep - 0.01), 'panel_white', shade=0.6, matrix=M)
    p.sheet([at(0, 0, deep), at(w, 0, deep), at(w, h, deep), at(0, h, deep)], 'picture', art.rects[name])


def shop():
    """Shop with the winding ramps left of Shin-Moriyama."""
    st = Set('apita', 5110, 5335)
    art = Atlas(512)
    art.draw('apita', 300, 130, lambda d, w, h: text(d, (w / 2, h / 2 + 2), 'アピタ', 'bold', 96, (24, 22, 20)), (246, 190, 20, 255))
    art.pack()
    g = -3.5
    main = Block(st, [(5138.6, 25.2), (5275.9, 22.6), (5276.1, 79.0), (5139.5, 86.8)])
    tower = Block(st, [(5198.0, 19.9), (5218.9, 19.4), (5219.2, 31.5), (5198.0, 32.0)])
    hut = Block(st, [(5215.5, 50.5), (5222.5, 50.3), (5222.7, 72), (5215.7, 72.3)])
    plant = Block(st, [(5276, 31), (5295, 31), (5295, 56), (5276, 56)])
    for level in LEVELS:
        stain = rain(51, 0.35)
        wall = lambda v: times(1.3, stain(v.x * 0.7 + v.z * 0.7, 0.4))
        main.wall(level, g - 1, g + 8.6, 'panel_grey', wall, long=12)    # two floors of shop behind panels
        top = decks(st, level, main, g, 3, 8.9, 3.45)
        main.cap(level, top, 'concrete', 1.1)
        tower.wall(level, g - 1, g + 25.5, 'panel_grey', lambda v: times(1.5, stain(v.x * 0.7 + v.z * 0.7, 0.3)))
        tower.cap(level, g + 25.5, 'concrete', 1.0)
        hut.wall(level, top, top + 4.2, 'panel_grey', 1.4)
        hut.cap(level, top + 4.2, 'concrete', 1.0)
        plant.wall(level, g - 1, g + 14.0, 'panel_grey', wall)
        plant.cap(level, g + 14.0, 'concrete', 0.9)
        k = (7, 4, 3)[level]
        spiral(st, level, rounded(5117.0, 5138.4, 25.6, 64.6, 7.5, k), 6.2, g + 0.4, top, 5)
        spiral(st, level, rounded(5294.6, 5313.6, 22.4, 62.6, 7.5, k), 6.0, g + 0.4, top, 5)
        for o0, o1 in ((22.8, 30.6), (56.4, 64.4)):                      # lanes from the ramp to each floor
            decks(st, level, Block(st, [(5276, o0), (5295.5, o0), (5295.5, o1), (5276, o1)]), g, 5, 1.6, (top - g - 1.6) / 5)
        low = Block(st, [(5314, 23), (5331, 19.5), (5333, 26), (5314, 30)])
        low.wall(level, g - 1, g + 3.2, 'panel_grey', 1.4)
        low.cap(level, g + 3.2, 'concrete', 1.0)
        for i in range(4):
            M, l = tower.frame(i)
            if l > 11:
                p = st.part(level, 5208)
                sign(p, M, l / 2 - 5.2, g + 20.4, 10.4, 4.5, art, 'apita')
        if level < 2:                                                    # shop front toward the line: a few high windows and doors
            i = main.facing(5200, 0)
            M, l = main.frame(i)
            for x in range(8, int(l) - 6, 14):
                s = main.s[i] + (main.s[(i + 1) % 4] - main.s[i]) * x / l
                st.part(level, s).box((x, g + 5.9, 0.02), (6.0, 1.1, 0.08), 'glass', shade=1.0, matrix=M)
                st.part(level, s).box((x, g + 5.9, 0.0), (6.3, 1.35, 0.08), 'aluminium', shade=0.8, matrix=M)
    report(st)
    st.save(art, ao=1.5)


def amusement():
    """White hall with red stripes behind the car park, left of Shin-Moriyama."""
    st = Set('maruhan', 5375, 5460)
    art = Atlas(512)
    art.draw('name', 440, 84, lambda d, w, h: text(d, (w / 2, h / 2), 'MARUHAN', 'latin_bold', 76, (196, 22, 30)), (246, 246, 244, 255))
    art.pack()
    g = -2.8
    b = Block(st, [(5453.9, 92.2), (5395.7, 110.6), (5381.6, 65.8), (5439.7, 47.4)])
    front = b.facing(5395, 0)
    for level in LEVELS:
        b.wall(level, g - 1, g + 10.1, 'panel_white', lambda v: 1.12, long=15)
        b.cap(level, g + 9.6, 'roof_white', 0.9)
        b.wall(level, g + 9.5, g + 10.15, 'awning_red', 1.0, inset=-0.06, long=30)
        for i in range(4):
            M, l = b.frame(i)
            s = lambda x: b.s[i] + (b.s[(i + 1) % 4] - b.s[i]) * x / l
            sign_at = (l * 0.5, l * 0.86) if i == front else (l, l)
            n = int(l / 1.5)
            for k in range(n):
                x = 0.9 + 1.5 * k
                if sign_at[0] - 1 < x < sign_at[1] + 1 or level == 2 and k % 2:
                    continue
                st.part(level, s(x)).box((x, g + 7.3, 0.02), (0.55 if level < 2 else 1.1, 4.4, 0.06), 'awning_red', shade=1.1, matrix=M)
            if i != front:
                continue
            sign(st.part(level, s(l * 0.68)), M, sign_at[0], g + 5.6, sign_at[1] - sign_at[0], (sign_at[1] - sign_at[0]) * 84 / 440, art, 'name')
            m = 8 if level < 2 else 1
            for k in range(m):                                           # glass front under a canopy
                w = (l - 8) / m
                st.part(level, s(4 + w * (k + 0.5))).box((4 + w * (k + 0.5), g + 1.5, 0.03), (w - 0.15, 2.9, 0.08), 'glass', matrix=M)
            st.part(level, s(l / 2)).box((l / 2, g + 3.4, 1.2), (l - 4, 0.45, 2.6), 'awning_red', shade=0.9, matrix=M)
    report(st)
    st.save(art, ao=1.4)


def hall():
    """Tall windowless block clad in big white tiles beside the down platform track at Ozone."""
    st = Set('ozone_hall', 3085, 3176)
    g = -1.3
    low = Block(st, [(3090.5, 9.8), (3167.2, 9.3), (3167.4, 29.4), (3090.6, 29.9)])
    high = Block(st, [(3092.0, 10.5), (3166.2, 10.0), (3166.4, 28.7), (3092.1, 29.2)])
    annex = Block(st, [(3160.5, 11.7), (3170.4, 11.7), (3170.5, 18.3), (3160.6, 18.3)])
    ledge, top = 7.2, 39.5
    for level in LEVELS:
        stain = rain(81, 0.3)
        tile = lambda v: times(0.9, stain(v.x * 0.5 + v.z * 0.5, min(1, max(0, 1 - (v.y - g) / top)) * 0.5))
        low.wall(level, g - 2.5, g + ledge, 'panel_white', tile, long=10)
        low.wall(level, g + ledge, g + ledge + 0.35, 'concrete', 1.3, inset=-0.08)
        low.cap(level, g + ledge + 0.35, 'concrete', 1.1)
        high.wall(level, g + ledge, g + top, 'panel_white', tile, long=10)
        high.wall(level, g + top, g + top + 0.4, 'aluminium', 1.0, inset=-0.06)
        high.cap(level, g + top - 1.0, 'concrete', 0.9)
        annex.wall(level, g - 2.5, g + top + 3.0, 'panel_white', tile, long=10)
        annex.cap(level, g + top + 3.0, 'concrete', 1.0)
        for block, y0, y1 in ((low, g - 1.0, g + ledge), (high, g + ledge + 0.35, g + top)):
            for i, a, b, sa, sb in block.edges():
                M, l = block.frame(i)
                s = lambda x: sa + (sb - sa) * x / l
                near = i == block.facing(3130, 0)
                if level == 0 and (near or l < 30):                      # joints of the tiles, 0.75 m apart
                    n, m = round(l / 0.75), round((y1 - y0) / 0.75)
                    for k in range(1, n):
                        x = l * k / n
                        flat(st.part(0, s(x)), [M @ Vector((x - 0.011, y0, 0.006)), M @ Vector((x + 0.011, y0, 0.006)), M @ Vector((x + 0.011, y1, 0.006)), M @ Vector((x - 0.011, y1, 0.006))], 'paint_grey', 0.5)
                    parts = max(1, round(l / 20))
                    for k in range(1, m):
                        y = y0 + (y1 - y0) * k / m
                        for j in range(parts):
                            x0, x1 = l * j / parts, l * (j + 1) / parts
                            flat(st.part(0, s((x0 + x1) / 2)), [M @ Vector((x0, y - 0.011, 0.006)), M @ Vector((x1, y - 0.011, 0.006)), M @ Vector((x1, y + 0.011, 0.006)), M @ Vector((x0, y + 0.011, 0.006))], 'paint_grey', 0.5)
                elif level == 1:                                         # every fourth joint, a little wider
                    n, m = round(l / 3), round((y1 - y0) / 3)
                    for k in range(1, n):
                        x = l * k / n
                        flat(st.part(1, s(x)), [M @ Vector((x - 0.03, y0, 0.01)), M @ Vector((x + 0.03, y0, 0.01)), M @ Vector((x + 0.03, y1, 0.01)), M @ Vector((x - 0.03, y1, 0.01))], 'paint_grey', 1.1)
                if l < 30 or block is low:
                    continue
                for c, f in enumerate((0.1, 0.24, 0.45, 0.62, 0.8, 0.92)):       # pairs of windows with upright louvres
                    for r in range(5):
                        if (c * 3 + r * 5 + i) % 4 == 1 or (level == 2 and (c + r) % 2):
                            continue
                        x, y, w, h = l * f, g + 9.6 + 6.0 * r, 1.5, 2.3
                        for dx in (0, 1.7) if (c + r) % 3 else (0,):
                            p = st.part(level, s(x))
                            p.box((x + dx, y + h / 2, 0.0), (w, h, 0.05), 'room_dark', matrix=M)
                            if level < 2:
                                p.box((x + dx, y - 0.06, 0.05), (w + 0.12, 0.1, 0.14), 'aluminium', matrix=M)
                                p.box((x + dx, y + h + 0.05, 0.05), (w + 0.12, 0.1, 0.14), 'aluminium', matrix=M)
                            if level == 0:
                                for k in range(9):
                                    p.box((x + dx - w / 2 + w * k / 8, y + h / 2, 0.06), (0.045, h, 0.11), 'aluminium', matrix=M)
        if level < 2:                                                    # plant on the roof behind a screen
            for s, o, w, d, h in ((3112, 22, 8, 10, 3), (3130, 21, 10, 12, 2.4), (3146, 18, 4, 8, 3.4), (3135, 13, 7, 2.4, 2)):
                Block(st, [(s - w / 2, o - d / 2), (s + w / 2, o - d / 2), (s + w / 2, o + d / 2), (s - w / 2, o + d / 2)]).wall(level, g + top - 1, g + top + h, 'panel_grey', 1.3)
    report(st)
    st.save(ao=1.6)


VIOLET, ORANGE, REDDISH, PALE, WHITE = (0.315, 0.270, 0.310), (0.475, 0.262, 0.182), (0.385, 0.165, 0.125), (0.60, 0.615, 0.66), (0.93, 0.93, 0.92)     # shares of 'wall_tint'


def flats():
    """The two tall blocks of flats left of the line just west of Kachigawa station: 15 floors, balconies between red brown piers to the south,
    violet, orange and red tiles toward the station (photograph of the station, 2023-01). The sides turned away are estimates."""
    st = Set('kachigawa_flats', 8180, 8215)
    g, n, H = -6.85, 15, 2.84
    top = g + 0.6 + n * H
    for name, ring in (('south', [(8186.6, 11.6), (8208.3, 11.1), (8208.5, 29.0), (8187.0, 29.3)]), ('north', [(8190.2, 33.6), (8207.8, 33.0), (8205.6, 56.8), (8191.0, 56.6)])):
        b = Block(st, ring)
        south, east, west = b.facing(8197, -60), b.facing(8260, 30), b.facing(8120, 30)
        for level in LEVELS:
            b.cap(level, top + 0.2, 'concrete', 1.0)
            b.wall(level, top, top + 1.1, 'wall_tint', PALE, long=40)
            for i in range(4):
                M, l = b.frame(i)
                p = st.part(level, 8198)
                box = lambda x0, x1, y0, y1, z0, z1, mat, shade=1.0: p.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat, shade=shade, matrix=M)
                face = lambda x0, x1, y0, y1, z, mat, shade=1.0: flat(p, [M @ Vector(c) for c in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))], mat, shade)
                trim = lambda x0, x1, y0, y1, z0, z1, mat, shade=1.0: face(x0, x1, y0, y1, z1, mat, shade)
                if i == south:                                           # balconies between piers
                    bays = 3
                    face(0, l, g - 1, top, -1.5, 'wall_tint', (0.34, 0.33, 0.33))
                    for x in (0, l):
                        box(x - (0 if x == 0 else 0.9), x + (0.9 if x == 0 else 0), g - 1, top + 1.1, -1.6, 0, 'wall_tint', PALE)
                    for k in range(1, bays):
                        box(l * k / bays - 0.55, l * k / bays + 0.55, g - 1, top, -1.5, 0.1, 'wall_tint', ORANGE if level < 2 else (0.5, 0.2, 0.12))
                    for f in range(n + 1):
                        y = g + 0.6 + f * H
                        for k in range(bays):
                            x0, x1 = l * k / bays + (0.55 if k else 0.9), l * (k + 1) / bays - (0.55 if k < bays - 1 else 0.9)
                            (box if level == 0 else trim)(x0, x1, y - 0.25, y + (1.05 if f < n else 0.1), -0.14, 0.02, 'wall_tint', WHITE)
                            if level < 2:
                                box(x0, x1, y - 0.25, y - 0.08, -1.5, -0.14, 'wall_tint', (0.7, 0.7, 0.69))
                            if level < 2 and f < n:
                                for q in (0.28, 0.72):                   # windows at the back, a screen between two flats
                                    c = x0 + (x1 - x0) * q
                                    trim(c - 1.25, c + 1.25, y, y + 2.05, -1.5, -1.45, 'glass')
                                    if level == 0:
                                        for e in (-1.27, 0, 1.27):
                                            trim(c + e - 0.025, c + e + 0.025, y, y + 2.08, -1.46, -1.42, 'aluminium')
                                        trim(c - 1.27, c + 1.27, y + 2.05, y + 2.1, -1.46, -1.42, 'aluminium')
                                if level == 0 and (f * 7 + k * 3) % 5 < 2:
                                    c = x0 + 1.0
                                    box(c - 0.4, c + 0.4, y + 0.02, y + 0.62, -1.3, -1.0, 'appliance')
                    continue
                if i not in (east, west):
                    face(0, l, g - 1, top, 0, 'wall_tint', VIOLET)
                    continue
                # from the right edge of the photograph: recessed balconies in orange, then windows in violet, a pale corner at the south
                flip = (b.P[i] - st.point(8197, 0, b.P[i].y)).length > (b.P[(i + 1) % 4] - st.point(8197, 0, b.P[i].y)).length
                X = (lambda x: l - x) if flip else (lambda x: x)
                span = lambda a, c: (min(X(a), X(c)), max(X(a), X(c)))
                rep = (0.0,) if name == 'south' else (0.0, l / 2)
                wide = l if name == 'south' else l / 2
                face(0, l, g - 1, g + 0.6, 0, 'wall_tint', REDDISH)
                if level == 2:
                    k = wide / 17.9
                    Y = lambda f: g + 0.6 + f * H
                    for r in rep:
                        c0 = 1.9 * k if r == 0 else 0.0
                        for x0, x1, f0, f1, mat in ((c0, wide, 0, 3, REDDISH), (c0, 9.4 * k, 3, n, VIOLET), (9.4 * k, wide, 3, 12, ORANGE), (9.4 * k, wide, 12, n, VIOLET), (0, c0, 0, n, PALE)):
                            if x1 > x0:
                                face(*span(r + x0, r + x1), Y(f0), Y(f1), 0, 'wall_tint', mat)
                        for f in range(n):
                            face(*span(r + 12.6 * k, r + 15.4 * k), Y(f) + 1.1, Y(f) + 2.35, 0.03, 'room_dark', 2.2)
                            face(*span(r + 4.5 * k, r + 6.6 * k), Y(f) + 0.45, Y(f) + 2.25, 0.03, 'panel_grey', 1.35)
                    continue
                for f in range(n):
                    y = g + 0.6 + f * H
                    main = REDDISH if f < 3 else VIOLET
                    side = REDDISH if f < 3 else ORANGE if f < 12 else VIOLET
                    for r in rep:
                        k = wide / 17.9
                        corner, start, rec0, rec1 = 1.9 * k if r == 0 else 0.0, 9.4 * k, 12.6 * k, 15.4 * k
                        if corner:
                            face(*span(r, r + corner), y, y + H, 0, 'wall_tint', PALE)
                        face(*span(r + corner, r + start), y, y + H, 0, 'wall_tint', main)
                        face(*span(r + start, r + rec0), y, y + H, 0, 'wall_tint', side)
                        face(*span(r + rec1, r + wide), y, y + H, 0, 'wall_tint', side)
                        # recess with a light railing
                        face(*span(r + rec0, r + rec1), y + 2.35, y + H, 0, 'wall_tint', side)
                        face(*span(r + rec0, r + rec1), y, y + 2.35, -1.3 if level < 2 else 0.0, 'room_dark', 2.2)
                        if level < 2:
                            for e in (rec0, rec1):
                                a, c = span(r + e - 0.02, r + e + 0.02)
                                p.loft([[M @ Vector((a, y, -1.3)), M @ Vector((a, y, 0))], [M @ Vector((a, y + 2.35, -1.3)), M @ Vector((a, y + 2.35, 0))]], 'wall_tint', tuple(0.7 * v for v in side), closed=False)
                                p.loft([[M @ Vector((a, y, 0)), M @ Vector((a, y, -1.3))], [M @ Vector((a, y + 2.35, 0)), M @ Vector((a, y + 2.35, -1.3))]], 'wall_tint', tuple(0.7 * v for v in side), closed=False)
                                # * v for v in side))
                            a, c = span(r + rec0, r + rec1)
                            flat(p, [M @ Vector(v) for v in ((a, y + 2.35, 0), (c, y + 2.35, 0), (c, y + 2.35, -1.3), (a, y + 2.35, -1.3))], 'concrete', 0.5, both=True)
                            (box if level == 0 else trim)(*span(r + rec0, r + rec1), y - 0.02, y + 0.1, -1.3, 0.02, 'wall_tint', (0.6, 0.6, 0.6))
                            trim(*span(r + rec0 + 0.3, r + rec1 - 0.5), y + 0.1, y + 2.1, -1.29, -1.25, 'glass')
                            (box if level == 0 else trim)(*span(r + rec0, r + rec1), y + 1.12, y + 1.18, -0.06, 0.0, 'aluminium')
                            if level == 0:
                                m = 15
                                for j in range(1, m):
                                    x = rec0 + (rec1 - rec0) * j / m
                                    trim(*span(r + x - 0.013, r + x + 0.013), y + 0.1, y + 1.14, -0.04, -0.02, 'aluminium')
                            else:
                                trim(*span(r + rec0, r + rec1), y + 0.1, y + 1.12, -0.05, -0.03, 'panel_white', 0.55)
                        # the big shuttered window, the narrow one beside the corner, the small one with a rail
                        for x0, x1, y0, y1, mat, shade in ((4.5, 6.6, 0.45, 2.25, 'panel_grey', 1.35), (2.3, 3.1, 0.75, 1.75, 'glass', 1.0), (9.9, 11.3, 0.75, 2.05, 'glass', 1.0)):
                            a, c = span(r + x0 * k, r + x1 * k)
                            trim(a, c, y + y0, y + y1, 0.0, 0.03, mat, shade)
                            if level == 0:
                                for u, v, yy0, yy1 in ((a - 0.05, a, y0 - 0.05, y1 + 0.05), (c, c + 0.05, y0 - 0.05, y1 + 0.05), (a, c, y0 - 0.05, y0), (a, c, y1, y1 + 0.05)):
                                    trim(u, v, y + yy0, y + yy1, 0.0, 0.07, 'aluminium')
                                if mat == 'panel_grey':                  # slats
                                    for j in range(1, 9):
                                        trim(a, c, y + y0 + (y1 - y0) * j / 9 - 0.01, y + y0 + (y1 - y0) * j / 9 + 0.01, 0.03, 0.045, 'panel_grey', 0.9)
                                elif x0 > 9:
                                    for j in range(3):
                                        trim(a, c, y + y0 + 0.15 + 0.28 * j, y + y0 + 0.18 + 0.28 * j, 0.1, 0.13, 'aluminium')
        if name == 'south':                                              # water tank and lift house on the roof, shops' low roof in pale blue round the foot
            for level in LEVELS:
                Block(st, [(8194, 18), (8200, 18), (8200, 25), (8194, 25)]).wall(level, top, top + 3.2, 'wall_tint', PALE)
                low = Block(st, [(8183.5, 8.7), (8210, 8.3), (8210, 12), (8183.5, 12)])
                low.wall(level, g - 1, g + 4.4, 'panel_white', 0.95)
                low.cap(level, g + 4.4, 'roof_blue', 1.6)
    report(st)
    st.save(ao=1.5)


def holders():
    """Two ball-shaped gas holders on the left before Shin-Moriyama."""
    st = Set('gas_holders', 4880, 4985)
    for s, o, r in ((4905, 212.5, 17.3), (4958.5, 216, 20.6)):
        base = -6.6
        C = st.point(s, o, base + 3.0 + r)
        for level in LEVELS:
            p = st.part(level, s)
            m, n = ((48, 24), (28, 14), (16, 8))[level]
            ring = [(r * math.sin(math.pi * k / n), -r * math.cos(math.pi * k / n)) for k in range(n + 1)]
            ring[0], ring[-1] = (0.01, -r), (0.01, r)
            p.lathe(ring, C, (0, 1, 0), 'panel_white', m, shade=lambda v: times(0.95 + 0.22 * (v.y - C.y) / r, (0.97, 1.05, 0.98)))
            legs = 12
            foot = C.y - r - 3.0
            for k in range(legs):
                a, b = 2 * math.pi * k / legs, 2 * math.pi * (k + 1) / legs
                q = lambda w, y, e=0.0: Vector((C.x + (r + e) * math.cos(w), y, C.z + (r + e) * math.sin(w)))
                p.rod(q(a, foot - 0.6), q(a, C.y + 0.8), 0.42, 'panel_white', (12, 7, 4)[level], shade=(0.95, 1.0, 0.95))
                if level < 2:
                    for u, v in ((a, b), (b, a)):
                        p.rod(q(u, foot + 0.6), q(v, C.y - 1.5), 0.07, 'panel_white', 4, shade=0.8, caps=False)
                    p.box(q(a, foot - 0.2), (1.5, 0.9, 1.5), 'concrete')
            if level == 2:
                continue
            last = None                                                  # stair round the upper half, platform on top
            for k in range(41 if level == 0 else 17):
                t = k / (40 if level == 0 else 16)
                lat, w = math.radians(2 + 80 * t), 0.6 + 2.4 * t
                e = r + 0.55
                v = C + Vector((e * math.cos(lat) * math.cos(w), e * math.sin(lat), e * math.cos(lat) * math.sin(w)))
                if last:
                    p.rod(last, v, 0.09, 'galvanized', 4, caps=False)
                    p.rod(last + UP * 1.1, v + UP * 1.1, 0.035, 'galvanized', 4, caps=False)
                    if level == 0:
                        p.rod(v, v + UP * 1.1, 0.025, 'galvanized', 3, caps=False)
                last = v
            p.rod(C + UP * (r + 0.1), C + UP * (r + 0.35), 2.6, 'galvanized', 16)
            for k in range(12):
                a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
                u, v = (C + Vector((2.5 * math.cos(w), r + 0.35, 2.5 * math.sin(w))) for w in (a, b))
                p.rod(u, u + UP * 1.1, 0.03, 'galvanized', 4)
                p.rod(u + UP * 1.1, v + UP * 1.1, 0.03, 'galvanized', 4)
    for level in (0, 1):                                                 # lift tower and bridge between them
        a, top = st.point(4929, 213, -7), st.point(4929, 213, 15)
        p = st.part(level, 4929)
        for x in (-1.3, 1.3):
            for z in (-1.3, 1.3):
                p.rod(a + Vector((x, 0, z)), top + Vector((x, 0, z)), 0.1, 'galvanized', 5)
        for k in range(9):
            y = a.y + (top.y - a.y) * k / 8
            for x0, z0, x1, z1 in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
                p.rod((a.x + 1.3 * x0, y, a.z + 1.3 * z0), (a.x + 1.3 * x1, y, a.z + 1.3 * z1), 0.05, 'galvanized', 4)
                if k < 8:
                    p.rod((a.x + 1.3 * x0, y, a.z + 1.3 * z0), (a.x + 1.3 * x1, y + (top.y - a.y) / 8, a.z + 1.3 * z1), 0.04, 'galvanized', 3)
        u, v = st.point(4921, 212.5, 13), st.point(4938.5, 215, 13)
        for h in (0, 1.1):
            p.rod(u + UP * h, v + UP * h, 0.12 if h == 0 else 0.04, 'galvanized', 4)
    report(st)
    st.save(ao=1.0)


def brewery():
    """Plant of the brewery right of the line: car park on two floors, basins for the waste water, pipes."""
    st = Set('brewery', 6108, 6378)
    g = -2.5
    park = Block(st, [(6114.6, -26.8), (6151.3, -27.0), (6179.6, -36.1), (6177.8, -68.8), (6115.3, -67.2)])
    block = Block(st, [(6190.4, -38.4), (6239.2, -32.4), (6242.0, -66.0), (6195.5, -70.0)])
    back = Block(st, [(6195.5, -70.0), (6242.0, -66.0), (6242.1, -78.1), (6196.6, -84.1)])
    pools = Block(st, [(6289.2, -25.4), (6330.2, -25.4), (6330.0, -49.4), (6289.5, -49.4)])
    pool = Block(st, [(6330.2, -26.8), (6351.6, -27.2), (6351.2, -49.6), (6330.0, -49.4)])
    for level in LEVELS:
        stain = rain(66, 0.55)
        grey = lambda v: times(1.15, stain(v.x * 0.7 + v.z * 0.7, 0.55))
        top = decks(st, level, park, g, 2, 0.4, 3.1)
        park.cap(level, top, 'concrete', 1.0)
        block.wall(level, g - 1.5, g + 9.0, 'concrete', grey, long=12)
        block.cap(level, g + 8.0, 'concrete', 0.8)
        back.wall(level, g - 1.5, g + 11.5, 'panel_cream', 1.05, long=12)
        back.cap(level, g + 11.5, 'panel_cream', 0.95)
        pools.wall(level, g - 2.5, g + 4.6, 'concrete', grey, long=12)
        pools.cap(level, g + 4.6, 'concrete', 0.9)
        pool.wall(level, g - 2.5, g + 5.6, 'concrete', grey, long=12)
        pool.cap(level, g + 4.8, 'room_dark', 2.0)
        for s, o, r, h, lid in ((6206.5, -49.5, 11.6, 10.4, 'paving_red'), (6230.5, -46.5, 11.6, 10.4, 'room_dark'), (6281, -39, 5.6, 2.6, 'roof_mint'), (6368.5, -45, 12.0, 4.5, 'room_dark')):
            C, p = st.point(s, o, g), st.part(level, s)
            n = (40, 22, 12)[level]
            p.lathe([(r, -2.5), (r, h), (r - 0.35, h), (r - 0.35, h - 0.9), (0.01, h - 0.9)], C, (0, 1, 0), 'concrete', n, shade=grey)
            p.rod(C + UP * (h - 0.88), C + UP * (h - 0.8), r - 0.4, lid, n, shade=1.2)
            if level < 2:                                                # bridge over the basin with its rails
                a, b = st.point(s - r, o, g + h + 0.1), st.point(s + r, o, g + h + 0.1)
                m = (a + b) / 2
                for e in (-0.5, 0.5):
                    w = (b - a).cross(UP).normalized() * e
                    p.rod(a + w, b + w, 0.1, 'steel_cream', 4)
                    p.rod(a + w + UP * 1.1, b + w + UP * 1.1, 0.03, 'steel_cream', 4)
                    for k in range(9):
                        q = a.lerp(b, k / 8) + w
                        p.rod(q, q + UP * 1.1, 0.025, 'steel_cream', 3)
                p.rod(m - UP * 0.6, m + UP * 1.6, 0.9, 'rust_light', 10)
            if level == 0:                                               # railing round the rim
                for k in range(36):
                    u, v = (C + Vector((r * math.cos(w), h, r * math.sin(w))) for w in (2 * math.pi * k / 36, 2 * math.pi * (k + 1) / 36))
                    p.rod(u, u + UP * 1.1, 0.02, 'galvanized', 3)
                    for y in (0.55, 1.1):
                        p.rod(u + UP * y, v + UP * y, 0.018, 'galvanized', 3, caps=False)
        for i, a, b, sa, sb in park.edges():                             # cars on the roof seen over the parapet are left out: higher than the eye
            pass
        # white pipes and vessels before the two basins
        for s, o, r, h in ((6212, -33.5, 1.3, 13.5), (6216, -33.0, 1.3, 13.5), (6220, -32.0, 1.6, 12.0), (6225, -31.0, 1.1, 14.5), (6229, -30.5, 1.1, 14.5), (6236, -32.0, 1.4, 11.0)):
            C, p = st.point(s, o, g), st.part(level, s)
            p.lathe([(r, -1.5), (r, h), (r * 0.6, h + r * 0.5), (0.01, h + r * 0.6)], C, (0, 1, 0), 'panel_white', (20, 10, 6)[level], shade=1.1)
            if level == 0:
                for k in range(1, int(h / 1.9)):
                    p.rod(C + UP * 1.9 * k, C + UP * (1.9 * k + 0.07), r + 0.03, 'galvanized', 20)
        if level < 2:
            for y in (3.2, 6.6, 9.4):
                for d in (0.0, 0.45, 0.9):
                    last = None
                    for s, o in ((6209, -35.4), (6214, -31.2), (6224, -29.2 - d * 0.3), (6234, -29.5), (6239.5, -33.0), (6240.8, -44)):
                        q = st.point(s, o - d * 0.2, g + y + d)
                        if last:
                            st.part(level, s).rod(last, q, 0.13, 'panel_white' if d else 'galvanized', 8 if level == 0 else 5, shade=1.05)
                        last = q
        for s0, s1, o0, o1, h in ((6251, 6262.5, -42, -50, 5.2), (6251, 6262.5, -52, -60, 3.6), (6271.5, 6280.5, -48.5, -60, 4.2), (6286.5, 6289, -43, -48.5, 3.4)):
            b = Block(st, [(s0, o0), (s1, o0), (s1, o1), (s0, o1)])
            b.wall(level, g - 2, g + h, 'panel_white', 1.05)
            b.cap(level, g + h, 'roof_white', 0.9)
        for k in range(4):                                               # covers of the long basins
            for o in (-31, -43.5):
                s = 6291.4 + 10.2 * k
                b = Block(st, [(s, o - 5), (s + 6.4, o - 5), (s + 6.4, o + 5), (s, o + 5)])
                b.wall(level, g + 4.6, g + 5.9, 'panel_white', 1.05)
                b.cap(level, g + 5.9, 'roof_white', 0.95)
        if level < 2:                                                    # pipe bridge along the works road
            for s in range(6246, 6372, 9):
                for o in (-60.6, -62.4):
                    st.part(level, s).rod(st.point(s, o, g - 2), st.point(s, o, g + 5.2), 0.12, 'galvanized', 6 if level == 0 else 4)
                st.part(level, s).rod(st.point(s, -60.4, g + 4.6), st.point(s, -62.6, g + 4.6), 0.1, 'galvanized', 4)
                if s + 9 < 6378:
                    for k in range(5):
                        o, y = -60.7 - 0.4 * k, g + 4.85
                        st.part(level, s).rod(st.point(s, o, y), st.point(s + 9, o, y), 0.15, ('panel_white', 'galvanized', 'panel_white', 'roof_mint', 'galvanized')[k], 8 if level == 0 else 4)
    report(st)
    st.save(ao=1.4)


def dome():
    """Nagoya Dome: 229.6 m across and 66.9 m high (public figures)."""
    st = Set('nagoya_dome', 2560, 2850)
    C = st.point(2700, -941, 0)
    C.y -= 2.0
    p = st.part(2, 2700)
    n = 72
    wall, high, R = 22.0, 66.9, 114.8
    r1 = 104.0
    ball = (r1 * r1 + (high - wall - 3) ** 2) / (2 * (high - wall - 3))
    p.lathe([(R, -4), (R, wall - 7)], C, (0, 1, 0), 'panel_grey', n, shade=1.05)
    p.lathe([(R - 1.5, wall - 7), (R - 1.5, wall - 3.5)], C, (0, 1, 0), 'room_dark', n, shade=2.0)
    p.lathe([(R, wall - 3.5), (R, wall), (r1 + 1.5, wall + 1.6), (r1 + 1.5, wall + 3)], C, (0, 1, 0), 'panel_white', n, shade=0.95)
    cap = [(r1 * math.cos(k), 0) for k in (0,)]
    curve = lambda r: wall + 3 + math.sqrt(ball * ball - r * r) - (ball - (high - wall - 3))
    rs = [r1, 90, 76, 62, 48, 36]
    p.lathe([(r, curve(r)) for r in rs], C, (0, 1, 0), 'panel_white', n, shade=lambda v: 0.98 + 0.05 * math.sin(v.x * 0.9) * math.sin(v.z * 0.9))
    p.lathe([(r, curve(r)) for r in (36, 24, 12, 0.01)], C, (0, 1, 0), 'panel_grey', 30, shade=0.62)    # glass in the middle
    st.save(levels=(45, 250, 7000))


def skyline():
    """Towers round Nagoya station, 6 to 11 km off from the bridges: only their outlines. Heights are public figures, places ±40 m."""
    import geo
    down = line.load()['down']
    towers = [  # name, latitude, longitude, height, half width x, z, turn in degrees, look
        ('JR Central Towers, offices', 35.17155, 136.88305, 245, 23, 23, 12, 'round'), ('JR Central Towers, hotel', 35.17035, 136.88245, 226, 23, 23, 12, 'round'),
        ('JR Central Towers, base', 35.1709, 136.8829, 88, 95, 32, 78, 'pale'), ('JR Gate Tower', 35.17245, 136.88355, 220, 27, 30, 12, 'glass'),
        ('Midland Square', 35.17025, 136.88520, 247, 20, 34, 12, 'glass'), ('JP Tower', 35.17345, 136.88325, 196, 24, 30, 12, 'glass'),
        ('Dai Nagoya Building', 35.17195, 136.88500, 174, 28, 30, 12, 'glass'), ('Lucent Tower', 35.17490, 136.88170, 180, 26, 26, 12, 'glass'),
        ('Spiral Towers', 35.16835, 136.88490, 170, 19, 19, 0, 'twist'), ('Global Gate', 35.16270, 136.88350, 170, 27, 27, 0, 'glass'),
        ('TV Tower', 35.17235, 136.90835, 180, 9, 9, 0, 'mast'),
    ]
    st = Set('skyline', 0, 100)
    p = st.part(2, 50)
    O = st.origin
    for name, la, lo, h, a, b, turn, look in towers:
        E, N = geo.en(la, lo)
        C = Vector((E - geo.E0 - O[0], 2.0 - O[1], geo.N0 - N - O[2]))
        M = Matrix.Translation(C) @ Matrix.Rotation(math.radians(turn), 4, 'Y')
        mat = {'pale': ('panel_cream', 1.05), 'round': ('panel_cream', 1.1), 'glass': ('panel_grey', 0.75), 'twist': ('panel_grey', 1.0), 'mast': ('panel_grey', 0.8)}[look]
        if look == 'round':
            p.lathe([(a, 0), (a, h - 14), (a * 0.82, h - 14), (a * 0.82, h)], C, (0, 1, 0), mat[0], 20, shade=mat[1])
        elif look == 'mast':
            for s in (-1, 1):
                for t in (-1, 1):
                    p.rod(C + Vector((s * 18, 0, t * 18)), C + Vector((s * 4, 90, t * 4)), 1.2, mat[0], 4)
            p.box((0, 95, 0), (12, 8, 12), mat[0], matrix=M)
            p.rod(C + Vector((0, 90, 0)), C + Vector((0, 180, 0)), 3.0, mat[0], 5, r2=0.6)
        elif look == 'twist':
            rings = []
            for k in range(11):
                y, w, f = h * k / 10, math.radians(12 * k), 1 - 0.035 * k
                rings.append([C + Vector((a * f * math.cos(w + c), y, a * f * math.sin(w + c))) for c in (math.radians(360 - 30 * j) for j in range(12))])
            p.loft(rings, mat[0], shade=mat[1])
        else:
            p.box((0, h / 2, 0), (2 * a, h, 2 * b), mat[0], shade=lambda v: mat[1] * (0.92 + 0.16 * (v.y - C.y) / h), matrix=M)
            if look == 'glass':
                p.box((0, h + 2, 0), (2 * a - 10, 6, 2 * b - 10), mat[0], shade=mat[1] * 0.8, matrix=M)
    st.save(levels=(45, 250, 16000))


def build():
    for f in (shop, amusement, hall, flats, holders, brewery, dome, skyline):
        f()
