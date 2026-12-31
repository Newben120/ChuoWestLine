"""矢田川橋梁: deck plate girders, one bridge for each track (REFERENCES L1, photographs 2015-2022)."""
import math

from mathutils import Matrix, Vector

from lib.kit import turn
from lib.sets import Set

PIERS = [4350, 4373, 4396.5, 4419.5, 4443, 4466, 4489]
ENDS = [4331.6, *PIERS, 4505.8]
MAST = {4373, 4419.5, 4466}                                             # these piers carry a mast of the overhead line
TOP = -0.36                                                             # top of the girders below rail level
DEEP, NARROW = 1.72, 0.86
GREEN = lambda v: 0.92 + 0.16 * math.sin(v.x * 1.7 + v.z * 2.3) * math.sin(v.y * 3.1)


def girders(st, level, track, a, b, out):
    """One span between s = a and b along `track`; out = +1 when the walkway is on the left."""
    n = max(2, round((b - a) / (1.25 if level == 0 else 2.5)))
    mid = (a + b) / 2
    p = st.part(level, st.s_of(st.point(mid, 0, 0, track)))
    M = st.frame(mid, 0, 0, track)
    long = b - a - 0.12
    deep = DEEP if b - a > 20 else 1.35
    for side in (-1, 1):
        x = side * NARROW
        p.box((x, TOP - deep / 2, 0), (0.02, deep, long), 'rail_green', shade=GREEN, matrix=M)
        for y in (TOP - 0.02, TOP - deep + 0.02):
            p.box((x, y, 0), (0.36, 0.035, long), 'rail_green', matrix=M)
        if level < 2:
            for i in range(n + 1):
                z = -long / 2 + 0.06 + (long - 0.12) * i / n
                for s in ((-1, 1) if level == 0 else (side,)):
                    p.box((x + s * 0.075, TOP - deep / 2, z), (0.13, deep - 0.08, 0.016), 'rail_green', shade=0.95, matrix=M)
    if level < 2:
        for i in range(0, n + 1, 4 if level == 0 else 5):
            z = -long / 2 + 0.1 + (long - 0.2) * i / n
            for u, v in (((-NARROW, TOP - 0.15), (NARROW, TOP - deep + 0.15)), ((NARROW, TOP - 0.15), (-NARROW, TOP - deep + 0.15)), ((-NARROW, TOP - deep + 0.12), (NARROW, TOP - deep + 0.12))):
                p.rod(M @ Vector((*u, z)), M @ Vector((*v, z)), 0.04, 'rail_green', 4)
        # sleepers lie on the girders
        k = round(long / 0.46)
        for i in range(k):
            z = -long / 2 + 0.2 + (long - 0.4) * i / (k - 1)
            p.box((0, TOP + 0.09, z), (2.35, 0.18, 0.2), 'wood', bevel=0.012 if level == 0 else 0, shade=0.75 + 0.5 * ((i * 37) % 11) / 11, matrix=M)
        for x in (-NARROW - 0.12, NARROW + 0.12):                       # guard timbers outside the rails
            p.box((x + math.copysign(0.05, x), TOP + 0.24, 0), (0.14, 0.12, long), 'wood', shade=0.9, matrix=M)
    else:
        p.box((0, TOP + 0.09, 0), (2.35, 0.18, long), 'wood', matrix=M)
    walkway(p, M, level, long, out)


def walkway(p, M, level, long, out):
    y = TOP + 0.1
    p.box((out * 1.68, y, 0), (0.86, 0.04, long), 'rail_green', shade=0.8, matrix=M)
    h = 1.12
    x = out * 2.08
    at = lambda a, b, c: M @ Vector((a, b, c))
    p.rod(at(x, y + h, -long / 2 + 0.25), at(x, y + h, long / 2 - 0.25), 0.028, 'rail_green', 6 if level == 0 else 4)
    if level == 2:
        return
    p.rod(at(x, y + 0.12, -long / 2 + 0.05), at(x, y + 0.12, long / 2 - 0.05), 0.022, 'rail_green', 4)
    n = round(long / 1.9)
    for i in range(n + 1):
        z = -long / 2 + 0.12 + (long - 0.24) * i / n
        p.box((x, y + h / 2 - 0.05, z), (0.055, h + 0.1 if 0 < i < n else h - 0.1, 0.055), 'rail_green', matrix=M)
        p.rod(at(out * 0.95, TOP - 0.75, z), at(out * 2.0, y - 0.03, z), 0.03, 'rail_green', 4)      # bracket under the walkway
        if i < n and level == 0:
            for k in range(1, 4):
                zz = z + (long - 0.24) / n * k / 4
                p.box((x, y + 0.12 + (h - 0.12) / 2, zz), (0.022, h - 0.12, 0.022), 'rail_green', matrix=M)
    for end in (-1, 1):                                                 # the rail bends down at the ends of a span
        z = end * (long / 2 - 0.25)
        p.tube([at(x, y + h, z), at(x, y + h - 0.02, z + end * 0.1), at(x, y + h - 0.12, z + end * 0.18), at(x, y + 0.7, z + end * 0.2), at(x, y, z + end * 0.2)], 0.026, 'rail_green', 5)


