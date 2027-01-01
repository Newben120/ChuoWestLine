"""神領車両区: retaining wall, sheds, office, number boards and what stands between the tracks (notes/stations_east.md chapter 4;
aerial view 2020, photographs 2011, 2020-03 and 2023-04). The beams of the overhead line are in data/catenary.json (yards)."""
import math

from mathutils import Matrix, Vector

from lib.atlas import Atlas, box, text
from lib.sets import Set
from sets._station_east import UP, flat, gable, hedge, ibeam, ribs, slab, tone, truss, window
from sets.lineside_kit import Land, fence, rain, report, smooth, swept, tufts

LEVELS = (0, 1, 2)
WALL = [(12905, 17.0), (12935, 15.6), (12965, 13.6), (12990, 12.45), (13262, 12.4), (13284, 13.9)]          # s, face of the retaining wall
BANK = [(13655, 12.2), (13691, 9.3), (13741, 8.6), (13791, 8.1), (13860, 7.9)]
# tracks 1 to 14, from the wall to the north
TRACKS = ['t073', 't056', 't063', 't060', 't065', 't061', 't064', 't055', 't098', 't066', 't074', 't067', 't068', 't070']
GREEN = lambda k: (k * 0.86, k * 0.97, k * 0.80)


def along(points, s):
    """Straight between the points."""
    for (a, u), (b, v) in zip(points, points[1:]):
        if s <= b:
            return u + (v - u) * max(0.0, (s - a) / (b - a))
    return points[-1][1]


def pictures():
    a = Atlas(1024)
    for n in range(1, 15):
        a.draw(f'n{n}', 62, 68, lambda d, w, h, n=n: (box(d, 1, 1, w - 1, h - 1, (238, 240, 238)), text(d, (w / 2, h / 2), str(n), 'latin_bold', 50, (22, 22, 24), spacing=-0.05)))

    def lamp(d, w, h):                                                   # red lamps that form 入
        box(d, 0, 0, w, h, (14, 13, 13))
        for p, q in (((0.50, 0.20), (0.16, 0.84)), ((0.36, 0.20), (0.50, 0.20)), ((0.46, 0.42), (0.86, 0.84))):
            n = 11
            for i in range(n + 1):
                x, y = w * (p[0] + (q[0] - p[0]) * i / n), h * (p[1] + (q[1] - p[1]) * i / n)
                box(d, x - 2.3, y - 2.3, x + 2.3, y + 2.3, (255, 62, 40), 2.3)
    a.draw('in_lamp', 64, 56, lamp)
    a.draw('in_plate', 64, 70, lambda d, w, h: (box(d, 0, 0, w, h, (236, 236, 230)), text(d, (w / 2, h * 0.5), '入', 'bold', 44, (206, 34, 28))))

    def safety(d, w, h):
        box(d, 0, 0, w, h, (196, 208, 214))
        for x, c in ((0.08, '安'), (0.27, '全'), (0.73, '第'), (0.92, '一')):
            text(d, (w * x, h / 2), c, 'bold', h * 0.72, (30, 74, 120))
        g = (26, 132, 84)
        box(d, w * 0.5 - h * 0.13, h * 0.12, w * 0.5 + h * 0.13, h * 0.88, g)
        box(d, w * 0.5 - h * 0.38, h * 0.37, w * 0.5 + h * 0.38, h * 0.63, g)
    a.draw('safety', 420, 62, safety)
    a.draw('plus', 48, 48, lambda d, w, h: (box(d, 0, 0, w, h, (20, 21, 22)), box(d, w * 0.38, h * 0.08, w * 0.62, h * 0.92, (240, 240, 236)), box(d, w * 0.08, h * 0.38, w * 0.92, h * 0.62, (240, 240, 236))))
    return a.pack()


# ---- the edge toward the main line --------------------------------------------------------------------------------------

def edges(st, land):
    top = lambda s: max(land.at(s, along(WALL, s) + 7.5), -0.4) + 0.06
    a, b = WALL[0][0], WALL[-1][0]
    stain = rain(5, 0.62)
    face = lambda s: (lambda o, t: [(o + 0.36, t - 0.3), (o + 0.36, t), (o + 0.1, t), (o + 0.05, (t - 1.1) / 2), (o, -1.1)])(along(WALL, s), top(s))
    swept(st, LEVELS, a, b, face, 'concrete', step=3.0, shade=lambda s, i: stain(s, (0, 0, 0.1, 0.5, 1)[i]) if i > 1 else 1.0)
    swept(st, (0, 1), a, b, lambda s: (lambda o, t: [(o + 4.2, land.at(s, o + 4.6) + 0.03), (o + 1.6, t - 0.06), (o + 0.34, t - 0.1)])(along(WALL, s), top(s)), 'ballast_old', step=6.0,
          shade=lambda s, i: 1.35 + 0.3 * tone(round(s), i))
    fence(st, 0, lambda s: (along(WALL, s) + 0.23, top(s)), a + 1, b - 1, 1.1, 'mesh_green', 'mesh_green', 2.0, 2, 2.6)
    fence(st, 1, lambda s: (along(WALL, s) + 0.23, top(s)), a + 1, b - 1, 1.1, 'mesh_green', 'mesh_green', 2.0)
    for s in (12990.0, 13042, 13094, 13146, 13198, 13250):                # joints and pipes that let the water out
        for k in range(12):
            q = s + 4.3 * k
            if a < q < b - 2:
                st.part(0, q).rod(st.point(q, along(WALL, q) - 0.05, top(q) - 0.95), st.point(q, along(WALL, q) + 0.3, top(q) - 0.9), 0.045, 'concrete_dark', 7)
    tufts(st, 0, a, b, lambda s: (along(WALL, s) + 0.75, top(s) - 0.06), each=0.5, high=0.5, seed=3)
    tufts(st, 0, a, b, lambda s: (along(WALL, s) - 0.3, land.at(s, along(WALL, s) - 0.6)), each=1.1, high=0.4, seed=4)
    # low wall with a hedge before the southern shed
    a, b = BANK[0][0], BANK[-1][0]
    rise = lambda s: land.at(s, along(BANK, s) + 1.5) + 0.12
    swept(st, LEVELS, a, b, lambda s: (lambda o, t: [(o + 0.3, t - 0.3), (o + 0.28, t), (o + 0.05, t), (o, -1.0)])(along(BANK, s), rise(s)), 'concrete', step=4.0, shade=lambda s, i: stain(s, (0, 0, 0.1, 1)[i]) if i > 1 else 1.0)
    for level in LEVELS:
        hedge(st, level, a + 6, b - 14, lambda s: along(BANK, s) + 1.05, rise, 1.15, 0.95, seed=31)
        hedge(st, level, 13446, 13588, 18.4, lambda s: land.at(s, 18.4), 1.7, 1.5, seed=32)
    # white guard rail of the road inside
    for level in (0, 1):
        fence(st, level, lambda s: (21.3, land.at(s, 21.3)), 13442, 13590, 0.75, 'paint_white', 'paint_white', 3.0, 1)
        fence(st, level, lambda s: (78.6, land.at(s, 78.6)), 13000, 13418, 1.5, 'paint_grey', 'galvanized', 2.5, 6)


