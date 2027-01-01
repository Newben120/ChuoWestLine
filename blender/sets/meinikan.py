"""名二環 (東名阪自動車道 in the older photographs) over the viaduct at s 7658: two decks on green plate girders, green heads on square pale piers, above 国道302号
(notes/lineside.md 3.5; photograph of 2015-04 and the view from Kachigawa station of 2023-01, aerial photograph of 2020). Built along the road, s = 0 at its south end."""
import math

import numpy as np
from mathutils import Vector

from lib import line
from lib.sets import Set
from sets.lineside_kit import Land, rain, report, swept

LEVELS = (0, 1, 2)
# the middle of the road, (s, off) of the down track, from the map of GSI
MAP = [(7790, -610), (7761, -453.2), (7662, -360), (7646, -297), (7641.5, -246), (7647, -168.4), (7652, -120.1), (7657, -7.5), (7661, 90), (7666, 187.6), (7668, 324.3), (7669, 396.3), (7670, 560)]
CLEAR = 6.45                                                            # underside of the girders above the rails
DEEP = 2.5
OUT, GAP = 10.35, 0.35                                                  # edges of the decks from the middle of the road
GREEN = 'bridge_green'


def road(down):
    """The road as a track of its own: even steps along smooth curves, level over the line, a little lower at both ends."""
    P = np.array([down.beside(s, o)[::2] for s, o in MAP])
    far = [0.0, *np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, far[-1], 1.0)
    x, z = (np.interp(t, far, P[:, i]) for i in (0, 1))
    k = np.hanning(91)
    k /= k.sum()
    soft = lambda v: np.convolve(np.pad(v, 45, mode='reflect', reflect_type='odd'), k, mode='valid')
    x, z = soft(x)[::5], soft(z)[::5]
    here = down.at(7657)[0]
    n = np.argmin((x - here[0]) ** 2 + (z - here[2]) ** 2)
    top = here[1] + CLEAR + DEEP + 0.25
    y = top - 0.000012 * ((np.arange(len(x)) - n) * 5.0) ** 2
    length = float(np.linalg.norm(np.diff(np.stack([x, z], 1), axis=0), axis=1).sum())
    return line.Track({'id': 'down', 'length': length, 'kind': 'road', 'bridges': [], 'x': list(x), 'y': list(y), 'z': list(z)}), n * length / (len(x) - 1)


def paint(seed):
    return lambda v: (lambda k: (k, k, k * 0.97))(0.92 + 0.10 * math.sin(v.x * 0.37 + v.z * 0.29 + seed) * math.sin(v.y * 1.9 + v.x * 0.13))


