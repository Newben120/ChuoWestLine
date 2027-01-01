"""Builds data/route.json: plan, profile and cant of every track between Chikusa and Kozoji.

usage: python tools/build_route.py [cache folder, default research]
"""
import json
import os
import sys
import warnings

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from shapely.geometry import LineString, Point

import geo
import network as net
from dem import Dem
from smooth import curvature, diff, fit

warnings.filterwarnings('ignore', 'All-NaN slice')
CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'route.json')
RAIL_TOP = 0.25                    # rail level above the ballast surface that the laser survey sees (estimated)
VIADUCT = 7.0                      # rail level above the streets on the viaduct at Kachigawa (estimated)


def arc(x):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])


def normals(x):
    t = np.gradient(x, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    return np.stack([-t[:, 1], t[:, 0]], 1)


def profile(z, w, h, lam=3e7, pins=None):
    """Piecewise parabolic profile through z (nan = unknown), insensitive to dips at underpasses."""
    n = len(z)
    known = ~np.isnan(z)
    b = np.where(known, z, 0.0)
    w = np.where(known, w, 0.0)
    for i, v in (pins or {}).items():
        b[i], w[i] = v, 1e3
    d = diff(n, 3) / h ** 2
    r, q = np.ones(d.shape[0]), w.copy()
    for _ in range(40):
        x = splu((diags(q + 1e-9) + lam * h * d.T @ diags(r) @ d).tocsc()).solve(q * b)
        e = b - x
        q = w / np.sqrt(e ** 2 + 0.03 ** 2) * np.where(e < 0, 0.6, 1.0)     # dips weigh less than humps
        r = 1 / np.sqrt((d @ x) ** 2 + 1e-7 ** 2) * 1e-4
    return x


segs = net.read_segments(os.path.join(CACHE, 'v16'))
g, pos = net.build_graph(segs)
dead = [n for n in g if g.degree(n) == 1]
west = sorted((n for n in dead if pos[n][1] < -92000), key=lambda n: pos[n][0])
east = sorted((n for n in dead if pos[n][0] > -9900 and pos[n][1] > -81600), key=lambda n: -pos[n][1])
ways = {'down': net.straightest(g, west[0], east[0]), 'up': net.straightest(g, west[1], east[1])}

dem = Dem(os.path.join(CACHE, 'd15'))
main, codes = {}, {}
for name, way in ways.items():
    x, h = fit(net.join(way), step=5.0, lam=6e10, eps=1e-7)
    main[name] = x
    at, spans = 0.0, []
    for u, v, k, p in way:
        d = LineString(p).length
        spans.append([at, at + d, g.edges[u, v, k]['code']])
        at += d
    codes[name] = spans


def merged(spans, code, gap=12):
    out = []
    for a, b, c in spans:
        if c != code:
            continue
        if out and a - out[-1][1] < gap:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


# ---- profile along the down track; everything close by follows it ----
down = main['down']
s = arc(down)
n = normals(down)
across = np.stack([dem(*(down + n * o).T) for o in (-5.5, -4, -2, -1, 0, 1, 2)])
ground = np.nanmedian(across[2:], axis=0)
cutting = (s > 1061) & (s < 2411)                       # retaining walls next to the track blur the survey
ground[cutting] = np.nanmin(across, axis=0)[cutting]
bridges = merged(codes['down'], net.BRIDGE)
weight = np.ones(len(s))
for a, b in bridges:
    ground[(s > a - 12) & (s < b + 12)] = np.nan
# Structures that the survey removed although the map does not mark them as bridges.
for a, b in ((3231, 3796), (7126, 9096)):
    ground[(s > a) & (s < b)] = np.nan
z = ground + RAIL_TOP
street = dem(*(down + n * -25).T)
hall = (s > 8201) & (s < 8461)                          # Kachigawa: the survey only knows the streets below the viaduct
z[hall], weight[hall] = np.nanmedian(street[hall]) + VIADUCT, 2
rail = profile(z, weight, s[1])
D = LineString(down)


def level(p):
    return float(np.interp(D.project(Point(p)), s, rail))


def lateral(p):
    q = D.project(Point(p))
    i = min(len(s) - 1, int(round(q / s[1])))
    return float((np.array(p) - down[i]) @ n[i])


def cant(k):
    """mm, positive when the right rail (seen toward Nakatsugawa) is raised. Estimated from the radius."""
    c = np.sign(k) * np.minimum(105, 11.8 * 90 ** 2 * abs(k) * 0.75)
    return np.where(abs(k) < 1 / 6000, 0, c)


tracks = []


def add(ident, kind, x, y, spans, cants=None):
    e, nn = x[:, 0], x[:, 1]
    tracks.append({
        'id': ident, 'kind': kind, 'length': round(float(arc(x)[-1]), 2),
        'x': [round(float(v) - geo.E0, 3) for v in e], 'z': [round(-(float(v) - geo.N0), 3) for v in nn],
        'y': [round(float(v), 3) for v in y], **({'cant': [round(float(v), 1) for v in cants]} if cants is not None else {}),
        'bridges': [[round(a, 1), round(b, 1)] for a, b in merged(spans, net.BRIDGE, 22)],   # 22: the viaduct goes on under the expressway at Kachigawa
        'covered': [[round(a, 1), round(b, 1)] for a, b in merged(spans, net.COVERED, 2)],
    })


for name in ('down', 'up'):
    x = main[name]
    k = curvature(x, s[1])
    y = rail if name == 'down' else np.array([level(p) for p in x])
    add(name, 'main', x, y, codes[name], cant(k))

# ---- the other tracks ----
used = {(u, v, k) for way in ways.values() for u, v, k, _ in way}
rest = g.copy()
rest.remove_edges_from([e for e in g.edges(keys=True) if e in used or (e[1], e[0], e[2]) in used])
M = {k: LineString(v) for k, v in main.items()}
host = {}                                               # node -> track that runs through it
for name, way in ways.items():
    for u, v, *_ in way:
        host[u] = host[v] = name
todo = []
for i, c in enumerate(sorted(net.chains(rest), key=lambda c: D.project(Point(c['pts'][0])))):
    if LineString(c['pts']).length < 8:
        continue
    c['id'] = f't{i:03d}'
    todo.append(c)
    for node in c['nodes'][1:-1]:
        host.setdefault(node, c['id'])
# by hand, where the map differs from March 2020 (notes/signals.md 6, notes/stations_east.md 2.2): the old track 3 of Kasugai has gone but for its
# ballast, and the map lacks the crossover under the road bridge east of Chikusa
GONE = {'t045', 't048'}
BEDS = {'t045': (32, 24)}           # what is left out at the ends, where others lie on the same ballast
MORE = [('t115', 'down', 1112.0, 'up', 1146.0)]
pos = dict(enumerate(pos))
for ident, one, a, two, b in MORE:
    ends = [M[one].interpolate(a).coords[0], M[two].interpolate(M[two].project(D.interpolate(b))).coords[0]]
    for k, (name, p) in enumerate(zip((one, two), ends)):
        pos[f'{ident}{k}'], host[f'{ident}{k}'] = p, name
    todo.append({'id': ident, 'pts': ends, 'start': f'{ident}0', 'end': f'{ident}1', 'nodes': [f'{ident}0', f'{ident}1'], 'codes': [(None, LineString(ends).length)]})
LEAD, SWING = 12.0, 10.0            # the map draws a switch as a corner; the real curve starts about SWING metres before it


def side_track(c):
    """Fits one track; where it leaves another one it starts on the fitted line of that track, in its direction."""
    pts = [tuple(p) for p in c['pts']]
    lead, joints = [0, 0], [None, None]
    for side, node in ((0, c['start']), (1, c['end'])):
        line = M.get(host.get(node))
        if line is None or line.length < 40:
            continue
        at = min(max(line.project(Point(pos[node])), LEAD + SWING), line.length - LEAD - SWING)
        ahead = np.array(pts[1] if side == 0 else pts[-2]) - np.array(pos[node])
        q0, q1 = (np.array(line.interpolate(at + o).coords[0]) for o in (-1, 1))
        sign = -1 if ahead @ (q1 - q0) > 0 else 1
        extra = [line.interpolate(at + sign * o).coords[0] for o in (22, 19, 16, 13, 10, 7, 4)] + [line.interpolate(at).coords[0]]
        pts = extra + pts[1:] if side == 0 else pts[:-1] + extra[::-1]
        lead[side] = LEAD
        # dir: sense of travel along the other track when this one is run from its start to its end
        joints[side] = [host[node], round(at + sign * SWING, 2), -sign if side == 0 else sign]
    total = LineString(pts).length
    count = max(2, int(round(total / 3.0)))
    raw = LineString(pts)
    pins = {0: pts[0], count: pts[-1]}
    for j in range(count + 1):
        d = total * j / count
        if (lead[0] and d <= LEAD + 0.5) or (lead[1] and d >= total - LEAD - 0.5):
            pins[j] = raw.interpolate(d).coords[0]
    for lam in (3e8, 3e7, 3e6):                         # the smoothest line that still follows the map
        x, h = fit(pts, step=3.0, lam=lam, eps=1e-6, pins=pins)
        if max(raw.distance(Point(p)) for p in x) < 0.45:
            break
    a = int(round(lead[0] / h)) if lead[0] else 0
    b = len(x) - (int(round(lead[1] / h)) if lead[1] else 0)
    return x[a:b], h, joints


while todo:
    ready = [c for c in todo if all(host.get(n) is None or host[n] in M or host[n] == c['id'] for n in (c['start'], c['end']))]
    for c in ready or todo[:1]:
        todo.remove(c)
        x, h, joints = side_track(c)
        if len(x) < 3:
            continue
        M[c['id']] = LineString(x)
        lat = np.array([lateral(p) for p in x])
        base = np.array([level(p) for p in x])
        q = arc(x)
        spans, at = [], 0.0
        for code, d in c['codes']:
            spans.append([at, at + d, code])
            at += d
        y = base.copy()
        if np.nanmax(abs(lat)) > 14 and len(x) > 12:
            own = dem(*x.T) + RAIL_TOP
            w = np.ones(len(x))
            for u, v in merged(spans, net.BRIDGE):
                on = (q > u - 8) & (q < v + 8)
                own[on] = dem(*x[on].T) + VIADUCT if v - u > 60 else np.nan      # the survey knows only the ground below
            near = abs(lat) < 9
            own[near], w[near] = base[near], 30
            if np.isfinite(own).sum() > 4:
                y = profile(own, w, h, lam=2e8)
                if max(abs(np.diff(y))) / h > 0.045:
                    y = profile(own, w, h, lam=2e9)
            if not any(near):
                y = np.clip(y, np.nanmin(own) - 1, np.nanmax(own) + 1)
        add(c['id'], 'side', x, y, spans)
        tracks[-1].update({'from': joints[0], 'to': joints[1]})

# where a track leaves another one, both lie on the same sleepers: same height until they are clear of each other
byid = {t['id']: t for t in tracks}
# the two tracks of the Aichi Loop Railway lie on one viaduct; the survey of t114 gives an even slope, that of t113 a hump
one, two = byid['t113'], byid['t114']
u = np.linspace(0, one['length'], len(one['y']))
even = LineString(np.array([two['x'], two['z']]).T)
beside = np.array([even.project(Point(a, b)) for a, b in zip(one['x'], one['z'])]) / two['length'] * (len(two['y']) - 1)
low, high, end = 940, 1720, 2010                       # the platform (1720-2010) is level with the others of the station
y = np.array(one['y'], float)
a, b = np.interp(beside[np.searchsorted(u, low)], np.arange(len(two['y'])), two['y']), 50.6
f = np.clip((u - low) / (high - low), 0, 1)
one['y'] = [round(float(v), 3) for v in np.where(u < low, np.interp(beside, np.arange(len(two['y'])), two['y']), np.where(u < high, a + (b - a) * f * (2 - f), np.where(u < end, b + (y[np.searchsorted(u, end)] - b) * (u - high) / (end - high), y)))]
for t in tracks[2:]:                                    # a track comes after those it leaves
    pts = np.array([t['x'], t['z']]).T
    y = np.array(t['y'], float)
    step = t['length'] / (len(y) - 1)
    keep = min(32, t['length'] * 0.45)
    fade = min(60, max(10, t['length'] - 2 * keep))
    delta = np.zeros(len(y))
    for end, joint in ((0, t['from']), (1, t['to'])):
        if not joint:
            continue
        o = byid[joint[0]]
        line = LineString(np.array([o['x'], o['z']]).T)
        u = np.arange(len(y)) * step
        u = u if end == 0 else u[::-1]
        w = np.clip(1 - (u - keep) / fade, 0, 1)
        w = w * w * (3 - 2 * w)
        on = [line.project(Point(p)) / (o['length'] / (len(o['y']) - 1)) for p in pts]
        other = np.interp(on, np.arange(len(o['y'])), o['y'])
        k = np.argmax(u >= keep) if end == 0 else len(u) - 1 - np.argmax(u[::-1] >= keep)
        delta += np.where(u <= keep, other - y, (other - y)[k]) * w
    t['y'] = [round(float(v), 3) for v in y + delta]
tracks[2:] = sorted((t for t in tracks[2:] if t['id'] not in GONE), key=lambda t: t['id'])
beds = []
for ident, ends in BEDS.items():
    t = byid[ident]
    step = t['length'] / (len(t['x']) - 1)
    a, b = (int(round(v / step)) for v in ends)
    cut = {k: t[k][a:len(t[k]) - b] for k in 'xzy'}
    beds.append({'id': f'{ident}_bed', 'kind': 'side', 'length': round(step * (len(cut['x']) - 1), 2), **cut, 'bridges': [], 'covered': []})

# ---- west of Chikusa: both main lines go on toward Tsurumai, as far as the map was fetched. s = 0 stays where it is, so s is negative there.
segs = net.read_segments(os.path.join(CACHE, 'v16'), lambda y: y >= net.SOUTH)
TSURUMAI = 13.3                     # rail level in the station of Tsurumai: 7 m above its streets (estimated)
for t in tracks[:2]:
    step, keep = t['length'] / (len(t['x']) - 1), 40
    old = np.array([np.add(t['x'], geo.E0), -np.array(t['z']) + geo.N0]).T
    pts, spans = net.onward(segs, old[0], -net.heading([tuple(p) for p in old[:8]]))
    line = LineString(pts)
    count = int(line.length / step)
    q = np.concatenate([[line.interpolate(i * step).coords[0] for i in range(count, 0, -1)], old[:keep]])
    x, _ = fit(q, step=step, lam=6e10, eps=1e-7, even=True, pins={count + i: old[i] for i in range(keep)})
    print(t['id'], 'west', round(count * step), 'm, off the map at most', round(max(line.distance(Point(p)) for p in x[:count]), 2))
    u = np.arange(-count, 0) * step
    y0, slope = t['y'][0], (t['y'][4] - t['y'][0]) / (4 * step)
    f = np.clip(-u / 900, 0, 1)
    y = y0 + slope * u * (1 - f) ** 2 + (TSURUMAI - y0) * f * f * (3 - 2 * f)
    bend = curvature(x, step)[:count]
    at, bridges, covered = 0.0, [], []
    for code, d in spans:
        for c, out in ((net.BRIDGE, bridges), (net.COVERED, covered)):
            if code == c or c == net.BRIDGE and code == net.COVERED:      # what lies below the expressway is a viaduct as well
                out.append([max(-at - d, -count * step), -at])
        at += d
    join = lambda spans: [[round(a, 1), round(b, 1)] for a, b in merged(sorted([a, b, 1] for a, b in spans if b > a), 1, 2)]
    t['x'] = [round(float(v) - geo.E0, 3) for v in x[:count, 0]] + t['x']
    t['z'] = [round(-(float(v) - geo.N0), 3) for v in x[:count, 1]] + t['z']
    t['y'] = [round(float(v), 3) for v in y] + t['y']
    t['cant'] = [round(float(v), 1) for v in cant(bend)] + t['cant']
    t['start'], t['bridges'], t['covered'] = round(-count * step, 3), join(bridges + t['bridges']), join(covered + t['covered'])

names = ['千種', '大曽根', '新守山', '勝川', '春日井', '神領', '高蔵寺']
spans = []
for x, y, t in net.tiles(os.path.join(CACHE, 'v16')):
    v = t.get('RailCL')
    for q in (v['features'] if v else []):
        if y <= net.SOUTH and x <= net.EAST and q['properties'].get('vt_sngldbl') == '駅部分' and q['properties'].get('vt_rtcode') == 'JR':
            geom = q['geometry']
            for line in ([geom['coordinates']] if geom['type'] == 'LineString' else geom['coordinates']):
                p = [net.plane(x, y, v['extent'], c) for c in line]
                if abs(lateral(p[0])) < 30:
                    spans.append(sorted(D.project(Point(c)) for c in (p[0], p[-1])))
spans.sort()
halls = []
for a, b in spans:
    if halls and a < halls[-1][1] + 30:
        halls[-1][1] = max(halls[-1][1], b)
    else:
        halls.append([a, b])
assert len(halls) == len(names), halls
assert abs(halls[0][0] - 733.8) < 2, 'the west end has moved: distances in data/section.json and in this file no longer fit'

json.dump({
    'crs': 'EPSG:6675', 'origin': {'E': geo.E0, 'N': geo.N0}, 'source': ['G1', 'G2', 'G3'],
    'note': 'x = 東, z = 南, y = 標高 (レール面)。down = 下り本線 (中津川方面)。s は下り本線に沿った距離で、千種駅の西 730 m が 0。本線は start (負) から length まで。',
    'stations': [{'name': nm, 's': [round(a, 1), round(b, 1)]} for nm, (a, b) in zip(names, halls)],
    'tracks': tracks, 'beds': beds,
}, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))

