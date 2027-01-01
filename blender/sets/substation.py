"""The fenced yard with electrical plant right of the up track between Kasugai and Jinryo (s 12392 to 12456, notes/lineside.md 4). Places from the aerial
photograph of 2020 (G4), sizes of the buildings from P2. What each thing is, and everything about its look, is an estimate: nothing could be read from the ground."""
import math

from mathutils import Matrix, Vector

from lib.sets import Set
from sets._station_east import flat, slab, truss, window
from sets.lineside_kit import rain, report

LEVELS = (0, 1, 2)
PAD = -2.25
RING = [(12395.5, -13.6), (12455.6, -13.6), (12454.6, -43.0), (12390.6, -43.6)]      # fence


def times(k, v):
    return tuple(k * x for x in v) if isinstance(v, (tuple, list)) else k * v


def line_fence(st, level, a, b, high=1.85):
    """Mesh fence on a low kerb between two places (s, off)."""
    A, B = st.point(a[0], a[1], PAD), st.point(b[0], b[1], PAD)
    long = (B - A).length
    n = max(1, round(long / (2.0 if level < 2 else 15)))
    up = Vector((0, 1, 0))
    for i in range(n):
        u, v = A.lerp(B, i / n), A.lerp(B, (i + 1) / n)
        p = st.part(level, a[0] + (b[0] - a[0]) * (i + 0.5) / n)
        d = (v - u).normalized()
        side = d.cross(up)
        M = Matrix(((d.x, 0, side.x, 0), (0, 1, 0, 0), (d.z, 0, side.z, 0), (0, 0, 0, 1)))
        M.translation = (u + v) / 2
        p.box((0, -0.05, 0), ((v - u).length, 0.5, 0.16), 'concrete', shade=0.95, matrix=M)
        if level == 2:
            continue
        p.rod(u + up * 0.1, u + up * (high + 0.1), 0.03, 'galvanized', 6 if level == 0 else 3)
        for h in (0.25, high):
            p.rod(u + up * h, v + up * h, 0.02, 'galvanized', 4 if level == 0 else 3, caps=False)
        if level == 0:                                                   # wires of the mesh, both ways
            m = round((v - u).length / 0.24)
            for k in range(m + 8):
                for g in (1, -1):
                    t0, t1 = (k - 8) / m, k / m
                    x0, x1 = max(0.0, t0), min(1.0, t1)
                    if x1 <= x0:
                        continue
                    y = lambda x: 0.25 + (high - 0.25) * ((x - t0) / (t1 - t0) if g > 0 else 1 - (x - t0) / (t1 - t0))
                    p.rod(u.lerp(v, x0) + up * y(x0), u.lerp(v, x1) + up * y(x1), 0.0035, 'galvanized', 3, caps=False)
        else:
            flat(p, [u + up * 0.25, v + up * 0.25, v + up * 0.3, u + up * 0.3], 'galvanized', 0.8, both=True)


def bushing(p, a, high, r, level, mat='insulator_grey'):
    """Ribbed insulator standing on a."""
    a = Vector(a)
    n = max(3, round(high / 0.09))
    if level == 0:
        out = [(r * 0.5, 0)]
        for i in range(n):
            y = high * i / n
            out += [(r, y + high / n * 0.25), (r * 0.55, y + high / n * 0.7)]
        out.append((r * 0.45, high))
        p.lathe(out, a, (0, 1, 0), mat, 10)
    else:
        p.rod(a, a + Vector((0, high, 0)), r * 0.75, mat, 5)


def transformer(st, level, s, off):
    """Tank with radiators on both sides, conservator and three bushings; long side along the line."""
    M, p = st.frame(s, off, PAD), st.part(level, s)
    at = lambda x, y, z: M @ Vector((x, y, z))
    stain = rain(int(s), 0.35)
    p.box((0, 0.15, 0), (3.6, 0.5, 8.4), 'concrete', matrix=M)
    p.box((0, 1.65, 0), (1.7, 2.3, 3.6), 'paint_grey', bevel=0.05 if level == 0 else 0, shade=lambda v: times(1.5, stain(v.x + v.z, 0.6)), matrix=M)
    for z in (-1, 1):
        if level == 2:
            p.box((0, 1.6, z * 2.65), (1.6, 1.9, 1.3), 'paint_grey', shade=1.4, matrix=M)
            continue
        for k in range(11 if level == 0 else 5):
            p.box((-0.8 + 1.6 * k / (10 if level == 0 else 4), 1.6, z * 2.65), (0.045 if level == 0 else 0.12, 1.9, 1.3), 'paint_grey', shade=1.5, matrix=M)
        for y in (0.75, 2.45):
            p.rod(at(-0.8, y, z * 2.65), at(0.8, y, z * 2.65), 0.06, 'paint_grey', 6, shade=1.3)
            p.rod(at(0, y, z * 1.8), at(0, y, z * 2.65), 0.06, 'paint_grey', 6, shade=1.3)
    if level < 2:
        p.rod(at(0.55, 3.55, -1.5), at(0.55, 3.55, 1.1), 0.32, 'paint_grey', 14 if level == 0 else 7, shade=1.5)
        for z in (-1.1, 0.7):
            p.rod(at(0.55, 2.8, z), at(0.55, 3.3, z), 0.05, 'paint_grey', 5, shade=1.3)
        for z in (-1.0, 0.0, 1.0):
            bushing(p, at(-0.4, 2.8, z), 1.15, 0.13, level)
            bushing(p, at(0.05, 2.8, z * 0.8), 0.7, 0.09, level)