# ---- boards, lamps and signals ------------------------------------------------------------------------------------------

def boards(st, rects):
    def board(s, n, base, face, lamp=True):
        t = st.tracks[TRACKS[n - 1]]
        x, _, z = st.down.at(s)[0]
        k = t.nearest(x, z)[0]
        for _ in range(4):
            (px, _, pz), (tx, tz) = t.at(k)
            _, (dx, dz) = st.down.at(s)
            k -= ((px - x) * dx + (pz - z) * dz) * (1 if tx * dx + tz * dz > 0 else -1)
        (px, _, pz), _ = t.at(k)
        off = (px - x) * dz - (pz - z) * dx
        M = st.frame(s, off + 0.55 * face, base + 7.62) @ Matrix.Rotation(0 if face > 0 else math.pi, 4, 'Y')       # +z of M is where it can be read from
        for level in (0, 1):
            p = st.part(level, s)
            y = 0.5 if lamp else 0.1
            p.box((0, y + 0.31, 0), (0.56, 0.62, 0.035), 'plate_white', matrix=M)
            p.sheet([M @ Vector(c) for c in ((-0.27, y + 0.01, 0.02), (0.27, y + 0.01, 0.02), (0.27, y + 0.61, 0.02), (-0.27, y + 0.61, 0.02))], 'picture', rects[f'n{n}'])
            if lamp:
                T = M @ Matrix.Translation((0, 0.25, 0.05)) @ Matrix.Rotation(math.radians(14), 4, 'X')
                p.box((0, 0, 0), (0.52, 0.46, 0.2), 'paint_black', matrix=T)
                p.sheet([T @ Vector(c) for c in ((-0.23, -0.2, 0.104), (0.23, -0.2, 0.104), (0.23, 0.2, 0.104), (-0.23, 0.2, 0.104))], 'picture', rects['in_lamp'], shade=1.0)
                if level == 0:
                    p.box((0, 0.24, 0.2), (0.56, 0.02, 0.24), 'paint_black', matrix=T)
            if level == 0:
                for q in (-0.2, 0.2):
                    p.box((q, y / 2 + 0.05, -0.03), (0.03, y + 0.3, 0.03), 'galvanized', matrix=M)

    def flood(s, off, base, face):
        M = st.frame(s, off, base + 7.62) @ Matrix.Rotation(0 if face > 0 else math.pi, 4, 'Y')
        for level in (0, 1):
            p = st.part(level, s)
            T = M @ Matrix.Translation((0, 0.36, 0.05)) @ Matrix.Rotation(math.radians(30), 4, 'X')
            p.box((0, 0, 0), (0.46, 0.34, 0.2), 'appliance', matrix=T)
            p.box((0, 0, 0.105), (0.40, 0.28, 0.02), 'lamp_clear', matrix=T)
            if level == 0:
                p.box((0, 0.13, 0), (0.05, 0.3, 0.05), 'galvanized', matrix=M)
    for n in range(1, 14):
        board(13045, n, 1.5, -1, n > 2)
    for n in range(1, 9):
        board(13276, n, 1.0, 1, n > 2)
    for n in range(9, 15):
        board(13316, n, 0.9, 1)
    for s, base, face in ((13045, 1.5, -1), (13139, 1.3, 1), (13189, 1.2, -1), (13276, 1.0, 1), (13316, 0.9, -1), (13741, 0.6, -1), (13841, 0.25, 1)):
        for off in (18, 30.5, 44.5, 57, 70) if s < 13400 else (63, 73, 79):
            flood(s, off + 1.4, base, face)

    def mast(s, off, base, face):
        """Signal of the yard: three lamps behind a railing, on a concrete pole with a ladder."""
        foot = st.point(s, off, base - 0.75)
        for level in LEVELS:
            p = st.part(level, s)
            p.rod(foot, foot + UP * 8.2, 0.16, 'concrete_pole', (14, 8, 4)[level], r2=0.12)
            if level == 2:
                continue
            M = st.frame(s, off, base) @ Matrix.Rotation(0 if face > 0 else math.pi, 4, 'Y')
            p.box((0, 5.95, 0.24), (0.34, 1.25, 0.16), 'paint_black', bevel=0 if level else 0.04, matrix=M)
            for i, m in enumerate(('lens_dark', 'glow_red', 'lens_dark')):
                c = M @ Vector((0, 6.35 - 0.4 * i, 0.325))
                p.rod(c, c + (M.to_3x3() @ Vector((0, 0, 0.012))), 0.085, m, 12 if level == 0 else 6)
                if level == 0:
                    p.box((0, 6.35 - 0.4 * i + 0.11, 0.43), (0.24, 0.02, 0.22), 'paint_black', matrix=M)
            if level == 0:
                for q in (-0.19, 0.19):
                    p.rod(M @ Vector((q, -0.2, -0.24)), M @ Vector((q, 6.3, -0.24)), 0.018, 'galvanized', 5)
                for k in range(19):
                    p.rod(M @ Vector((-0.19, 0.1 + 0.32 * k, -0.24)), M @ Vector((0.19, 0.1 + 0.32 * k, -0.24)), 0.011, 'galvanized', 4)
                p.box((0, 5.15, 0.2), (0.9, 0.04, 0.95), 'galvanized', matrix=M)
                for h in (0.5, 0.95):
                    p.tube([M @ Vector(v) for v in ((-0.44, 5.15 + h, -0.25), (-0.44, 5.15 + h, 0.66), (0.44, 5.15 + h, 0.66), (0.44, 5.15 + h, -0.25))], 0.016, 'galvanized', 5)
                for x, z in ((-0.44, 0.66), (0.44, 0.66)):
                    p.rod(M @ Vector((x, 5.15, z)), M @ Vector((x, 6.1, z)), 0.016, 'galvanized', 5)
            p.box((0, 1.6, 0.2), (0.3, 0.5, 0.2), 'appliance', matrix=M)
    for s, off, base in ((13292, 30.9, 0.95), (13297, 44.4, 0.95), (13301, 53.4, 1.0)):
        mast(s, off, base, 1)
    mast(13012, 26, 1.55, -1)
    mast(13016, 39.3, 1.55, -1)


