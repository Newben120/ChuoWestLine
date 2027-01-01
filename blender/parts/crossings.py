"""What stands at a level crossing: alarm, barrier, arms, detectors, cabinet and the warning light for the driver.

A part shows its face toward +z (to the people who come), x is their right, y = 0 the ground. The arms turn about their origin.
The places of the lamps are written to data/crossings.json under "made". Common shapes of Japanese crossings; those of these ten
places are not known from photographs (KNOWN_ISSUES.md).
"""
import json
import math
import os

from mathutils import Matrix, Vector

from lib.kit import ROOT, Part

FILE = os.path.join(ROOT, 'data', 'crossings.json')
LAMP = {}


def striped(p, a, b, r, step, sides, mats=('paint_yellow', 'paint_black')):
    a, b = Vector(a), Vector(b)
    n = max(1, round((b - a).length / step))
    for i in range(n):
        p.rod(a.lerp(b, i / n), a.lerp(b, (i + 1) / n), r, mats[i % 2], sides, caps=i in (0, n - 1))


def alarm(p, near):
    n = 14 if near else 5
    p.box((0, -0.3, 0), (0.5, 0.92, 0.5), 'concrete', bevel=0.02 if near else 0)
    striped(p, (0, 0.1, 0), (0, 3.55, 0), 0.057, 0.38 if near else 0.7, n)
    if near:
        p.lathe([(0.0, 3.62), (0.05, 3.6), (0.06, 3.55)], (0, 0, 0), (0, 1, 0), 'paint_black', 12)
    for turn in (45, -45):                                               # the cross
        M = Matrix.Translation((0, 3.02, 0.075 + (0.014 if turn > 0 else 0))) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
        cuts = [-0.6, -0.42, -0.24, -0.08, 0.08, 0.24, 0.42, 0.6]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            p.box(((a + b) / 2, 0, 0), (b - a, 0.15, 0.012), 'paint_yellow' if i % 2 == 0 else 'paint_black', matrix=M)
    lamps = []
    for side in (1, -1):
        for x in (-0.3, 0.3):
            z = 0.1 * side
            p.rod((x, 2.38, z - 0.05 * side), (x, 2.38, z + 0.03 * side), 0.17, 'paint_black', 24 if near else 10)
            p.rod((x, 2.38, z + 0.03 * side), (x, 2.38, z + 0.045 * side), 0.088, 'lens_dark', 20 if near else 8)
            lamps.append([x, 2.38, round(z + 0.052 * side, 4), 0.088, side, 0 if x < 0 else 1])
            if near:                                                     # hood
                ring = lambda d, r: [(x + r * math.sin(math.radians(a)), 2.38 + r * math.cos(math.radians(a)), z + side * d * (1 if abs(a) < 60 else 0.55)) for a in range(-120, 121, 20)]
                p.loft([ring(0.03, 0.112), ring(0.2, 0.118)], 'paint_black', closed=False)
                p.loft([ring(0.2, 0.112), ring(0.03, 0.106)], 'paint_black', closed=False)
    p.box((0, 2.38, 0), (0.62, 0.07, 0.07), 'paint_black')
    p.box((0, 1.98, 0.02), (0.62, 0.2, 0.15), 'paint_black', bevel=0.01 if near else 0)                     # from which side a train comes
    arrows = []
    for way in (-1, 1):
        dots = [(0.05 + 0.03 * i, 0) for i in range(5)] + [(0.14, 0.03), (0.14, -0.03), (0.11, 0.055), (0.11, -0.055)]
        arrows += [[round(way * (0.055 + x), 4), round(1.98 + y, 4), 0.099, 0.0135, 1, way] for x, y in dots]
    p.box((0, 1.52, 0.09), (0.17, 0.24, 0.1), 'paint_yellow', bevel=0.01 if near else 0)                    # emergency button
    p.rod((0, 1.5, 0.14), (0, 1.5, 0.158), 0.038, 'plastic_red', 14 if near else 6)
    p.box((0, 1.77, 0.066), (0.3, 0.16, 0.008), 'plate_white')
    if near:
        p.box((0, 1.595, 0.142), (0.13, 0.035, 0.004), 'plastic_red')
        p.box((0, 1.77, 0.071), (0.26, 0.035, 0.004), 'plastic_red')
        p.box((0, 1.72, 0.071), (0.24, 0.018, 0.004), 'paint_black')
        for y in (1.15, 0.8):
            p.rod((0.09, y, 0), (0.09, y + 0.02, 0), 0.03, 'galvanized', 8)
        p.rod((0.085, 0.1, 0), (0.085, 2.2, 0), 0.016, 'galvanized', 7)
    p.rod((0, 3.3, -0.05), (0, 3.3, -0.2), 0.09, 'appliance', n, r2=0.05)                                   # loudspeaker
    p.rod((0, 3.3, 0.05), (0, 3.3, 0.13), 0.05, 'appliance', n, r2=0.1)
    LAMP['alarm'], LAMP['arrows'] = lamps, arrows


