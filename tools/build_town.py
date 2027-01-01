"""Builds public/world/town.bin: every building with its real plan and height (REFERENCES P1, P2), the shape and colour of its
roof (measured from G4) and the kind of front it gets. The page and blender/ build the walls, windows and balconies from it.

usage: python tools/build_town.py [cache folder, default research]
"""
import json
import math
import os
import pickle
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree, contains_xy
from shapely.geometry import LineString, Point, Polygon

from dem import Dem
import geo
from ortho import Ortho

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'world')
CHUNK, PAD, REACH = 400.0, 100.0, 820.0

STYLE = {n: i for i, n in enumerate(['siding', 'mortar', 'modern', 'apartment', 'mansion', 'office', 'shop', 'factory', 'public', 'shed', 'open'])}
WALL = {n: i for i, n in enumerate(['siding', 'mortar', 'tile', 'alc', 'ribbed', 'concrete', 'board', 'brick'])}
ROOF = {n: i for i, n in enumerate(['kawara', 'slate', 'seam', 'folded', 'flat', 'tiles'])}
FLAT, GABLE, HIP, SHED, LOW = range(5)                                    # LOW: broad gable of a factory

# paints as sRGB, seen on the photographs of the line (L1, L3, L4); picked by the seed of the building
PAINT = {
    'siding': ['#e8e2d4', '#ddd3bf', '#efece4', '#cdbfa6', '#c4bdb2', '#d9d5cb', '#b59f86', '#e6dcc8', '#a9a8a4', '#efe9dc', '#cfc9bd', '#bda98e', '#dfe0dc', '#94887b', '#d3c3b0'],
    'mortar': ['#d8cfbd', '#c9bda8', '#e0dacb', '#b9ae9d', '#cbc5b8', '#bfb09a', '#d4cbbb', '#a79d8f', '#c7b8a4', '#dad6ca'],
    'modern': ['#efeeea', '#e9e7e0', '#3f4244', '#55565a', '#f1efe9', '#8d8a84', '#6a5f56', '#dcd8cd', '#2f3336', '#c8c4ba'],
    'apartment': ['#e4ddcf', '#d6ccb9', '#eae6db', '#c8b79f', '#d9d6cd', '#b7a58f', '#cfd2d0', '#e2d2ba'],
    'mansion': ['#d8cdbd', '#c5b29a', '#e4ded2', '#b08d72', '#a9785c', '#cfc6b8', '#dcd9d2', '#8f7260', '#bfb7ab', '#e9e5dc', '#9b6a52', '#c9bfb0'],
    'office': ['#d9d7d0', '#c9c6be', '#e5e2da', '#b5b3ad', '#cfc4b3', '#a8adb0', '#dedbd3', '#bfae98'],
    'shop': ['#e6e3da', '#d5d0c4', '#efeee9', '#c4bbaa', '#b0aea8', '#dcd2bf', '#8c8a86'],
    'factory': ['#c9ccc8', '#b3bab6', '#d8d9d3', '#9aa6a3', '#aebfc4', '#c6c0b0', '#8fa19a', '#dad6c9', '#a2a4a3', '#b9ad98'],
    'public': ['#e6e0d2', '#dad3c4', '#efece4', '#cfc6b5', '#d9d9d4'],
    'shed': ['#b8bcb9', '#a5a199', '#c9c7bf', '#8e8a80', '#9fa9a6', '#b3a892'],
    'open': ['#b4b8b8'],
}
KINDS = {'siding': 'siding', 'mortar': 'mortar', 'modern': 'ribbed', 'apartment': 'siding', 'mansion': 'tile', 'office': 'alc', 'shop': 'alc', 'factory': 'ribbed', 'public': 'concrete', 'shed': 'ribbed', 'open': 'ribbed'}


def srgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def rectangles(ring):
    """Splits a plan into at most four rectangles that may overlap, the way wings meet: (u, [(a0, a1, b0, b1)...], share covered)."""
    e = np.roll(ring, -1, 0) - ring
    l = np.hypot(*e.T)
    ang = np.arctan2(e[:, 1], e[:, 0])
    t = math.atan2((np.sin(4 * ang) * l).sum(), (np.cos(4 * ang) * l).sum()) / 4
    u = np.array([math.cos(t), math.sin(t)])
    a, b = ring @ u, ring @ np.array([-u[1], u[0]])
    p = Polygon(np.stack([a, b], 1)).buffer(0)
    if p.is_empty or p.area < 1:
        return u, [], 0

    def cuts(v):
        v = np.sort(v)
        out = [v[0]]
        for x in v[1:]:
            if x - out[-1] > 0.45:
                out.append(x)
        return np.array(out)
    A, B = cuts(a), cuts(b)
    if len(A) < 2 or len(B) < 2 or len(A) > 26 or len(B) > 26:
        return u, [], 0
    ma, mb = np.meshgrid((A[1:] + A[:-1]) / 2, (B[1:] + B[:-1]) / 2, indexing='ij')
    inside = contains_xy(p, ma.ravel(), mb.ravel()).reshape(ma.shape)
    size = np.outer(np.diff(A), np.diff(B))
    todo = inside.copy()
    out = []
    for _ in range(4):
        best = None
        for i0 in range(len(A) - 1):
            free = np.ones(len(B) - 1, bool)
            for i1 in range(i0, len(A) - 1):
                free &= inside[i1]
                j = 0
                while j < len(free):
                    if not free[j]:
                        j += 1
                        continue
                    k = j
                    while k + 1 < len(free) and free[k + 1]:
                        k += 1
                    new = (size[i0:i1 + 1, j:k + 1] * todo[i0:i1 + 1, j:k + 1]).sum()
                    if best is None or new > best[0] + 1e-6:
                        best = (new, i0, i1, j, k)
                    j = k + 1
        if best is None or best[0] < max(2.5, 0.04 * p.area):
            break
        _, i0, i1, j, k = best
        out.append((A[i0], A[i1 + 1], B[j], B[k + 1]))
        todo[i0:i1 + 1, j:k + 1] = False
    left = (size * todo).sum() + max(0, p.area - (size * inside).sum())
    return u, out, 1 - left / p.area