# ---- between the tracks -------------------------------------------------------------------------------------------------

def things(st, land, rects):
    """Cabinets, extinguishers, low signals, the crossing in front of the sheds."""
    gaps = [25.6, 30.7, 39.5, 44.6, 53.5, 66.4]
    for k in range(70):
        s, off = 13006 + 4.6 * k, gaps[int(6 * tone('gap', k))]
        up = land.at(s, off)
        kind = tone('kind', k)
        for level in (0, 1):
            p = st.part(level, s)
            M = st.frame(s, off, up)
            if kind < 0.34:
                h = 0.9 + 0.5 * tone('h', k)
                p.box((0, h / 2 + 0.1, 0), (0.45, h, 0.7), 'appliance', bevel=0.015 if level == 0 else 0, matrix=M)
                p.box((0, 0.05, 0), (0.6, 0.12, 0.85), 'concrete', matrix=M)
            elif kind < 0.5:
                p.box((0, 0.4, 0), (0.35, 0.8, 0.35), 'plastic_red', bevel=0.02 if level == 0 else 0, matrix=M)
            elif kind < 0.62:
                p.box((0, 0.42, 0), (0.4, 0.55, 0.4), 'plastic_blue', bevel=0.03 if level == 0 else 0, matrix=M)
            elif kind < 0.82:
                p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 1.05, 0)), 0.045, 'paint_yellow', 7 if level == 0 else 4)
            elif level == 0:                                             # short walk of boards
                p.box((0, 0.06, 0), (0.5, 0.06, 3.2), 'concrete', matrix=M)
    for s in (13005, 13016, 13080, 13105, 13189, 13276, 13316):           # striped guards on the stays
        for off in (26.2, 54.2):
            up = land.at(s, off)
            a, b = st.point(s + 1.3, off, up), st.point(s + 0.35, off, up + 2.1)
            for i in range(8):
                st.part(0, s).rod(a.lerp(b, i / 8), a.lerp(b, (i + 1) / 8), 0.055, 'paint_black' if i % 2 else 'paint_yellow', 7)
    # boards across the tracks with yellow edges, low signals and white crosses before the sheds
    for level in (0, 1):
        slab(st, level, 13620.8, 13623.2, 37.5, 60.5, land.at(13622, 48) - 0.2, 0.985, 'concrete', shade=1.05)
        for s in (13620.8, 13623.2):
            slab(st, level, s - 0.05, s + 0.05, 37.5, 60.5, 0.9, 0.995, 'plate_orange', shade=1.2)
    for off in (41.2, 46.3, 51, 56.6):
        s = 13606.0
        up = land.at(s, off)
        for level in (0, 1):
            p = st.part(level, s)
            M = st.frame(s, off, up) @ Matrix.Rotation(math.pi, 4, 'Y')
            p.box((0, 0.55, 0), (0.42, 0.62, 0.3), 'paint_black', bevel=0.03 if level == 0 else 0, matrix=M)
            p.box((0, 0.12, 0), (0.5, 0.26, 0.5), 'concrete', matrix=M)
            for y in (0.4, 0.7):
                p.rod(M @ Vector((0, y, 0.15)), M @ Vector((0, y, 0.17)), 0.075, 'lamp_clear' if y > 0.5 else 'lens_dark', 10 if level == 0 else 5)
            p.rod(M @ Vector((0.75, 0, 0)), M @ Vector((0.75, 1.0, 0)), 0.03, 'paint_white', 5)
            p.sheet([M @ Vector(c) for c in ((0.53, 0.72, 0.035), (0.97, 0.72, 0.035), (0.97, 1.16, 0.035), (0.53, 1.16, 0.035))], 'picture', rects['plus'])


def platforms(st, land):
    """Narrow yellow stages between the northern tracks, for cleaning the trains."""
    rail = [(13660, 0.9), (13700, 0.72), (13741, 0.5), (13792, 0.28), (13841, 0.1), (13940, -0.2)]
    for off, a, b in ((67.55, 13704, 13937), (73.1, 13704, 13937), (78.65, 13710, 13935)):
        n = round((b - a) / 2.5)
        for i in range(n):
            u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            mid, up = (u + v) / 2, along(rail, (u + v) / 2)
            M = st.frame(mid, off, up)
            l = v - u
            for level in LEVELS:
                p = st.part(level, mid)
                if level == 2:
                    if i % 4 == 0:
                        p.box((0, 1.0, l * 1.5), (0.95, 0.12, l * 4), 'galvanized', matrix=M)
                    continue
                p.box((0, 1.0, 0), (0.95, 0.06, l), 'galvanized', matrix=M)
                for x in (-0.46, 0.46):
                    p.box((x, 1.0, 0), (0.05, 0.11, l), 'paint_yellow', matrix=M)
                    p.rod(M @ Vector((x * 0.8, -0.7, l / 2)), M @ Vector((x * 0.8, 1.0, l / 2)), 0.035, 'paint_yellow', 6 if level == 0 else 3, caps=False)
                for y in (1.55, 2.05):
                    p.rod(M @ Vector((0, y, -l / 2)), M @ Vector((0, y, l / 2)), 0.022, 'paint_yellow', 6 if level == 0 else 3, caps=False)
                p.rod(M @ Vector((0, 1.0, l / 2)), M @ Vector((0, 2.05, l / 2)), 0.025, 'paint_yellow', 6 if level == 0 else 3, caps=False)
                if level == 0 and i % 6 == 3:                            # taps and hoses
                    p.box((0, 1.3, 0.3), (0.16, 0.5, 0.2), 'plastic_blue', bevel=0.02, matrix=M)
        for end, d in ((a, -1), (b, 1)):                                 # steps
            M = st.frame(end, off, along(rail, end))
            for level in (0, 1):
                for k in range(5):
                    st.part(level, end).box((0, 0.8 - 0.28 * k, d * (0.14 + 0.25 * k)), (0.9, 0.05, 0.26), 'galvanized', matrix=M)


