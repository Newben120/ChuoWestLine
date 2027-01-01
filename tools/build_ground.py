"""Says what covers the ground: three small pictures for each square of public/world/ground.json, in public/world/cover/<column // 4>.bin.

first   grey: distance to the edge of the carriageway (128 = edge, 1.6 m either way)
second  grey: share of plants
third   red: 0 soil, 128 gravel, 255 paved; green: how light the surface is beside its usual tone (128 = as usual);
        blue: 0 vegetable field, 128 neither, 255 rice

Roads and the use of the land come from the city models (P1, P2); plants, paving and lightness are measured in the aerial view of
2020 (G4), of which no picture is kept. usage: python tools/build_ground.py [cache folder]
"""
import io
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import binary_closing, binary_opening, distance_transform_edt as edt, gaussian_filter, maximum_filter
from scipy.spatial import cKDTree

from shapely import contains_xy, prepare as prep
from shapely.geometry import LineString, Polygon, box as Box
from shapely.ops import unary_union

from ortho import Ortho

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'world')
G = json.load(open(os.path.join(OUT, 'ground.json')))
CHUNK, MARGIN = G['chunk'], G['margin']
SIDE = CHUNK + 2 * MARGIN
STEP = 2.0                                                                 # metres along the line for which a slope is judged
# usual share of plants and paving of a use of land, where the aerial view says nothing
USUAL = {'201': (0.8, 0), '202': (0.4, 0), '203': (1, 0), '204': (0.8, 0.1), '205': (0.85, 0.1), '211': (0.2, 0.55), '212': (0.05, 0.95), '213': (0.08, 0.85), '214': (0.25, 0.5), '215': (0.05, 0.9), '216': (0.15, 0.5),
         '217': (0.55, 0.2), '218': (0.2, 0.7), '222': (0.03, 0.95), '223': (0.3, 0.4), '224': (0.5, 0.2), '231': (0.4, 0.3), '263': (0.7, 0.2)}


def prepare():
    global town, view, box, tracks, rail, LANES
    town = pickle.load(open(os.path.join(CACHE, 'plateau', 'town.pkl'), 'rb'))
    view = Ortho(os.path.join(CACHE, 'ortho'), 0, 0, 0, 0)
    box = {}
    for k, rings in (('bldg', [[b['ring']] for b in town['bldg']]), ('tran', [r for _, r in town['tran']]), ('luse', [r for _, r in town['luse']])):
        box[k] = np.array([[r[0][:, 0].min(), r[0][:, 0].max(), r[0][:, 1].min(), r[0][:, 1].max()] for r in rings])
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    p, on, ways = [], [], []
    for t in route['tracks']:
        s = np.linspace(t.get('start', 0), t['length'], len(t['x']))
        k = np.ones(len(s), bool)
        for a, b in t['bridges']:
            k[(s > a) & (s < b)] = False
        p.append(np.stack([t['x'], t['z']], 1))
        on.append(k)
        cut = np.split(p[-1], np.nonzero(np.diff(k.astype(int)))[0] + 1)
        flags = np.split(k, np.nonzero(np.diff(k.astype(int)))[0] + 1)
        ways += [LineString(q[::3]) for q, f in zip(cut, flags) if f[0] and len(q) > 6]
    p, on = np.concatenate(p), np.concatenate(on)
    tracks, rail, LANES = cKDTree(p), cKDTree(p[on]), unary_union(ways)
    faced_slopes(route)


