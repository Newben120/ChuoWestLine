"""Reads the CityGML files of PLATEAU (REFERENCES P1, P2) and keeps what the town needs: buildings, roads and land use, in world coordinates.

usage: python tools/plateau.py [cache folder, default research/plateau]   -> <cache>/town.pkl
"""
import glob
import json
import os
import pickle
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

import geo

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research/plateau'
REACH = 1000.0

route = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'route.json')))
tree = cKDTree(np.concatenate([np.stack([t['x'], t['z']], 1)[::10] for t in route['tracks']]))

POS = re.compile(r'<gml:posList>([^<]*)</gml:posList>')
LA0, LO0, H = 35.23, 137.0, 1e-3


def plane(la, lo):
    """Latitude and longitude to the world, exact to a millimetre over the section (second order around the nearest grid point)."""
    out = np.zeros((len(la), 2))
    for i, (a, b) in enumerate(zip(la, lo)):
        out[i] = geo.world(*geo.en(a, b))
    return out


def ring(text):
    a = np.array(text.split(), float).reshape(-1, 3)
    return a


def tag(block, name):
    m = re.search(rf'<{name}(?: [^>]*)?>([^<]*)</{name}>', block)
    return m.group(1) if m else None



def buildings(path):
    s = open(path, encoding='utf8').read()
    out = []
    for block in s.split('<bldg:Building ')[1:]:
        m = re.search(r'<bldg:lod0(?:FootPrint|RoofEdge)>.*?</bldg:lod0(?:FootPrint|RoofEdge)>', block, re.S)
        solid = re.search(r'<bldg:lod1Solid>.*?</bldg:lod1Solid>', block, re.S)
        if not solid:
            continue
        faces = [ring(t) for t in POS.findall(solid.group(0))]
        ys = np.concatenate([f[:, 2] for f in faces])
        foot = [ring(t) for t in POS.findall(m.group(0))] if m else [f for f in faces if np.ptp(f[:, 2]) < 0.01 and abs(f[0, 2] - ys.min()) < 0.01]
        if not foot:
            continue
        foot = max(foot, key=len)
        p = plane(foot[:1, 0], foot[:1, 1])[0]
        if tree.query(p)[0] > REACH:
            continue
        num = lambda t: float(t) if t not in (None, '') else None
        b = {
            'ring': plane(foot[:-1, 0], foot[:-1, 1]), 'y0': float(ys.min()), 'y1': float(ys.max()), 'measured': num(tag(block, 'bldg:measuredHeight')),
            'storeys': num(tag(block, 'bldg:storeysAboveGround')), 'usage': tag(block, 'bldg:usage'), 'detail': tag(block, 'uro:detailedUsage'), 'class': tag(block, 'bldg:class'),
            'structure': tag(block, 'uro:buildingStructureType'), 'year': tag(block, 'bldg:yearOfConstruction'), 'land': tag(block, 'uro:landUseType'), 'id': block[8:49], 'name': tag(block, 'gml:name'),
        }
        roofs = re.findall(r'<bldg:RoofSurface.*?</bldg:RoofSurface>', block, re.S)
        if roofs:
            b['roof'] = []
            for r in roofs:
                for t in POS.findall(r):
                    a = ring(t)
                    b['roof'].append(np.column_stack([plane(a[:-1, 0], a[:-1, 1]), a[:-1, 2]]))
        out.append(b)
    return out


def areas(path):
    s = open(path, encoding='utf8').read()
    out = []
    kind = 'tran:Road ' if '_tran_' in path else 'luse:LandUse '
    for block in s.split('<' + kind)[1:]:
        code = tag(block, 'luse:class') or tag(block, 'tran:function') or tag(block, 'tran:class')
        for poly in re.findall(r'<gml:Polygon.*?</gml:Polygon>', block, re.S):
            rings = [ring(t) for t in POS.findall(poly)]
            if not rings:
                continue
            q = plane(rings[0][::max(1, len(rings[0]) // 12), 0], rings[0][::max(1, len(rings[0]) // 12), 1])
            if tree.query(q)[0].min() > REACH:
                continue
            out.append((code, [plane(r[:, 0], r[:, 1]) for r in rings]))
    return out


def work(path):
    return path, buildings(path) if '_bldg_' in path else areas(path)


if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(CACHE, '*.gml')), key=os.path.getsize, reverse=True)
    town = {'bldg': [], 'tran': [], 'luse': []}
    with ProcessPoolExecutor(3) as pool:
        for path, items in pool.map(work, files):
            town[os.path.basename(path).split('_')[1]] += items
    print({k: len(v) for k, v in town.items()})
    pickle.dump(town, open(os.path.join(CACHE, 'town.pkl'), 'wb'))
