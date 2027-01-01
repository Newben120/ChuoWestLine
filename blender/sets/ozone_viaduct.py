"""East of Ozone: the viaduct of 1962 with a deck for each track and a grey floor between them, and the double track of the Meitetsu Seto line beside it,
from its island platform to the long concrete frame on which it crosses over (notes/lineside.md 3.2, aerial photograph of 2020; heights are 推定)."""
import json
import math
import os

import numpy as np
from mathutils import Vector

from lib import kit, line
from lib.sets import Set
from sets._station_east import flat, gable, ibeam, truss
from sets.lineside_kit import Land, rain, report, smooth, swept
from sets.viaduct_kit import WALL, bank_end, bare, deck, frames, girders, rect, wall

LEVELS = (0, 1, 2)
FRAME = (3788.5, 3876.0)                                                # the concrete frame over the line
SOFFIT, SLAB = 5.56, 6.30                                               # its underside and top, from rail level of the JR line
ARMS = [q[0] for q in json.load(open(os.path.join(kit.ROOT, 'data', 'catenary.json')))['supports'] if q[1] == 'arm']
SLABS = [q[0] for q in json.load(open(os.path.join(kit.ROOT, 'data', 'catenary.json')))['supports'] if q[1] == 'slab']
SPANS = [(3394.0, 3429.5, 1.7), (3490.5, 3514.0, 1.5), (3571.0, 3589.0, 1.3), (3674.0, 3688.0, 1.2), (3759.5, 3774.0, 1.3)]    # over the roads
OPEN = [(3394.0, 3429.5), (3491.0, 3514.0), (3571.0, 3589.0), (3680.0, 3688.0), (3762.0, 3773.0)]


def guard(st, levels, s, off, up, long):
    """Yellow and black beam that stops high loads before they reach the bridge."""
    for level in levels[:2]:
        n = max(1, round(long / 0.9)) if level == 0 else 1
        p = st.part(level, s)
        for i in range(n):
            p.box((0, up, -long / 2 + long * (i + 0.5) / n), (0.35, 0.5, long / n), 'paint_black' if level == 0 and i % 2 else 'sign_yellow', shade=0.9, matrix=st.frame(s, off, 0))


def jr():
    from sets.viaducts import blocks
    a, b = 3379.5, 3785.5
    st = Set('ozone_east', a, 3880.0)
    land = Land(a - 40, 3920, st.tracks)
    up = lambda s: -st.tracks['up'].nearest(*st.down.at(s)[0][::2])[1]
    flat_ = lambda v: lambda s: v
    dl, dr, ul, ur = flat_(WALL), flat_(-2.55), lambda s: up(s) + 2.55, lambda s: up(s) - WALL
    poles = [s for s in ARMS if a < s < b]
    steel = SPANS[0][:2]
    for u, v in ((a, steel[0]), (steel[1], b)):
        wall(st, LEVELS, u, v, dl, 1, high=0.95, seed=11, poles=poles)
        wall(st, LEVELS, u, v, ur, -1, high=0.95, seed=12, poles=poles)
    for off, out in ((dl, 1), (ur, -1), (dr, -1), (ul, 1)):              # the girders over the wide road: painted plates on both sides of each track
        wall(st, LEVELS, *steel, off, out, high=0.9, low=-1.7, seed=13, joints=False, mat='girder_red')
        for level in (0, 1):
            n = 24 if level == 0 else 8
            for i in range(n + 1):
                s = steel[0] + 0.15 + (steel[1] - steel[0] - 0.3) * i / n
                st.part(level, s).box((out * 0.27, -0.4, 0), (0.14, 2.5, 0.02 if level == 0 else 0.05), 'girder_red', shade=0.85, matrix=st.frame(s, off(s), 0))
    for l, r in ((dl, dr), (ul, ur)):
        side = l is dl
        deck(st, LEVELS, a, b, l, r, trough=(side, not side), seed=5)
        for u, v, deep in SPANS:
            girders(st, LEVELS, land, u, v, l, r, deep, steel='girder_red' if u == steel[0] else None)
        for u, v in blocks(a, b, SPANS, 27):
            frames(st, LEVELS, land, u, v, [lambda s: l(s) - 1.2, lambda s: r(s) + 0.9], bay=8.5)
    marks = [a + 12.0, *(v for s in OPEN for v in s), b]
    for u, v in zip(marks[::2], marks[1::2]):
        if v - u > 2:
            bare(st, LEVELS, land, u, v, lambda s: dr(s) - 0.02, lambda s: ul(s) + 0.02, up=-0.22, seed=round(u), columns=False, weeds=False)
    bank_end(st, LEVELS, land, a + 0.1, 1, 14, -24)
    bank_end(st, LEVELS, land, b - 0.1, -1, 13, -24)
    for s, sides in ((3411.5, (1, -1)), (3498, (1,)), (3579.5, (1, -1)), (3680, (1, -1)), (3766.5, (1, -1))):
        for g in sides:
            guard(st, LEVELS, s, (WALL + 1.15) if g > 0 else up(s) - WALL - 1.15, -2.6, 26 if s < 3420 else 16)
    frame(st, land, up)
    report(st)
    st.save(ao=1.6)


