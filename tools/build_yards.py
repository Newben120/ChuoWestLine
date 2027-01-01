"""What stands between the houses: public/world/yards.bin. Garden walls, utility poles with their wires, trees, parked cars, road lines.

The edges of the plots, the roads and their width come from the city models (P1, P2) and the map (G1), the trees from the green in
the aerial view of 2020 (G4). Which plot has a wall or a hedge, where a pole or a car stands, follows by rule (estimate).
Heights are left to the page, which knows the ground. usage: python tools/build_yards.py [cache folder]
"""
import json
import math
import os
import pickle
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, maximum_filter
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union

import geo
import network as net
from ortho import Ortho

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'world')
CHUNK, PAD = 400.0, 100.0
LOW, SPACE, BLOCK, HEDGE, MESH, BARS = range(6)                             # kinds of walls between plots
WIDTH = {'3m未満': 2.4, '3m-5.5m未満': 4.4, '5.5m-13m未満': 8.0, '13m-19.5m未満': 15.0, '19.5m以上': 23.0}


def clean(rings):
    p = Polygon(rings[0], [r for r in rings[1:] if len(r) > 2])
    return p if p.is_valid else p.buffer(0)


def beside(route):
    """Places given as metres along the down track and to its left."""
    d = next(t for t in route['tracks'] if t['id'] == 'down')
    x, z = np.array(d['x']), np.array(d['z'])
    at = np.arange(len(x)) * d['length'] / (len(x) - 1)
    tx, tz = np.gradient(x), np.gradient(z)

    def point(s, off):
        px, pz, dx, dz = (np.interp(s, at, v) for v in (x, z, tx, tz))
        l = math.hypot(dx, dz)
        return px + dz / l * off, pz - dx / l * off
    return point


def crossings(route):
    """The ways over the level crossings, and the viaducts that leave the railway: kept free."""
    point = beside(route)
    out = [LineString([point(*p) for p in q['course']]).buffer(q['half'] + 1.5, cap_style=2)
           for q in json.load(open(os.path.join(HERE, '..', 'data', 'structures.json')))['sets'].values() if 'course' in q]
    for c in json.load(open(os.path.join(HERE, '..', 'data', 'crossings.json')))['list']:
        half, (a, b) = c['width'] / 2 + 1.3, (c['ends'][0] + 7, c['ends'][1] - 7)
        out.append(Polygon([point(c['s'] + c['skew'] * o + q, o) for o, q in ((a, -half), (b, -half), (b, half), (a, half))]))
    return out