def faced_slopes(route):
    """Which slopes beside the line are faced with concrete, every STEP metres and on either side: where most of what the aerial view
    shows of them is smooth and grey. Mown grass keeps 8 and more of green there, concrete -3 to 0; bare soil is redder."""
    global MAIN, FACED, START
    t = next(q for q in route['tracks'] if q['id'] == 'down')
    START = t.get('start', 0)
    s = np.linspace(START, t['length'], len(t['x']))
    along, m = np.arange(START, t['length'], 0.5), 0.5
    x, z = np.interp(along, s, t['x']), np.interp(along, s, t['z'])
    left = np.stack([np.gradient(z), -np.gradient(x)], 1)
    left /= np.hypot(*left.T)[:, None]
    MAIN = cKDTree(np.stack([x, z], 1)), along, left
    o = np.arange(-26, 24, m)
    X, Z = x[:, None] + left[:, :1] * o, z[:, None] + left[:, 1:] * o
    c = view.colour(X.ravel(), Z.ravel()).reshape(*X.shape, 3)
    ok = np.isfinite(c[..., 0])
    c = np.nan_to_num(c)
    lum, exg, red = c.mean(2), 2 * c[..., 1] - c[..., 0] - c[..., 2], c[..., 0] - c[..., 2]
    high = np.full(X.shape, np.nan)
    for q in G['chunks']:
        ox, oz = q['c'][0] * CHUNK, q['c'][1] * CHUNK
        k = (X >= ox) & (X < ox + CHUNK) & (Z >= oz) & (Z < oz + CHUNK)
        if k.any():
            raw = np.fromfile(os.path.join(OUT, 'ground.bin'), np.uint16, q['v'][1] * 3, offset=q['v'][0]).reshape(-1, 3) / 100.0
            high[k] = LinearNDInterpolator(raw[:, [0, 2]] - G['pad'] + np.array([ox, oz]), raw[:, 1])(X[k], Z[k])
    slope = np.hypot(*np.gradient(gaussian_filter(np.nan_to_num(high), 1.2), m)) > 0.33
    rough = np.sqrt(np.maximum(gaussian_filter(lum * lum, 1.8) - gaussian_filter(lum, 1.8) ** 2, 0))
    mean = lambda a: gaussian_filter(a, 2.4)
    grey = slope & ok & (mean(exg) < 3) & (mean(red) < 18.5) & (lum > 118) & (lum < 215) & (rough < 14)
    known = slope & ok & ~((lum < 105) & (exg < 5))                        # not what lies in the shade
    FACED = []
    for side in (o < -5.5, o > 3.5):
        n = lambda a: gaussian_filter((a & side).sum(1).astype(np.float32), 7 / m)[:: int(STEP / m)] * m
        a = np.pad((n(grey) > 0.45 * n(known)) & (n(known) > 1.2), 20)
        a = binary_opening(binary_closing(a, np.ones(int(40 / STEP) + 1)), np.ones(int(16 / STEP) + 1))
        FACED.append(a[20:-20])
    FACED = np.array(FACED)


def clean(rings):
    q = Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]) if len(rings[0]) > 2 else Polygon()
    return q if q.is_valid else q.buffer(0)


def steepness(c, X, Z):
    """Rise over run of the made ground of a square."""
    q = next(k for k in G['chunks'] if k['c'] == c)
    raw = np.fromfile(os.path.join(OUT, 'ground.bin'), np.uint16, q['v'][1] * 3, offset=q['v'][0]).reshape(-1, 3) / 100.0
    high = LinearNDInterpolator(raw[:, [0, 2]] - G['pad'] + np.array([c[0] * CHUNK, c[1] * CHUNK]), raw[:, 1])(X[::2, ::2], Z[::2, ::2])
    step = X[0, 2] - X[0, 0]
    gz, gx = np.gradient(gaussian_filter(np.nan_to_num(high, nan=float(raw[:, 1].mean())), 0.8 / step), step)
    return np.hypot(gx, gz).repeat(2, 0).repeat(2, 1)