def frame(st, land, up):
    """The long frame: portals every 6 m, a slab over the tracks, open between the beams along its left edge."""
    a, b = FRAME
    right = -11.3
    full = lambda s: smooth([(3788, 11.6), (3822, 11.6), (3829, 7.6), (3877, 7.6)], s)     # left edge of the slab
    left = 14.2
    stain = rain(21, 0.55)
    n = 15
    at = [a + 0.5 + (b - a - 1.0) * i / (n - 1) for i in range(n)]
    for level in LEVELS:
        tone = lambda s, i: 0.72 + 0.12 * math.sin(s * 0.31 + i * 2.2) * math.sin(s * 0.13 + i)
        swept(st, level, a, b, lambda s: [(full(s) + (right - full(s)) * f, SLAB) for f in (0, 0.25, 0.5, 0.75, 1)], 'concrete', 3.0, tone)
        swept(st, level, a, b, lambda s: [(right, SOFFIT + 0.02), (full(s), SOFFIT + 0.02)], 'concrete', 6.0, 0.5)
        swept(st, level, a, b, lambda s: [(right, SLAB), (right, SLAB - 0.3), (right, SOFFIT)], 'concrete', 3.0, lambda s, i: stain(s, i / 2))
        swept(st, level, a, b, lambda s: [(full(s), SOFFIT), (full(s), SLAB)], 'concrete', 3.0, lambda s, i: stain(s, 1 - i))
        for s, d in ((a, 1), (b, -1)):
            M = st.frame(s, (full(s) + right) / 2, 0)
            st.part(level, s + d).box((0, (SOFFIT + SLAB) / 2, d * 0.1), (full(s) - right, SLAB - SOFFIT, 0.2), 'concrete', shade=0.8, matrix=M)
        for i, s in enumerate(at):
            if level == 2 and i % 2:
                continue
            M, p = st.frame(s, 0, 0), st.part(level, s)
            for x in (right + 0.5, left - 0.5):
                foot = land.at(s, x) - 0.6
                shade = lambda v: stain(v.x + v.z, min(1, max(0, (SOFFIT - v.y) / 7)))
                p.box((x, (foot + SOFFIT) / 2, 0), (1.0, SOFFIT - foot, 0.9), 'concrete', shade=shade, matrix=M)
            p.box(((left + full(s)) / 2, (SOFFIT + SLAB) / 2 - 0.1, 0), (left - full(s), SLAB - SOFFIT + 0.1, 0.9), 'concrete', shade=0.8, matrix=M)
            if level < 2:                                                # haunches
                for x, g in ((right + 1.0, 1), (left - 1.0, -1)):
                    c = [(x, SOFFIT - 0.9), (x + g * 1.3, SOFFIT + 0.02), (x, SOFFIT + 0.02)]
                    p.loft([[M @ Vector((u, y, z)) for u, y in (c if g > 0 else c[::-1])] for z in (-0.44, 0.44)], 'concrete', shade=0.66)
        for s in SLABS if level < 2 else ():                            # hangers of the feeders
            for x in (3.3, up(s) - 3.3):
                st.part(level, s).rod(st.point(s, x, SOFFIT + 0.05), st.point(s, x, 4.5), 0.045, 'galvanized', 6 if level == 0 else 3)
        if level < 2:                                                   # wall between the columns on the right, as high as the train's windows
            swept(st, level, a, b, lambda s: [(right + 0.9, 0.9), (right + 0.9, -1.2)][::-1], 'concrete', 3.0, 0.7)
            swept(st, level, a, b, lambda s: [(right + 0.7, 0.9), (right + 0.7, -3.0)], 'concrete', 3.0, 0.75)
            swept(st, level, a, b, lambda s: [(right + 0.9, 0.9), (right + 0.7, 0.9)], 'concrete', 3.0, 0.8)


# ---- Meitetsu Seto line -----------------------------------------------------------------------------------------------

