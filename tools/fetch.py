"""Downloads the map data of the Geospatial Information Authority of Japan along the line into the cache folder.

usage: python tools/fetch.py [cache folder, default research]
Needs data/route.json for the way of the line. Files that are there already are not fetched again.
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import geo

CACHE = sys.argv[1] if len(sys.argv) > 1 else 'research'
BASE = 'https://cyberjapandata.gsi.go.jp/xyz'
LA0, LO0 = 35.2425, 136.9839                      # near the origin of the world
down = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'route.json')))['tracks'][0]
line = [(LA0 - z / 110950, LO0 + (x - 133) / (111320 * math.cos(math.radians(LA0)))) for x, z in list(zip(down['x'], down['z']))[::20]]


def tile(la, lo, z):
    return int((lo + 180) / 360 * 2 ** z), int((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * 2 ** z)


def along(z, reach):
    d = reach / 111000
    return {tile(la + a * d, lo + b * d * 1.22, z) for la, lo in line for a in (-1, 0, 1) for b in (-1, 0, 1)}


west, east = tile(35.55, 136.60, 11), tile(34.95, 137.40, 11)
sets = [
    ('optimal_bvmap-v1/16', 'pbf', 'v16', along(16, 800)),
    ('dem5a_png/15', 'png', 'd15', along(15, 1300)),
    ('dem_png/11', 'png', 'd11', {(x, y) for x in range(west[0], east[0] + 1) for y in range(west[1], east[1] + 1)}),
]


def get(job):
    url, path = job
    for wait in (1, 4, 0):
        try:
            data = urllib.request.urlopen(url, timeout=30).read()
            open(path, 'wb').write(data)
            return 1
        except urllib.error.HTTPError as e:
            if e.code == 404:                     # outside the surveyed area
                return 0
        except OSError:
            pass
        time.sleep(wait)
    raise SystemExit(f'cannot fetch {url}')


for layer, ext, folder, tiles in sets:
    os.makedirs(os.path.join(CACHE, folder), exist_ok=True)
    jobs = [(f'{BASE}/{layer}/{x}/{y}.{ext}', os.path.join(CACHE, folder, f'{x}-{y}.{ext}')) for x, y in tiles]
    jobs = [j for j in jobs if not os.path.exists(j[1])]
    with ThreadPoolExecutor(6) as pool:
        print(layer, len(tiles), 'tiles,', sum(pool.map(get, jobs)), 'fetched')
