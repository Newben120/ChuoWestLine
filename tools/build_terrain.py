"""Builds public/world/: ground meshes, water and the far terrain. tools/build_ground.py says afterwards what covers them.

usage: python tools/build_terrain.py [cache folder, default research]
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy.spatial import Delaunay, cKDTree
from shapely import contains_xy, prepare
from shapely.geometry import Polygon
from shapely.ops import unary_union

import geo
import network as net
from dem import Dem

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'world')
CHUNK, PAD = 400.0, 100.0
MARGIN = 32.0                      # a ground picture reaches this far over the edge of its chunk
REACH = 820.0                      # half width of the detailed ground
BED = 0.72                         # ground below rail level under the ballast
os.makedirs(OUT, exist_ok=True)

route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
dem = Dem(os.path.join(CACHE, 'd15'))


def height(x, z):
    return dem(np.asarray(x) + geo.E0, geo.N0 - np.asarray(z))


def world(x, y, extent, p):
    E, N = net.plane(x, y, extent, p)
    return E - geo.E0, geo.N0 - N


# ---- tracks: sample points with rail level; parts on bridges are left out ----
bed, everything = [], []
for t in route['tracks']:
    p = np.stack([t['x'], t['y'], t['z']], 1)
    s = np.linspace(t.get('start', 0), t['length'], len(p))
    every = max(1, int(round(4 / (s[1] - s[0]))))
    on = np.ones(len(p), bool)
    for a, b in t['bridges']:
        if b - a > 6:
            on[(s > a) & (s < b)] = False
    everything.append(p[::every])
    d = np.gradient(p[:, [0, 2]], axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    for o in (-3.3, 0, 3.3):
        q = p.copy()
        q[:, [0, 2]] += side * o
        bed.append(q[on][::every])
bed, everything = np.concatenate(bed), np.concatenate(everything)
near_bed, near_track = cKDTree(bed[:, [0, 2]]), cKDTree(everything[:, [0, 2]])

# ---- map features ----
water = []
for x, y, t in net.tiles(os.path.join(CACHE, 'v16')):
    def polys(layer):
        v = t.get(layer)
        for q in (v['features'] if v else []):
            g = q['geometry']
            for rings in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []):
                yield q['properties'], [[world(x, y, v['extent'], c) for c in r] for r in rings], rings[0], v['extent']

    for prop, rings, *_ in polys('WA'):
        p = Polygon(rings[0], rings[1:]).buffer(0)
        if p.area > 4:
            water.append(p)
water = unary_union(water).buffer(0.05)
prepare(water)
print('water', round(water.area))

# ---- points of the ground mesh ----
pts = []
x0, z0 = everything[:, 0].min() - REACH, everything[:, 2].min() - REACH
x1, z1 = everything[:, 0].max() + REACH, everything[:, 2].max() + REACH
for step, lo, hi in ((5, 0, 60), (12, 60, 220), (32, 220, REACH + 60)):
    gx, gz = np.meshgrid(np.arange(x0, x1, step), np.arange(z0, z1, step))
    g = np.stack([gx.ravel(), gz.ravel()], 1)
    d, _ = near_track.query(g, distance_upper_bound=hi)
    g = g[(d >= lo) & (d < hi)]
    b, _ = near_bed.query(g, distance_upper_bound=4.6)
    pts.append(g[~np.isfinite(b)])                          # the bed brings its own points
pts.append(bed[:, [0, 2]])
rim = []
for p in getattr(water, 'geoms', [water]):
    for ring in [p.exterior, *p.interiors]:
        if ring.length > 30:
            r = np.array(ring.segmentize(12).coords)
            b, _ = near_track.query(r)
            rim.append(r[(b < REACH) & (b > 5)])
bank = water.buffer(1.8)
for p in getattr(bank, 'geoms', [bank]):
    for ring in [p.exterior, *p.interiors]:
        if ring.length > 30:
            r = np.array(ring.segmentize(12).coords)
            b, _ = near_track.query(r)
            rim.append(r[(b < REACH) & (b > 5)])
pts.append(np.concatenate(rim))
pts = np.concatenate(pts)
_, k = np.unique(np.round(pts / 0.8), axis=0, return_index=True)
pts = pts[np.sort(k)]
h = height(pts[:, 0], pts[:, 1])
bad = np.isnan(h)
h[bad] = h[~bad][cKDTree(pts[~bad]).query(pts[bad])[1]]
# ---- water: a surface of its own at the level of the lowest ground near by; its bed lies deeper
wx, wz = np.meshgrid(np.arange(x0, x1, 4), np.arange(z0, z1, 4))
w = np.stack([wx.ravel(), wz.ravel()], 1)
w = w[near_track.query(w, distance_upper_bound=REACH + 40)[0] < REACH + 40]
w = w[contains_xy(bank, w[:, 0], w[:, 1])]
wh = height(w[:, 0], w[:, 1])
w, wh = w[~np.isnan(wh)], wh[~np.isnan(wh)]
low = cKDTree(w)
level = np.array([np.percentile(wh[k], 12) for k in low.query_ball_point(w, 16)])
level = np.array([level[k].mean() for k in low.query_ball_point(w, 24)])
flat = lambda q: level[low.query(q)[1]]
wet = contains_xy(water.buffer(-0.3), pts[:, 0], pts[:, 1])
shore = contains_xy(water.buffer(0.4), pts[:, 0], pts[:, 1]) & ~wet
h[wet] = np.minimum(h[wet], flat(pts[wet])) - 0.9
h[shore] = np.minimum(h[shore], flat(pts[shore]) + 0.3)
sea, seatri, count = [], [], 0
for p in getattr(water.buffer(0.7), 'geoms', [water]):
    if near_track.query(np.array(p.exterior.coords))[0].min() > REACH:
        continue
    ring = np.concatenate([np.array(r.segmentize(14).coords)[:-1] for r in [p.exterior, *p.interiors]])
    a0, b0, a1, b1 = p.bounds
    gx, gz = np.meshgrid(np.arange(a0, a1, 14), np.arange(b0, b1, 14))
    g = np.stack([gx.ravel(), gz.ravel()], 1)
    g = g[contains_xy(p.buffer(-3), g[:, 0], g[:, 1])]
    q = np.concatenate([ring, g])
    if len(q) < 3:
        continue
    t = Delaunay(q).simplices
    m = q[t].mean(1)
    t = t[contains_xy(p, m[:, 0], m[:, 1])]
    sea.append(q)
    seatri.append(t + count)
    count += len(q)
sea, seatri = np.concatenate(sea), np.concatenate(seatri)
# lay the bed under the tracks and run out to the surveyed ground
b, i = near_bed.query(pts, distance_upper_bound=9)
ok = np.isfinite(b)
w = np.clip((b[ok] - 0.6) / 4.5, 0, 1)
h[ok] = (bed[i[ok], 1] - BED) * (1 - w) + h[ok] * w
# nothing may reach up through a bridge
c, i = near_track.query(pts, distance_upper_bound=5)
ok = np.isfinite(c)
h[ok] = np.minimum(h[ok], everything[i[ok], 1] - BED)
tri = Delaunay(pts).simplices
a, bb, cc = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
edge = np.max([np.linalg.norm(a - bb, axis=1), np.linalg.norm(bb - cc, axis=1), np.linalg.norm(cc - a, axis=1)], axis=0)
mid = (a + bb + cc) / 3
tri, mid = tri[edge < 110], mid[edge < 110]
e1, e2 = pts[tri[:, 1]] - pts[tri[:, 0]], pts[tri[:, 2]] - pts[tri[:, 0]]
turn = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
tri[turn > 0] = tri[turn > 0][:, ::-1]                       # x-z plane seen from above: counter-clockwise faces up
wet = np.zeros(len(tri), bool)
q = [sea[seatri[:, k]] for k in range(3)]
turn = (q[1][:, 0] - q[0][:, 0]) * (q[2][:, 1] - q[0][:, 1]) - (q[1][:, 1] - q[0][:, 1]) * (q[2][:, 0] - q[0][:, 0])
seatri[turn > 0] = seatri[turn > 0][:, ::-1]
tri = np.concatenate([tri, seatri + len(pts)])
mid = np.concatenate([mid, sea[seatri].mean(1)])
wet = np.concatenate([wet, np.ones(len(seatri), bool)])
pts, h = np.concatenate([pts, sea]), np.concatenate([h, flat(sea)])
print('ground points', len(pts), 'triangles', len(tri))

chunks = {}
for t, m, f in zip(tri, mid, wet):
    chunks.setdefault((int(m[0] // CHUNK), int(m[1] // CHUNK)), []).append((t, f))
blob, index = bytearray(), []


def put(a):
    global blob
    while len(blob) % 4:
        blob += b'\0'
    at = len(blob)
    blob += a.tobytes()
    return at


for (cx, cz), items in sorted(chunks.items()):
    ox, oz = cx * CHUNK, cz * CHUNK
    t = np.array([q[0] for q in items])
    f = np.array([q[1] for q in items])
    order = np.argsort(f, kind='stable')                     # dry ground first, then water
    t = t[order]
    dry = int((~f).sum())
    ids, inv = np.unique(t, return_inverse=True)
    v = np.stack([(pts[ids, 0] - ox + PAD) * 100, (h[ids] + 50) * 100, (pts[ids, 1] - oz + PAD) * 100], 1)
    v = np.clip(np.round(v), 0, 65535).astype('<u2')
    index.append({
        'c': [cx, cz], 'v': [put(v), len(v)], 'i': [put(inv.reshape(-1).astype('<u4' if len(v) > 65535 else '<u2')), int(t.size), dry * 3],
        'y': [round(float(h[ids].min()), 1), round(float(h[ids].max()), 1)],
    })
open(os.path.join(OUT, 'ground.bin'), 'wb').write(blob)
print('chunks', len(index), 'bin MB', round(len(blob) / 1e6, 2))

# ---- far terrain, one point every 180 m ----
Z = 11
tiles = {}
for f in glob.glob(os.path.join(CACHE, 'd11', '*.png')):
    x, y = map(int, re.findall(r'\d+', os.path.basename(f)))
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.int64)
    v = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    tiles[x, y] = np.where(v == 2 ** 23, 0, np.where(v < 2 ** 23, v, v - 2 ** 24) * 0.01)
tx, ty = min(k[0] for k in tiles), min(k[1] for k in tiles)
big = np.zeros(((max(k[1] for k in tiles) - ty + 1) * 256, (max(k[0] for k in tiles) - tx + 1) * 256))
for (x, y), a in tiles.items():
    big[(y - ty) * 256:(y - ty + 1) * 256, (x - tx) * 256:(x - tx + 1) * 256] = a
STEP, N = 180.0, 221
half = STEP * (N - 1) / 2
la0, lo0 = 35.2425, 136.9839
gx, gz = np.meshgrid(-half + STEP * np.arange(N), -half + STEP * np.arange(N))
lat, lon = la0 - gz / 110950, lo0 + (gx - 133) / (111320 * math.cos(math.radians(la0)))
px = ((lon + 180) / 360 * 2 ** Z - tx) * 256 - 0.5
py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * 2 ** Z - ty) * 256 - 0.5
i, j = np.clip(px.astype(int), 0, big.shape[1] - 2), np.clip(py.astype(int), 0, big.shape[0] - 2)
u, v = px - i, py - j
far = big[j, i] * (1 - u) * (1 - v) + big[j, i + 1] * u * (1 - v) + big[j + 1, i] * (1 - u) * v + big[j + 1, i + 1] * u * v
d = near_track.query(np.stack([gx.ravel(), gz.ravel()], 1))[0].reshape(N, N)
far = np.where(d < REACH - 120, far - 14, far - 1.0)          # hidden below the detailed ground
np.round(far * 10).astype('<i2').tofile(os.path.join(OUT, 'far.bin'))
json.dump({'chunk': CHUNK, 'pad': PAD, 'margin': MARGIN, 'far': {'step': STEP, 'n': N}, 'chunks': index}, open(os.path.join(OUT, 'ground.json'), 'w'), separators=(',', ':'))
print('far', far.min().round(), far.max().round())