# ---- sheds --------------------------------------------------------------------------------------------------------------

def sheet_wall(st, level, M, s_of, x, side, z0, z1, y0, y1, n, rows=2, ends=False):
    """Corrugated asbestos sheets on a long wall at x, seen from `side`; the upper row is greener."""
    for r in range(rows):
        a, b = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
        tint = (lambda k: GREEN(k)) if r == rows - 1 and rows > 1 else (lambda k: (k, k, k * 0.98))
        for i in range(n):
            u, v = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            k = 0.86 + 0.24 * tone('sheet', x, r, i)
            lo, hi = (v, u) if side > 0 else (u, v)
            p = st.part(level, s_of((u + v) / 2))
            ribs(p, M @ Vector((x, a - 0.04 * (r > 0), lo)), M @ Vector((x, a - 0.04 * (r > 0), hi)), M.to_3x3() @ Vector((side * 0.02 * (rows - r), b - a, 0)), 'slate_wall', 0.26, 0.035,
                 shade=lambda q, k=k, tint=tint: tint(k * (0.9 + 0.14 * math.sin(q.x * 2.3 + q.z * 2.1) * math.sin(q.y * 1.7 + q.x))), plain=level > 0)


def long_wall(st, level, M, s_of, x, side, z0, z1, bays, eave, rows, high=None):
    """Concrete foot, band of windows, sheets, a steel post at every bay."""
    step = (z1 - z0) / bays
    T = lambda z: M @ Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(90 * side), 4, 'Y')       # +z of it looks out of the wall
    for i in range(bays):
        u = z0 + step * i
        m = u + step / 2
        p = st.part(level, s_of(m))
        W = T(m)
        k = 0.72 + 0.2 * tone('foot', x, i)
        p.box((0, 0.3, -0.1), (step, 1.6, 0.24), 'concrete', shade=lambda q, k=k: k * (0.9 + 0.1 * math.sin(q.x * 3.1 + q.z * 2.7)), matrix=W)
        shut = tone('shut', x, i) > 0.86
        if shut:
            flat(p, [W @ Vector(c) for c in ((-step / 2, 1.1, 0), (step / 2, 1.1, 0), (step / 2, 2.85, 0), (-step / 2, 2.85, 0))], 'slate_wall', 0.95)
        else:
            window(p, W, -step / 2 + 0.25, 1.1, step - 0.5, 1.75, 11 if level == 0 else 4, 2 if level == 0 else 1, 'sash_white', 0.05 if level == 0 else 0.09, 0.12, level, shade=1.3 + 1.5 * tone('win', x, i))
            for q in (-1, 1):
                p.box((q * (step / 2 - 0.125), 1.97, -0.02), (0.25, 1.75, 0.06), 'slate_wall', matrix=W)
        if high:
            window(p, W, -step / 2 + 0.3, high, step - 0.6, 1.25, 7 if level == 0 else 3, 1, 'sash_white', 0.05 if level == 0 else 0.09, 0.1, level, shade=2.2 + 1.8 * tone('high', x, i))
        p.box((-step / 2, eave / 2 + 0.15, 0.1), (0.2, eave - 0.3, 0.14), 'pole_grey', shade=0.75, matrix=W)
        if level == 0 and i % 2:
            p.rod(W @ Vector((-step / 2 + 0.3, 0.1, 0.16)), W @ Vector((-step / 2 + 0.3, eave - 0.2, 0.16)), 0.05, 'gutter', 7)
    if high:
        sheet_wall(st, level, M, s_of, x + side * 0.03, side, z0, z1, 2.85, high, bays, 1)
        sheet_wall(st, level, M, s_of, x + side * 0.03, side, z0, z1, high + 1.25, eave, bays, 1)
    else:
        sheet_wall(st, level, M, s_of, x + side * 0.03, side, z0, z1, 2.85, eave, bays, rows)


def shed_roof(st, level, M, s_of, half, z0, z1, eave, ridge, bays, over=0.45, strips=((0.34, 1.0), (0.66, 1.0)), vent=None):
    step = (z1 - z0) / bays
    slope = (ridge - eave) / half
    for i in range(bays):
        u, v = z0 + step * i, z0 + step * (i + 1)
        u, v = u - (0.5 if i == 0 else 0), v + (0.5 if i == bays - 1 else 0)
        p = st.part(level, s_of((u + v) / 2))
        for side in (-1, 1):
            e = Vector((side * (half + over), eave - over * slope + 0.1, 0))
            lo, hi = (v, u) if side > 0 else (u, v)
            a, b = M @ (e + Vector((0, 0, lo))), M @ (e + Vector((0, 0, hi)))
            lift = M.to_3x3() @ Vector((-side * (half + over), (half + over) * slope, 0))
            ribs(p, a, b, lift, 'roof_white', 0.9, 0.04, 0.95 + 0.1 * tone('roof', i, side), plain=level > 0)
            flat(p, [b - UP * 0.08, a - UP * 0.08, a - UP * 0.08 + lift, b - UP * 0.08 + lift], 'slate_under', 0.5)
            flat(p, [a - UP * 0.14, b - UP * 0.14, b + UP * 0.02, a + UP * 0.02], 'gutter', 0.8)
            if level < 2 and i % 3 != 2:                                 # lights in the roof
                for t, w in strips:
                    n = (lift.cross(b - a)).normalized()
                    n = n if n.y > 0 else -n
                    d = lift.normalized()
                    c = lift * t + n * 0.06
                    flat(p, [a + c, b + c, b + c + d * w, a + c + d * w], 'slate_roof', 0.8)
        if vent and vent[0] <= (u + v) / 2 <= vent[1]:
            p.box((0, ridge + 0.5, (u + v) / 2), (1.5, 0.85, v - u), 'roof_dark', shade=0.8, matrix=M)
            p.box((0, ridge + 0.98, (u + v) / 2), (1.9, 0.12, v - u), 'roof_dark', shade=1.1, matrix=M)


