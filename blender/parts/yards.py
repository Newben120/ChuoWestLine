"""What stands in the streets and gardens: utility poles, parked cars, trees and weeds.

Poles: y up from the ground, wires along x. Cars: x forward. Trees: crown of the radius named in TREES, scaled by the page.
Names end in _near and _far for the two steps by distance. Cars are of no make: only the shape of their class.
"""
import math
import random

from lib.kit import Part

# ---------------------------------------------------------------- utility pole, 11.6 m above the ground

TOP, ARM, LOW, TEL = 11.6, 11.15, 9.3, 6.6                                 # top; heights of the 6600 V arm, the 100 V rack, the telephone cables


def pole(name, near, transformer=False, lamp=False):
    p = Part(name)
    grime = lambda v: 0.9 + 0.1 * math.sin(v.y * 1.3) if v.y > 1.4 else 0.78
    p.rod((0, -0.4, 0), (0, TOP, 0), 0.175, 'concrete_pole', 14 if near else 6, r2=0.095, shade=1.35)
    p.box((0, ARM, 0.12), (0.075, 0.075, 1.8), 'galvanized')
    if near:
        for z in (-0.62, 0.32, 0.86):
            p.lathe([(0.0, 0.0), (0.028, 0.0), (0.05, 0.03), (0.055, 0.07), (0.035, 0.09), (0.05, 0.11), (0.045, 0.15), (0.0, 0.17)], (0, ARM + 0.04, z), (0, 1, 0), 'insulator', 10)
        p.rod((0, ARM - 0.42, 0.10), (0, ARM - 0.03, 0.55), 0.016, 'galvanized', 5)
        for i, y in enumerate((LOW, LOW - 0.32, LOW - 0.64)):
            p.lathe([(0.0, 0), (0.04, 0.0), (0.03, 0.03), (0.04, 0.06), (0.0, 0.06)], (0, y - 0.03, 0.17), (0, 1, 0), 'insulator', 8)
            p.box((0, y, 0.12), (0.05, 0.03, 0.12), 'galvanized')
        for y in (TEL, TEL - 0.35, TEL - 0.7):
            p.box((0, y, 0.17), (0.09, 0.05, 0.12), 'galvanized')
            p.lathe([(0.172, 0), (0.176, 0), (0.176, 0.05), (0.172, 0.05)], (0, y - 0.02, 0), (0, 1, 0), 'galvanized', 12)
        p.box((0.33, TEL - 0.36, 0.24), (0.52, 0.17, 0.16), 'appliance_dark', bevel=0.03)      # joint of the telephone cable
        for i in range(17):                                               # steps
            y = 2.0 + i * 0.45
            for s in ((1,) if i % 2 else (-1,)):
                p.rod((0, y, 0), (0, y, s * 0.30), 0.009, 'galvanized', 4)
        p.lathe([(0.176, 0), (0.180, 0), (0.180, 0.9), (0.176, 0.9)], (0, 1.6, 0), (0, 1, 0), 'sign_yellow', 14, shade=lambda v: 0.05 if math.floor((v.y + math.atan2(v.z, v.x) * 0.12) / 0.15) % 2 else 1.0)
        p.lathe([(0.0, 0), (0.03, 0.0), (0.03, 9.0), (0, 9.0)], (0.17, 0.2, 0.05), (0, 1, 0), 'pipe_beige', 6)
    if transformer:
        for x in ((-0.42, 0.42) if near else (0,)):
            p.lathe([(0, 0), (0.24, 0.0), (0.27, 0.04), (0.27, 0.80), (0.24, 0.86), (0, 0.90)], (x, 9.75, -0.34), (0, 1, 0), 'pole_grey', 16 if near else 6)
            if near:
                for k in range(10):
                    a = math.pi * (1 + k / 9)
                    p.box((x + 0.29 * math.cos(a), 10.15, -0.34 + 0.29 * math.sin(a)), (0.02, 0.6, 0.02), 'pole_grey')
                for q in (-0.1, 0.1):
                    p.lathe([(0, 0), (0.035, 0), (0.022, 0.05), (0.035, 0.1), (0.018, 0.16), (0, 0.16)], (x + q, 10.62, -0.34), (0, 1, 0), 'insulator', 8)
        p.box((0, 9.68, -0.28), (1.4, 0.07, 0.10), 'galvanized')
        if near:
            for x in (-0.6, 0.0, 0.6):                                    # cut-outs above
                p.box((x, 11.0, -0.40), (0.10, 0.26, 0.12), 'insulator', bevel=0.02)
            p.box((0, 10.95, -0.30), (1.5, 0.06, 0.06), 'galvanized')
    if lamp and near:
        p.rod((0, 5.35, 0), (0, 5.75, 0.95), 0.024, 'galvanized', 6)
        p.box((0, 5.76, 1.15), (0.20, 0.09, 0.52), 'appliance', bevel=0.02)
        p.box((0, 5.71, 1.17), (0.15, 0.02, 0.40), 'lamp_clear')
    return p


