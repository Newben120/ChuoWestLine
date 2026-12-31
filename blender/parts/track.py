"""Sleepers with their fastenings, the rail and the parts of turnouts. Sizes come from data/track.json."""
import json
import math
import os
import random

from lib.kit import ROOT, Part, turn

SPEC = json.load(open(os.path.join(ROOT, 'data', 'track.json')))
MM = 0.001


def rail_outline(name, fine=True):
    """Half of the section from the middle of the head round to the middle of the foot, as (x, y) in metres, then mirrored."""
    r = SPEC['rails'][name]
    h, f, hd, w = r['height'], r['foot'] / 2, r['head'] / 2, r['web'] / 2
    d = r['headDepth']
    corner = 13
    P = [(0, 0), (10, -0.2), (hd - corner, -1.0)]
    n = 4 if fine else 1
    for i in range(1, n + 1):
        t = math.pi / 2 * i / n
        P.append((hd - corner + corner * math.sin(t), -1.0 - corner * (1 - math.cos(t))))
    P += [(hd, -d + 12), (hd - 2, -d + 8)]
    P += [(w + 9, -d - 2), (w + 2, -d - 12), (w, -d - 26)]
    P += [(w, -h + 46), (w + 3, -h + 34), (w + 12, -h + 25)]
    P += [(f - 2, -h + r['footEdge']), (f, -h + r['footEdge'] - 3), (f, -h + 1), (f - 1, -h)]
    return [(x * MM, y * MM) for x, y in P] + [(-x * MM, y * MM) for x, y in reversed(P[1:])]


def seat_height(kind):
    """Height of the top of the sleeper under the rail."""
    return -(SPEC['rails'][SPEC['kinds'][kind]['rail']]['height'] + SPEC['pad']) * MM


def rail_x(kind):
    return (SPEC['gauge'] / 2 + SPEC['rails'][SPEC['kinds'][kind]['rail']]['head'] / 2) * MM


def leaf_fastening(p, x, y, foot, detail):
    """Rail pad, and on each side of the rail a leaf spring held down by one bolt (type 5 fastening of concrete sleepers)."""
    if detail:
        p.box((x, y + 0.005, 0), (foot * 2 - 0.006, 0.010, 0.17), 'rubber')
    for side in (-1, 1):
        e = x + side * foot
        top = y + 0.010 + 0.012
        if not detail:
            p.loft([[(e - side * 0.022, top + 0.006, -0.042), (e - side * 0.022, top + 0.006, 0.042), (e + side * 0.045, top + 0.022, 0.042), (e + side * 0.045, top + 0.022, -0.042)],
                    [(e - side * 0.022, y, -0.042), (e - side * 0.022, y, 0.042), (e + side * 0.078, y, 0.042), (e + side * 0.078, y, -0.042)]], 'rust')
            continue
        # the spring lies on the foot, rises over the bolt and rests on its seat behind
        line = [(-0.022, top + 0.001), (-0.004, top + 0.002), (0.012, top + 0.012), (0.034, top + 0.015), (0.056, top + 0.010), (0.070, y + 0.004), (0.078, y + 0.002)]
        thick = 0.0065
        up = [(e + side * a, b + thick) for a, b in line]
        low = [(e + side * a, b) for a, b in reversed(line)]
        p.prism(up + low, -0.042, 0.042, 'rust', shade=lambda v: 0.9 + 0.35 * max(0, (v.y - y - 0.02) * 20))
        c = e + side * 0.036
        base = top + 0.015 + thick
        p.lathe([(0.0, 0), (0.021, 0), (0.021, 0.004), (0.0, 0.004)], (c, base, 0), (0, 1, 0), 'rust_light', 10)
        p.lathe([(0.0, 0), (0.0185, 0), (0.0185, 0.018), (0.016, 0.020), (0, 0.020)], (c, base + 0.004, 0), (0, 1, 0), 'rust', 6)
        p.lathe([(0.0, 0), (0.0105, 0), (0.0105, 0.026), (0.008, 0.029), (0, 0.029)], (c, base + 0.02, 0), (0, 1, 0), 'rust_light', 8)
        p.box((e + side * 0.012, y + 0.007, 0), (0.024, 0.014, 0.11), 'concrete_dark')


