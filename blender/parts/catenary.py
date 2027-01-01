"""Overhead line: poles, beams, brackets. y = 0 is rail level; x across the track, z along it (REFERENCES L1, L2).

Sizes are estimates from photographs (data/catenary.json holds what the page needs of them).
Every part comes twice: `name` for close range and `name_far` with the same outline and few faces.
"""
import json
import math
import os

from mathutils import Matrix, Vector

from lib.kit import ROOT, Part, turn

D = json.load(open(os.path.join(ROOT, 'data', 'catenary.json')))['sizes']
CONTACT, MESSENGER = D['contact'], D['messenger']
LOW, HIGH = D['beamLow'], D['beamHigh']
BAY = D['bay']
STEEL = 'galvanized'
OLD = lambda v: (lambda k: (0.86 + 0.2 * k, 0.80 + 0.2 * k, 0.74 + 0.22 * k))(0.5 + 0.5 * math.sin(v.x * 7.1 + v.y * 3.7 + v.z * 5.0))


def angle(p, a, b, w=0.065, mat=STEEL, far=False, face=(0, 0, 1)):
    """An angle section from a to b; a flat strip when far."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    n = Vector(face)
    u = d.cross(n).normalized() * w
    if far:
        p.loft([[c - u * 0.5, c + u * 0.5, c + n * 0.03] for c in (a, b)], mat, OLD, caps=False)
        return
    t = 0.008
    k = n * w
    tu, tk = u.normalized() * t, n * t
    p.loft([[c - u * 0.5, c + u * 0.5, c + u * 0.5 + tk, c - u * 0.5 + tu + tk, c - u * 0.5 + tu + k, c - u * 0.5 + k] for c in (a, b)], mat, OLD)


def rod_insulator(p, a, b, far, r=0.052):
    """White long-rod insulator with sheds between two caps."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if far:
        p.rod(a, b, r * 0.8, 'insulator', 5, caps=False)
        return
    l = d.length
    d = d.normalized()
    p.rod(a, a + d * 0.06, 0.034, STEEL, 8)
    p.rod(b - d * 0.06, b, 0.034, STEEL, 8)
    n = max(4, round((l - 0.12) / 0.045))
    prof = [(0.026, 0.06)]
    for i in range(n):
        z = 0.06 + (l - 0.12) * (i + 0.5) / n
        prof += [(0.028, z - 0.012), (r, z + 0.002), (r, z + 0.008), (0.028, z + 0.012)]
    p.lathe(prof + [(0.026, l - 0.06)], a, d, 'insulator', 10)


def disc_insulator(p, top, n, far, r=0.115):
    """String of suspension discs hanging down from `top`; returns its lower end."""
    x, y, z = top
    if far:
        p.rod((x, y, z), (x, y - 0.14 * n - 0.1, z), r * 0.55, 'insulator_grey', 5, caps=False)
        return y - 0.14 * n - 0.1
    p.rod((x, y, z), (x, y - 0.14 * n - 0.1, z), 0.012, STEEL, 5)
    for i in range(n):
        c = y - 0.06 - 0.14 * i
        p.lathe([(0.03, 0), (0.045, -0.03), (r, -0.055), (r, -0.068), (0.05, -0.075), (0.02, -0.085)], (x, c, z), (0, 1, 0), 'insulator_grey', 12)
    return y - 0.14 * n - 0.1


def pin_insulator(p, x, y, z, far):
    if far:
        p.rod((x, y, z), (x, y + 0.2, z), 0.05, 'insulator_grey', 4, caps=False)
        return
    p.rod((x, y, z), (x, y + 0.08, z), 0.012, STEEL, 5)
    p.lathe([(0.03, 0.06), (0.065, 0.07), (0.065, 0.10), (0.04, 0.115), (0.055, 0.13), (0.05, 0.17), (0.03, 0.19), (0.036, 0.21), (0.0, 0.215)], (x, y, z), (0, 1, 0), 'insulator_grey', 10)


def concrete_pole(far):
    p = Part('pole_concrete' + ('_far' if far else ''))
    foot, top = -3.2, D['poleTop']
    r = lambda y: 0.182 - 0.0062 * (y + 1)
    p.rod((0, foot, 0), (0, top, 0), r(foot), 'concrete_pole', 7 if far else 18, r2=r(top), shade=lambda v: 0.92 + 0.10 * math.sin(v.y * 0.9 + v.x * 6), caps=not far)
    band = lambda y0, y1, mat, extra=0.004: p.rod((0, y0, 0), (0, y1, 0), r(y0) + extra, mat, 7 if far else 18, r2=r(y1) + extra, caps=False)
    band(1.55, 1.85, 'paint_yellow')
    if not far:
        for y in (3.2, LOW - 0.9, LOW - 0.72, HIGH - 0.06):
            band(y, y + 0.05, STEEL, 0.012)
        p.rod((0, top, 0), (0, top + 0.03, 0), r(top) + 0.008, 'concrete_pole', 12)
        p.box((r(1.7) + 0.006, 1.7, 0), (0.006, 0.12, 0.10), 'paint_black')
    return p


