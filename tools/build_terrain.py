"""Builds public/world/: ground meshes, ground pictures, building footprints and the far terrain.

usage: python tools/build_terrain.py [cache folder, default research]
"""
import glob
import io
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import Delaunay, cKDTree
from shapely import contains_xy, prepare
from shapely.geometry import LineString, MultiPolygon, Polygon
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
    s = np.linspace(0, t['length'], len(p))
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
water, roads, buildings, lots = [], [], [], []
WIDTH = {'3m未満': 2.4, '3m-5.5m未満': 4.4, '5.5m-13m未満': 8.0, '13m-19.5m未満': 15.0, '19.5m以上': 23.0}
seen = set()
for x, y, t in net.tiles(os.path.join(CACHE, 'v16')):
    def polys(layer):
        v = t.get(layer)
        for q in (v['features'] if v else []):
            g = q['geometry']
            for rings in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []):
                yield q['properties'], [[world(x, y, v['extent'], c) for c in r] for r in rings], rings[0], v['extent']

    def lines(layer):
        v = t.get(layer)
        for q in (v['features'] if v else []):
            g = q['geometry']
            for line in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates'] if g['type'] == 'MultiLineString' else []):
                yield q['properties'], [world(x, y, v['extent'], c) for c in line]
    for prop, rings, *_ in polys('WA'):
        p = Polygon(rings[0], rings[1:]).buffer(0)
        if p.area > 4:
            water.append(p)
    for prop, line in lines('RdCL'):
        roads.append((WIDTH.get(prop.get('vt_rnkwidth'), 4.4), prop['vt_code'], prop.get('vt_lvorder', 0), line))
    for prop, rings, raw, extent in polys('BldA'):
        # A building on the edge of a tile is cut there; the parts simply stand next to each other.
        p = Polygon(rings[0]).buffer(0)
        if p.geom_type != 'Polygon' or p.area < 12:
            continue
        buildings.append((prop['vt_code'], p))
water = unary_union(water).buffer(0.05)
prepare(water)
print('roads', len(roads), 'buildings', len(buildings), 'water', round(water.area))

# ---- points of the ground mesh ----
pts = []
x0, z0 = everything[:, 0].min() - REACH, everything[:, 2].min() - REACH
x1, z1 = everything[:, 0].max() + REACH, everything[:, 2].max() + REACH
for step, lo, hi in ((5, 0, 55), (15, 55, 210), (45, 210, REACH + 60)):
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
pts.append(np.concatenate(rim))
pts = np.concatenate(pts)
_, k = np.unique(np.round(pts / 0.8), axis=0, return_index=True)
pts = pts[np.sort(k)]
h = height(pts[:, 0], pts[:, 1])
bad = np.isnan(h)
h[bad] = h[~bad][cKDTree(pts[~bad]).query(pts[bad])[1]]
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
wet = contains_xy(water, mid[:, 0], mid[:, 1])
print('ground points', len(pts), 'triangles', len(tri))

# ---- the ground is coloured by the density of buildings ----
centre = np.array([p.centroid.coords[0] for _, p in buildings])
built = cKDTree(centre)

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


def shade(img, noise):
    a = np.asarray(img).astype(np.float32)
    return Image.fromarray(np.clip(a * (1 + noise[..., None]), 0, 255).astype(np.uint8))