def gable_end(st, level, M, s, end, half, eave, ridge, head, doors, z, panes=None, leaves=True, closed=()):
    """Wall with the doors. doors: [(from, to)] across, end: -1 toward Nagoya, 1 toward Nakatsugawa."""
    E = M @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(0 if end > 0 else math.pi, 4, 'Y')           # +z of it looks out
    q = lambda x, y, d=0.0: E @ Vector((x, y, d))
    span = [(end * a, end * b) if end > 0 else (-b, -a) for a, b in doors]
    span.sort()
    p = st.part(level, s)
    edges = [-half] + [v for d in span for v in d] + [half]
    roof = lambda x: eave + (ridge - eave) * (1 - abs(x) / half)
    fade = lambda k: (lambda v, k=k: k * (0.88 + 0.16 * math.sin(v.x * 1.7 + v.z * 1.3) * math.sin(v.y * 2.1)))
    for i in range(0, len(edges), 2):                                    # piers
        a, b = edges[i], edges[i + 1]
        if b - a > 0.05:
            ribs(p, q(a, 0), q(b, 0), UP * head, 'slate_wall', 0.26, 0.035, fade(0.92), plain=level > 0)
    n = 4 if level < 2 else 2
    for i in range(n):                                                   # the wide part above them
        a, b = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
        p.loft([[q(a, head), q(b, head)], [q(a, roof(a)), q(b, roof(b))]], 'slate_wall', fade(0.84 + 0.2 * tone('gable', s, i)), closed=False)
    if level == 0:
        w = half / round(half / 0.9)
        for i in range(1, round(2 * half / w)):                          # joints of the sheets
            x = -half + w * i
            if roof(x) - head > 0.3:
                p.box((x, (head + roof(x)) / 2, 0.02), (0.035, roof(x) - head - 0.1, 0.03), 'slate_wall', shade=0.72, matrix=E)
    p.box((0, head, 0.06), (2 * half, 0.22, 0.14), 'steel_rusty' if level < 2 else 'slate_wall', shade=0.9, matrix=E)
    for side in (-1, 1):                                                 # white edge of the roof
        a, b = Vector((side * (half + 0.45), eave - 0.45 * (ridge - eave) / half + 0.06, 0.42)), Vector((0, ridge + 0.06, 0.42))
        ibeam(p, E @ a, E @ b, 0.24, 0.06, 'paint_white', plain=True)
    if panes and level < 3:
        x0, x1, y0, y1 = panes
        window(p, E @ Matrix.Translation((0, 0, 0.1)), x0, y0, x1 - x0, y1 - y0, 10 if level == 0 else 5, 4 if level == 0 else 2, 'sash_silver', 0.05 if level == 0 else 0.09, 0.08, level, shade=3.2)
    for i, (a, b) in enumerate(span):
        if level == 2 or i in closed:
            flat(p, [q(a, 0, -0.06), q(b, 0, -0.06), q(b, head, -0.06), q(a, head, -0.06)], 'louvre' if i in closed else 'room_dark', 0.75 if i in closed else 1)
            if level < 2 and i in closed:
                for x in (a, (a + b) / 2, b):
                    p.box((x, head / 2, 0), (0.09, head, 0.1), 'louvre', shade=0.6, matrix=E)
            continue
        if not leaves:
            continue
        for x, d in ((a, -1), (b, 1)):                                   # leaves folded back along the way in
            L = E @ Matrix.Translation((x + d * 0.09, 0, 1.2))
            p.box((0, head / 2 + 0.05, 0), (0.05, head - 0.1, 2.3), 'panel_grey', shade=1.05, matrix=L)
            if level == 0:
                for z2 in (-1.1, 0, 1.1):
                    p.box((-d * 0.06, head / 2 + 0.05, z2), (0.07, head - 0.1, 0.06), 'galvanized', shade=0.8, matrix=L)
                m = 4
                for k in range(m):
                    y0, y1 = 0.1 + (head - 0.15) * k / m, 0.1 + (head - 0.15) * (k + 1) / m
                    for u, v in ((-1.1, 1.1), (1.1, -1.1)):
                        p.rod(L @ Vector((-d * 0.06, y0, u)), L @ Vector((-d * 0.06, y1, v)), 0.02, 'galvanized', 4, caps=False)
                    p.box((-d * 0.06, y0, 0), (0.06, 0.06, 2.24), 'galvanized', shade=0.8, matrix=L)
    return E


def inside(st, level, M, s_of, half, z0, z1, eave, tracks, bays):
    """Green floor, pits, posts, lamps: what one sees through the doors."""
    step = (z1 - z0) / bays
    for i in range(bays):
        u, v = z0 + step * i, z0 + step * (i + 1)
        m = (u + v) / 2
        p = st.part(level, s_of(m))
        q = lambda x, y, z: M @ Vector((x, y, z))
        dark = max(0.35, 1 - 0.13 * min(i, bays - 1 - i))                # less and less light toward the middle
        xs = [-half] + [w for t in tracks for w in (t - 0.5, t + 0.5)] + [half]
        for a, b in zip(xs[::2], xs[1::2]):
            flat(p, [q(b, -0.02, u), q(a, -0.02, u), q(a, -0.02, v), q(b, -0.02, v)], 'floor_green', 1.1 * dark)
        for t in tracks:
            flat(p, [q(t + 0.5, -0.45, u), q(t - 0.5, -0.45, u), q(t - 0.5, -0.45, v), q(t + 0.5, -0.45, v)], 'room_dark', 0.8 * dark)
            if level == 0:
                for d in (-0.52, 0.52):
                    p.box((t + d, -0.01, m), (0.09, 0.05, step), 'paint_yellow', shade=0.7 * dark, matrix=M)
        for side in (-1, 1):
            a, b = (u, v) if side < 0 else (v, u)
            x = side * (half - 0.25)
            flat(p, [q(x, 0, a), q(x, 0, b), q(x, eave, b), q(x, eave, a)], 'slate_under', 0.9 * dark)
        if level == 0:
            for x in [(a + b) / 2 for a, b in zip(tracks, tracks[1:])]:
                p.box((x, eave / 2, u), (0.22, eave, 0.22), 'mast_zinc', shade=0.8 * dark, matrix=M)
                p.box((x, 0.75, m), (0.7, 1.5, 1.3), 'appliance' if tone('bench', i, x) > 0.5 else 'mesh_green', shade=0.75 * dark, matrix=M)
            for t in tracks:
                p.box((t + 1.9, eave - 1.2, m), (0.1, 0.07, step * 0.55), 'glow_white', matrix=M)