grade = np.gradient(rail, s) * 1000
print('tracks', len(tracks), 'km', round(sum(t['length'] for t in tracks) / 1000, 1), 'size', os.path.getsize(OUT))
print('grade max', grade.max().round(1), 'min', grade.min().round(1))
res = ground + RAIL_TOP - rail
print('profile residual: median', np.nanmedian(abs(res)).round(3), '90%', np.nanpercentile(abs(res), 90).round(2))
for name in main:
    k = curvature(main[name], s[1])
    print(name, 'min radius', round(1 / abs(k).max()), [(int(s[i]), int(1 / k[i])) for i in range(0, len(k) - 1, 40) if abs(k[i]) > 1 / 2500])
gap = [M['up'].distance(Point(p)) for p in down]
def least(t):
    x = np.stack([t['x'], t['z']], 1)
    return 1 / max(1e-9, abs(curvature(x, t['length'] / (len(x) - 1)))[2:-2].max()) if len(x) > 6 else 9e9


print('tight', sorted((round(least(t)), t['id'], round(t['length'])) for t in tracks)[:14])
print('steep', sorted(((round(1000 * float(max(abs(np.diff(t['y']))) / t['length'] * (len(t['y']) - 1)), 1), t['id']) for t in tracks), reverse=True)[:8])
print('track spacing', np.percentile(gap, [1, 5, 25, 50]).round(2))
np.save(os.path.join(CACHE, 'rail.npy'), np.stack([s, rail, ground]))
