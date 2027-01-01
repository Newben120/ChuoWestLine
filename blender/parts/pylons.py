"""Steel towers of transmission lines, two circuits of three wires and an earth wire on top. The arms reach along x, the lines run along z, y = 0 the ground.

`near` parts are solid angle steel. From afar the page draws the same bars as thin ribbons (src/line/power.js): their ends are written to
data/power.json under "made", with the ends of the insulators. Shapes are the usual ones in Japan (estimate).
"""
import json
import os

from mathutils import Vector

from lib.kit import ROOT, Part

FILE = os.path.join(ROOT, 'data', 'power.json')
# height, half widths at the foot, the waist and the top, height of the waist, arms (height, reach), painted red and white
SHAPES = {
    'big': (44.0, 3.9, 1.05, 0.62, 25.5, ((27.5, 4.3), (32.3, 5.0), (37.1, 4.3)), False),
    'slim': (34.0, 2.3, 0.85, 0.55, 19.0, ((20.2, 3.3), (23.9, 3.8), (27.6, 3.3)), False),
    'red': (70.0, 6.2, 1.5, 0.8, 42.0, ((45.0, 5.6), (52.0, 6.6), (59.0, 5.6)), True),
}
MADE = {}


def bars(name):
    """[(a, b, half width, weight)]; weight 0 legs, 1 bracing."""
    high, foot, waist, top, knee, arms, _ = SHAPES[name]
    last = arms[-1][0] + 1.6
    half = lambda y: foot + (waist - foot) * y / knee if y < knee else waist + (top - waist) * (y - knee) / (last - knee)
    out = []
    levels = [0.0]
    while levels[-1] < knee - 1.2:                                       # panels about as high as they are wide
        levels.append(min(knee, levels[-1] + max(1.7, half(levels[-1]) * 1.65)))
    levels[-1] = knee
    while levels[-1] < last - 0.8:
        levels.append(min(last, levels[-1] + max(1.5, half(levels[-1]) * 2.1)))
    levels[-1] = last
    corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    at = lambda k, y: Vector((corners[k % 4][0] * half(y), y, corners[k % 4][1] * half(y)))
    for n, (y0, y1) in enumerate(zip(levels, levels[1:])):
        for k in range(4):
            out.append((at(k, y0), at(k, y1), 0.085 if y0 < knee else 0.06, 0))
            out.append((at(k, y0), at(k + 1, y1), 0.04, 1))
            out.append((at(k + 1, y0), at(k, y1), 0.04, 1))
            if n % 2 == 0 and n:
                out.append((at(k, y0), at(k + 1, y0), 0.035, 1))
    peak = Vector((0, high, 0))
    for k in range(4):
        out.append((at(k, last), peak, 0.05, 0))
    for y, reach in arms:
        for g in (1, -1):
            tip = Vector((g * reach, y + 0.15, 0))
            for z in (1, -1):
                w, v = half(y), half(y + 1.5)
                low, up = Vector((g * w, y, z * w)), Vector((g * v, y + 1.5, z * v))
                out.append((low, tip, 0.05, 0))
                out.append((up, tip, 0.045, 0))
                for t in (0.33, 0.66):
                    out.append((low.lerp(tip, t), up.lerp(tip, max(0, t - 0.3)), 0.03, 1))
            for t in (0.25, 0.5, 0.75):
                a, b = Vector((g * half(y), y, half(y))).lerp(tip, t), Vector((g * half(y), y, -half(y))).lerp(tip, t)
                out.append((a, b, 0.03, 1))
    return out


def tower(name):
    high, foot, *_, arms, painted = SHAPES[name]
    p = Part(f'{name}_near')
    band = high / 7
    for a, b, r, _ in bars(name):
        if painted:                                                      # seven bands, red at both ends
            lo, hi = sorted((a, b), key=lambda v: v.y)
            cuts = [lo.y] + [band * i for i in range(1, 7) if lo.y + 0.05 < band * i < hi.y - 0.05] + [hi.y]
            run = (hi.y - lo.y) or 1
            for u, v in zip(cuts, cuts[1:]):
                q = ('tower_red', 'paint_white')[min(6, int(((u + v) / 2) / band)) % 2]
                p.rod(lo.lerp(hi, (u - lo.y) / run), lo.lerp(hi, (v - lo.y) / run), r * 1.25, q, 4, caps=False)
            if hi.y - lo.y < 0.02:
                p.rod(a, b, r * 1.25, ('tower_red', 'paint_white')[min(6, int(a.y / band)) % 2], 4, caps=False)
        else:
            p.rod(a, b, r * 1.25, 'galvanized', 4, caps=False, shade=1.15)
    for x in (1, -1):
        for z in (1, -1):
            p.rod((x * foot, -0.8, z * foot), (x * foot, 0.35, z * foot), 0.42, 'concrete', 10, r2=0.32)
    hang = []
    for y, reach in arms:
        for g in (1, -1):
            for i in range(9):
                p.rod((g * reach, y - 0.12 - 0.17 * i, 0), (g * reach, y - 0.2 - 0.17 * i, 0), 0.125, 'insulator', 8, r2=0.05)
            p.rod((g * reach, y + 0.15, 0), (g * reach, y - 1.75, 0), 0.022, 'galvanized', 5)
            hang.append([g * reach, round(y - 1.75, 2)])
    flat = []
    for a, b, r, w in bars(name):
        flat.append([*(round(v, 2) for v in (*a, *b)), round(r, 3), w])
    for y, reach in arms:
        for g in (1, -1):
            flat.append([g * reach, y + 0.15, 0, g * reach, y - 1.75, 0, 0.09, 2])
    MADE[name] = {'high': high, 'bars': flat, 'hang': hang, 'peak': high - 0.1}
    return p.finish()


def build():
    objects = [tower(n) for n in SHAPES]
    data = json.load(open(FILE))
    data['made'] = MADE
    with open(FILE, 'w') as f:
        f.write('{\n' + ',\n'.join(f'  "{k}": ' + (('[\n    ' + ',\n    '.join(json.dumps(x, ensure_ascii=False) for x in v) + '\n  ]') if isinstance(v, list) else json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in data.items()) + '\n}\n')
    return objects
