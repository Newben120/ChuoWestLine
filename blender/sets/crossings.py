"""The ways over the tracks at the ten level crossings (data/crossings.json): slabs between the rails, slopes, paint, fences.
What stands and moves there is in blender/parts/crossings.py and src/line/crossings.js. One set for each crossing."""
import json
import math

from lib import kit, line
from lib.sets import Set
from parts.crossings import FILE, write
from sets._station_east import flat, tone
from sets.lineside_kit import Land, fence, tufts

DATA = json.load(open(FILE))
IN, OUT = 0.4685, 0.603                                                   # the gap for the flanges and the head of the rail, from the middle of the track


def build():
    tracks = line.load()
    made = {}
    for c in DATA['list']:
        made[c['id']] = crossing(c, tracks)
    data = open(FILE).read()
    write(data, {**json.loads(data)['made'], 'gates': made})


def crossing(c, tracks):
    st = Set(f'crossing_{c["id"]}', c['s'] - 40, c['s'] + 40, tracks, cell=80.0)
    land = Land(c['s'] - 60, c['s'] + 60, tracks)
    K, W, seed = c['skew'], c['width'], int(c['id'])
    T = sorted(c['tracks'], reverse=True)                                 # from the left (north) to the right
    place = lambda off, q, up: st.point(c['s'] + K * off + q, off, up)
    beds = [(o + 0.86, y - r * 0.86) for o, y, r in T] + [(o - 0.86, y + r * 0.86) for o, y, r in T]
    beds.sort(reverse=True)
    first, last = T[0][0] + 1.75, T[-1][0] - 1.75
    ends = [(c['ends'][0], land.at(c['s'] + K * c['ends'][0], c['ends'][0]) + 0.05), (c['ends'][1], land.at(c['s'] + K * c['ends'][1], c['ends'][1]) + 0.05)]

    def height(off):
        """Of the way, from its northern to its southern end."""
        if off > first:
            f = (off - first) / (ends[0][0] - first)
            return beds[0][1] + (ends[0][1] - beds[0][1]) * f * f * (3 - 2 * f)
        if off < last:
            f = (off - last) / (ends[1][0] - last)
            return beds[-1][1] + (ends[1][1] - beds[-1][1]) * f * f * (3 - 2 * f)
        for (a, u), (b, v) in zip(beds, beds[1:]):
            if b <= off <= a:
                return v + (u - v) * (off - b) / (a - b)
        return beds[0][1] if off > beds[0][0] else beds[-1][1]
    # pieces across the tracks
    gaps = []
    for o, _, _ in T:
        gaps += [(o + OUT, o + IN), (o - IN, o - OUT)]
    gaps.sort(reverse=True)
    solid, at = [], first
    for a, b in gaps:
        if at - a > 0.05:
            solid.append((at, a, 'slab'))
        at = min(at, b)
    solid.append((at, last, 'slab'))
    paint = c.get('paint')
    lanes = [(-W / 2, W / 2, None)]
    if c['kind'] == 'road':                                              # footways on both sides
        lanes = [(-W / 2, -W / 2 + 2.9, 'foot'), (-W / 2 + 2.9, W / 2 - 2.9, None), (W / 2 - 2.9, W / 2, 'foot')]
    elif paint:
        a, b = paint[0] - W / 2, paint[1] - W / 2
        lanes = [q for q in ((-W / 2, a, 'edge'), (a, b, 'green'), (b, W / 2, 'edge' if W - paint[1] < 1 else None)) if q[1] - q[0] > 0.03]
    wear = lambda v: 0.93 + 0.1 * math.sin(v.x * 1.7 + v.z * 2.3) * math.sin(v.x * 0.9 - v.z * 1.1) + 0.05 * math.sin(v.x * 9.1 + v.z * 7.7)
    for level in (0, 1, 2):
        p = st.part(level, c['s'])
        if level == 2:
            for a, b in ((ends[0][0], first), (first, last), (last, ends[1][0])):
                flat(p, [place(a, -W / 2, height(a)), place(b, -W / 2, height(b)), place(b, W / 2, height(b)), place(a, W / 2, height(a))], 'concrete' if a == first and c['kind'] != 'road' else 'asphalt', 1.0)
            continue
        for a, b, _ in solid:
            # slabs of concrete about a metre long; asphalt between the tracks where there is much room
            wide = a - b > 1.3 and c['kind'] != 'foot'
            for q0, q1, lane in lanes:
                n = max(1, round((q1 - q0) / (1.0 if level == 0 else 4.0)))
                for i in range(n):
                    u, v = q0 + (q1 - q0) * i / n, q0 + (q1 - q0) * (i + 1) / n
                    k = 0.9 + 0.2 * tone(c['id'], round(a, 2), i, lane)
                    joint = 0.005 if level == 0 and not wide else 0
                    mat, tint = ('paving_green', (0.95, 1.0, 1.0)) if lane == 'green' else ('asphalt', (1.35, 1.33, 1.3)) if wide and lane != 'foot' else ('concrete', (1.05, 1.0, 0.95)) if lane == 'edge' else ('concrete', (0.74, 0.70, 0.65)) if lane == 'foot' else ('concrete', (0.5, 0.49, 0.475) if c['kind'] == 'road' else (0.76, 0.74, 0.71))
                    rows = [a, (a + b) / 2, b] if a - b > 0.8 and level == 0 else [a, b]
                    for r0, r1 in zip(rows, rows[1:]):
                        flat(p, [place(r0, u + joint, height(r0) - 0.004), place(r1, u + joint, height(r1) - 0.004), place(r1, v - joint, height(r1) - 0.004), place(r0, v - joint, height(r0) - 0.004)], mat,
                             lambda x, k=k, tint=tint: tuple(k * wear(x) * t for t in tint))
            if level == 0:                                               # edges of the slabs beside the rails and a dark floor under the joints
                flat(p, [place(a, -W / 2, height(a) - 0.03), place(b, -W / 2, height(b) - 0.03), place(b, W / 2, height(b) - 0.03), place(a, W / 2, height(a) - 0.03)], 'concrete_dark', 0.5)
            for side in (-1, 1):                                          # open ends of the slabs
                q = side * W / 2
                flat(p, [place(a, q, height(a) - 0.004), place(b, q, height(b) - 0.004), place(b, q, height(b) - 0.3), place(a, q, height(a) - 0.3)], 'concrete', 0.7, both=True)
        for a, b in gaps:                                                # bottom of the gap, angle irons along it
            inner = b if any(abs(b - (o + IN)) < 1e-6 for o, _, _ in T) else a
            d = 0.012 if inner == b else -0.012
            flat(p, [place(a, -W / 2, height(a) - 0.055), place(b, -W / 2, height(b) - 0.055), place(b, W / 2, height(b) - 0.055), place(a, W / 2, height(a) - 0.055)], 'rubber', 1.0)
            if level == 0:
                flat(p, [place(inner - 0.012, -W / 2, height(inner)), place(inner + 0.012, -W / 2, height(inner)), place(inner + 0.012, W / 2, height(inner)), place(inner - 0.012, W / 2, height(inner))], 'steel_rusty', 0.9)
                flat(p, [place(inner + d, -W / 2, height(inner)), place(inner + d, W / 2, height(inner)), place(inner + d, W / 2, height(inner) - 0.06), place(inner + d, -W / 2, height(inner) - 0.06)], 'steel_rusty', 0.6, both=True)
        # slopes up to the tracks
        for a, b in ((ends[0][0], first), (last, ends[1][0])):
            n = 8 if level == 0 else 3
            rows = [a + (b - a) * i / n for i in range(n + 1)]
            m = max(2, round(W / (0.9 if level == 0 else 3)))
            for r0, r1 in zip(rows, rows[1:]):
                for i in range(m):
                    u, v = -W / 2 + W * i / m, -W / 2 + W * (i + 1) / m
                    flat(p, [place(r0, u, height(r0)), place(r1, u, height(r1)), place(r1, v, height(r1)), place(r0, v, height(r0))], 'asphalt', lambda x: 1.3 * wear(x))
                for side in (-1, 1):
                    q, e = side * W / 2, side * (W / 2 + 0.06)
                    deep = lambda r: min(0.75, height(r) - land.at(c['s'] + K * r + e, r) + 0.12)
                    flat(p, [place(r0, q, height(r0)), place(r1, q, height(r1)), place(r1, e, height(r1) - deep(r1)), place(r0, e, height(r0) - deep(r0))], 'concrete', lambda x: 0.72 * wear(x), both=True)
        stripes(c, p, place, height, W, level)
        # fences on both sides of the way
        for i, gate in enumerate(c['gates']):
            out = 1 if gate > 0 else -1
            off = gate - 0.55 * out
            for side in (-1, 1):
                q0 = W / 2 + 0.95
                a = c['s'] + K * off + side * q0
                lo, hi = sorted((a, a + side * 5.0))
                fence(st, level, lambda s: (off, land.at(s, off)), lo, hi, 1.15, 'concrete' if c['kind'] == 'foot' else 'paint_white', 'galvanized', 1.25, 4 if c['kind'] == 'foot' else 2)
    for i, gate in enumerate(c['gates']):
        for side in (-1, 1):
            a = c['s'] + K * gate + side * (W / 2 + 0.6)
            lo, hi = sorted((a, a + side * 5.5))
            tufts(st, 0, lo, hi, lambda s: (gate - (0.5 if gate > 0 else -0.5), land.at(s, gate) - 0.02), each=0.35, high=0.5, seed=seed + i * 3 + side)
    st.save(None, ao=0.0)
    return [[g, round(height(g), 3), round(land.at(c['s'] + K * g - W / 2 - 1, g), 3), round(land.at(c['s'] + K * g + W / 2 + 1, g), 3)] for g in c['gates']]