def sheds(st, rects):
    # north: three tracks through it
    mid, zn = 13740.0, 109.0
    N = st.frame(mid, 48.0, 0.73)
    at = lambda z: mid + z
    EAVE, RIDGE, HEAD, B = 7.2, 9.7, 5.7, 31
    tracks = [-4.45, 0.55, 5.5]
    doors = [(t - 1.85, t + 1.85) for t in tracks]
    for level in LEVELS:
        if level == 2:
            n = 5
            for i in range(n):
                u, v = -zn + 2 * zn * i / n, -zn + 2 * zn * (i + 1) / n
                st.part(2, at((u + v) / 2)).box((0, EAVE / 2, (u + v) / 2), (18, EAVE, v - u), 'slate_wall', shade=GREEN(0.85), matrix=N)
            shed_roof(st, 2, N, at, 9.0, -zn, zn, EAVE, RIDGE, n, vent=(-90, 90))
        else:
            long_wall(st, level, N, at, 9.0, 1, -zn, zn, B, EAVE, 3 if level == 0 else 2)
            long_wall(st, level, N, at, -9.0, -1, -zn, zn, B, EAVE, 3 if level == 0 else 2)
            shed_roof(st, level, N, at, 9.0, -zn, zn, EAVE, RIDGE, B if level == 0 else 16, vent=(-88, 92))
            inside(st, level, N, at, 9.0, -zn, zn, EAVE, tracks, B if level == 0 else 16)
        for end in (-1, 1):
            E = gable_end(st, level, N, at(end * (zn - 0.5)), end, 9.0, EAVE, RIDGE, HEAD, doors, end * zn)
            if level < 2 and end < 0:
                p = st.part(level, at(-zn + 0.5))
                for t in tracks:                                          # 入 at every track
                    x = -t - 1.45
                    p.box((x, 4.75, 0.35), (0.6, 0.72, 0.28), 'plate_white', matrix=E)
                    p.sheet([E @ Vector(c) for c in ((x - 0.25, 4.45, 0.495), (x + 0.25, 4.45, 0.495), (x + 0.25, 5.05, 0.495), (x - 0.25, 5.05, 0.495))], 'picture', rects['in_plate'])
                for x in (-7.9, 2.0):
                    p.box((x, HEAD + 0.55, 0.3), (0.7, 0.5, 0.3), 'appliance', matrix=E)
                    p.box((x, HEAD + 0.5, 0.46), (0.6, 0.38, 0.02), 'lamp_clear', matrix=E)
    # south: wide and higher, close to the main line
    mid2, zs = 13770.5, 60.5
    S = st.frame(mid2, 25.3, 0.62)
    at2 = lambda z: mid2 + z
    EAVE2, RIDGE2, HEAD2, B2 = 8.6, 13.0, 5.7, 18
    for level in LEVELS:
        if level == 2:
            for i in range(3):
                u, v = -zs + 2 * zs * i / 3, -zs + 2 * zs * (i + 1) / 3
                p = st.part(2, at2((u + v) / 2))
                p.box((0, EAVE2 / 2, (u + v) / 2), (27.4, EAVE2, v - u), 'slate_wall', shade=0.86, matrix=S)
                p.box((-13.75, 2.0, (u + v) / 2), (0.05, 1.7, v - u - 0.6), 'room_dark', shade=2, matrix=S)
                p.box((-13.75, 6.0, (u + v) / 2), (0.05, 1.2, v - u - 0.6), 'room_dark', shade=3, matrix=S)
            shed_roof(st, 2, S, at2, 13.7, -zs, zs, EAVE2, RIDGE2, 3, vent=(-50, 50))
        else:
            long_wall(st, level, S, at2, -13.7, -1, -zs, zs, B2, EAVE2, 1, high=5.4)
            sheet_wall(st, level, S, at2, 13.7, 1, -zs, zs, 6.9, EAVE2, 9, 1)
            shed_roof(st, level, S, at2, 13.7, -zs, zs, EAVE2, RIDGE2, B2 if level == 0 else 9, vent=(-52, 52), strips=((0.24, 1.1), (0.5, 1.1), (0.76, 1.1)))
        for end in (-1, 1):
            doors2 = [(0.5, 4.5), (7.7, 11.7)] if end < 0 else [(7.5, 11.5)]
            E = gable_end(st, level, S, at2(end * (zs - 0.5)), end, 13.7, EAVE2, RIDGE2, HEAD2, doors2, end * zs, panes=(-4.5, 4.5, 8.9, 11.35), closed=(0, 1))
            p = st.part(level, at2(end * (zs - 0.5)))
            if level < 2:
                for x in ((6.6, 9.3) if end < 0 else (-9.3, -6.6, -3)):
                    window(p, E @ Matrix.Translation((0, 0, 0.09)), x, 6.2, 1.9, 1.35, 4 if level == 0 else 2, 2 if level == 0 else 1, 'sash_white', 0.06, 0.08, level, room='curtain', shade=0.9)
                for x in ((5.4, 10.4) if end < 0 else (-11.0, 1.0, 6.0)):
                    window(p, E @ Matrix.Translation((0, 0, 0.09)), x, 1.2, 2.2, 1.5, 4 if level == 0 else 2, 2 if level == 0 else 1, 'sash_white', 0.06, 0.08, level, shade=1.6)


# ---- the other buildings ------------------------------------------------------------------------------------------------