roadtree = [(LineString(l).bounds, wd, code, lv, l) for wd, code, lv, l in roads if len(l) > 1 and code not in (2704, 2714)]
rng = np.random.default_rng(5)
by_chunk = {}
for n, (code, p) in enumerate(buildings):
    by_chunk.setdefault((int(centre[n][0] // CHUNK), int(centre[n][1] // CHUNK)), []).append(n)
pictures = bytearray()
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
    dist = float(near_track.query([[ox + CHUNK / 2, oz + CHUNK / 2]])[0][0])
    # picture of the ground
    size = 1024 if near_track.query(np.stack(np.meshgrid(np.linspace(ox, ox + CHUNK, 9), np.linspace(oz, oz + CHUNK, 9)), -1).reshape(-1, 2))[0].min() < 60 else 512
    side = CHUNK + 2 * MARGIN
    k = size / side
    px, pz = ox - MARGIN, oz - MARGIN
    gx, gz = np.meshgrid(px + (np.arange(64) + 0.5) * side / 64, pz + (np.arange(64) + 0.5) * side / 64)
    near = built.query(np.stack([gx.ravel(), gz.ravel()], 1), k=4)[0]
    town = np.clip((46 - near.mean(1)) / 26, 0, 1).reshape(64, 64)
    town = np.asarray(Image.fromarray((town * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)).astype(np.float32)[..., None] / 255
    base = np.array([88, 106, 56]) * (1 - town) + np.array([142, 137, 123]) * town
    coarse = np.asarray(Image.fromarray((rng.random((40, 40)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)).astype(np.float32) / 255 - 0.5
    img = shade(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)), coarse * 0.16 + rng.normal(0, 0.03, (size, size)))
    draw = ImageDraw.Draw(img)
    here = [r for r in roadtree if r[0][0] < ox + CHUNK + 50 and r[0][2] > ox - 50 and r[0][1] < oz + CHUNK + 50 and r[0][3] > oz - 50 and r[3] == 0 and r[2] != 2703]
    for grow, tone in ((2.0, (150, 147, 139)), (0.0, (97, 96, 93))):
        for bounds, wd, code, lv, line in here:
            if grow and wd < 8:
                continue
            q = [((a - px) * k, (b - pz) * k) for a, b in line]
            ww = max(1, int(round((wd + grow) * k)))
            c = (134, 129, 118) if code in (2711, 2721, 2731) else tone
            draw.line(q, fill=c, width=ww, joint='curve')
            for a, b in (q[0], q[-1]):
                draw.ellipse([a - ww / 2, b - ww / 2, a + ww / 2, b + ww / 2], fill=c)
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    out = io.BytesIO()
    img.save(out, 'WEBP', quality=72, method=6)
    shot = [len(pictures), out.tell()]
    pictures += out.getvalue()
    # footprints
    rec, count = bytearray(), 0
    for n in by_chunk.get((cx, cz), []):
        code, p = buildings[n]
        d = near_track.query(centre[n])[0]
        if d > REACH or (d > 350 and p.area < 90) or (d > 180 and p.area < 35):
            continue
        ring = np.array(p.simplify(0.25).exterior.coords)[:-1]
        if len(ring) > 60 or len(ring) < 3:
            continue
        if Polygon(ring).exterior.is_ccw:
            ring = ring[::-1]
        g = height(ring[:, 0], ring[:, 1])
        if np.isnan(g).all():
            continue
        g = np.nanmin(g)
        area = p.area
        jitter = (hash((round(centre[n][0]), round(centre[n][1]))) % 1000) / 1000
        if code == 3103:
            tall = 62 + 20 * jitter
        elif code == 3102:                                   # robust building of three storeys and more
            tall = 9.6 + 3.1 * min(9, int((area / 95) ** 0.5 * (0.6 + 1.5 * jitter)))
        elif code in (3111, 3112):                           # without walls: carports, canopies
            tall = 3.0 if area < 120 else 4.6
        else:
            tall = 6.2 + 1.6 * jitter if area < 260 else 7.0 + 3 * jitter
        over = False
        if d < 60:
            under = near_track.query_ball_point(centre[n], 60)
            inside = [k for k in under if contains_xy(p, everything[k, 0], everything[k, 2])]
            if code in (3111, 3112) and d < 9:              # roofs of platforms are made with the platforms
                continue
            if inside:                                       # station building or footbridge over the tracks
                over, g, tall = True, max(everything[k, 1] for k in inside) + 5.8, 4.2
        rec += np.array([len(ring), 4 if over else {3101: 0, 3102: 1, 3103: 2}.get(code, 3)], 'u1').tobytes()
        rec += np.array([round((g + 50) * 100), round(tall * 100)], '<u2').tobytes()
        rec += np.clip(np.round((ring - [ox - PAD, oz - PAD]) * 100), 0, 65535).astype('<u2').tobytes()
        count += 1
    index.append({
        'c': [cx, cz], 'v': [put(v), len(v)], 'i': [put(inv.reshape(-1).astype('<u4' if len(v) > 65535 else '<u2')), int(t.size), dry * 3],
        'p': shot, 'b': [put(np.frombuffer(bytes(rec), 'u1')), len(rec), count], 'y': [round(float(h[ids].min()), 1), round(float(h[ids].max()), 1)],
    })
open(os.path.join(OUT, 'ground.bin'), 'wb').write(blob)
open(os.path.join(OUT, 'pictures.bin'), 'wb').write(pictures)
print('chunks', len(index), 'bin MB', round(len(blob) / 1e6, 2), 'pictures MB', round(len(pictures) / 1e6, 2), 'buildings', sum(c['b'][2] for c in index))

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