# ---------------------------------------------------------------- cars

CARS = {  # length, width, height, belt line, bonnet: start of the screen, roof from-to, end of the glass, wheel radius, wheel base, plate
    'kei': dict(l=3.40, w=1.475, h=1.72, belt=0.98, nose=0.86, screen=0.98, roof=(0.42, -1.46), tail=-1.62, wheel=0.275, base=2.46, plate='plate_yellow'),
    'compact': dict(l=3.95, w=1.695, h=1.50, belt=0.93, nose=0.80, screen=0.98, roof=(0.18, -1.28), tail=-1.78, wheel=0.30, base=2.55, plate='plate_white'),
    'van': dict(l=4.70, w=1.735, h=1.83, belt=1.02, nose=0.90, screen=1.52, roof=(0.72, -2.02), tail=-2.24, wheel=0.32, base=2.85, plate='plate_white'),
    'sedan': dict(l=4.60, w=1.76, h=1.46, belt=0.92, nose=0.80, screen=0.92, roof=(0.02, -0.95), tail=-1.72, wheel=0.32, base=2.70, plate='plate_white', boot=0.96),
}


def body(p, c, near):
    """Lower body: the outline from the side, drawn across the width and drawn in towards the flanks."""
    l, w, low = c['l'] / 2, c['w'] / 2, 0.20
    boot = c.get('boot', c['belt'])
    side = [(-l + 0.05, low + 0.10), (-l + 0.16, low), (l - 0.18, low), (l - 0.03, low + 0.10), (l, 0.42), (l - 0.03, 0.60), (l - 0.12, c['nose'] - 0.08), (l - 0.34, c['nose']), (c['screen'] + 0.06, c['belt'] + 0.01),
            (c['tail'] + 0.02, c['belt'] if 'boot' not in c else c['belt'] + 0.05), (-l + 0.10, boot), (-l + 0.01, boot - 0.10), (-l, 0.5)]
    mid = (sum(x for x, _ in side) / len(side), 0.55)
    steps = ((0.0, 0.93, 0.80), (0.055, 0.985, 0.95), (0.16, 1.0, 1.0)) if near else ((0.0, 0.97, 0.9), (0.12, 1.0, 1.0))
    half = [(-w + d, fx, fy) for d, fx, fy in steps]
    rings = []
    for z, fx, fy in half + [(-z, fx, fy) for z, fx, fy in reversed(half)]:
        rings.append([(mid[0] + (x - mid[0]) * fx, mid[1] + (y - mid[1]) * fy, z) for x, y in side])
    p.loft(rings, 'paint_tint', lambda v: 0.55 if v.y < 0.24 else 1.0)