# middle of its two tracks, as (s, off) of the JR down track; half the distance between them
MAP = [(2955, 335), (2958, 317.8), (2962, 284.8), (2967, 264.4), (2978, 229.9), (2989, 205.9), (3001, 185.2), (3015, 163.5), (3045, 127.7), (3072, 102.1), (3112, 77), (3139, 63.5), (3166, 53), (3200, 44.0), (3229, 38.8),
       (3263, 33.6), (3300, 27.7), (3331, 22.7), (3364, 18.0), (3400, 13.2), (3430, 10.9), (3464, 9.9), (3526, 9.3), (3561, 9.3), (3628, 9.2), (3687, 9.0), (3750, 9.0), (3784, 7.4), (3821, 2.0), (3833, -0.8), (3853, -6.0),
       (3874, -12.6), (3899, -23.0), (3926, -36.5), (3943, -46.5), (3967, -62.4), (3986, -77.4), (4010, -99), (4030, -121.3), (4042, -137.9), (4055, -158.1), (4063, -175.7), (4138, -364)]
HALF = [(3100, 1.95), (3166, 4.8), (3200, 6.0), (3263, 6.3), (3331, 6.7), (3364, 6.0), (3400, 4.2), (3430, 2.75), (3464, 1.95)]
LEVEL = [(2955, 0.0), (3430, 0.0), (3590, 0.5), (3620, 1.1), (3780, 6.2), (3808, 6.95)]      # its rails above 14.5 m; then with the frame
SETO_SPANS = [(3232, 3254), (3394, 3430), (3488, 3507), (3571, 3589), (3673, 3688), (3758, 3775)]


def seto_track(jr):
    P = [jr.beside(s, o) for s, o in MAP]
    x, z = np.array([p[0] for p in P]), np.array([p[2] for p in P])
    far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
    t = np.arange(0, far[-1], 1.0)
    k = np.hanning(41)
    k /= k.sum()
    soft = lambda v: np.convolve(np.pad(v, 20, mode='reflect', reflect_type='odd'), k, mode='valid')
    x, z = soft(np.interp(t, far, x))[::4], soft(np.interp(t, far, z))[::4]
    s = np.interp(t, far, [q[0] for q in MAP])[::4]                      # place along the JR line
    base = 14.5
    y = []
    for v in s:
        if v < 3808:
            y.append(base + float(np.interp(v, *zip(*LEVEL))))
        elif v < 3880:
            y.append(jr.at(v)[0][1] + SLAB + 0.62)
        else:
            y.append(jr.at(3880)[0][1] + SLAB + 0.62 - max(0.0, v - 3960) * 0.02)
    y = np.convolve(np.pad(y, 6, mode='edge'), np.ones(13) / 13, mode='valid')
    length = float(np.hypot(np.diff(x), np.diff(z)).sum())
    return line.Track({'id': 'down', 'length': length, 'kind': 'main', 'bridges': [], 'x': list(x), 'y': [float(v) for v in y], 'z': list(z)}), s