def town(part, parts):
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    section = json.load(open(os.path.join(HERE, '..', 'data', 'section.json')))
    tracks = np.concatenate([np.stack([t['x'], t['y'], t['z']], 1)[::2] for t in route['tracks']])
    near = cKDTree(tracks[:, [0, 2]])
    down = next(t for t in route['tracks'] if t['id'] == 'down')
    D = np.stack([down['x'], down['z']], 1)
    line = cKDTree(D)
    step, zero = (down['length'] - down['start']) / (len(D) - 1), down['start']
    town = pickle.load(open(os.path.join(CACHE, 'plateau', 'town.pkl'), 'rb'))
    town['bldg'].sort(key=lambda b: b['ring'][0][0] // 300 * 1e6 + b['ring'][0][1])
    n = len(town['bldg'])
    town['bldg'] = town['bldg'][n * part // parts:n * (part + 1) // parts]
    dem = Dem(os.path.join(CACHE, 'd15'))
    height = lambda x, z: dem(np.asarray(x) + geo.E0, geo.N0 - np.asarray(z))
    view = Ortho(os.path.join(CACHE, 'ortho'), 0, 0, 0, 0)
    roads = [LineString(r) for code, rings in town['tran'] for r in rings[:1] if len(r) > 2]
    roadtree = STRtree(roads)
    halls = [(p['body'][0], p['body'][1]) for st in section['stations'] for p in st['platforms']]
    chunks, stats, skipped = {}, {}, {'far': 0, 'rail': 0, 'shape': 0}
    own = set(json.load(open(os.path.join(HERE, '..', 'data', 'structures.json')))['ownBuildings']['ids'])
    looks = json.load(open(os.path.join(HERE, '..', 'data', 'landmarks.json')))['looks']
    for b in town['bldg']:
        if b.get('id') in own:                                            # modelled by hand in blender/sets
            continue
        ring = b['ring']
        d, i = near.query(ring)
        dist = d.min()
        poly = Polygon(ring)
        if not poly.is_valid:
            poly = poly.buffer(0)
            if poly.geom_type != 'Polygon' or poly.is_empty:
                skipped['shape'] += 1
                continue
        area = poly.area
        if dist > REACH or area < 3 or (dist > 120 and area < 12) or (dist > 400 and area < 45):
            skipped['far'] += 1
            continue
        c = np.array(poly.centroid.coords[0])
        q, k = line.query(c)
        s = zero + k * step
        inside = contains_xy(poly, tracks[:, 0][(near_i := near.query_ball_point(c, 60))], tracks[:, 2][near_i]).any() if dist < 60 else False
        if inside or dist < 2.0 or (dist < 5 and any(a - 6 < s < e + 6 for a, e in halls)):      # stations and bridges are built on their own
            skipped['rail'] += 1
            continue
        ring = np.array(poly.simplify(0.12).exterior.coords)[:-1]
        if len(ring) > 100:
            ring = np.array(poly.simplify(0.6).exterior.coords)[:-1]
        if len(ring) < 3 or len(ring) > 120:
            skipped['shape'] += 1
            continue
        if Polygon(ring).exterior.is_ccw:
            ring = ring[::-1]
        g = height(ring[:, 0], ring[:, 1])
        if np.isnan(g).all():
            continue
        base = float(np.nanmin(g))
        tall = float(b['measured'] or b['y1'] - b['y0'])
        tall = min(max(tall, 2.2), 160)
        seed = int(abs(hash((round(c[0] * 10), round(c[1] * 10))))) % 65521
        rnd = np.random.default_rng(seed)
        usage, detail = int(b['usage'] or 461), int(b['detail'] or 0)
        open_ = b['class'] in ('3003', '3004')
        storeys = int(b['storeys'] or 0)
        # ---- what kind of building
        if open_:
            style = 'open'
        elif area < 14 or (tall < 3.4 and area < 45):
            style = 'shed'
        elif usage in (441, 431) or usage == 452:
            style = 'factory' if tall < 16 else 'office'
        elif usage in (422, 421):
            style = 'public' if area > 150 else 'office'
        elif usage in (401, 403):
            style = 'office'
        elif usage in (402, 404):
            style = 'shop' if tall < 9.5 else 'office'
        elif usage in (412, 414):
            style = 'mansion' if tall > 9.6 or area > 420 else 'apartment'
        elif usage in (411, 413, 415):
            style = 'mansion' if tall > 13 or (tall > 9.6 and area > 260) else ('modern' if rnd.random() < 0.2 else 'siding' if rnd.random() < 0.62 else 'mortar')
        elif usage == 451:
            style = 'factory' if area > 60 else 'shed'
        else:
            style = 'mansion' if tall > 14 else 'factory' if area > 380 else 'siding' if tall > 4.4 and area > 35 else 'shed'
        hand = looks.get((b.get('id') or '')[-12:], {})
        style = hand.get('style', style)
        if style == 'shed' and tall > 4.6 and area < 36:                     # a hut: the survey hit a wire, a tree or the viaduct beside it
            tall = 2.7 + 0.02 * area
        # ---- colour of the roof, and whether its two sides differ in light
        u, rects, share = rectangles(ring)
        v = np.array([-u[1], u[0]])
        gx = np.concatenate([np.stack(np.meshgrid(np.linspace(a0 + 0.8, a1 - 0.8, 7), np.linspace(b0 + 0.8, b1 - 0.8, 7)), -1).reshape(-1, 2) for a0, a1, b0, b1 in rects[:1]]) if rects and min(rects[0][1] - rects[0][0], rects[0][3] - rects[0][2]) > 2.4 else np.array([[c @ u, c @ v]])
        w = gx[:, :1] * u + gx[:, 1:] * v
        tone = view.colour(w[:, 0], w[:, 1])
        lum = tone.mean(1)
        colour = np.nanmedian(tone, 0) if np.isfinite(lum).any() else np.array([120, 120, 118])
        across = [0.0, 0.0]
        if len(gx) == 49 and np.isfinite(lum).all():
            m = lum.reshape(7, 7)                                          # rows run along b, columns along a
            across = [abs(m[:3].mean() - m[4:].mean()), abs(m[:, :3].mean() - m[:, 4:].mean())]   # ridge along a, ridge along b
        spread = float(np.nanstd(lum)) if np.isfinite(lum).any() else 0
        # ---- roof
        kind, ridge = FLAT, 0
        if rects:
            la, lb = rects[0][1] - rects[0][0], rects[0][3] - rects[0][2]
            ridge = 0 if la >= lb else 1
            if style in ('siding', 'mortar', 'apartment', 'shop', 'public', 'office', 'shed', 'factory') and share > 0.86 and tall < 12:
                pitched = {'siding': 0.9, 'mortar': 0.95, 'apartment': 0.7, 'shop': 0.3, 'public': 0.35, 'office': 0.15, 'shed': 0.2, 'factory': 0.55}[style]
                sign = max(across) > 14
                if area < 420 and (rnd.random() < pitched or (sign and style in ('siding', 'mortar', 'apartment'))):
                    if sign and 0.62 < la / lb < 1.6:
                        ridge = 0 if across[0] >= across[1] else 1
                    kind = GABLE if rnd.random() < (0.55 if style in ('siding', 'apartment') else 0.4) else HIP
                    if style in ('shop', 'office', 'public', 'shed', 'factory'):
                        kind = GABLE if area > 40 else SHED
                elif style == 'factory' and min(la, lb) > 7:
                    kind = LOW
            elif style == 'modern':
                kind = [FLAT, SHED, GABLE, HIP][int(rnd.random() * 4)] if share > 0.86 else FLAT
        if style == 'open':
            kind = LOW if area > 60 and rects else FLAT
        blue = colour[2] - colour[0]
        if kind in (GABLE, HIP):
            cover = 'kawara' if style == 'mortar' or (style == 'siding' and rnd.random() < 0.25) else 'seam' if style in ('modern', 'shed', 'factory', 'shop') else 'tiles' if colour[0] > colour[2] + 28 else 'slate'
        elif kind == SHED:
            cover = 'seam'
        elif kind == LOW or style in ('open', 'factory', 'shed'):
            cover = 'folded'
        else:
            cover = 'flat'
        pitch = {'kawara': 0.46, 'slate': 0.42, 'tiles': 0.44, 'seam': 0.3}.get(cover, 0.12)
        if kind == SHED:
            pitch = 0.16
        if kind == LOW:
            pitch = 0.09
        rise = 0.0
        if kind != FLAT:
            short = (rects[0][3] - rects[0][2]) if ridge == 0 else (rects[0][1] - rects[0][0])
            rise = pitch * short * (1 if kind == SHED else 0.5)
        eaves = max(2.1, tall - rise * 0.5)                                 # the survey gives about the middle of the roof
        if not storeys:
            storeys = max(1, round((eaves + (0.4 if kind != FLAT else -0.3)) / (2.95 if style not in ('office', 'public', 'shop') else 3.6)))
        if style in ('factory', 'shed', 'open'):
            storeys = 1 if tall < 7.5 else 2 if tall < 11 else storeys
        storeys = min(max(storeys, 1), max(1, int(eaves / 2.35)), 60)
        # ---- front towards the road, balconies towards the south
        e = np.roll(ring, -1, 0) - ring
        l = np.hypot(*e.T)
        out = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(l, 1e-6)[:, None]
        mid = ring + e / 2
        best, front = 1e9, int(np.argmax(l))
        for r in roadtree.query(Point(c).buffer(30 + math.sqrt(area))):
            for n in np.nonzero(l > 1.6)[0]:
                away = roads[r].distance(Point(mid[n] + out[n] * 2.5))
                if away < best:
                    best, front = away, int(n)
        south = int(np.argmax(l * np.clip(out[:, 1] * 0.92 + out[:, 0] * 0.38, 0.01, 1) ** 1.5))    # +z is south
        # ---- colours
        paint = np.array(srgb(PAINT[style][int(rnd.random() * len(PAINT[style]))]), float) * (0.95 + 0.08 * rnd.random())
        wall = KINDS[style]
        if style == 'siding' and rnd.random() < 0.3:
            wall = 'mortar'
        if style == 'mansion' and rnd.random() < 0.25:
            wall = 'mortar'
        if style == 'mansion' and tall < 14 and rnd.random() < 0.3:
            wall = 'concrete'
        if style == 'modern' and paint.mean() > 150:
            wall = 'mortar' if rnd.random() < 0.6 else 'siding'
        if style == 'shop' and rnd.random() < 0.3:
            wall = 'ribbed'
        if style == 'shed' and rnd.random() < 0.3:
            wall = 'board'
        if style == 'office' and rnd.random() < 0.35:
            wall = 'tile'
        wall = hand.get('wall', wall)
        if 'paint' in hand:
            paint = np.array(srgb(hand['paint']), float)
        # the aerial view is taken in hard sun and the camera's own curve: bring it to the paint's own colour
        roof = np.clip((colour - 14) * 0.92, 18, 235)
        if cover in ('kawara', 'slate') and roof.mean() > 150:
            roof *= 150 / roof.mean()
        # ---- write
        cx, cz = int(c[0] // CHUNK), int(c[1] // CHUNK)
        ox, oz = cx * CHUNK - PAD, cz * CHUNK - PAD
        use = rects if kind != FLAT else []
        flags = (1 if usage in (413, 414, 402, 404) else 0) | (2 if dist < 90 else 0)
        rec = struct.pack('<BBBBHHHBBBBB3B3BHhB', len(ring), STYLE[style], kind, len(use), round((base + 50) * 100), round(eaves * 100), round(rise * 100), storeys, WALL[wall], ROOF[cover], front, south,
                          *np.clip(paint, 0, 255).astype(int).tolist(), *roof.astype(int).tolist(), seed, round(math.atan2(u[1], u[0]) * 10000), ridge | flags << 1)
        rec += np.clip(np.round((ring - [ox, oz]) * 100), 0, 65535).astype('<u2').tobytes()
        for a0, a1, b0, b1 in use:
            m = u * (a0 + a1) / 2 + v * (b0 + b1) / 2 - [ox, oz]
            rec += struct.pack('<4H', *(int(np.clip(round(x * 100), 0, 65535)) for x in (m[0], m[1], (a1 - a0) / 2, (b1 - b0) / 2)))
        chunks.setdefault((cx, cz), []).append(rec)
        stats[style] = stats.get(style, 0) + 1
        stats[f'roof {kind}'] = stats.get(f'roof {kind}', 0) + 1
    return chunks, stats, skipped


def main():
    chunks, stats, skipped = {}, {}, {}
    with ProcessPoolExecutor(4) as pool:
        for c, s, k in pool.map(town, range(8), [8] * 8):
            for key, recs in c.items():
                chunks.setdefault(key, []).extend(recs)
            for a, b in ((stats, s), (skipped, k)):
                for key, v in b.items():
                    a[key] = a.get(key, 0) + v
    blob, index = bytearray(), []
    for k in sorted(chunks):
        data = b''.join(chunks[k])
        index.append([*k, len(blob), len(data), len(chunks[k])])
        blob += data
    open(os.path.join(OUT, 'town.bin'), 'wb').write(blob)
    json.dump({'chunk': CHUNK, 'pad': PAD, 'styles': list(STYLE), 'walls': list(WALL), 'roofs': list(ROOF), 'chunks': index}, open(os.path.join(OUT, 'town.json'), 'w'), separators=(',', ':'))
    print('MB', round(len(blob) / 1e6, 2), 'buildings', sum(len(v) for v in chunks.values()), skipped, stats)


if __name__ == '__main__':
    main()