def sleeper_pc(name, detail):
    s = SPEC['sleepers']['pc']
    half, seat, xr = s['length'] / 2 * MM, seat_height('main'), rail_x('main')
    bottom = s['bottom'] / 2 * MM
    p = Part(name)
    # stations along x: distance, half width of the top, height of the top against the seat
    slope = 1 / 40
    seat_top, mid_top = s['seat']['top'] / 2 * MM, s['middle']['top'] / 2 * MM
    drop = (s['seat']['height'] - s['middle']['height']) * MM
    S = [(half, seat_top * 0.96, -0.034), (half - 0.03, seat_top, -0.006), (xr + 0.17, seat_top, 0.17 * slope), (xr - 0.17, seat_top, -0.17 * slope), (0.24, mid_top, -drop), (0, mid_top, -drop)]
    if not detail:
        S = [S[0], S[3], S[5]]
    S = [(-x, w, h) for x, w, h in S] + [(x, w, h) for x, w, h in reversed(S[:-1])]
    foot = seat - s['seat']['height'] * MM
    c = 0.012 if detail else 0
    rings = []
    for x, w, h in S:
        y = seat + h
        low = bottom * (0.97 if abs(x) > half - 0.01 else 1)
        if detail:
            rings.append([(x, foot, -low), (x, y - c * 1.6, -w - c * 0.55), (x, y, -w + c), (x, y, w - c), (x, y - c * 1.6, w + c * 0.55), (x, foot, low)])
        else:
            rings.append([(x, foot, -low), (x, y, -w), (x, y, w), (x, foot, low)])

    def shade(v):                                             # brake dust under and between the rails
        a = abs(v.x)
        k = 0.80 if a < 0.42 else 0.70 if a < 0.75 else 0.95
        return (k, k * (0.955 if a < 0.8 else 0.985), k * (0.90 if a < 0.8 else 0.96))

    p.loft(rings, 'concrete', shade)
    for x in (-xr, xr):
        leaf_fastening(p, x, seat, SPEC['rails']['60']['foot'] / 2 * MM, detail)
    return p


def spike(p, x, y, z, side):
    p.box((x, y + 0.008, z), (0.016, 0.016, 0.016), 'rust')
    p.box((x - side * 0.007, y + 0.020, z), (0.034, 0.012, 0.022), 'rust', bevel=0.003)


def sleeper_wood(name, detail, seed=0, length=None):
    s = SPEC['sleepers']['wood']
    rnd = random.Random(seed)
    half, w, h = (length or s['length'] * MM) / 2, s['width'] / 2 * MM, s['height'] * MM
    seat, xr = seat_height('side'), rail_x('side')
    p = Part(name)
    n = 11 if detail else 2
    rings = []
    for i in range(n):
        x = -half + 2 * half * i / (n - 1)
        j = [rnd.uniform(-0.006, 0.006) if detail else 0 for _ in range(6)]
        e = 0.012 if detail else 0.0
        end = 0.006 if i in (0, n - 1) else 0
        ring = [(x, seat - h, -w), (x, seat - e - end + j[0], -w + j[1]), (x, seat - end + j[2] * 0.4, -w + e * 1.4), (x, seat - end + j[3] * 0.4, w - e * 1.4), (x, seat - e - end + j[4], w + j[5]), (x, seat - h, w)]
        rings.append(ring if detail else [ring[0], ring[1], ring[4], ring[5]])
    tone = [rnd.uniform(0.75, 1.35) for _ in range(n)]
    p.loft(rings, 'wood', lambda v: tone[min(n - 1, max(0, round((v.x + half) / (2 * half) * (n - 1))))] * (1.0 if v.y > seat - 0.03 else 0.7))
    foot = SPEC['rails']['50N']['foot'] / 2 * MM
    for x in (-xr, xr):
        p.box((x, seat + 0.005, 0), (foot * 2 + 0.15, 0.010, 0.16), 'rust', bevel=0.002 if detail else 0)
        if detail:
            for side, z in ((-1, -0.045), (1, 0.045), (-1, 0.05), (1, -0.05)):
                spike(p, x + side * (foot + 0.008), seat + 0.010, z, side)
            for side in (-1, 1):
                p.lathe([(0, 0), (0.014, 0), (0.014, 0.014), (0, 0.016)], (x + side * (foot + 0.045), seat + 0.010, 0.0), (0, 1, 0), 'rust', 6)
    return p


def rail_piece(name, kind):
    """A metre of rail for pictures of the part itself; the viewer draws the same outline along the track."""
    p = Part(name)
    p.prism(rail_outline(kind), 0, 1, 'rust')
    return p


def stone(rnd, size):
    """A broken stone: a few cuts off a block."""
    import bmesh
    from mathutils import Vector
    b = bmesh.new()
    pts = []
    for _ in range(rnd.randint(9, 13)):
        v = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        pts.append(b.verts.new(Vector((v.x * rnd.uniform(0.8, 1.15), v.y * rnd.uniform(0.5, 0.85), v.z * rnd.uniform(0.7, 1.05))) * size / 2))
    r = bmesh.ops.convex_hull(b, input=b.verts)
    bmesh.ops.delete(b, geom=[g for g in r['geom_interior'] if isinstance(g, bmesh.types.BMVert)], context='VERTS')
    return b


