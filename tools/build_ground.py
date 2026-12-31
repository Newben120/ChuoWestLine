"""Says what covers the ground: public/world/cover.bin, two small pictures for each square of public/world/ground.json.

first   red: distance to the edge of the carriageway (128 = edge, 3 m either way), green: share of plants, blue: 0 soil, 128 gravel, 255 paved
second  red: rice field, green: vegetable field, blue: how light the surface is beside its usual tone (128 = as usual)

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
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, maximum_filter, uniform_filter
from scipy.spatial import cKDTree

from ortho import Ortho

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'world')
G = json.load(open(os.path.join(OUT, 'ground.json')))
CHUNK, MARGIN = G['chunk'], G['margin']
SIDE = CHUNK + 2 * MARGIN
# usual share of plants and paving of a use of land, where the aerial view says nothing
USUAL = {'201': (0.8, 0), '202': (0.4, 0), '203': (1, 0), '205': (0.85, 0.1), '211': (0.2, 0.55), '212': (0.05, 0.95), '213': (0.08, 0.85), '214': (0.25, 0.5), '215': (0.05, 0.9), '216': (0.15, 0.5),
         '217': (0.55, 0.2), '218': (0.2, 0.7), '222': (0.03, 0.95), '223': (0.3, 0.4), '224': (0.5, 0.2), '231': (0.4, 0.3), '263': (0.7, 0.2)}


def prepare():
    global town, view, box, tracks, rail
    town = pickle.load(open(os.path.join(CACHE, 'plateau', 'town.pkl'), 'rb'))
    view = Ortho(os.path.join(CACHE, 'ortho'), 0, 0, 0, 0)
    box = {}
    for k, rings in (('bldg', [[b['ring']] for b in town['bldg']]), ('tran', [r for _, r in town['tran']]), ('luse', [r for _, r in town['luse']])):
        box[k] = np.array([[r[0][:, 0].min(), r[0][:, 0].max(), r[0][:, 1].min(), r[0][:, 1].max()] for r in rings])
    route = json.load(open(os.path.join(HERE, '..', 'data', 'route.json')))
    p, on = [], []
    for t in route['tracks']:
        s = np.linspace(0, t['length'], len(t['x']))
        k = np.ones(len(s), bool)
        for a, b in t['bridges']:
            k[(s > a) & (s < b)] = False
        p.append(np.stack([t['x'], t['z']], 1))
        on.append(k)
    p, on = np.concatenate(p), np.concatenate(on)
    tracks, rail = cKDTree(p), cKDTree(p[on])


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
    road = sheet([(town['tran'][i][1], 1) for i in find('tran')]) > 0
    # rails: no road lies across them on the ground (roads over them are bridges of their own)
    X, Z = np.meshgrid(ox + (np.arange(size) + 0.5) * m, oz + (np.arange(size) + 0.5) * m)
    if near:
        d = rail.query(np.stack([X.ravel(), Z.ravel()], 1), distance_upper_bound=9)[0].reshape(size, size)
        lane = np.repeat(np.repeat(d < 5.5, 2, 0), 2, 1)
        road &= ~lane
    # ---- carriageway and footpaths
    e = edt(road) / k
    wide = maximum_filter(e[::4, ::4], int(9 * k / 4) | 1).repeat(4, 0).repeat(4, 1) > 5.3
    walk = road & wide & (e < 2.3)
    drive = road & ~walk
    inside, outside = edt(drive), edt(~drive)
    sdf = half(np.where(drive, inside - 0.5, 0.5 - outside).astype(np.float32)) / k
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
    paved = np.where(half(walk.astype(np.float32)) > 0.4, 1, paved)
    plants = np.where(half(road.astype(np.float32)) > 0.5, plants * 0.15, plants)
    if near:
        bed = np.clip((8 - d) / 3, 0, 1)
        paved = paved * (1 - bed) + 0.5 * bed
        plants = plants * (1 - 0.75 * np.clip((4.5 - d) / 2, 0, 1))
    grow = lambda q: half((edt(np.isin(use, [codes.index(q) + 1])) / k > 0.45).astype(np.float32))
    rice, crop = grow('201'), grow('202')
    tone = gaussian_filter(np.where(ok, lum, 118) * 1.0, 1.4 / m)
    w = gaussian_filter(ok.astype(np.float32), 1.4 / m)
    level = np.where(plants > 0.5, 88, 138)
    tone = np.clip(128 + (tone / np.maximum(level, 1) - 1) * 150 * np.clip(w * 1.3, 0, 1), 40, 225)
    plants, paved = gaussian_filter(plants, 0.8), gaussian_filter(paved, 1.2)
    first = np.stack([np.clip(128 + sdf / 3 * 127, 0, 255), plants * 255, paved * 255], -1)
    second = np.stack([rice * 255, crop * 255, tone], -1)
    out = []
    for a, s, q in ((first, size, 66), (second, size // 2, 60)):
        f = io.BytesIO()
        im = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
        (im if s == size else im.resize((s, s), Image.BOX)).save(f, 'WEBP', quality=q, method=5)
        out.append(f.getvalue())
    return out


def main():
    blob = bytearray()
    with ProcessPoolExecutor(4, initializer=prepare) as pool:
        for c, two in zip(G['chunks'], pool.map(picture, [c['c'] for c in G['chunks']], chunksize=4)):
            c['p'] = []
            for b in two:
                c['p'].append([len(blob), len(b)])
                blob += b
            c.pop('b', None)
    open(os.path.join(OUT, 'cover.bin'), 'wb').write(blob)
    json.dump(G, open(os.path.join(OUT, 'ground.json'), 'w'), separators=(',', ':'))
    print('squares', len(G['chunks']), 'MB', round(len(blob) / 1e6, 2))


if __name__ == '__main__':
    main()