def cabin(p, c, near):
    w, h = c['w'] / 2, c['h']
    a, b = c['roof']
    foot = [(c['screen'], c['belt']), (a, h - 0.03), (b, h - 0.03), (c['tail'], c['belt'])]
    zb, zt = w - 0.09, w - 0.20
    ring = lambda x0, x1, z, y: [(x0, y, -z), (x1, y, -z), (x1, y, z), (x0, y, z)]
    y0, y1 = c['belt'] - 0.04, h - 0.05
    p.loft([ring(foot[3][0], foot[0][0], zb, y0), ring(b, a, zt, y1), ring(b + 0.08, a - 0.10, zt - 0.09, h)], 'paint_tint')
    lift = lambda t: (y0 + (y1 - y0) * t)
    k = lambda t, p0, p1: p0 + (p1 - p0) * t
    o = 0.006
    t0, t1 = 0.12, 0.90
    # glass: front, back, sides
    for x0, x1, s in ((foot[0][0], a, 1), (foot[3][0], b, -1)):
        q = [(k(t0, x0, x1) + s * o, lift(t0) + o, -s * -(k(t0, zb, zt) - 0.07)), (k(t0, x0, x1) + s * o, lift(t0) + o, -s * (k(t0, zb, zt) - 0.07)),
             (k(t1, x0, x1) + s * o, lift(t1) + o, -s * (k(t1, zb, zt) - 0.07)), (k(t1, x0, x1) + s * o, lift(t1) + o, -s * -(k(t1, zb, zt) - 0.07))]
        p.sheet(q, 'car_glass')
    cuts = [0.05, 0.47, 0.52, 0.97] if near else [0.05, 0.95]
    for s in (1, -1):
        for u0, u1 in zip(cuts[::2], cuts[1::2]):
            x = lambda u, t: k(u, k(t, foot[0][0], a), k(t, foot[3][0], b)) 
            z = lambda t: s * (k(t, zb, zt) + o)
            q = [(x(u0, t0), lift(t0), z(t0)), (x(u1, t0), lift(t0), z(t0)), (x(u1, t1), lift(t1), z(t1)), (x(u0, t1), lift(t1), z(t1))]
            p.sheet(q if s > 0 else [q[1], q[0], q[3], q[2]], 'car_glass')