def slim_pole(far):
    """Square-looking grey pole of the elevated line at Kachigawa: stands outside the parapet."""
    p = Part('pole_slim' + ('_far' if far else ''))
    top = 8.9
    p.box((0, (top - 1.6) / 2, 0), (0.26, top + 1.6, 0.26), 'pole_grey', bevel=0 if far else 0.03, segments=2)
    p.box((0, 0.95, 0), (0.275, 0.16, 0.275), 'plastic_orange')
    if not far:
        p.box((0, top + 0.02, 0), (0.3, 0.04, 0.3), 'pole_grey')
        p.box((0, -1.2, 0), (0.55, 0.6, 0.6), 'concrete', bevel=0.02)
        for y in (LOW - 1.4, MESSENGER + 0.45):
            p.box((0, y, 0), (0.32, 0.08, 0.32), STEEL)
    return p


def lattice_pole(far):
    """Mast of angle steel on the piers of the Yada river bridge, and old ones at Kozoji."""
    p = Part('pole_lattice' + ('_far' if far else ''))
    foot, top = -2.2, 10.2
    half = lambda y: 0.23 - 0.0085 * (y - foot)
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = (sx * half(foot), foot, sz * half(foot)), (sx * half(top), top, sz * half(top))
            angle(p, a, b, 0.07, 'mast_zinc', far, face=(-sx, 0, 0))
    n = 11 if far else 22
    for i in range(n):
        y0, y1 = foot + (top - foot) * i / n, foot + (top - foot) * (i + 1) / n
        for k in range(4):
            t = math.pi / 2 * k
            c, s = math.cos(t), math.sin(t)
            g = lambda u, y: (c * u * half(y) - s * half(y), y, s * u * half(y) + c * half(y))
            u = 1 if (i + k) % 2 else -1
            angle(p, g(-u, y0), g(u, y1), 0.045, 'mast_zinc', far, face=(-s, 0, c))
    if not far:
        p.box((0, foot + 0.03, 0), (0.62, 0.06, 0.62), 'mast_zinc')
        p.box((0, 1.6, half(1.6) + 0.02), (0.22, 0.22, 0.02), 'plastic_orange')
    p.tube([(0, top, 0), (0, top + 0.45, 0), (0.06, top + 0.6, 0), (0.18, top + 0.6, 0)], 0.022, 'mast_zinc', 4 if far else 7)
    return p


def tower_pole(far):
    """Square mast of angle steel, 0.6 m wide, that carries the beams of the depot at Jinryo (photographs 2011, 2021)."""
    p = Part('pole_tower' + ('_far' if far else ''))
    foot, top, h = -0.9, HIGH + 0.35, 0.3
    corner = lambda k: ((-1, -1), (1, -1), (1, 1), (-1, 1))[k % 4]
    for k in range(4):
        x, z = corner(k)
        angle(p, (x * h, foot, z * h), (x * h, top, z * h), 0.085, STEEL, far, face=(-x, 0, 0))
    n = 8 if far else 13
    for i in range(n):
        y0, y1 = foot + (top - foot) * i / n, foot + (top - foot) * (i + 1) / n
        for k in range(4):
            (x0, z0), (x1, z1) = corner(k), corner(k + 1)
            out = ((x0 + x1) / 2, 0, (z0 + z1) / 2)
            angle(p, (x0 * h, y0, z0 * h), (x1 * h, y1, z1 * h), 0.05, STEEL, far, face=out)
            if not far:
                angle(p, (x1 * h, y0, z1 * h), (x0 * h, y1, z0 * h), 0.05, STEEL, face=out)
    p.box((0, top + 0.04, 0), (0.66, 0.08, 0.66), STEEL, taper=(0.4, 0.4))
    for s in (-1, 1):
        p.box((0, 2.35, s * (h + 0.03)), (0.34, 0.34, 0.02), 'plastic_orange')
    if not far:
        p.box((0, foot + 0.35, 0), (1.0, 0.5, 1.0), 'concrete', bevel=0.02)
    return p


def yard_frame(far):
    """Wide frame on a beam of the depot: three strings of discs for the lines that run along the tracks."""
    p = Part('yard_frame' + ('_far' if far else ''))
    w, top = 1.2, HIGH + 1.45
    for s in (-1, 1):
        angle(p, (s * w, HIGH, 0.02), (s * w, top, 0.02), 0.075, STEEL, far)
    angle(p, (-w, top, 0.02), (w, top, 0.02), 0.075, STEEL, far)
    for s in (-1, 0, 1):
        disc_insulator(p, (s * 0.6, top - 0.02, 0.05), 2, far)
    return p