def breaker(st, level, s, off, turn=False):
    """Three poles of a switch on a steel frame."""
    M, p = st.frame(s, off, PAD), st.part(level, s)
    put = (lambda x, y, z: M @ Vector((z, y, x))) if turn else (lambda x, y, z: M @ Vector((x, y, z)))
    if level == 2:
        p.box((0, 1.6, 0), (1.6, 2.6, 1.6), 'paint_grey', shade=1.2, matrix=M)
        return
    for x in (-0.95, 0.95):
        for z in (-0.35, 0.35):
            p.rod(put(x, 0, z), put(x, 1.9, z), 0.045, 'galvanized', 4)
        p.rod(put(x, 1.9, -0.45), put(x, 1.9, 0.45), 0.05, 'galvanized', 4)
    for z in (-0.35, 0.35):
        p.rod(put(-1.15, 1.95, z), put(1.15, 1.95, z), 0.05, 'galvanized', 4)
        for x in (-0.95, 0.0, 0.95):
            bushing(p, put(x, 2.0, z), 0.95, 0.11, level)
    for x in (-0.95, 0.0, 0.95):
        p.rod(put(x, 2.97, -0.5), put(x, 2.97, 0.5), 0.035, 'galvanized', 5)
    p.box((0, 0.75, 0), (0.55, 0.9, 0.5), 'paint_grey', shade=1.5, matrix=M)