def seto():
    jr_ = line.load()['down']
    way, along = seto_track(jr_)
    st = Set('seto', 0, way.length, {'down': way})
    land = Land(0, way.length, {'down': way})
    here = lambda s: float(np.interp(s, along, np.arange(len(along)) * way.step)) if s < along[-1] else way.length
    back = lambda t: float(np.interp(t, np.arange(len(along)) * way.step, along))
    half = lambda t: smooth(HALF, back(t))
    left, right = lambda t: half(t) + 2.75, lambda t: -half(t) - 2.75
    F0, F1 = here(FRAME[0]), here(3874.0)
    poles = [here(s) for s in (3020, 3060, 3110, 3160, 3198, 3229, 3263, 3301, 3333, 3364, 3397, 3431, 3470, 3508, 3547, 3591, 3631, 3672, 3707, 3741, 3762, 3783)] + [here(3783) + d for d in (17, 36, 57, 79, 103, 131, 160, 190, 222, 256, 290)]
    poles = [t for t in poles if t < way.length - 2]
    off = lambda t, g: g * (half(t) + 2.95)
    apart = here(3254)                                                   # west of it each track has a deck of its own
    wall(st, LEVELS, 0, way.length, left, 1, high=0.9, seed=31, poles=[t for t in poles if not F0 - 1 < t < F1 + 1])
    wall(st, LEVELS, 0, way.length, right, -1, high=0.9, seed=32, poles=[t for t in poles if not F0 - 1 < t < F1 + 1])
    il, ir = lambda t: half(t) - 2.6, lambda t: -half(t) + 2.6
    p0 = here(3150)
    for side, x in ((-1, il), (1, ir)):
        wall(st, LEVELS, p0, apart, x, side, high=0.6, seed=33)
    for u, v, sides in ((0, p0, [(left, right)]), (p0, apart, [(left, il), (ir, right)]), (apart, F0, [(left, right)]), (F1, way.length, [(left, right)])):
        for l, r in sides:
            deck(st, LEVELS, u, v, l, r, trough=(l is left, r is right), seed=7)
    for level in LEVELS:                                                 # on the frame: a ledge that lifts it over the slab
        swept(st, level, F0, F1, lambda s: [(left(s), -0.79), (right(s), -0.79)], 'ballast_old', 4.0, 0.95)
    spans = [(here(a), here(b), 1.6) for a, b in SETO_SPANS] + [(here(3874) + 1, here(3874) + 21, 1.8), (here(3944), here(3966), 1.7)]
    from sets.viaducts import blocks
    for u, v, deep in spans:
        for l, r in ([(left, il), (ir, right)] if u < apart - 5 else [(left, right)]):
            girders(st, LEVELS, land, u, v, l, r, deep)
    for u, v in blocks(0, way.length, spans, 27, extra=(p0, apart, F0, F1)):
        if F0 - 1 < (u + v) / 2 < F1 + 1:
            continue
        for l, r in ([(left, il), (ir, right)] if p0 < (u + v) / 2 < apart else [(left, right)]):
            rows = [lambda t, l=l: l(t) - 1.2, lambda t, r=r: r(t) + 1.2]
            if l((u + v) / 2) - r((u + v) / 2) > 14:
                rows[1:1] = [lambda t: half(t) - 2.6, lambda t: 2.6 - half(t)]
            frames(st, LEVELS, land, u, v, rows, bay=8.5)
    rails(st, way, half)
    platform(st, here, half)
    wires(st, poles, half)
    for level, cell in list(st.parts):
        t = (cell + 0.5) * st.cell
        d = jr_.nearest(*way.at(t)[0][::2])[1]
        if d > (100, 290, 1e9)[level]:
            del st.parts[level, cell]
    report(st)
    st.save(ao=1.4)


def rails(st, way, half):
    for level in LEVELS:
        for g in (1, -1):
            c = lambda t: g * half(t)
            if level < 2:
                swept(st, level, 0, way.length, lambda t: [(c(t) + 2.5, -0.74), (c(t) + 1.4, -0.24), (c(t) - 1.4, -0.24), (c(t) - 2.5, -0.74)], 'ballast_old', 5.0, lambda s, i: 1.12 + 0.1 * math.sin(s * 1.3 + i))
            for r in (0.56, -0.56):
                if level < 2:
                    swept(st, level, 0, way.length, lambda t: [(c(t) + r + 0.033, -0.17), (c(t) + r + 0.033, 0), (c(t) + r - 0.033, 0), (c(t) + r - 0.033, -0.17)], 'rust', 5.0, 1.0)
                swept(st, level, 0, way.length, lambda t: [(c(t) + r + 0.028, 0.003), (c(t) + r - 0.028, 0.003)], 'steel_bright', 5.0, 1.0)
            if level < 2:
                t = 0.4
                while t < way.length:
                    M = st.frame(t, c(t), -0.21)
                    st.part(level, t).box((0, 0, 0), (2.0, 0.09, 0.2), 'concrete', shade=0.85 + 0.1 * math.sin(t * 7), matrix=M)
                    t += 0.68 if level == 0 else 2.72


