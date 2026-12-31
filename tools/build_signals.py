"""Works out where signals, stopping marks, signs and beacons stand and writes them to data/signals.json under "made".

usage: python tools/build_signals.py            (needs numpy and node), then: python blender/build.py signals
What was decided by hand stays under "given" in the same file. Everything is placed in the frame of a track: s along `down`
(the page takes the nearest point of the track named beside it), x to the left as the train sees it, y up from rail level,
z ahead. Distances in metres.
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'blender', 'lib'))
import line as geometry  # noqa: E402

FILE = os.path.join(ROOT, 'data', 'signals.json')
read = lambda name: json.load(open(os.path.join(ROOT, 'data', f'{name}.json')))
DATA = read('signals')
GIVEN, MADE = DATA['given'], DATA['made']
SIZE = GIVEN['sizes']
TRACKS = geometry.load()
DOWN = TRACKS['down']
SECTION, OPERATION, TIMETABLE, CATENARY = (read(n) for n in ('section', 'operation', 'timetable', 'catenary'))
SIGN = {'down': 1, 'up': -1}
WANTED = {}


def picture(name):
    WANTED[name] = True
    return name


# ---------------------------------------------------------------- places

class Frame:
    """The middle of a track beside s of `down`, looking the way of the train."""

    def __init__(self, track, s, way, own=None):
        """own: distance along the track itself, given instead of s where the track runs far from `down`."""
        self.track, self.way = TRACKS[track], way
        if own is not None:
            (x, _, z), _ = self.track.at(own)
            s = DOWN.nearest(x, z)[0]
        (x, _, z), (tx, tz) = DOWN.at(s)
        self.s, self.own = s, self.track.nearest(x, z)[0] if own is None else own
        (self.x, self.y, self.z), (ax, az) = self.track.at(self.own)
        self.turn = turn = way * (1 if ax * tx + az * tz > 0 else -1)
        self.ahead, self.left = (ax * turn, az * turn), (az * turn, -ax * turn)

    def point(self, off, along=0.0):
        return self.x + self.left[0] * off + self.ahead[0] * along, self.z + self.left[1] * off + self.ahead[1] * along

    def local(self, x, z):
        dx, dz = x - self.x, z - self.z
        return dx * self.left[0] + dz * self.left[1], dx * self.ahead[0] + dz * self.ahead[1]


def where(f):
    """s along `down`; own along the track itself; turn: 1 where the train runs toward the end of the track, -1 toward its start."""
    return {'track': f.track.id, 's': round(float(f.s), 1), 'own': round(float(f.own), 1), 'turn': int(f.turn)}


def room(x, z, skip=()):
    """Distance to the middle of the nearest track."""
    best = 1e9
    for t in TRACKS.values():
        if t.id in skip:
            continue
        k = ((t.xz - (x, z)) ** 2).sum(1)
        if k.min() < 40 ** 2:
            best = min(best, t.nearest(x, z)[1])
    return best


def poles():
    """Poles of the overhead line in the plane, from tools/poles.mjs."""
    out = subprocess.run(['node', os.path.join(ROOT, 'tools', 'poles.mjs'), '0', '19336'], capture_output=True, text=True, check=True).stdout
    list_ = []
    for row in out.splitlines():
        s = float(row.split()[1])
        for off in re.findall(r'off (-?[\d.]+)', row.split('; tracks')[0]):
            x, _, z = DOWN.beside(s, float(off))
            list_.append((x, z))
    return np.array(list_)


POLES = poles()
BRIDGES = CATENARY['under']['ranges']
PLATFORMS = [(st['name'], p) for st in SECTION['stations'] for p in st['platforms']]


def on_platform(f, off, margin=0.25):
    for _, p in PLATFORMS:
        if not p['body'][0] - 1 < f.s < p['body'][1] + 1:
            continue
        x, z = f.point(off)
        a = Frame(p['tracks'][0], f.s, 1).local(x, z)[0]
        if p['kind'] == 'island':
            b = Frame(p['tracks'][1], f.s, 1).local(x, z)[0]
            if a < -1.56 + margin and b > 1.56 - margin:
                return True
        else:
            q = -a if p['side'] == 'R' else a
            if 1.56 - margin < q < 1.56 + p['width'] + margin:
                return True
    return False


def free(f, off, clear, posts=0.9):
    x, z = f.point(off)
    if room(x, z) < clear - 0.01 or on_platform(f, off):
        return False
    return not len(POLES) or np.hypot(*(POLES - (x, z)).T).min() > posts


def hidden(f, off, reach=12):
    """A pole of the overhead line stands in front, or a bridge lies just before it."""
    for x, z in POLES[np.hypot(*(POLES - (f.x, f.z)).T) < 25]:
        a, b = f.local(x, z)
        if -reach < b < 1.5 and abs(a - off) < 0.75:
            return True
    return any(a - 4 < f.s < b + 4 or (0 < (f.s - b if f.way > 0 else a - f.s) < 12) for a, b in BRIDGES)


def stand(track, s, way, offs, clear=1.95, fixed=False, reach=40, own=None):
    """First place near s where a post can stand and be seen. Returns the frame and its distance to the left."""
    for quiet in (False, True):
        for d in [0] if fixed else sorted(np.arange(-reach, reach + 1, 1.0), key=abs):
            f = Frame(track, None, way, own + d) if own is not None else Frame(track, s + d, way)
            for off in offs:
                if free(f, off, clear) and (quiet or fixed or not hidden(f, off)):
                    return f, off
    raise SystemExit(f'no room for a post at {track} {s}')


# ---------------------------------------------------------------- signals

HEAD = SIZE['head']
POST = {k: v for k, v in SIZE['post'].items()}
FOOT = POST['foot'] / 1000
STEP_BELOW = 0.28


def half(n):
    return ((n - 1) * HEAD['pitch'] / 2 + HEAD['margin']) / 1000


def round_(v):
    return [round(float(q), 3) for q in v]


def gantry(f):
    """Beam over the main tracks beside each other; pieces in the frame of the signal."""
    offs = sorted(o for t in ('down', 'up') for o in [f.local(*np.array(TRACKS[t].at(TRACKS[t].nearest(f.x, f.z)[0])[0])[[0, 2]])[0]])
    offs = [o for o in offs if abs(o) < 6]
    lo, hi = offs[0] - 3.3, offs[-1] + 3.3
    bay = SIZE['gantry']['bay'] / 1000
    n = math.ceil((hi - lo) / bay)
    lo -= (n * bay - (hi - lo)) / 2
    return [['gantry_leg', round(lo, 3), FOOT, 0.0], ['gantry_leg', round(lo + n * bay, 3), FOOT, 0.0]] + [['gantry_beam', round(lo + i * bay, 3), SIZE['gantry']['height'] / 1000 + FOOT, 0.0] for i in range(n)]


def signal(g, beams):
    n = len(g['heads'])
    way = SIGN[g['dir']]
    s = g['s']
    mount = g.get('mount', 'post')
    first = POST['off'] / 1000
    pieces, boards, heads = [], [], []
    if mount == 'gantry':
        f, off = Frame(g['track'], s, way), 0.0
        top = SIZE['gantry']['height'] / 1000 + FOOT
        key = round(s, 1)
        if key not in beams:
            pieces += gantry(f)
            beams.add(key)
        levels = [top - SIZE['hanger']['drop'] / 1000]
        pieces.append(['signal_hanger', 0.0, round(top, 3), 0.0])
    else:
        offs = [first, 2.5, 2.3, 2.1, 1.95, 2.9, 3.1, 3.4]
        offs = [-o for o in offs] if g.get('side') == 'right' else offs + [-o for o in offs]
        f, off = stand(g['track'], s, way, offs, fixed=g.get('fixed', False), own=g.get('own'))
        levels = [POST['low']] if mount == 'low' else [POST['one']] if n == 1 else POST['two'] if n == 2 else POST['three']
        levels = [v / 1000 for v in levels]
        pieces.append([{'low': 'signal_post_low'}.get(mount, ['signal_post', 'signal_post_two', 'signal_post_three'][n - 1]), off, FOOT, 0.0])
    for (name, to, lamps), y in zip(g['heads'], levels):
        h = half(lamps)
        heads.append({'name': name, 'to': to, 'part': f'signal_head{lamps}', 'at': round_((off, y, 0))})
        plate = SIZE['namePlate']['size']
        # the board hangs under the head, or beside it where another head is below
        x, py, z = (off, y - h - 0.05 - plate[1] / 2000, -0.105) if n == 1 and mount != 'gantry' else (off + (HEAD['width'] + plate[0]) / 2000 + 0.03, y, -0.16)
        if g['kind'] == '閉塞' and n == 1 and mount != 'gantry':
            name = f'閉{name}'
        boards.append([picture(f'name:{name}'), 'name_plate', *round_((x, py, z))])
        pieces.append(['name_plate', *round_((x, py, z))])
        if mount in ('post', 'low') and not (mount == 'low'):
            pieces.append(['signal_step', off, round(y - h - STEP_BELOW, 3), 0.0])
    return {'id': g['id'], 'kind': g['kind'], 'dir': g['dir'], **where(f), 'off': round(float(off), 2), 'mount': mount, 'heads': heads, 'pieces': pieces, 'boards': boards, 'sure': g['sure'], 'why': g['why']}


def main():
    beams = set()
    MADE['signals'] = [signal(g, beams) for g in GIVEN['signals']]
    MADE['wanted'] = list(WANTED)
    MADE['columns'] = {'pieces': ['部品', 'x', 'y', 'z', '向き (度、省けば0)'], 'boards': ['絵', '板のある部品', 'x', 'y', 'z']}
    save(DATA)
    for q in MADE['signals']:
        print(q['id'], q['kind'], q['dir'], q['track'], q['s'], q['off'], q['mount'], [h['name'] for h in q['heads']])


def save(data):
    """The same layout as blender/parts/signals.py: one entry to a line."""
    def lines(o, depth):
        pad = ' ' * depth
        flat = json.dumps(o, ensure_ascii=False)
        if depth > 5 or len(flat) < 150 or not isinstance(o, (dict, list)):
            return flat
        if isinstance(o, dict):
            return '{\n' + ',\n'.join(f'{pad} {json.dumps(k, ensure_ascii=False)}: {lines(v, depth + 1)}' for k, v in o.items()) + f'\n{pad}}}'
        return '[\n' + ',\n'.join(f'{pad} {json.dumps(v, ensure_ascii=False)}' for v in o) + f'\n{pad}]'
    with open(FILE, 'w') as f:
        f.write(lines(data, 0) + '\n')


if __name__ == '__main__':
    main()