def build():
    down = line.load()['down']
    way, here = road(down)
    st = Set('meinikan', 0, way.length, {'down': way})
    near = Land(7560, 7760, {'down': down})
    def ground(s, off):
        x, y, z = way.beside(s, off)
        g = near.world(x, z)
        return (g if g == g else down.at(7657)[0][1] - 7.3) - y
    piers = [here - 24.0, here + 20.0]                                  # either side of the railway
    while piers[0] > 45:
        piers.insert(0, piers[0] - 42.0)
    while piers[-1] < way.length - 45:
        piers.append(piers[-1] + 42.0)
    ends = [0.0, *piers, way.length]
    low = -DEEP - 0.25
    for level in LEVELS:
        pace = (3.0, 6.0, 14.0)[level]
        stain = rain(3, 0.66)
        for side in (1, -1):
            a, b = side * GAP, side * OUT
            l, r = max(a, b), min(a, b)
            # slab, road surface, parapets
            swept(st, level, 0, way.length, [(l, 0.0), (r, 0.0)], 'asphalt', pace, 1.15)
            swept(st, level, 0, way.length, [(r, -0.28), (r + 1.3, -0.45), (l - 1.3, -0.45), (l, -0.28)], 'concrete', pace, lambda s, i: (0.62, 0.45, 0.45, 0.62)[i])
            for x, out in ((l, 1), (r, -1)):
                outer = abs(x) > 5
                h = 1.0
                face = [(x, h), (x, 0.0)] if out > 0 else [(x, 0.0), (x, h)]
                rear = [(x + out * 0.24, -0.34), (x + out * 0.24, 0.3), (x + out * 0.24, h)] if out > 0 else [(x + out * 0.24, h), (x + out * 0.24, 0.3), (x + out * 0.24, -0.34)]
                cap = [(x + out * 0.24, h), (x, h)] if out > 0 else [(x, h), (x + out * 0.24, h)]
                swept(st, level, 0, way.length, face, 'concrete', pace, 0.85)
                if outer:
                    swept(st, level, 0, way.length, rear, 'concrete', pace, lambda s, i, out=out: stain(s, ((1, 0.5, 0) if out > 0 else (0, 0.5, 1))[i]))
                swept(st, level, 0, way.length, cap, 'concrete', pace, 0.8)
                if outer:                                               # pale screens with posts on the outer sides
                    swept(st, level, 0, way.length, [(x + out * 0.1, 3.0), (x + out * 0.1, h)] if out > 0 else [(x + out * 0.1, h), (x + out * 0.1, 3.0)], 'panel_grey', pace, 1.0)
                    swept(st, level, 0, way.length, [(x + out * 0.16, h), (x + out * 0.16, 3.0)] if out > 0 else [(x + out * 0.16, 3.0), (x + out * 0.16, h)], 'panel_grey', pace, lambda s, i: 0.95 + 0.05 * math.sin(s))
                    if level < 2:
                        s = 1.0
                        while s < way.length:
                            st.part(level, s).box((0, 1.4, 0), (0.14, 3.3, 0.12), 'steel_white', shade=0.9, matrix=st.frame(s, x + out * 0.2, 0))
                            s += 4.0 if level == 0 else 8.0
            # girders with their stiffeners, cross frames and the lower flanges
            xs = [side * (GAP + 1.3), side * (GAP + 3.77), side * (GAP + 6.23), side * (OUT - 1.3)]
            for i, x in enumerate(xs if level < 2 else xs[::3]):
                edge = abs(x) > 8
                k = paint(i + side)
                for u, v in zip(ends, ends[1:]):
                    swept(st, level, u + 0.06, v - 0.06, [(x + 0.01, low), (x + 0.01, -0.44)], GREEN, pace * 1.3, 0.95)
                    swept(st, level, u + 0.06, v - 0.06, [(x - 0.01, -0.44), (x - 0.01, low)], GREEN, pace * 1.3, 0.95)
                    swept(st, level, u + 0.06, v - 0.06, [(x - 0.26, low), (x + 0.26, low)], GREEN, pace * 1.3, 0.7)
                    swept(st, level, u + 0.06, v - 0.06, [(x + 0.26, low + 0.035), (x - 0.26, low + 0.035)], GREEN, pace * 1.3, 1.05)
                    if level < 2:
                        n = round((v - u) / (1.5 if level == 0 else 4.5))
                        for j in range(n + 1):
                            s = u + 0.15 + (v - u - 0.3) * j / n
                            d = 1 if x > 0 else -1
                            for g in ((d,) if edge else (1, -1)) if level == 0 else ((d,) if edge else ()):
                                st.part(level, s).box((g * 0.09, (low - 0.44) / 2, 0), (0.15, -0.5 - low, 0.014 if level == 0 else 0.03), GREEN, shade=k, matrix=st.frame(s, x, 0))
            if level < 2:
                for u, v in zip(ends, ends[1:]):
                    n = round((v - u) / 6)
                    for j in range(n + 1):
                        s = u + 0.4 + (v - u - 0.8) * j / n
                        F = st.frame(s, 0, 0)
                        p = st.part(level, s)
                        for x0, x1 in zip(xs, xs[1:]):
                            for y0, y1 in ((-0.7, low + 0.25), (low + 0.25, -0.7), (low + 0.22, low + 0.22)):
                                p.rod(F @ Vector((x0, y0, 0)), F @ Vector((x1, y1, 0)), 0.05, GREEN, 4 if level == 0 else 3, caps=False)
                        e = side * (OUT - 1.3)                          # brackets under the edge
                        p.rod(F @ Vector((e, -1.2, 0)), F @ Vector((side * (OUT - 0.1), -0.5, 0)), 0.05, GREEN, 4 if level == 0 else 3, caps=False)
        # piers: square pale columns with a green head, one for each deck, pipes down their sides
        for s in piers:
            for side in (1, -1):
                c = side * (GAP + OUT) / 2
                M = st.frame(s, c, 0)
                p = st.part(level, s)
                foot = ground(s, c) - 0.6
                head = low - 0.25
                w = 1.15
                shade = lambda v: 0.95 - 0.06 * max(0, math.sin(v.y * 0.8 + s)) - 0.05 * math.sin(v.x + v.z)
                hw = (OUT - GAP) / 2 - 0.5
                ring = [(-hw, head), (-hw, head - 0.9), (-w - 0.1, head - 2.3), (w + 0.1, head - 2.3), (hw, head - 0.9), (hw, head)]
                p.loft([[M @ Vector((x, y, z)) for x, y in ring] for z in (-1.1, 1.1)], GREEN, shade=paint(s))
                p.box((0, (head - 2.3 + foot) / 2, 0), (w * 2, head - 2.3 - foot, w * 2), 'steel_white', bevel=0.08 if level == 0 else 0, shade=shade, matrix=M)
                if level == 2:
                    continue
                for z in (-1.12, 1.12):
                    for x in (-hw * 0.9, -hw * 0.5, 0, hw * 0.5, hw * 0.9):
                        p.box((x, head - 0.55, z), (0.05, 0.9, 0.12), GREEN, shade=0.9, matrix=M)
                for x in (GAP + 1.3, GAP + 3.77, GAP + 6.23, OUT - 1.3):
                    p.box((side * x - c, head + 0.12, 0), (0.5, 0.24, 0.9), 'paint_black', matrix=M)
                p.rod(M @ Vector((side * (w + 0.12), head - 1.6, 0.5)), M @ Vector((side * (w + 0.12), foot, 0.5)), 0.09, 'pole_grey', 7 if level == 0 else 4, caps=False)
                if level == 0:
                    y = head - 3.2
                    while y > foot + 1:
                        p.box((side * (w + 0.1), y, 0.5), (0.14, 0.08, 0.26), 'galvanized', matrix=M)
                        y -= 1.8
                    for z in (-w - 0.01, w + 0.01):                      # welds round the column
                        for y in (head - 5.2, head - 8.6):
                            p.box((0, y, z), (w * 1.9, 0.03, 0.012), 'steel_white', shade=0.7, matrix=M)
    for level, cell in list(st.parts):                                  # nobody comes near the far ends: the next level does there
        if abs((cell + 0.5) * st.cell - here) > (85, 300, 1e9)[level]:
            del st.parts[level, cell]
    report(st)
    st.save(ao=1.6)