def platform(st, here, half):
    """Island platform of Ozone on the Seto line, its low dark roof and the white ends without a roof."""
    a, b = here(3268), here(3386)
    r0, r1 = here(3285), here(3364)
    e = lambda t: max(1.0, half(t) - 1.45)
    for level in LEVELS:
        swept(st, level, a, b, lambda t: [(e(t), 1.07), (e(t) - 0.5, 1.07), (e(t) - 1.0, 1.07), (-e(t) + 1.0, 1.07), (-e(t) + 0.5, 1.07), (-e(t), 1.07)], 'coping', 5.0, lambda s, i: 1.0 if i in (0, 1, 4, 5) else 0.82)
        for g in (1, -1):
            o = (lambda t: [(e(t), -0.8), (e(t) - 0.1, 0.92), (e(t), 0.92), (e(t), 1.07)]) if g > 0 else (lambda t: [(-e(t), 1.07), (-e(t), 0.92), (-e(t) + 0.1, 0.92), (-e(t), -0.8)])
            swept(st, level, a, b, o, 'concrete', 5.0, 0.8)
            if level < 2:
                swept(st, level, a + 1, b - 1, lambda t: (lambda c: [(c + 0.15, 1.076), (c - 0.15, 1.076)])(g * (e(t) - 0.95)), 'tactile', 5.0, 1.0)
        # roof
        w = lambda t: e(t) + 0.15
        swept(st, level, r0, r1, lambda t: [(w(t), 4.35), (0, 4.75), (-w(t), 4.35)], 'slate_roof', 6.0, 0.9)
        swept(st, level, r0, r1, lambda t: [(-w(t), 4.18), (0, 4.55), (w(t), 4.18)], 'steel_white', 6.0, 0.62)
        for g in (1, -1):
            swept(st, level, r0, r1, (lambda t: [(w(t), 4.12), (w(t), 4.4)]) if g > 0 else (lambda t: [(-w(t), 4.4), (-w(t), 4.12)]), 'steel_white', 6.0, 0.85)
        n = 15
        for i in range(n):
            t = r0 + 2.5 + (r1 - r0 - 5) * i / (n - 1)
            M, p = st.frame(t, 0, 0), st.part(level, t)
            for x in (1.7, -1.7):
                p.box((x, 2.8, 0), (0.18, 3.5, 0.18), 'steel_white', shade=0.9, matrix=M)
            if level < 2:
                p.rod(M @ Vector((-w(t) + 0.1, 4.16, 0)), M @ Vector((w(t) - 0.1, 4.16, 0)), 0.07, 'steel_white', 4)
        for s, d in ((a, -1), (b, 1)):
            M = st.frame(s, 0, 0)
            st.part(level, s - d).box((0, 0.1, 0), (2 * e(s), 1.94, 0.2), 'concrete', shade=0.8, matrix=M)
            if level < 2:
                st.part(level, s - d).box((0, 1.65, -d * 0.2), (2 * e(s) - 0.4, 1.1, 0.08), 'steel_white', shade=0.85, matrix=M)
        if level < 2:                                                   # benches, machines, the ways down with their glass
            for k, (long, wide, high, mat) in enumerate(((7.0, 2.6, 1.1, 'panel_white'), (2.2, 0.8, 1.9, 'panel_grey'), (6.5, 2.6, 1.1, 'panel_white'), (2.4, 0.6, 0.45, 'plastic_blue'), (1.1, 0.8, 1.85, 'steel_white'), (2.4, 0.6, 0.45, 'plastic_blue'))):
                t = r0 + 10 + k * 11.5
                st.part(level, t).box((0, 1.07 + high / 2, 0), (wide, high, long), mat, shade=0.9, matrix=st.frame(t, 0, 0))


def wires(st, poles, half):
    """Portals of the overhead line with the contact and carrying wires (1500 V)."""
    for level in LEVELS:
        last = None
        for t in poles:
            M, p = st.frame(t, 0, 0), st.part(level, t)
            at = lambda x, y: M @ Vector((x, y, 0))
            w = half(t) + 3.15
            for g in (1, -1):
                p.rod(at(g * w, -1.2), at(g * w, 7.6), 0.15, 'concrete_pole', 8 if level == 0 else 4)
            if level == 2:
                continue
            truss(p, at(w, 6.9), at(-w, 6.9), 0.55, 'galvanized', max(4, round(2 * w / 1.1)), r=0.035, sides=4 if level == 0 else 3)
            now = []
            for g in (1, -1):
                c = g * half(t)
                p.rod(at(c, 6.65), at(c, 5.55), 0.03, 'galvanized', 5 if level == 0 else 3)
                p.rod(at(c, 5.95), at(c + g * 0.9, 5.3), 0.02, 'galvanized', 4 if level == 0 else 3, caps=False)
                now.append((at(c + g * 0.15, 5.05), at(c, 5.95)))
            if last and (now[0][0] - last[0][0]).length < 60:
                for (c0, m0), (c1, m1) in zip(last, now):
                    p.rod(c0, c1, 0.008, 'copper_old', 3, caps=False)
                    k = 8 if level == 0 else 3
                    q = [m0.lerp(m1, i / k) - Vector((0, 1.6 * (i / k) * (1 - i / k), 0)) for i in range(k + 1)]
                    for u, v in zip(q, q[1:]):
                        p.rod(u, v, 0.008, 'copper_old', 3, caps=False)
                    for i in range(1, k if level == 0 else 1):
                        p.rod(q[i], c0.lerp(c1, i / k), 0.004, 'copper_old', 3, caps=False)
            last = now


def build():
    jr()
    seto()