def wheels(p, c, near):
    r, w = c['wheel'], c['w'] / 2
    for x in (c['base'] / 2 + 0.06, -c['base'] / 2 + 0.06):
        for s in (1, -1):
            n = 18 if near else 8
            arch = [(x + (r + 0.055) * math.cos(math.pi * i / (n // 2)), r + (r + 0.055) * math.sin(math.pi * i / (n // 2))) for i in range(n // 2 + 1)]
            arch = arch + [(x - r - 0.055, 0.21), (x + r + 0.055, 0.21)]
            p.loft([[(a, b, s * (w - 0.10)) for a, b in arch], [(a, b, s * (w + 0.004)) for a, b in arch]], 'appliance_dark', 0.35)
            p.lathe([(0, 0), (r - 0.03, 0), (r, 0.03), (r, 0.16), (r - 0.03, 0.19), (0, 0.19)], (x, r, s * (w - 0.175)), (0, 0, s), 'tyre', n)
            p.lathe([(0, 0.0), (r * 0.60, 0.0), (r * 0.66, 0.012), (r * 0.66, 0.0)], (x, r, s * (w + 0.018)), (0, 0, s), 'wheel', n)
            if near:
                for k in range(5):
                    t = 2 * math.pi * k / 5 + 0.3
                    p.sheet([(x + 0.05 * math.cos(t - 0.6), r + 0.05 * math.sin(t - 0.6), s * (w + 0.021)), (x + 0.05 * math.cos(t + 0.6), r + 0.05 * math.sin(t + 0.6), s * (w + 0.021)),
                             (x + r * 0.55 * math.cos(t + 0.32), r + r * 0.55 * math.sin(t + 0.32), s * (w + 0.021)), (x + r * 0.55 * math.cos(t - 0.32), r + r * 0.55 * math.sin(t - 0.32), s * (w + 0.021))], 'tyre', both=True)


def fittings(p, c):
    l, w = c['l'] / 2, c['w'] / 2
    for s in (1, -1):
        p.box((l - 0.13, 0.66, s * (w - 0.24)), (0.24, 0.15, 0.36), 'lamp_clear', bevel=0.04)
        p.box((-l + 0.085, 0.80, s * (w - 0.13)), (0.15, 0.32, 0.17), 'lamp_red', bevel=0.03)
        p.box((c['screen'] - 0.18, c['belt'] + 0.07, s * (w + 0.075)), (0.10, 0.14, 0.19), 'paint_tint', bevel=0.03)
        for x in (0.32, -0.62):
            p.box((x, c['belt'] - 0.12, s * (w + 0.006)), (0.17, 0.028, 0.02), 'paint_tint', shade=0.8)
        for x in (c['screen'] - 0.12, -0.18, -1.10):                       # gaps of the doors
            p.box((x, 0.60, s * (w - 0.002)), (0.010, 0.62, 0.012), 'appliance_dark')
        p.box((0, 0.255, s * (w - 0.02)), (c['base'] - 0.75, 0.09, 0.05), 'appliance_dark')
    p.box((l - 0.04, 0.34, 0), (0.10, 0.17, 1.15), 'appliance_dark', bevel=0.02)
    p.box((l - 0.05, 0.60, 0), (0.09, 0.07, 0.72), 'appliance_dark', bevel=0.02)
    p.box((l + 0.012, 0.42, 0), (0.02, 0.165, 0.33), c['plate'])
    p.box((-l - 0.004, 0.62 if 'boot' not in c else 0.52, 0), (0.02, 0.165, 0.33), c['plate'])
    p.box((-l + 0.02, 0.33, 0), (0.08, 0.15, w * 1.7), 'appliance_dark', bevel=0.02)


def plain_car(name, c):
    """From a hundred metres: body, cabin with a dark band of glass, four dark wheels."""
    p = Part(name)
    l, w = c['l'] / 2, c['w'] / 2
    a, b = c['roof']
    ring = lambda x0, x1, z, y: [(x0, y, -z), (x1, y, -z), (x1, y, z), (x0, y, z)]
    front, back = c['screen'] + 0.06, c['tail'] + 0.02
    top = c.get('boot', c['belt'])
    p.loft([[(-l, 0.24, -w), (l, 0.24, -w), (l, 0.24, w), (-l, 0.24, w)], [(-l, top - 0.1, -w), (l, c['nose'] - 0.12, -w), (l, c['nose'] - 0.12, w), (-l, top - 0.1, w)],
            [(back - 0.1, top, -w + 0.06), (front + 0.1, c['belt'], -w + 0.06), (front + 0.1, c['belt'], w - 0.06), (back - 0.1, top, w - 0.06)]], 'paint_tint')
    p.loft([ring(back, front, w - 0.09, c['belt'] - 0.02), ring(b - 0.05, a + 0.05, w - 0.19, c['h'] - 0.14)], 'car_glass')
    p.loft([ring(b - 0.05, a + 0.05, w - 0.19, c['h'] - 0.14), ring(b + 0.05, a - 0.08, w - 0.26, c['h'])], 'paint_tint')
    for x in (c['base'] / 2 + 0.06, -c['base'] / 2 + 0.06):
        p.box((x, c['wheel'], 0), (c['wheel'] * 1.7, c['wheel'] * 1.9, 2 * w + 0.01), 'tyre')
    return p


def car(name, c, near):
    p = Part(name)
    body(p, c, near)
    cabin(p, c, near)
    wheels(p, c, near)
    if near:
        fittings(p, c)
    else:
        l, w = c['l'] / 2, c['w'] / 2
        for s in (1, -1):
            p.box((l - 0.11, 0.66, s * (w - 0.24)), (0.24, 0.15, 0.36), 'lamp_clear')
            p.box((-l + 0.085, 0.78, s * (w - 0.13)), (0.16, 0.3, 0.17), 'lamp_red')
    return p


def light_truck(name, near):
    """Small truck of the 660 cc class with a flat bed."""
    p = Part(name)
    c = dict(l=3.395, w=1.475, h=1.77, belt=1.02, nose=1.0, screen=1.60, roof=(1.02, 0.42), tail=0.36, wheel=0.27, base=1.95, plate='plate_yellow')
    w = c['w'] / 2
    side = [(0.36, 0.28), (1.55, 0.28), (1.68, 0.36), (1.69, 0.62), (1.62, 1.04), (0.36, 1.04)]
    p.loft([[(x, y, z) for x, y in side] for z in (-w + 0.02, w - 0.02)], 'paint_tint')
    cabin(p, c, near)
    if name.endswith('_box'):
        for x in (c['base'] / 2 + 0.06, -c['base'] / 2 + 0.06):
            p.box((x, c['wheel'], 0), (0.46, 0.51, c['w'] + 0.01), 'tyre')
    else:
        wheels(p, {**c}, near)
    p.box((-0.68, 0.62, 0), (2.0, 0.07, 1.42), 'paint_tint', shade=0.8)
    p.box((-0.68, 0.45, 0), (2.0, 0.22, 0.7), 'appliance_dark')
    for s in (1, -1):
        p.box((-0.68, 0.80, s * 0.70), (2.0, 0.30, 0.03), 'paint_tint')
    p.box((-1.67, 0.80, 0), (0.03, 0.30, 1.42), 'paint_tint')
    p.box((0.34, 1.15, 0), (0.04, 1.0, 1.36), 'paint_tint', shade=0.9)
    if near:
        for s in (1, -1):
            p.box((1.66, 0.72, s * 0.50), (0.07, 0.17, 0.26), 'lamp_clear', bevel=0.02)
            p.box((-1.69, 0.52, s * 0.55), (0.05, 0.12, 0.24), 'lamp_red')
            p.box((1.35, 1.25, s * 0.86), (0.07, 0.26, 0.15), 'appliance_dark', bevel=0.02)
        p.box((1.70, 0.42, 0), (0.02, 0.165, 0.33), 'plate_yellow')
        p.box((-1.70, 0.42, 0), (0.02, 0.165, 0.33), 'plate_yellow')
        p.box((1.69, 0.34, 0), (0.05, 0.14, 1.3), 'appliance_dark')
    return p


# ---------------------------------------------------------------- trees: cards with sprays of leaves round a trunk

LEAVES = ['broad', 'fine', 'needle', 'bush', 'grass', 'herb', 'reed', 'creeper']      # squares of leaves.webp, four to a row
TREES = {  # crown radius in metres, height of the crown's middle, half height, spray, lobes
    'round': dict(r=3.0, y=4.6, h=2.6, leaf='broad', lobes=9, trunk=0.19),
    'small': dict(r=1.5, y=2.3, h=1.35, leaf='broad', lobes=6, trunk=0.08),
    'upright': dict(r=2.2, y=5.0, h=3.4, leaf='fine', lobes=9, trunk=0.14),
    'conifer': dict(r=1.7, y=4.6, h=4.2, leaf='needle', lobes=0, trunk=0.15),
    'bush': dict(r=1.0, y=0.62, h=0.72, leaf='bush', lobes=4, trunk=0.0),
}


def tile(name, row=4, rows=2):
    i = LEAVES.index(name)
    e = 0.004
    return (i % row / row + e, i // row / rows + e, (i % row + 1) / row - e, (i // row + 1) / rows - e)


def card(p, c, u, v, size, rect, shade):
    """Square card round c, spanned by the unit vectors u and v."""
    q = [[c[k] + (a * u[k] + b * v[k]) * size / 2 for k in range(3)] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.sheet(q, 'leaf_card', rect, shade)


def frame(n, turn):
    x, y, z = n
    h = math.hypot(x, z) or 1e-6
    a, b = (-z / h, 0, x / h), (-x * y / h, h, -z * y / h)
    c, s = math.cos(turn), math.sin(turn)
    return [a[k] * c + b[k] * s for k in range(3)], [b[k] * c - a[k] * s for k in range(3)]


def tree(name, t, near, seed):
    rnd = random.Random(seed)
    p = Part(name)
    r, y0, h = t['r'], t['y'], t['h']
    rect = tile(t['leaf'])
    if t['trunk']:
        n = 9 if near else 5
        k = t['trunk']
        p.tube([(0, -0.3, 0), (0.02 * r, y0 * 0.45, 0.01 * r), (-0.02 * r, y0, 0.02 * r), (0, y0 + h * 0.6, 0)] if near else [(0, -0.3, 0), (0, y0, 0)], k, 'bark', n)
    if t['lobes'] == 0:                                                    # conifer: whorls of hanging sprays
        levels, around = (19, 9) if near else (9, 5)
        for i in range(levels):
            f = i / (levels - 1)
            y, w = y0 - h * 0.86 + 2 * h * 0.90 * f, r * (1 - f) ** 0.8 + 0.12
            for j in range(around):
                a = 2 * math.pi * (j + 0.5 * (i % 2) + rnd.random() * 0.4) / around
                n = (math.cos(a) * 0.86, 0.5, math.sin(a) * 0.86)
                u, v = frame(n, rnd.uniform(-0.3, 0.3))
                s = (1.45 if near else 2.0) * (0.55 + 0.6 * w / r)
                card(p, (math.cos(a) * w * 0.62, y, math.sin(a) * w * 0.62), u, v, s, rect, rnd.uniform(0.72, 1.05) * (0.72 + 0.28 * f))
        return p
    lobes = []
    for i in range(t['lobes']):
        a, e = 2.4 * i + rnd.random(), -0.35 + 1.25 * (i + 0.5) / t['lobes'] + rnd.uniform(-0.1, 0.1)
        q = 0.52 * math.cos(e)
        lobes.append((math.cos(a) * r * q, y0 + h * 0.62 * math.sin(e), math.sin(a) * r * q, 0.50 * rnd.uniform(0.85, 1.15)))
    if near and t['trunk']:
        for x, y, z, _ in lobes[::2]:
            p.rod((0, y0 * 0.62, 0), (x * 0.8, y, z * 0.8), t['trunk'] * 0.45, 'bark', 5, r2=0.02)
    count = {'near': {'round': 46, 'small': 40, 'upright': 44, 'bush': 34}, 'far': {'round': 8, 'small': 7, 'upright': 8, 'bush': 6}}['near' if near else 'far'][name.split('_')[0]]
    for x, y, z, q in lobes:
        for i in range(count):
            f = 1 - 2 * (i + 0.5) / count                                  # spread evenly over the ball
            a = 2.39996 * i + rnd.random()
            g = math.sqrt(1 - f * f)
            n = (g * math.cos(a), f, g * math.sin(a))
            c = (x + n[0] * r * q * 0.86, y + n[1] * h * q * 0.86, z + n[2] * r * q * 0.86)
            d = ((c[0]) / r, (c[1] - y0) / h, c[2] / r)
            out = math.sqrt(sum(v * v for v in d))
            if out < 0.42:
                continue
            tilt = [n[k] + rnd.uniform(-0.6, 0.6) for k in range(3)]
            m = math.sqrt(sum(v * v for v in tilt)) or 1
            u, v = frame([v / m for v in tilt], rnd.random() * 6.3)
            s = {'round': 0.86, 'small': 0.55, 'upright': 0.74, 'bush': 0.40}[name.split('_')[0]] * (1 if near else 2.3)
            light = (0.50 + 0.36 * min(1, out)) * (0.86 + 0.22 * d[1]) * rnd.uniform(0.85, 1.2)
            card(p, c, u, v, s, rect, light)
    return p


def weeds(name, leaf, wide, tall, n, seed):
    """A clump of weeds: upright cards that cross."""
    rnd = random.Random(seed)
    p = Part(name)
    for i in range(n):
        a = math.pi * i / n + rnd.uniform(-0.2, 0.2)
        x, z = rnd.uniform(-0.18, 0.18) * wide, rnd.uniform(-0.18, 0.18) * wide
        c, s = math.cos(a) * wide / 2, math.sin(a) * wide / 2
        h = tall * rnd.uniform(0.8, 1.1)
        p.sheet([(x - c, -0.05, z - s), (x + c, -0.05, z + s), (x + c, h, z + s), (x - c, h, z - s)], 'leaf_card', tile(leaf), 1.0)
    return p


def build():
    out = []
    for near in (True, False):
        e = '_near' if near else '_far'
        out += [pole('pole' + e, near), pole('poletrans' + e, near, transformer=True), pole('polelamp' + e, near, lamp=True)]
        out += [car(k + e, c, near) for k, c in CARS.items()] + [light_truck('truck' + e, near)]
        out += [tree(k + e, t, near, 3 + i) for i, (k, t) in enumerate(TREES.items())]
    out += [plain_car(k + '_box', c) for k, c in CARS.items()] + [light_truck('truck_box', False)]
    out += [weeds('grass', 'grass', 0.8, 0.55, 3, 1), weeds('herb', 'herb', 0.9, 1.15, 3, 2), weeds('reed', 'reed', 1.3, 1.6, 3, 3), weeds('creeper', 'creeper', 1.1, 0.5, 3, 4)]
    return [p.finish() for p in out]