def beam_bay(far):
    """One bay of the truss beam, 0 <= x <= bay, the diagonal rising to the left."""
    p = Part('beam_bay' + ('_far' if far else ''))
    angle(p, (0, HIGH, 0), (BAY, HIGH, 0), 0.09, STEEL, far)
    angle(p, (0, LOW, 0), (BAY, LOW, 0), 0.09, STEEL, far)
    if not far:
        angle(p, (0, HIGH, -0.02), (BAY, HIGH, -0.02), 0.09, STEEL, face=(0, 0, -1))
        angle(p, (0, LOW, -0.02), (BAY, LOW, -0.02), 0.09, STEEL, face=(0, 0, -1))
        for y in (LOW, HIGH):
            p.box((0, y, 0.004), (0.2, 0.16, 0.012), STEEL)
    angle(p, (0, LOW, 0), (0, HIGH, 0), 0.07, STEEL, far)
    angle(p, (0.05, HIGH - 0.03, 0.01), (BAY - 0.05, LOW + 0.03, 0.01), 0.06, 'steel_rusty', far)
    return p


def beam_end(far):
    """From the pole at x = 0 to the first joint of the lower chord at x = bay."""
    p = Part('beam_end' + ('_far' if far else ''))
    angle(p, (0, HIGH, 0), (BAY, HIGH, 0), 0.09, STEEL, far)
    angle(p, (0.12, HIGH - 0.06, 0), (BAY, LOW, 0), 0.075, STEEL, far)
    angle(p, (0.14, LOW - 0.85, 0), (BAY, LOW, 0), 0.075, STEEL, far)
    if not far:
        angle(p, (0, HIGH, -0.02), (BAY, HIGH, -0.02), 0.09, STEEL, face=(0, 0, -1))
        p.box((BAY - 0.05, LOW, 0.004), (0.42, 0.2, 0.012), STEEL)
        for y in (LOW - 0.85, HIGH):
            p.box((0.16, y, 0), (0.12, 0.2, 0.36), STEEL, bevel=0.01)
    return p


def drop(far):
    """V of two channels under the beam, ending in a short post that carries the brackets."""
    p = Part('drop' + ('_far' if far else ''))
    y = MESSENGER
    for s in (-1, 1):
        angle(p, (s * 0.38, LOW + 0.03, 0.02), (s * 0.05, y + 0.36, 0.02), 0.085, STEEL, far)
    p.box((0, y + 0.08, 0.02), (0.10, 0.72, 0.08), STEEL)
    if not far:
        p.box((0, y + 0.42, 0.03), (0.24, 0.2, 0.014), STEEL)
        p.box((0, y - 0.02, 0.02), (0.13, 0.12, 0.12), STEEL)
    return p


def pipe(far):
    """Bracket from a drop at x = 0 toward the left: insulator and tube that holds the messenger wire; 0 <= x <= 2.6."""
    p = Part('pipe' + ('_far' if far else ''))
    y = MESSENGER + 0.06
    rod_insulator(p, (0.07, y, 0.02), (0.55, y, 0.02), far)
    p.rod((0.55, y, 0.02), (2.6, y, 0.02), 0.024, STEEL, 4 if far else 8)
    if not far:
        p.rod((2.6, y, 0.02), (2.62, y, 0.02), 0.028, STEEL, 8)
    return p


def pull(far):
    """Arm that holds the contact wire sideways: its tip at x = 0, y = contact; it comes from the right (x < 0), hanging from the tube."""
    p = Part('pull' + ('_far' if far else ''))
    y = CONTACT
    line = [(-1.25, y + 0.62, 0.02), (-1.05, y + 0.60, 0.02), (-0.8, y + 0.52, 0.02), (-0.5, y + 0.34, 0.02), (-0.2, y + 0.13, 0.02), (0, y + 0.012, 0.02)]
    p.tube(line if not far else line[::2] + [line[-1]], 0.013, 'copper_old', 4 if far else 7)
    p.box((-1.25, y + 0.8, 0.02), (0.05, 0.42, 0.03), STEEL)
    if not far:
        p.box((0, y + 0.02, 0.02), (0.05, 0.035, 0.05), 'copper_old')
    return p