def prepare():
    global plots, plottree, roads, roadtree, houses, housetree, tracks, view, lanes, hedges
    town = pickle.load(open(os.path.join(CACHE, 'plateau', 'town.pkl'), 'rb'))
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    tracks = cKDTree(np.concatenate([np.stack([t['x'], t['z']], 1) for t in route['tracks']]))
    near = lambda r, d: tracks.query(r[0][:: max(1, len(r[0]) // 6)])[0].min() < d
    plots = [(c, clean(r)) for c, r in town['luse'] if c != '215' and near(r, 700)]
    roads = [clean(r) for _, r in town['tran'] if near(r, 700)]
    houses = [clean([b['ring']]) for b in town['bldg'] if near([b['ring']], 700)] + crossings(route)
    point = beside(route)
    hedges = [(high, LineString([point(*p) for p in way])) for high, way in json.load(open(os.path.join(HERE, '..', 'data', 'depot.json')))['hedges']]
    plottree, roadtree, housetree = STRtree([p for _, p in plots]), STRtree(roads), STRtree(houses)
    view = Ortho(os.path.join(CACHE, 'ortho'), 0, 0, 0, 0)
    # middle lines of the roads, joined over the edges of the map tiles
    lanes = []
    by = {}
    for x, y, t in net.tiles(os.path.join(CACHE, 'v16')):
        v = t.get('RdCL')
        for q in (v['features'] if v else []):
            g, prop = q['geometry'], q['properties']
            if prop.get('vt_lvorder', 0) != 0 or prop['vt_code'] in (2703, 2704, 2713, 2714, 2711, 2721, 2731):
                continue
            for line in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates'] if g['type'] == 'MultiLineString' else []):
                p = []
                for c in line:
                    E, N = net.plane(x, y, v['extent'], c)
                    p.append((round(E - geo.E0, 1), round(geo.N0 - N, 1)))
                if len(p) > 1:
                    by.setdefault(WIDTH.get(prop.get('vt_rnkwidth'), 4.4), []).append(LineString(p))
    for w, lines in by.items():
        m = linemerge(unary_union(lines))
        for l in getattr(m, 'geoms', [m]):
            if l.length > 18 and tracks.query(np.array(l.coords))[0].min() < 520:
                lanes.append((w, l.simplify(0.15)))


def on_road(x, z):
    p = Point(x, z)
    return any(roads[i].covers(p) for i in roadtree.query(p))


def free(shape, grow=0.0):
    s = shape.buffer(grow) if grow else shape
    return not any(houses[i].intersects(s) for i in housetree.query(s))


def walls(cell, area):
    """Edges of plots with a wall: x0, z0, x1, z1, kind, height in decimetres."""
    out, seen = [], set()
    for i in plottree.query(area):
        code, p = plots[i]
        if code not in ('211', '212', '213', '214', '222', '217', '224', '231', '202') or p.geom_type != 'Polygon' or p.area < 30:
            continue
        c = p.centroid
        if (int(c.x // CHUNK), int(c.y // CHUNK)) != cell:
            continue
        d = tracks.query([c.x, c.y])[0]
        if d > 380:
            continue
        rnd = np.random.default_rng(int(abs(c.x * 13 + c.y * 71)) % 2 ** 31)
        inner = p.buffer(-0.12).simplify(0.2)
        if inner.geom_type != 'Polygon' or inner.is_empty:
            continue
        lived = any(houses[k].intersects(p) for k in housetree.query(p))
        style = rnd.random()
        ring = np.array(inner.exterior.coords)
        if not inner.exterior.is_ccw:
            ring = ring[::-1]
        gate = False
        for a, b in zip(ring[:-1], ring[1:]):
            l = float(np.hypot(*(b - a)))
            if l < 1.6:
                continue
            t = (b - a) / l
            n = np.array([t[1], -t[0]])                                    # outward of an anticlockwise ring
            mid = (a + b) / 2
            street = on_road(*(mid + n * 0.9))
            key = tuple(np.round(mid / 1.2).astype(int))
            if not street:
                if key in seen or any((key[0] + i, key[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    continue
                seen.add(key)
            r = rnd.random()
            if code == '211' and lived:
                if street:
                    kind, h = (BLOCK, 12 + int(3 * r)) if style < 0.30 else (HEDGE, 13 + int(5 * r)) if style < 0.44 else (LOW, 5 + int(5 * r)) if style < 0.60 else (BARS, 11) if style < 0.74 else (None, 0)
                else:
                    kind, h = (BLOCK, 10 + int(5 * r)) if r < 0.42 else (LOW, 6) if r < 0.60 else (MESH, 11) if r < 0.76 else (BARS, 12) if r < 0.84 else (None, 0)
            elif code == '222':
                kind, h = (MESH, 11) if not street and r < 0.55 else (LOW, 3) if r < 0.3 else (None, 0)
            elif code in ('213', '214'):
                kind, h = (MESH, 18) if style < 0.5 else (BLOCK, 18) if style < 0.72 else (HEDGE, 16)
            elif code == '217':
                kind, h = (HEDGE, 9) if style < 0.5 else (BARS, 9)
            elif code == '202':
                kind, h = (None, 0)
            elif lived:
                kind, h = (MESH, 13) if not street and r < 0.45 else (BLOCK, 13) if not street and r < 0.62 else (None, 0)
            else:
                kind, h = (MESH, 12) if r < 0.3 else (None, 0)
            if kind is None:
                continue
            parts = [(0.0, l)]
            if street:                                                     # way in, and room for the car
                gap = 1.5 if gate else (4.6 if code == '211' else 6.5)
                if l < gap + 1.2:
                    gate = True
                    continue
                if not gate or l > 14:
                    at = rnd.uniform(0.3, l - gap - 0.3)
                    parts = [(0.0, at), (at + gap, l)]
                    gate = True
            line = LineString([a, b]).buffer(0.10, cap_style=2)
            for u, v in parts:                                             # nothing where a house stands on the edge
                cuts = [(u, v)]
                for k in housetree.query(line):
                    if not houses[k].intersects(line):
                        continue
                    q = np.array(houses[k].intersection(line).envelope.exterior.coords) if houses[k].intersection(line).area > 0 else None
                    if q is None or len(q) < 3:
                        continue
                    f = (q - a) @ t
                    cuts = [s for x, y in cuts for s in ((x, min(y, f.min())), (max(x, f.max()), y)) if s[1] - s[0] > 0.8]
                for x, y in cuts:
                    if y - x > 0.8:
                        p0, p1 = a + t * x, a + t * y
                        if min(tracks.query([p0, p1])[0]) > 4.5:
                            out.append((*p0, *p1, kind, h))
    return out


def poles(cell):
    """Utility poles along the roads: x, z, direction of the road, kind, and the poles their wires run to."""
    chains = []
    for n, (w, line) in enumerate(lanes):
        rnd = np.random.default_rng(int(line.length * 100) + 7)
        if rnd.random() > {2.4: 0.35, 4.4: 0.8, 8.0: 0.85, 15.0: 0.6, 23.0: 0.25}[w] or line.length < 24:
            continue
        side, step = (1 if rnd.random() < 0.5 else -1), rnd.uniform(27, 34)
        k = max(1, round((line.length - 8) / step))
        chain = []
        for s in np.linspace(4, line.length - 4, k + 1):
            p, q = np.array(line.interpolate(s).coords[0]), np.array(line.interpolate(min(line.length, s + 1)).coords[0])
            t = q - p
            if not t.any():
                continue
            t /= np.hypot(*t)
            m = np.array([-t[1], t[0]]) * side
            x = w / 2
            for x in np.arange(1.0, 15, 0.4):
                if not on_road(*(p + m * x)):
                    break
            at = p + m * max(1.0, x - 0.45)
            if x > 14 or tracks.query(at)[0] < 7 or not free(Point(at).buffer(0.25)):
                chain.append(None)
                continue
            chain.append((at[0], at[1], math.atan2(t[1], t[0]), w))
        chains.append(chain)
    all_, links = [], []
    for c in chains:
        last = None
        for p in c:
            if p is None:
                last = None
                continue
            all_.append(p)
            if last is not None:
                links.append((last, len(all_) - 1))
            last = len(all_) - 1
    return all_, links


def trees(cell, area):
    """x, z, radius, kind (0 broad and round, 1 upright, 2 conifer, 3 bush)."""
    ox, oz = cell[0] * CHUNK, cell[1] * CHUNK
    N, m = 800, CHUNK / 800
    X, Z = np.meshgrid(ox + (np.arange(N) + 0.5) * m, oz + (np.arange(N) + 0.5) * m)
    rgb = view.colour(X, Z).reshape(N, N, 3)
    seen = np.isfinite(rgb[..., 0])
    c = np.nan_to_num(rgb)
    lum, exg = c.mean(2), 2 * c[..., 1] - c[..., 0] - c[..., 2]
    im = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(im)
    at = lambda g: [((x - ox) / m, (z - oz) / m) for x, z in g.exterior.coords]
    for i in plottree.query(area):
        code, p = plots[i]
        v = {'203': 2, '201': 1, '202': 1}.get(code, 0)
        if v:
            for g in getattr(p, 'geoms', [p]):
                if g.geom_type == 'Polygon':
                    d.polygon(at(g), fill=v)
    use = np.array(im)
    im = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(im)
    for i in housetree.query(area):
        for g in getattr(houses[i], 'geoms', [houses[i]]):
            if g.geom_type == 'Polygon':
                d.polygon(at(g), fill=1)
    built = np.array(im) > 0
    rnd = np.random.default_rng((cell[0] + 500) * 1000 + cell[1] + 500)
    green = np.clip((exg - 2) / 9, 0, 1) * np.clip((142 - lum) / 32, 0, 1)
    green = np.where(seen, green, np.where(use == 2, 0.9, 0))
    green = np.where(use == 2, np.maximum(green, 0.7), green)
    green = np.where(built | (use == 1), 0, green)
    g = gaussian_filter(green, 1.0)
    mask = g > 0.42
    room = edt(mask) * m
    score = gaussian_filter(room, 1.2) + rnd.random((N, N)) * 0.15
    top = (score == maximum_filter(score, int(2.6 / m) | 1)) & (room > 0.55)
    j, i = np.nonzero(top)
    order = np.argsort(-room[j, i])
    out, kept = [], []
    dist = tracks.query(np.stack([X[j, i], Z[j, i]], 1))[0] if len(j) else []
    for k in order:
        x, z, r, dd = X[j[k], i[k]], Z[j[k], i[k]], float(room[j[k], i[k]]) * 1.25, dist[k]
        wood = use[j[k], i[k]] == 2
        if dd < 4.2 + min(r, 2) or dd > 640 or (dd > 260 and r < 1.3) or (dd > 420 and r < 2.0):
            continue
        r = min(r, 4.6) if not wood else rnd.uniform(2.2, 3.6)
        if kept and min((x - a) ** 2 + (z - b) ** 2 - (0.75 * (r + q)) ** 2 for a, b, q in kept[-260:]) < 0:
            continue
        kept.append((x, z, r))
        q = rnd.random()
        kind = 3 if r < 1.05 else (2 if q < 0.22 else 0) if wood else 1 if q < 0.22 else 2 if q < 0.3 else 0
        out.append((x, z, r, kind))
    return out


def cars(cell, area):
    """x, z, direction, kind, colour."""
    out = []
    here = lambda x, z: (int(x // CHUNK), int(z // CHUNK)) == cell

    def stall(x, z, a, rnd):
        s = Polygon([(x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a)) for u, v in ((-2.45, -1.05), (2.45, -1.05), (2.45, 1.05), (-2.45, 1.05))])
        if tracks.query([x, z])[0] > 6 and free(s):
            kind = int(rnd.choice(5, p=[0.36, 0.24, 0.2, 0.12, 0.08]))
            out.append((x, z, a + (math.pi if rnd.random() < 0.5 else 0), kind, int(rnd.choice(8, p=[0.33, 0.22, 0.17, 0.08, 0.07, 0.05, 0.04, 0.04]))))
            return True
        return False

    for i in plottree.query(area):
        code, p = plots[i]
        if p.geom_type != 'Polygon' or not here(p.centroid.x, p.centroid.y):
            continue
        d = tracks.query([p.centroid.x, p.centroid.y])[0]
        if d > 420:
            continue
        rnd = np.random.default_rng(int(abs(p.centroid.x * 31 + p.centroid.y * 17)) % 2 ** 31)
        if code in ('222', '212', '213') and p.area > 130:
            r = p.minimum_rotated_rectangle
            if r.geom_type != 'Polygon':
                continue
            q = np.array(r.exterior.coords)
            e = [q[1] - q[0], q[2] - q[1]]
            long = e[0] if np.hypot(*e[0]) >= np.hypot(*e[1]) else e[1]
            t = long / np.hypot(*long)
            n = np.array([-t[1], t[0]])
            o = np.array(p.centroid.coords[0])
            half = [np.abs((q - o) @ t).max(), np.abs((q - o) @ n).max()]
            full = 0.62 if code == '222' else 0.4
            for row, v in enumerate(np.arange(-half[1] + 2.8, half[1] - 2.4, 5.3)):
                if row % 3 == 1:                                           # lane between two rows
                    continue
                for u in np.arange(-half[0] + 1.6, half[0] - 1.4, 2.5):
                    if rnd.random() < full:
                        x, z = o + t * u + n * v
                        if p.contains(Point(x, z).buffer(1.5)):
                            stall(x, z, math.atan2(n[1], n[0]), rnd)
        elif code == '211' and rnd.random() < 0.62:
            # beside the house, near the road, across its line
            for _ in range(10):
                k = rnd.random() * p.exterior.length
                a, b = np.array(p.exterior.interpolate(k).coords[0]), np.array(p.exterior.interpolate(k + 0.5).coords[0])
                t = b - a
                if not t.any():
                    continue
                t /= np.hypot(*t)
                n = np.array([-t[1], t[0]])
                if not p.contains(Point(a + n * 1.0)):
                    n = -n
                if not on_road(*(a - n * 0.8)):
                    continue
                x, z = a + n * 2.9
                if p.contains(Point(x, z)) and p.contains(Point(a + n * 5.0)) and stall(x, z, math.atan2(n[1], n[0]), rnd):
                    break
    return out


def lines(cell, area):
    """White lines on roads of two lanes and more: middle line and edges, left out where roads meet."""
    out = []
    for w, line in lanes:
        if w < 7 or line.length < 30 or not line.intersects(area):
            continue
        end = w * 0.5 + 4
        for s in np.arange(end, line.length - end, 6.0):
            p, q = np.array(line.interpolate(s).coords[0]), np.array(line.interpolate(min(line.length, s + 6)).coords[0])
            if (int(p[0] // CHUNK), int(p[1] // CHUNK)) != cell or not np.hypot(*(q - p)):
                continue
            if tracks.query((p + q) / 2)[0] < 7 or tracks.query(p)[0] > 420:
                continue
            t = (q - p) / np.hypot(*(q - p))
            n = np.array([-t[1], t[0]])
            reach = []
            for side in (1, -1):
                x = 1.0
                while x < 16 and on_road(*((p + q) / 2 + n * side * x)):
                    x += 0.3
                reach.append(x)
            if max(reach) > 15 or min(reach) < 2.2:                         # another road joins here
                continue
            mid = n * (reach[0] - reach[1]) / 2
            half = (reach[0] + reach[1]) / 2 - (2.3 if sum(reach) > 10.6 else 0.0)
            out.append((*(p + mid), *(q + mid), 0 if half < 5.2 else 1, half))
    return out


def by_hand(cell):
    """Hedges beside the line, in lengths of 4 m."""
    out = []
    for high, way in hedges:
        n = max(1, round(way.length / 4))
        p = [way.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
        out += [(*a, *b, HEDGE, round(high * 10)) for a, b in zip(p, p[1:]) if (int(a[0] // CHUNK), int(a[1] // CHUNK)) == cell]
    return out


def square(cell):
    area = box(cell[0] * CHUNK, cell[1] * CHUNK, (cell[0] + 1) * CHUNK, (cell[1] + 1) * CHUNK)
    return cell, walls(cell, area) + by_hand(cell), trees(cell, area), cars(cell, area), lines(cell, area)


def main():
    cells = [tuple(c['c']) for c in json.load(open(os.path.join(OUT, 'ground.json')))['chunks']]
    blob, index, count = bytearray(), [], {'walls': 0, 'poles': 0, 'wires': 0, 'trees': 0, 'cars': 0, 'lines': 0}
    with ProcessPoolExecutor(4, initializer=prepare) as pool:
        job = pool.submit(poles, None)
        done = list(pool.map(square, cells, chunksize=6))
        masts, links = job.result()
    home = {}
    for n, p in enumerate(masts):
        home.setdefault((int(p[0] // CHUNK), int(p[1] // CHUNK)), []).append(n)
    # ends of a row reach over to the next row's nearest pole
    tree = cKDTree([p[:2] for p in masts])
    degree = np.zeros(len(masts), int)
    joined = {tuple(sorted(l)) for l in links}
    for a, b in links:
        degree[a] += 1
        degree[b] += 1
    for a in np.nonzero(degree < 2)[0]:
        for k in tree.query(masts[a][:2], k=6)[1][1:]:
            far = math.dist(masts[a][:2], masts[k][:2])
            if 8 < far < 36 and tuple(sorted((a, k))) not in joined:
                joined.add(tuple(sorted((int(a), int(k)))))
                break
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    rails = cKDTree(np.concatenate([np.stack([t['x'], t['z']], 1) for t in route['tracks']]))
    wires = {}
    for a, b in joined:
        p, q = np.array(masts[a][:2]), np.array(masts[b][:2])
        if rails.query(p + (q - p) * np.linspace(0, 1, 9)[:, None])[0].min() > 6:
            wires.setdefault(a, []).append(b)
    for cell, w, t, c, l in done:
        ox, oz = cell[0] * CHUNK - PAD, cell[1] * CHUNK - PAD
        u = lambda x, o: int(np.clip(round((x - o) * 100), 0, 65535))
        turn = lambda a: round(math.remainder(a, 2 * math.pi) * 10000)
        mine = home.get(cell, [])
        sizes = []
        at = len(blob)
        for x0, z0, x1, z1, kind, h in w:
            blob += struct.pack('<4HBB', u(x0, ox), u(z0, oz), u(x1, ox), u(z1, oz), kind, h)
        for n in mine:
            x, z, a, wide = masts[n]
            blob += struct.pack('<2HhBB', u(x, ox), u(z, oz), turn(a), round(wide), len(wires.get(n, [])))
            for k in wires.get(n, []):
                blob += struct.pack('<2h', round((masts[k][0] - x) * 100), round((masts[k][1] - z) * 100))
                count['wires'] += 1
        for x, z, r, kind in t:
            blob += struct.pack('<2HBB', u(x, ox), u(z, oz), min(255, round(r * 20)), kind)
        for x, z, a, kind, tint in c:
            blob += struct.pack('<2HhBB', u(x, ox), u(z, oz), turn(a), kind, tint)
        for x0, z0, x1, z1, kind, half in l:
            blob += struct.pack('<4HBB', u(x0, ox), u(z0, oz), u(x1, ox), u(z1, oz), kind, min(255, round(half * 20)))
        sizes = [len(w), len(mine), len(t), len(c), len(l)]
        for k, n in zip(('walls', 'poles', 'trees', 'cars', 'lines'), sizes):
            count[k] += n
        if sum(sizes):
            index.append([*cell, at, len(blob) - at, *sizes])
    open(os.path.join(OUT, 'yards.bin'), 'wb').write(blob)
    json.dump({'chunk': CHUNK, 'pad': PAD, 'chunks': index}, open(os.path.join(OUT, 'yards.json'), 'w'), separators=(',', ':'))
    print('MB', round(len(blob) / 1e6, 2), count)


if __name__ == '__main__':
    main()