def office(st, rects):
    """Four floors; galleries and steel braces on the side of the line, 安全✚第一 on the eastern end."""
    mid = 13470.5
    M = st.frame(mid, 36.9, 0.62)
    HX, HZ, F, N = 9.6, 31.0, 3.3, 4
    TOP = F * N + 0.5
    wall = lambda k=1.0: (lambda v: k * (0.93 + 0.07 * math.sin(v.x * 0.9 + v.z * 1.1) * math.sin(v.y * 0.8)))
    out = lambda side: M @ Matrix.Translation((side * HX, 0, 0)) @ Matrix.Rotation(math.radians(90 * side), 4, 'Y')
    for level in LEVELS:
        cells = [(-HZ, -10.5), (-10.5, 10.5), (10.5, HZ)]
        for u, v in cells:
            p = st.part(level, mid + (u + v) / 2)
            p.box((0, TOP / 2, (u + v) / 2), (2 * HX - 0.3, TOP, v - u), 'office_blue', shade=wall(0.98), matrix=M)
            p.box((0, TOP + 0.03, (u + v) / 2), (2 * HX - 1, 0.06, v - u), 'paving_green', matrix=M)
            for x in (-HX + 0.1, HX - 0.1):
                p.box((x, TOP + 0.2, (u + v) / 2), (0.4, 0.5, v - u), 'office_blue', shade=1.0, matrix=M)
        bays, step = 12, 4.45
        z0 = -HZ + 1.0
        for side in (-1, 1):
            W = out(side)
            for i in range(bays if level < 2 else 3):
                w = step if level < 2 else step * 4
                c = z0 + w * (i + 0.5)
                p = st.part(level, mid + c)
                x = -side * c                                            # the frame of a wall runs the other way on the other side
                for f in range(N):
                    y = F * f + 0.35
                    if level == 2:
                        p.box((x, y + 1.75, -0.13), (w - 0.5, 1.5, 0.04), 'room_dark', shade=2.4, matrix=W)
                        continue
                    window(p, W @ Matrix.Translation((0, 0, -0.1)), x - w / 2 + 0.3, y + 0.95, w - 0.6, 1.6, 4 if level == 0 else 2, 2 if level == 0 else 1, 'sash_silver', 0.05 if level == 0 else 0.08, 0.08, level,
                           room='curtain' if tone('blind', side, i, f) > 0.6 else 'room_dark', shade=0.55 + 0.9 * tone('room', side, i, f))
                    if side < 0:
                        p.box((x, y - 0.06, 0.55), (w, 0.16, 1.2), 'concrete', shade=1.5, matrix=W)      # galleries
                        if i == 0:                                       # open stairs at the western end
                            p.box((x, y + 0.98, 1.1), (w, 0.05, 0.05), 'steel_white', matrix=W)
                            for k in range(28 if level == 0 else 7):
                                p.box((x - w / 2 + w * k / (28 if level == 0 else 7), y + 0.5, 1.1), (0.025, 0.95, 0.025), 'steel_white', matrix=W)
                        else:
                            p.box((x, y + 0.45, 1.1), (w, 1.05, 0.14), 'panel_white', shade=lambda v, k=0.9 + 0.1 * tone('front', i, f): k * (0.95 + 0.05 * math.sin(v.x * 2 + v.z * 2)), matrix=W)
                    elif level == 0 and tone('air', i, f) > 0.5:
                        p.box((x + 1.2, y + 0.45, 0.2), (0.8, 0.6, 0.32), 'appliance', bevel=0.02, matrix=W)
                    p.box((x - w / 2, y + 1.45, -0.02), (0.5, F - 0.1, 0.14), 'office_blue', shade=0.97, matrix=W)
                if side < 0 and i in (1, 4, 7, 10) and level < 2:        # braces against earthquakes
                    for f in (0, 1, 2):
                        y = F * f + 0.45
                        for a, b in ((-1, 1), (1, -1)):
                            ibeam(p, W @ Vector((x + a * (w / 2 - 0.35), y, 1.32)), W @ Vector((x + b * (w / 2 - 0.35), y + F - 0.25, 1.32)), 0.26, 0.2, 'paint_grey', side=W.to_3x3() @ Vector((1, 0, 0)), plain=level > 0, shade=1.3)
        # ends: a high stair tower in the east, a blank wall with the motto
        p = st.part(level, mid + HZ - 4)
        p.box((-3.4, TOP + 1.4, HZ - 5.5), (6.4, 2.8, 6.0), 'office_blue', shade=0.98, matrix=M)
        p.box((-3.4, TOP + 2.86, HZ - 5.5), (6.9, 0.14, 6.5), 'fascia_grey', matrix=M)
        p.box((0, TOP + 0.48, HZ - 0.3), (2 * HX + 1.3, 0.16, 1.9), 'fascia_grey', matrix=M)
        E = M @ Matrix.Translation((0, 0, HZ))
        if level < 2:
            p.sheet([E @ Vector(c) for c in ((-7.2, 6.6, 0.02), (-0.4, 6.6, 0.02), (-0.4, 7.6, 0.02), (-7.2, 7.6, 0.02))], 'picture', rects['safety'])
            window(p, E @ Matrix.Translation((0, 0, 0.03)), 2.3, 10.4, 1.1, 1.5, 1, 2, 'sash_silver', 0.06, 0.06, level)
            for y in (3.6, 6.9, 10.2):
                p.box((0, y, 0.01), (2 * HX, 0.05, 0.03), 'office_blue', shade=0.7, matrix=E)
            p.box((-1.6, 1.15, 0.03), (1.9, 2.3, 0.08), 'door_steel', matrix=E)
        p = st.part(level, mid - 15)
        p.box((1.5, TOP + 1.5, -14), (7, 3.0, 8), 'office_blue', shade=0.96, matrix=M)
        if level < 2:
            p.box((1.5, TOP + 3.9, -14), (2.6, 1.8, 3.2), 'appliance', shade=0.9, matrix=M)
            for k in range(4):
                p.box((-5.5, TOP + 0.65, -24 + 2.6 * k), (1.2, 1.1, 1.0), 'appliance', shade=0.9, matrix=M)
            # railing round the roof
            fence(st, level, lambda s: (36.9 - HX + 0.25, 0.62 + TOP + 0.4), mid - HZ + 1, mid + HZ - 9, 1.05, 'steel_white', 'steel_white', 2.2, 2)
        if level < 2:
            for z in (-27, -9, 9, 24):                                    # aerials
                q = M @ Vector((6, TOP, z))
                st.part(level, mid + z).rod(q, q + UP * 2.2, 0.03, 'galvanized', 5)