def cantilever(far):
    """Hinged bracket on a pole at x = 0 that reaches left to the middle of the track at x = reach."""
    p = Part('cantilever' + ('_far' if far else ''))
    x = D['reach']
    y0, y1, y2 = CONTACT + 0.32, MESSENGER, MESSENGER + 0.42
    n = 4 if far else 8
    for y in (y0, y2):
        if not far:
            p.box((0.21, y, 0), (0.12, 0.16, 0.16), STEEL, bevel=0.01)
    rod_insulator(p, (0.24, y0, 0), (0.70, y0 + 0.07, 0), far)
    rod_insulator(p, (0.24, y2, 0), (0.70, y2 - 0.055, 0), far)
    p.rod((0.70, y0 + 0.07, 0), (x + 0.02, y1 + 0.01, 0), 0.024, STEEL, n)                                  # strut
    p.rod((0.70, y2 - 0.055, 0), (x + 0.05, y1 + 0.06, 0), 0.017, STEEL, n)                                 # stay
    p.rod((1.25, y0 + 0.17, 0), (x + 0.35, y0 + 0.06, 0), 0.019, STEEL, n)                                  # tube for the arm
    p.rod((x - 0.75, y0 + 0.09, 0), (x - 0.62, y1 - 0.13, 0), 0.010, STEEL, 4)
    if not far:
        p.box((x, y1 + 0.03, 0), (0.07, 0.09, 0.05), STEEL)
        p.tube([(x + 0.32, y0 + 0.07, 0), (x + 0.42, y0 + 0.01, 0), (x + 0.40, y0 - 0.06, 0)], 0.012, STEEL, 6)
    return p


def arm_pull(far):
    """Light arm of the bracket: tip at x = 0, y = contact, from the left (x > 0)."""
    p = Part('arm_pull' + ('_far' if far else ''))
    y = CONTACT
    line = [(0.95, y + 0.36, 0), (0.8, y + 0.33, 0), (0.5, y + 0.2, 0), (0.2, y + 0.07, 0), (0, y + 0.012, 0)]
    p.tube(line if not far else [line[0], line[2], line[-1]], 0.012, 'copper_old', 4 if far else 7)
    if not far:
        p.box((0, y + 0.02, 0), (0.05, 0.035, 0.05), 'copper_old')
    return p


def crossarm(far):
    """At the top of a concrete pole: wires for the signals and stations, and the earth wire above."""
    p = Part('crossarm' + ('_far' if far else ''))
    y = D['poleTop'] - 0.35
    p.box((0, y, 0.2), (D['arm'] * 2 + 0.2, 0.075, 0.075), STEEL)
    for x in D['armWires']:
        pin_insulator(p, x, y + 0.03, 0.2, far)
    p.rod((0, y + 0.3, 0), (0, y + 0.95, 0), 0.022, STEEL, 4 if far else 6)
    if not far:
        for s in (-1, 1):
            p.rod((s * 0.05, y - 0.55, 0.16), (s * 0.62, y - 0.03, 0.2), 0.014, STEEL, 5)
        p.box((0, y, 0.12), (0.42, 0.06, 0.05), STEEL)
    return p


def feeder_frame(far):
    """Stands on a beam: two strings of discs with the thick feeder cables."""
    p = Part('feeder_frame' + ('_far' if far else ''))
    w = D['feederGap'] / 2 + 0.22
    top = HIGH + 1.0
    for s in (-1, 1):
        angle(p, (s * w, HIGH, 0.02), (s * w, top, 0.02), 0.065, STEEL, far)
    angle(p, (-w, top, 0.02), (w, top, 0.02), 0.065, STEEL, far)
    for s in (-1, 1):
        disc_insulator(p, (s * D['feederGap'] / 2, top - 0.02, 0.05), 3, far)
    return p


def feeder_arm(far):
    """On the back of a pole: one string of discs with a feeder, x < 0 away from the track."""
    p = Part('feeder_arm' + ('_far' if far else ''))
    y = D['feederArm'] + 0.52
    angle(p, (0, y, 0.02), (-0.85, y, 0.02), 0.07, STEEL, far)
    if not far:
        angle(p, (-0.1, y - 0.5, 0.02), (-0.62, y - 0.02, 0.02), 0.05, STEEL)
    disc_insulator(p, (-0.72, y - 0.02, 0.05), 3, far)
    return p


def feeder_low(far):
    """Where a road passes over the line the feeders run low, on spools at the outside of the pole."""
    p = Part('feeder_low' + ('_far' if far else ''))
    for y in D['feederLow']:
        p.box((-0.3, y, 0), (0.3, 0.05, 0.05), STEEL)
        rod_insulator(p, (-0.42, y - 0.13, 0), (-0.42, y + 0.13, 0), far, 0.06)
    return p


def build():
    makers = [concrete_pole, slim_pole, lattice_pole, tower_pole, yard_frame, beam_bay, beam_end, drop, pipe, pull, cantilever, arm_pull, crossarm, feeder_frame, feeder_arm, feeder_low]
    return [m(far).finish() for m in makers for far in (False, True)]