def stones_loose(name, seed, count, x0, x1, z, y, size=(0.03, 0.062)):
    """Stones that stick out of the ballast; laid over the baked surface near the camera."""
    from mathutils import Matrix
    rnd = random.Random(seed)
    p = Part(name)
    for _ in range(count):
        d = rnd.uniform(*size)
        x, zz = rnd.uniform(x0, x1), rnd.uniform(-z, z)
        t = rnd.uniform(0.75, 1.3)
        warm = rnd.uniform(0, 1)
        m = turn(rnd.uniform(-25, 25), rnd.uniform(0, 360), rnd.uniform(-25, 25), (x, y(x) + rnd.uniform(-0.012, 0.006), zz))
        p._take(stone(rnd, d), 'stone', (t * (1 + 0.10 * warm), t, t * (1 - 0.10 * warm)), m)
    return p


def ballast_height(kind):
    """Top of the ballast across the track, as (x, y) from the middle outward."""
    b, s = SPEC['ballast'], SPEC['sleepers'][SPEC['kinds'][kind]['sleeper']]
    y = seat_height(kind) - b['belowSleeperTop'] * MM
    half = s['length'] / 2 * MM
    edge = half + b['shoulder'] * MM
    foot = b['foot'] * MM
    return [(0, y - (0.012 if kind == 'main' else 0.0)), (0.35, y), (half, y + 0.004), (edge, y), (edge + (y - foot) * b['slope'], foot)]


def point_machine(name):
    """Electric point machine beside the track (type NS), its rods and long bearers' plate; the lock box points to the rail."""
    p = Part(name)
    grey = 'paint_grey'
    p.box((0, 0.045, 0), (0.62, 0.09, 1.02), 'rust', bevel=0.004)
    p.box((0, 0.20, 0.02), (0.40, 0.22, 0.86), grey, bevel=0.018, segments=2, shade=lambda v: 0.8 + v.y * 0.8)
    p.box((0, 0.325, 0.02), (0.43, 0.035, 0.50), grey, bevel=0.012, segments=2)
    p.lathe([(0, 0), (0.105, 0), (0.115, 0.02), (0.115, 0.27), (0.10, 0.29), (0, 0.29)], (0, 0.21, 0.36), (0, 0, 1), grey, 22)
    for x in (-0.13, 0.13):
        p.box((x, 0.335, -0.36), (0.03, 0.02, 0.05), 'rust')
    for z in (-0.44, 0.47):
        for x in (-0.26, 0.26):
            p.lathe([(0, 0), (0.017, 0), (0.017, 0.02), (0, 0.022)], (x, 0.09, z), (0, 1, 0), 'rust', 6)
    p.tube([(0.10, 0.10, -0.50), (0.10, 0.10, -0.62), (0.10, 0.02, -0.72), (0.14, -0.10, -0.80)], 0.022, 'rubber')
    return p


def ats_coil(name, long):
    """Beacon between the rails: a flat plastic body on a steel frame."""
    p = Part(name)
    w, l = (0.36, 0.54) if long else (0.30, 0.36)
    y = -0.075
    p.box((0, y, 0), (w, 0.05, l), 'paint_white' if long else 'paint_grey', bevel=0.012, segments=2, shade=0.75)
    for z in (-l * 0.36, l * 0.36):
        p.box((0, y - 0.045, z), (w + 0.12, 0.03, 0.05), 'rust')
        for x in (-w / 2 - 0.03, w / 2 + 0.03):
            p.lathe([(0, 0), (0.013, 0), (0.013, 0.014), (0, 0.016)], (x, y - 0.03, z), (0, 1, 0), 'rust_light', 6)
    p.tube([(w / 2, y - 0.02, l * 0.2), (w / 2 + 0.10, y - 0.06, l * 0.24), (w / 2 + 0.2, y - 0.16, l * 0.24)], 0.012, 'rubber')
    return p


def trough(name):
    """Two metres of concrete cable trough with four lids."""
    p = Part(name)
    p.box((0, 0.075, 0), (0.27, 0.15, 2.0), 'concrete', shade=0.85)
    for i in range(4):
        z = -0.75 + 0.5 * i
        p.box((0, 0.17, z), (0.30, 0.04, 0.492), 'concrete', bevel=0.006, shade=0.93 + 0.05 * (i % 3))
        p.box((0, 0.1915, z + 0.2), (0.05, 0.002, 0.02), 'concrete_dark')
    return p


def build():
    shelf = ballast_height('main')
    y_main = lambda x: next(a[1] + (b[1] - a[1]) * (abs(x) - a[0]) / (b[0] - a[0]) for a, b in zip(shelf, shelf[1:]) if abs(x) <= b[0])
    parts = [
        sleeper_pc('sleeper_pc', True), sleeper_pc('sleeper_pc_far', False),
        sleeper_wood('sleeper_wood_a', True, 1), sleeper_wood('sleeper_wood_b', True, 2), sleeper_wood('sleeper_wood_far', False, 1),
        point_machine('point_machine'), ats_coil('ats_coil', False), ats_coil('ats_coil_p', True), trough('trough'),
        stones_loose('stones_a', 5, 230, -1.9, 1.9, 0.30, y_main), stones_loose('stones_b', 6, 230, -1.9, 1.9, 0.30, y_main),
    ]
    return [p.finish() for p in parts]