def stripes(c, p, place, height, W, level):
    """White paint: lines to stop at, edges of the lanes."""
    def band(o0, o1, q0, q1, k=0.8):
        o0, o1 = max(o0, o1), min(o0, o1)
        n = max(1, round(abs(o1 - o0) / 1.2))
        for i in range(n):
            a, b = o0 + (o1 - o0) * i / n, o0 + (o1 - o0) * (i + 1) / n
            lift = 0.008
            flat(p, [place(a, q0, height(a) + lift), place(b, q0, height(b) + lift), place(b, q1, height(b) + lift), place(a, q1, height(a) + lift)], 'paint_white', lambda v: k * (0.85 + 0.15 * math.sin(v.x * 5.3 + v.z * 6.1)))
    if c['kind'] == 'foot':
        return
    north, south = c['gates']
    half = W / 2 - (2.9 if c['kind'] == 'road' else 0.25)
    if c['kind'] == 'road':
        band(north + 1.0, north + 1.45, -half + 0.1, -0.1)                # traffic keeps to the left
        band(south - 1.45, south - 1.0, 0.1, half - 0.1)
        for side in (-1, 1):
            for a, b in ((c['ends'][0], c['tracks'][0][0] + 1.8), (c['tracks'][-1][0] - 1.8, c['ends'][1])):
                band(a, b, side * half - 0.08, side * half + 0.08)
        for a, b in ((c['ends'][0], north + 1.6), (south - 1.6, c['ends'][1])):
            band(a, b, -0.07, 0.07)
    else:
        band(north + 0.9, north + 1.25, -half, half)
        band(south - 1.25, south - 0.9, -half, half)