def gantry(st, level, ends, high, bays, wires=3):
    """Lattice beam on two lattice or pipe posts between two places (s, off), with strings of insulators beneath."""
    (s0, o0), (s1, o1) = ends
    a, b = st.point(s0, o0, PAD), st.point(s1, o1, PAD)
    up = Vector((0, high, 0))
    p = st.part(level, (s0 + s1) / 2)
    n = (b - a).cross(Vector((0, 1, 0))).normalized() * 0.28
    for e, s in ((a, s0), (b, s1)):
        q = st.part(level, s)
        q.rod(e - Vector((0, 0.2, 0)), e + up * 1.07, 0.15, 'galvanized', (12, 6, 4)[level], r2=0.11, shade=1.2)
    if level == 2:
        p.rod(a + up, b + up, 0.16, 'galvanized', 4, shade=1.1)
        return
    for g in (1, -1):
        truss(p, a + up * 0.955 + n * g, b + up * 0.955 + n * g, high * 0.07, 'galvanized', bays if level == 0 else max(2, bays // 2), 0.032, 4 if level == 0 else 3, shade=1.2)
    if level == 0:
        for i in range(bays + 1):
            c = a.lerp(b, i / bays) + up * 0.955
            p.rod(c - n, c + n, 0.022, 'galvanized', 3, shade=1.2)
    for i in range(wires):
        c = a.lerp(b, (i + 1) / (wires + 1)) + up * 0.95
        if level == 0:
            for k in range(6):
                p.rod(c - Vector((0, 0.1 + 0.15 * k, 0)), c - Vector((0, 0.17 + 0.15 * k, 0)), 0.12, 'insulator', 9, r2=0.05)
        p.rod(c, c - Vector((0, 1.05, 0)), 0.02 if level == 0 else 0.06, 'insulator_grey', 4)


def house(st, level, s0, s1, o0, o1, high, seed):
    """Plain concrete block with a parapet; o0 is the side toward the tracks."""
    stain = rain(seed, 0.45)
    s, o = (s0 + s1) / 2, (o0 + o1) / 2
    M = st.frame(s, o, PAD)
    p = st.part(level, s)
    w, l = abs(o1 - o0), s1 - s0
    p.box((0, high / 2 - 0.1, 0), (w, high + 0.2, l), 'concrete', shade=lambda v: times(1.3, stain(v.x * 0.7 + v.z * 0.7, min(1, max(0, 1 - (v.y - PAD) / high)))), matrix=M)
    p.box((0, high + 0.06, 0), (w + 0.3, 0.3, l + 0.3), 'concrete', shade=1.25, matrix=M)
    p.box((0, high + 0.215, 0), (w - 0.1, 0.02, l - 0.1), 'roof_white', shade=0.9, matrix=M)
    if level == 2:
        return
    F = M @ Matrix.Translation((w / 2 + 0.005, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')        # front toward the tracks
    for x in (-l * 0.32, l * 0.05):
        for k in range(8 if level == 0 else 3):                          # louvres
            y = high * 0.5 + (0.9 * k / (8 if level == 0 else 3))
            p.box((x, y, 0.03), (1.6, 0.05 if level == 0 else 0.16, 0.07), 'aluminium', shade=0.8, matrix=F)
        p.box((x, high * 0.5 + 0.42, 0.0), (1.7, 1.05, 0.03), 'paint_black', matrix=F)
    p.box((l * 0.34, 1.05, 0.02), (1.7, 2.1, 0.05), 'paint_grey', shade=1.2, matrix=F)
    if level == 0:
        p.box((l * 0.34, 1.05, 0.05), (0.02, 2.1, 0.02), 'paint_black', matrix=F)
        p.box((l * 0.34, 2.35, 0.3), (2.2, 0.08, 0.7), 'concrete', matrix=F)


def build():
    st = Set('substation', 12385, 12462)
    for level in LEVELS:
        # gravel yard with a road of asphalt along the far side
        ring = [st.point(s, o, PAD) for s, o in RING]
        n = (6, 3, 1)[level]
        for i in range(n):
            u, v = i / n, (i + 1) / n
            flat(st.part(level, 12393 + 60 * (i + 0.5) / n), [ring[3].lerp(ring[2], u), ring[3].lerp(ring[2], v), ring[0].lerp(ring[1], v), ring[0].lerp(ring[1], u)], 'ballast_old', 1.25)
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):                # its edge down to the ground
                x, y = ring[a].lerp(ring[b], u), ring[a].lerp(ring[b], v)
                flat(st.part(level, 12393 + 60 * (i + 0.5) / n), [x - Vector((0, 1.6, 0)), y - Vector((0, 1.6, 0)), y, x], 'concrete', 0.8, both=True)
        flat(st.part(level, 12408), [st.point(s, o, PAD + 0.03) for s, o in ((12391, -43), (12428, -42.6), (12428, -38.4), (12391.6, -38.8))], 'asphalt', 1.2)
        flat(st.part(level, 12408), [st.point(s, o, PAD + 0.03) for s, o in ((12406, -38.5), (12412.4, -38.5), (12412.4, -29.4), (12406, -29.4))], 'asphalt', 1.2)
        for a, b in zip(RING, RING[1:] + RING[:1]):
            line_fence(st, level, a, b)
        house(st, level, 12398.6, 12411.6, -19.0, -28.6, 4.0, 3)
        house(st, level, 12402.4, 12405.6, -30.0, -34.0, 2.6, 4)
        for s0, s1, o0, o1, h in ((12399.6, 12407.4, -16.0, -17.2, 1.7), (12413.2, 12414.6, -15.6, -16.8, 1.9), (12416.9, 12418.4, -15.2, -16.4, 1.8), (12423.4, 12426.0, -20.4, -21.4, 1.5), (12441.0, 12442.2, -37.4, -40.0, 2.5)):
            slab(st, level, s0, s1, min(o0, o1), max(o0, o1), PAD, PAD + h, 'paint_grey', shade=1.55, bevel=0.03 if level == 0 else 0)
        for o in (-28.6, -35.2):
            transformer(st, level, 12420.6, o)
        for s, o, t in ((12427.4, -28.4, 0), (12427.4, -35.2, 0), (12436.2, -21, 1), (12444, -21, 0), (12440.4, -28.4, 1), (12444.3, -28.4, 0), (12435.4, -35.2, 0), (12439, -35.0, 1)):
            breaker(st, level, s, o, t)
        gantry(st, level, ((12428.4, -17.4), (12450.0, -17.4)), 7.2, 16, 6)
        gantry(st, level, ((12428.4, -31.8), (12450.0, -31.8)), 7.2, 16, 6)
        gantry(st, level, ((12450.0, -17.4), (12450.0, -31.8)), 7.2, 10, 3)
        gantry(st, level, ((12428.4, -24.6), (12436.0, -24.6)), 6.2, 6, 3)
        gantry(st, level, ((12436.0, -17.4), (12436.0, -24.6)), 6.2, 6, 0)
        gantry(st, level, ((12428.4, -39.0), (12436.0, -39.0)), 6.2, 6, 3)
        if level < 2:                                                    # bare conductors between the beams
            p = st.part(level, 12440)
            for i in range(6):
                s = 12428.4 + 21.6 * (i + 1) / 7
                a, b = st.point(s, -17.4, PAD + 5.8), st.point(s, -31.8, PAD + 5.8)
                last = a
                for k in range(1, 6):
                    c = a.lerp(b, k / 5) - Vector((0, 0.5 * 4 * k / 5 * (1 - k / 5), 0))
                    p.rod(last, c, 0.014 if level == 0 else 0.02, 'paint_black', 4 if level == 0 else 3, caps=False)
                    last = c
            for i, s in enumerate((12404.6, 12404.9, 12405.2)):           # feeders to the supports of the line
                a, b = st.point(12428.4 + 0.6 * i, -17.4, PAD + 6.9), st.point(s, -5.9 - 0.2 * i, 7.6)
                last = a
                for k in range(1, 7):
                    c = a.lerp(b, k / 6) - Vector((0, 0.7 * 4 * k / 6 * (1 - k / 6), 0))
                    st.part(level, 12417).rod(last, c, 0.016 if level == 0 else 0.022, 'paint_black', 4 if level == 0 else 3, caps=False)
                    last = c
    report(st)
    st.save(ao=1.4)