def small(st, land, rects):
    """Hut with the lime roof, stores with orange doors, tanks, the building over the track in the east."""
    for level in LEVELS:
        gable(st, level, 13424.5, 13436.8, 29.0, 45.9, land.at(13430, 37), land.at(13430, 37) + 3.2, land.at(13430, 37) + 5.0, 'wall_cream', 'roof_lime', along=False, over=0.5, wshade=0.9)
        p, M = gable(st, level, 13686.2, 13703.2, 16.6, 25.2, 0.3, 4.0, 5.1, 'steel_rusty', 'steel_rust', over=0.3, wshade=1.15, rshade=1.5)
        if level < 2:
            W = M @ Matrix.Translation((-4.3, 0, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'Y')
            for z in (-5.3, 0.3):
                p.box((z, 1.5, 0.05), (4.9, 3.0, 0.08), 'plate_orange', shade=lambda v: 0.62 + 0.3 * math.sin(v.x * 4 + v.y * 2) * math.sin(v.z * 3), matrix=W)
                if level == 0:
                    for k in range(7):
                        p.box((z - 2.4 + 0.8 * k, 1.5, 0.1), (0.05, 3.0, 0.03), 'steel_rusty', matrix=W)
        # white wall round the pumps, two tanks behind it
        g = land.at(13632, 20)
        box_ = lambda s0, s1, o0, o1, h, mat, k: slab(st, level, s0, s1, o0, o1, -1.0, g + h, mat, shade=k)
        drip = lambda v: 1.25 * (0.72 + 0.28 * math.sin(v.x * 2.9 + v.z * 3.3) * math.sin(v.x * 7.1 - v.z * 5.0))
        for s0, s1, o0, o1 in ((13623, 13641, 13.0, 13.25), (13623, 13641, 21.9, 22.2), (13623, 13623.25, 13.25, 21.9), (13640.75, 13641, 13.25, 21.9)):
            box_(s0, s1, o0, o1, 2.7, 'concrete', drip)
        box_(13624, 13640, 14, 21, 1.9, 'concrete_dark', 1.2)
        for s, o in ((13628.0, 25.4), (13631.4, 24.9)):
            q = st.point(s, o, land.at(s, o))
            p = st.part(level, s)
            n = (22, 12, 6)[level]
            p.lathe([(0.02, 5.75), (0.5, 5.62), (0.83, 5.3), (0.95, 4.95), (0.95, 0.75), (0.8, 0.45), (0.02, 0.4)], q, (0, 1, 0), 'appliance', n)
            if level < 2:
                for k in range(3):
                    a = 2.1 * k
                    p.box((q.x + 0.75 * math.cos(a), q.y + 0.4, q.z + 0.75 * math.sin(a)), (0.16, 0.9, 0.16), 'paint_grey')
                p.tube([q + Vector((0, 5.7, 0)), q + Vector((0, 6.3, 0)), q + Vector((0.5, 6.3, 0)), q + Vector((0.5, 5.9, 0))], 0.07, 'galvanized', 7 if level == 0 else 4)
                for y in (1.6, 3.2):
                    p.rod(q + UP * y, q + UP * (y + 0.07), 0.965, 'paint_grey', n)
        if level < 2:
            for o, m in ((14.6, 'galvanized'), (15.3, 'plastic_blue'), (19.6, 'galvanized'), (20.3, 'galvanized')):
                a, b = st.point(13624.5, o, g + 2.35), st.point(13639.5, o, g + 2.35)
                st.part(level, 13632).rod(a, b, 0.11, m, 9 if level == 0 else 5)
            for s in (13626, 13629.5, 13633, 13637):
                c = st.point(s, 17.5, g + 1.9)
                st.part(level, s).rod(c, c + UP * 1.1, 0.45, 'appliance', 14 if level == 0 else 6)
    # the track runs through this one; what it is for is not known
    t = st.tracks['t098']
    x, _, z = st.down.beside(14313.5, 12.2)
    k = t.nearest(x, z)[0]
    W = st.frame(k, 0, 0, track='t098')
    fwd = 1 if (W.to_3x3() @ Vector((0, 0, 1))).dot(st.frame(14313, 0, 0).to_3x3() @ Vector((0, 0, 1))) > 0 else -1
    for level in LEVELS:
        for i, (u, v, h, w) in enumerate(((-19, -9, 6.3, 4.6), (-9, 8, 7.4, 4.9), (8, 19, 6.3, 4.6))):
            p = st.part(level, 14313.5 + fwd * (u + v) / 2)
            for side in (-1, 1):
                T = W @ Matrix.Translation((side * w, 0, (u + v) / 2)) @ Matrix.Rotation(math.radians(90 * side), 4, 'Y')
                l = v - u
                ribs(p, T @ Vector((-l / 2, -0.5, 0)), T @ Vector((l / 2, -0.5, 0)), UP * (h + 0.5), 'panel_white', 0.3, 0.03, lambda v: (0.86, 0.95, 1.0), plain=level > 0)
                flat(p, [T @ Vector((l / 2, 0, -0.12)), T @ Vector((-l / 2, 0, -0.12)), T @ Vector((-l / 2, h, -0.12)), T @ Vector((l / 2, h, -0.12))], 'panel_grey', 0.5)
                if level < 2:
                    window(p, T @ Matrix.Translation((0, 0, 0.06)), -l / 2 + 1, 3.7, l - 2, 1.1, 8 if level == 0 else 3, 1, 'sash_silver', 0.06, 0.07, level, shade=2.4)
            p.box((0, h + 0.07, (u + v) / 2), (2 * w + 0.4, 0.14, v - u), 'roof_white', shade=(0.86, 0.94, 0.98), matrix=W)
            for z2, out in ((u, -1), (v, 1)):                            # ends, or the step to the lower roof
                open_ = 5.5
                E = W @ Matrix.Translation((0, 0, z2)) @ Matrix.Rotation(0 if out > 0 else math.pi, 4, 'Y')
                for a, b, y0 in ((-w, -2.15, -0.5), (2.15, w, -0.5), (-2.15, 2.15, open_)):
                    flat(p, [E @ Vector(c) for c in ((a, y0, 0), (b, y0, 0), (b, h, 0), (a, h, 0))], 'panel_white', lambda v: (0.84, 0.93, 0.98), both=True)
            if level < 2:
                p.box((0, h - 0.5, (u + v) / 2), (0.14, 0.08, (v - u) * 0.6), 'glow_white', matrix=W)


def build():
    st = Set('depot', 12900, 14350)
    land = Land(12880, 14360, st.tracks)
    a = pictures()
    edges(st, land)
    boards(st, a.rects)
    things(st, land, a.rects)
    platforms(st, land)
    sheds(st, a.rects)
    office(st, a.rects)
    small(st, land, a.rects)
    report(st)
    st.save(a, ao=1.6)
