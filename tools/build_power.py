"""Transmission lines near the railway: data/power.json. Courses from the map of GSI (G3, PwrTrnsmL); their bends are towers, and the towers
counted on the aerial photograph (G4) are in "seen". Towers between, heights and shapes are estimates (KNOWN_ISSUES.md).

usage: python tools/build_power.py [cache folder, default research]
"""
import json
import math
import os
import sys

import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString
from shapely.ops import linemerge, unary_union

import geo
import network as net
from dem import Dem

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, '..', 'data', 'power.json')
REACH, SPAN = 900, 360                                                     # metres from the line; longest span without a tower between
HIGH = {'big': 44, 'slim': 34, 'red': 70}


def main():
    data = json.load(open(FILE))
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    down = next(t for t in route['tracks'] if t['id'] == 'down')
    D = np.stack([down['x'], down['z']], 1)
    step, zero = (down['length'] - down['start']) / (len(D) - 1), down['start']
    line = cKDTree(D)
    rails = cKDTree(np.concatenate([np.stack([t['x'], t['z']], 1) for t in route['tracks']]))

    def so(p):
        i = min(max(int(line.query(p)[1]), 1), len(D) - 2)
        t = (D[i + 1] - D[i - 1]) / np.linalg.norm(D[i + 1] - D[i - 1])
        q = np.asarray(p) - D[i]
        return zero + i * step + q @ t, q[0] * t[1] - q[1] * t[0]

    def at(s, off):
        i = min(max(round((s - zero) / step), 1), len(D) - 2)
        t = (D[i + 1] - D[i - 1]) / np.linalg.norm(D[i + 1] - D[i - 1])
        return D[i] + t * (s - zero - i * step) + np.array([t[1], -t[0]]) * off
    raw = []
    for a, b, t in net.tiles(os.path.join(CACHE, 'v16')):
        v = t.get('PwrTrnsmL')
        for f in (v['features'] if v else []):
            g = f['geometry']
            for c in [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']:
                p = [net.plane(a, b, v['extent'], q) for q in c]
                raw.append(LineString([(round((e - geo.E0) / 1.5) * 1.5, round((geo.N0 - n) / 1.5) * 1.5) for e, n in p]))
    merged = linemerge(unary_union([l for l in raw if l.length > 0]))
    ways = []
    for g in getattr(merged, 'geoms', [merged]):
        p = np.array(g.simplify(2.5).coords)
        if np.allclose(p[0], p[-1]) or g.length < 60 or g.length / len(p) < 24:      # fences of substations
            continue
        ways.append(p)
    # the same tower where lines meet
    nodes = []

    def node(p, seen=False):
        for n in nodes:
            if np.hypot(*(n['p'] - p)) < (42 if n['seen'] else 9):
                return n
        n = {'p': np.asarray(p, float), 'seen': seen, 'red': False}
        nodes.append(n)
        return n
    for s, off, red in data['seen']:
        n = node(at(s, off), True)
        n['red'] = red == 1
        n['kind'] = red if isinstance(red, str) else None
    lines = []
    for p in ways:
        chain = []
        for k, (a, b) in enumerate(zip(p, p[1:])):
            chain.append((a, True))
            d = b - a
            far = np.hypot(*d)
            mid = []
            for n in nodes:
                if n['seen']:
                    t = (n['p'] - a) @ d / far
                    if 10 < t < far - 10 and abs((n['p'] - a) @ [-d[1], d[0]]) / far < 14:
                        mid.append((t, n['p']))
            stops = [0, *[t for t, _ in sorted(mid, key=lambda m: m[0])], far]
            places = dict(mid)
            for u, v in zip(stops, stops[1:]):
                if u:
                    chain.append((places[u], True))
                m = math.ceil((v - u) / SPAN)
                chain += [(a + d * (u + (v - u) * i / m) / far, False) for i in range(1, m)]
        chain.append((p[-1], True))
        row = []
        for q, fixed in chain:
            if any(np.hypot(*(at(*o) - q)) < 30 for o in data['none']) and not any(m['seen'] and np.hypot(*(m['p'] - q)) < 12 for m in nodes):
                continue
            n = node(q)
            if not n['seen'] and rails.query(n['p'])[0] < 6.5:                     # no tower stands on the track: the map's line is drawn a little off
                continue
            if not row or row[-1] is not n:
                row.append(n)
        # of the part within reach
        keep = [abs(so(n['p'])[1]) < REACH and 200 < so(n['p'])[0] < 18900 for n in row]
        part = []
        for i, n in enumerate(row):
            if any(keep[max(0, i - 1):i + 2]):
                part.append(n)
            elif part:
                lines.append(part)
                part = []
        if len(part) > 1:
            lines.append(part)
    used = []
    for row in lines:
        for n in row:
            if not any(n is m for m in used):
                used.append(n)
    dem = Dem(os.path.join(CACHE, 'd15'))
    towers = []
    for n in used:
        s, off = so(n['p'])
        ahead = np.zeros(2)                                                        # arms stand across the mean direction of its lines
        for row in lines:
            for i, m in enumerate(row):
                if m is n:
                    for a, b in zip(row[max(0, i - 1):i + 1], row[max(0, i - 1) + 1:i + 2]):
                        d = (b['p'] - a['p']) / (np.hypot(*(b['p'] - a['p'])) or 1)
                        ahead += d if d @ ahead >= 0 else -d
        g = float(dem(n['p'][0] + geo.E0, geo.N0 - n['p'][1]))
        if g != g:
            g = float(down['y'][min(len(D) - 1, max(0, round((s - zero) / step)))]) - 1.5
        kind = 'red' if n['red'] else n['kind'] if n.get('kind') else 'slim' if 12900 < s < 19600 and abs(off) < 130 else 'big'
        high = HIGH[kind] * (1 if kind == 'red' else 0.92 + 0.16 * ((n['p'][0] * 0.37 + n['p'][1] * 0.71) % 1))
        towers.append([*(round(float(v), 1) for v in (n['p'][0], g, n['p'][1])), round(math.atan2(ahead[0], ahead[1]), 3), round(high, 1), kind, round(s), round(off)])
    data['towers'] = towers
    data['lines'] = [[next(i for i, m in enumerate(used) if m is n) for n in row] for row in lines]
    with open(FILE, 'w') as f:
        f.write('{\n' + ',\n'.join(f'  "{k}": ' + (('[\n    ' + ',\n    '.join(json.dumps(x, ensure_ascii=False) for x in v) + '\n  ]') if isinstance(v, list) else json.dumps(v, ensure_ascii=False)) for k, v in data.items()) + '\n}\n')
    print(len(towers), 'towers', len(lines), 'lines;', 'near:', sorted((t[6], t[7], t[5]) for t in towers if abs(t[7]) < 60))


main()