def pier(st, level, track, s, long, mast, out):
    """long: metres across the track."""
    p = st.part(level, st.s_of(st.point(s, 0, 0, track)))
    M = st.frame(s, 0, 0, track)
    top, down = TOP - DEEP - 0.12, -11.5
    wide = 1.05
    ring = lambda y, k: [M @ Vector((q[0] * k + math.copysign(long / 2 - wide, q[0]) * (1 if abs(q[0]) > 1e-9 else 0), y, q[1] * k)) for q in
                         [(wide * math.cos(t), wide * math.sin(t)) for t in (math.pi * 2 * (i + 0.5) / (16 if level == 0 else 10) for i in range(16 if level == 0 else 10))]]
    rusty = lambda v: (lambda d: (0.52 + 0.25 * d, 0.46 + 0.28 * d, 0.40 + 0.32 * d))(min(1, max(0, (top - v.y) / 6 + 0.12 * math.sin(v.x * 5 + v.z * 3))))
    steps = [top, top - 1.2, top - 3, top - 6, down] if level < 2 else [top, down]
    p.loft([ring(y, 1 + (top - y) * 0.022) for y in steps], 'concrete', shade=rusty)
    for x in (-NARROW, NARROW):
        p.box((x, top + 0.06, 0), (0.5, 0.12, 1.1), 'rust', matrix=M)
    if level == 0:                                                      # platform for looking at the bearings
        for z in (-1.35, 1.35):
            p.box((out * 1.9, top - 0.05, z * 0.55), (0.9, 0.04, 0.7), 'rail_green', matrix=M)
        for z in (-0.9, 0.9):
            p.rod(M @ Vector((out * 2.32, top, z)), M @ Vector((out * 2.32, top + 1.1, z)), 0.02, 'rail_green', 4)
        for y in (0.55, 1.1):
            p.rod(M @ Vector((out * 2.32, top + y, -0.9)), M @ Vector((out * 2.32, top + y, 0.9)), 0.02, 'rail_green', 4)
    if mast:
        x0, x1 = out * (long / 2 - 0.5), out * 3.62
        lo = [(x0, top - 2.3), (x0, top - 0.02), (x1, top - 0.02), (x1, top - 0.75)]
        if out < 0:
            lo.reverse()
        p.loft([[M @ Vector((x, y, z)) for x, y in lo] for z in (-0.55, 0.55)], 'concrete', shade=0.72)


def build():
    st = Set('yada', 4331.6, 4505.8)
    offset = lambda s: st.tracks['up'].nearest(*st.down.at(s)[0][::2])[0]
    for level in (0, 1, 2):
        for track, out, long in (('down', 1, 3.4), ('up', -1, 3.9)):
            ends = [s if track == 'down' else offset(s) for s in ENDS]
            for a, b in zip(ends, ends[1:]):
                girders(st, level, track, a, b, out)
            for s0, s in zip(ENDS, ends):
                if s0 in PIERS:
                    pier(st, level, track, s, long, s0 in MAST, out)
            for s, d in ((ends[0], -1), (ends[-1], 1)):                 # abutments
                p = st.part(level, st.s_of(st.point(s, 0, 0, track)))
                M = st.frame(s, 0, 0, track)
                p.box((0, -4.5, d * 1.6), (4.4, 6.6, 3.2), 'brick' if track == 'up' else 'concrete', shade=0.75, matrix=M)
                p.box((0, -1.25, d * 1.9), (5.2, 1.0, 2.6), 'concrete', shade=0.7, matrix=M)
    for s, track in ((4402, 'down'), (4446, 'down')):                   # planks from one bridge to the other
        M = st.frame(s, -3.5, TOP + 0.12)
        st.part(0, s).box((0, 0, 0), (3.0, 0.05, 0.9), 'rail_green', shade=0.8, matrix=M)
        st.part(1, s).box((0, 0, 0), (3.0, 0.05, 0.9), 'rail_green', shade=0.8, matrix=M)
    st.save(ao=1.6)