def picture(c):
    ox, oz = c[0] * CHUNK - MARGIN, c[1] * CHUNK - MARGIN
    gx, gz = np.meshgrid(np.linspace(ox, ox + SIDE, 9), np.linspace(oz, oz + SIDE, 9))
    near = tracks.query(np.stack([gx.ravel(), gz.ravel()], 1))[0].min() < 90
    size = 768 if near else 448
    k = 2 * size / SIDE                                                    # drawn at twice the size
    m = SIDE / size

    def find(kind):
        b = box[kind]
        return np.nonzero((b[:, 0] < ox + SIDE) & (b[:, 1] > ox) & (b[:, 2] < oz + SIDE) & (b[:, 3] > oz))[0]

    def sheet(items, mode='L', back=0):
        im = Image.new(mode, (2 * size, 2 * size), back)
        d = ImageDraw.Draw(im)
        for rings, v in items:
            for n, r in enumerate(rings):
                if len(r) > 2:
                    d.polygon([((x - ox) * k, (z - oz) * k) for x, z in r], fill=v if n == 0 else 0)
        return np.asarray(im)

    half = lambda a: a.reshape(size, 2, size, 2).mean((1, 3))
    built = half(sheet([([town['bldg'][i]['ring']], 1) for i in find('bldg')]).astype(np.float32)) > 0.3
    codes = sorted(USUAL)
    use = sheet([(town['luse'][i][1], codes.index(town['luse'][i][0]) + 1 if town['luse'][i][0] in USUAL else 0) for i in find('luse')])
    X, Z = np.meshgrid(ox + (np.arange(size) + 0.5) * m, oz + (np.arange(size) + 0.5) * m)
    P = np.stack([X.ravel(), Z.ravel()], 1)
    d = rail.query(P, distance_upper_bound=9)[0].reshape(size, size) if near else np.full((size, size), np.inf)
    # ---- carriageway and footpaths; no road lies across the rails on the ground (those over them are bridges of their own)
    frame = Box(ox - 12, oz - 12, ox + SIDE + 12, oz + SIDE + 12)
    all_ = unary_union([q for q in (clean(town['tran'][i][1]) for i in find('tran')) if not q.is_empty]).buffer(0.12).buffer(-0.12).intersection(frame)
    broad = all_.buffer(-5.3).buffer(5.6)
    lane = all_.difference(broad).union(broad.intersection(all_.buffer(-2.3)))
    if near:
        lane = lane.difference(LANES.intersection(frame).buffer(5.5))
    prep(lane)
    prep(all_)
    drive = contains_xy(lane, P[:, 0], P[:, 1])
    lines = [r for g in getattr(lane, 'geoms', [lane]) if g.geom_type == 'Polygon' for r in (g.exterior, *g.interiors)]
    far = np.full(len(P), 3.2)
    if lines:
        edge = np.concatenate([np.array(r.segmentize(0.2).coords) for r in lines])
        far = np.minimum(cKDTree(edge).query(P, distance_upper_bound=3.2, workers=1)[0], 3.2)
    sdf = np.where(drive, far, -far).reshape(size, size)
    road = contains_xy(all_, P[:, 0], P[:, 1]).reshape(size, size).astype(np.float32)
    walk = road * (~drive.reshape(size, size))
    # ---- measured cover
    rgb = view.colour(X, Z).reshape(size, size, 3)
    seen = np.isfinite(rgb[..., 0])
    c3 = np.nan_to_num(rgb)
    lum = c3.mean(2)
    exg = 2 * c3[..., 1] - c3[..., 0] - c3[..., 2]
    ok = seen & ~maximum_filter(built, int(1.2 / m) | 1) & (lum > 52)      # neither roof nor deep shade
    leaf = np.clip((exg - 4) / 12, 0, 1) * (lum < 190)
    grey = np.clip(1 - np.abs(c3[..., 0] - c3[..., 2] - 4) / 34, 0, 1) * np.clip((lum - 60) / 50, 0, 1)
    u = use[::2, ::2]
    table = np.array([(0.35, 0.3)] + [USUAL[q] for q in codes], np.float32)
    usual = table[u]
    share = gaussian_filter(ok.astype(np.float32), 1.6 / m) + 1e-4
    far = gaussian_filter(ok.astype(np.float32), 7 / m) + 1e-4

    def spread(a, prior):
        """Own value where the ground is seen, else that of the neighbours, else the usual one."""
        n1, n2 = gaussian_filter(a * ok, 1.6 / m) / share, gaussian_filter(a * ok, 7 / m) / far
        w1, w2 = np.clip(share * 3, 0, 1), np.clip(far * 4, 0, 1)
        return np.where(ok, a, n1 * w1 + (1 - w1) * (n2 * w2 + (1 - w2) * prior))

    plants = spread(leaf, usual[..., 0])
    paved = spread(grey, usual[..., 1])
    code = lambda *q: np.isin(u, [codes.index(v) + 1 for v in q])
    paved = np.where(code('211', '212', '213', '214', '222', '215', '218'), np.clip(paved * 1.15 + 0.05, 0, 1), paved * 0.8)
    paved = np.where(code('201', '202', '203', '205', '217'), paved * 0.45, paved)
    wild = code('204', '205', '203', '217', '218')                         # banks are green in June, also where the view of August shows them mown
    plants = np.where(wild, np.clip(plants * 0.6 + 0.5 - np.clip((lum - 165) / 60, 0, 0.5) * ok, 0, 1), plants)
    paved = np.where(walk > 0.5, 1, paved)
    plants = np.where(road > 0.5, plants * 0.15, plants)
    if near:
        bed = np.clip((8 - d) / 3, 0, 1)
        paved = paved * (1 - bed) + 0.5 * bed
        plants = plants * (1 - 0.75 * np.clip((4.5 - d) / 2, 0, 1))
    if near:                                                               # slopes of the line that are faced with concrete, from foot to top
        away, k_ = MAIN[0].query(P, distance_upper_bound=45)
        k_ = np.minimum(k_, len(MAIN[1]) - 1)
        side = np.einsum('ij,ij->i', P - MAIN[0].data[k_], MAIN[2][k_]) > 0
        faced = FACED[side.astype(int), np.clip(((MAIN[1][k_] - START) / STEP).astype(int), 0, FACED.shape[1] - 1)].reshape(size, size) & np.isfinite(away).reshape(size, size)
        faced &= (tracks.query(P, distance_upper_bound=24)[0].reshape(size, size) < 24) & (road < 0.5) & (steepness(c, X, Z) > 0.27)
        faced = np.clip(gaussian_filter(binary_opening(faced, iterations=2).astype(np.float32), 0.35 / m) * 3 - 0.8, 0, 1)
        paved, plants = paved * (1 - faced) + faced, plants * (1 - faced)
    grow = lambda q: half((edt(np.isin(use, [codes.index(q) + 1])) / k > 0.45).astype(np.float32))
    rice, crop = grow('201'), grow('202')
    tone = gaussian_filter(np.where(ok, lum, 118) * 1.0, 1.4 / m)
    w = gaussian_filter(ok.astype(np.float32), 1.4 / m)
    level = np.where(plants > 0.5, 88, 138)
    tone = np.clip(128 + (tone / np.maximum(level, 1) - 1) * 150 * np.clip(w * 1.3, 0, 1), 40, 225)
    plants, paved = gaussian_filter(plants, 0.7), gaussian_filter(paved, 1.0)
    grey = lambda a: np.repeat(np.clip(np.round(a), 0, 255).astype(np.uint8)[..., None], 3, 2)
    third = np.stack([paved * 255, tone, 128 + rice * 127 - crop * 128], -1)
    out = []
    for a, s, q in ((grey(128 + sdf / 1.6 * 127), size, 90), (grey(plants * 255), size, 50), (third, size // 2, 70)):
        f = io.BytesIO()
        im = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
        (im if s == size else im.resize((s, s), Image.BOX)).save(f, 'WEBP', quality=q, method=5)
        out.append(f.getvalue())
    return out


def main():
    with ProcessPoolExecutor(4, initializer=prepare) as pool:
        store(dict(zip((tuple(c['c']) for c in G['chunks']), pool.map(picture, [c['c'] for c in G['chunks']], chunksize=4))))


def store(pictures):
    """One file for every four columns of squares, so that a visitor only loads the part of the line around them."""
    folder = os.path.join(OUT, 'cover')
    os.makedirs(folder, exist_ok=True)
    files = {}
    for c in G['chunks']:
        blob = files.setdefault(c['c'][0] // 4, bytearray())
        c['p'] = []
        for b in pictures[tuple(c['c'])]:
            c['p'].append([len(blob), len(b)])
            blob += b
        c.pop('b', None)
    for f in os.listdir(folder):
        if f.endswith('.bin'):
            os.remove(os.path.join(folder, f))
    for k, blob in files.items():
        open(os.path.join(folder, f'{k}.bin'), 'wb').write(blob)
    json.dump(G, open(os.path.join(OUT, 'ground.json'), 'w'), separators=(',', ':'))
    print('squares', len(G['chunks']), 'MB', {k: round(len(b) / 1e6, 2) for k, b in sorted(files.items())})


if __name__ == '__main__':
    main()