def machine(p, near):
    p.box((0, -0.3, 0), (0.62, 1.1, 0.62), 'concrete', bevel=0.02 if near else 0)
    p.box((0, 0.68, 0), (0.4, 0.86, 0.42), 'paint_yellow', bevel=0.025 if near else 0)
    p.box((0, 1.12, 0), (0.44, 0.04, 0.46), 'paint_yellow', shade=0.9)
    if near:
        p.box((0, 0.66, 0.213), (0.33, 0.66, 0.008), 'paint_yellow', shade=0.92)
        for side in (1, -1):                                             # slanting stripes below
            for i in range(4):
                x = -0.2 + 0.1 * i
                p.sheet([(x * side, 0.27, 0.2125 * side), ((x + 0.05) * side, 0.27, 0.2125 * side), ((x + 0.1) * side, 0.45, 0.2125 * side), ((x + 0.05) * side, 0.45, 0.2125 * side)], 'paint_black')
        p.box((0.12, 0.78, 0.222), (0.03, 0.09, 0.02), 'galvanized')
    p.rod((0, 0.92, 0.2), (0, 0.92, 0.3), 0.07, 'galvanized', 14 if near else 6)
    p.rod((0, 0.92, -0.2), (0, 0.92, -0.3), 0.07, 'galvanized', 14 if near else 6)


def arm(length):
    def make(p, near):
        sides = 8 if near else 4
        striped(p, (0.1, 0, 0), (length, 0, 0), 0.03, 0.4 if near else 0.8, sides)
        p.box((-0.2, 0, 0), (0.85, 0.1, 0.05), 'paint_yellow', shade=0.95)
        p.box((-0.52, -0.03, 0), (0.26, 0.24, 0.12), 'pole_grey', bevel=0.01 if near else 0)
        for x in [0.9 + 1.15 * i for i in range(int((length - 0.7) / 1.15) + 1)]:                          # red reflectors
            p.box((x, 0, 0), (0.07, 0.085, 0.085), 'plastic_red')
        if near:                                                         # the line below it, held by cords
            low = -0.36
            striped(p, (0.55, low, 0), (length - 0.1, low, 0), 0.011, 0.4, 5)
            for i in range(int((length - 0.6) / 0.55) + 1):
                x = 0.55 + 0.55 * i
                p.rod((x, 0, 0), (x, low, 0), 0.006, 'paint_yellow', 4, caps=False)
    return make


def cabinet(p, near):
    b = 0.015 if near else 0
    p.box((0, 0.1, 0), (1.15, 0.3, 0.75), 'concrete', bevel=b)
    p.box((0, 1.0, 0), (1.0, 1.55, 0.6), 'galvanized', bevel=b, shade=1.15)
    p.box((0, 1.8, 0.02), (1.1, 0.06, 0.72), 'galvanized', shade=1.0)
    if near:
        p.box((0, 1.0, 0.302), (0.012, 1.45, 0.006), 'rubber')
        for x in (-0.07, 0.07):
            p.box((x, 1.0, 0.312), (0.025, 0.14, 0.02), 'pole_grey')
        for x in (-0.28, 0.28):
            for i in range(4):
                p.box((x, 0.42 + 0.05 * i, 0.303), (0.24, 0.018, 0.008), 'rubber')
        p.rod((0.42, 1.8, -0.2), (0.42, 2.4, -0.2), 0.04, 'galvanized', 8)


def detector(p, near):
    """One end of a beam that finds cars on the crossing."""
    p.box((0, 0.03, 0), (0.3, 0.12, 0.3), 'concrete')
    p.rod((0, 0.05, 0), (0, 0.62, 0), 0.05, 'paint_yellow', 10 if near else 5)
    p.box((0, 0.76, 0), (0.2, 0.3, 0.2), 'appliance', bevel=0.02 if near else 0)
    p.box((0, 0.76, 0.1), (0.11, 0.16, 0.012), 'lens_dark')


def warning(p, near):
    """Five lamps in a ring for the driver; they flash when something stands on the crossing. Seen from +z."""
    n = 12 if near else 5
    p.box((0, 0.03, 0), (0.45, 0.2, 0.45), 'concrete')
    p.rod((0, 0.1, 0), (0, 3.9, 0), 0.05, 'galvanized', n)
    p.rod((0, 3.55, 0.05), (0, 3.55, 0.075), 0.3, 'paint_white', 28 if near else 10)
    p.rod((0, 3.55, 0.07), (0, 3.55, 0.085), 0.272, 'paint_black', 28 if near else 10)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        x, y = 0.17 * math.cos(a), 3.55 + 0.17 * math.sin(a)
        p.rod((x, y, 0.08), (x, y, 0.11), 0.062, 'lens_dark', 14 if near else 6)
    if near:
        p.box((0, 2.2, 0.08), (0.24, 0.34, 0.14), 'appliance', bevel=0.012)


PARTS = {'alarm': alarm, 'machine': machine, 'arm2': arm(2.5), 'arm3': arm(3.3), 'arm4': arm(4.4), 'arm5': arm(5.5), 'arm8': arm(8.7), 'cabinet': cabinet, 'detector': detector, 'warning': warning}


def build():
    objects = []
    for name, fn in PARTS.items():
        for near in (True, False):
            p = Part(f'{name}_{"near" if near else "far"}')
            fn(p, near)
            objects.append(p.finish())
    data = open(FILE).read()
    made = {**json.loads(data)['made'], 'lamps': LAMP}
    write(data, made)
    return objects


def write(data, made):
    """Only the last entry of the file is machine-made."""
    with open(FILE, 'w') as f:
        f.write(data[:data.index('"made":')] + '"made": ' + json.dumps(made, separators=(',', ':')) + '\n}\n')
