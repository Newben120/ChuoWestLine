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
        boards.append([picture(f'name:{name}'), *round_((x, py, z - 0.0035)), plate[0] / 1000, plate[1] / 1000])
        pieces.append(['name_plate', *round_((x, py, z))])
        if mount in ('post', 'low') and not (mount == 'low'):
            pieces.append(['signal_step', off, round(y - h - STEP_BELOW, 3), 0.0])
    return {'id': g['id'], 'kind': g['kind'], 'dir': g['dir'], **where(f), 'off': round(float(off), 2), 'mount': mount, 'heads': heads, 'pieces': pieces, 'boards': boards, 'sure': g['sure'], 'why': g['why']}


# ---------------------------------------------------------------- repeaters

def repeater(g, beams):
    """中継信号機: shows what the signal `of` shows, before the train can see that one."""
    way, main_ = SIGN[g['dir']], g['dir']
    pieces = []
    if g['mount'] == 'gantry':
        f, off = Frame(main_, g['s'], way), 0.0
        top = SIZE['gantry']['height'] / 1000 + FOOT
        if round(g['s'], 1) not in beams:
            pieces += gantry(f)
            beams.add(round(g['s'], 1))
        y = top - SIZE['hanger']['drop'] / 1000
        pieces.append(['signal_hanger', 0.0, round(top, 3), 0.0])
    else:
        f, off = stand(main_, g['s'], way, [2.7, 2.5, 2.3, 2.9, 3.1, -2.7], reach=12)
        y = SIZE['repeater']['height'] / 1000
        pieces += [['repeater_post', off, FOOT, 0.0], ['signal_step', off, round(y - 0.72, 3), 0.0]]
    pieces.append(['repeater_head', *round_((off, y, 0))])
    if g.get('flasher'):
        pieces += [['flasher', *round_((off - 0.86, y, -0.04))], ['arm', *round_((off - 0.95, y, 0.03))]]
    return {'id': g['id'], 'of': g['of'], 'dir': g['dir'], **where(f), 'off': round(float(off), 2), 'at': round_((off, y, 0)), 'flash': round_((off - 0.86, y, -0.04)) if g.get('flasher') else None, 'pieces': pieces, 'boards': [], 'sure': g['sure'], 'why': g['why']}


# ---------------------------------------------------------------- signs

HIGH = SECTION['platformHeight']['value']
SIGNS = []


def sign(kind, f, pieces, boards, sure='推定', **more):
    for q in boards:
        WANTED_SIGNS[q[0]] = True
    SIGNS.append({'k': kind, **where(f), **more, 'pieces': [[q[0], *round_(q[1:])] for q in pieces], 'boards': [[q[0], *round_(q[1:])] for q in boards], 'sure': sure})


WANTED_SIGNS = {}


def beside(track, s, way, offs, clear=1.9, own=None, reach=0, posts=0.45):
    """Like stand(), for small things: None where there is no room."""
    for d in sorted(np.arange(-reach, reach + 1, 1.0), key=abs):
        f = Frame(track, None, way, own + d) if own is not None else Frame(track, s + d, way)
        for off in offs:
            if free(f, off, clear, posts):
                return f, off
    return None


def stopping():
    """停止位置目標, one for each length of train at each platform."""
    out = subprocess.run(['node', os.path.join(ROOT, 'tools', 'stops.mjs')], capture_output=True, text=True, check=True).stdout
    size, up, off = SIZE['stop']['diagonal'] / 1000, HIGH + SIZE['stop']['height'] / 1000, SIZE['stop']['off'] / 1000
    for r in json.loads(out):
        if r['express']:
            continue                                                       # what the limited express has is not known
        f = Frame(r['track'], None, r['dir'], r['own'])
        side = (1 if r['side'] == 'L' else -1) * r['dir']
        roofs = next(p['roof'] for n, p in PLATFORMS if n == r['station'] and r['track'] in p['tracks'])
        z = 0.6
        lit = r['station'] == '春日井'
        pieces = [['stop_box' if lit else 'stop_mark', side * off, up, z]]
        if any(a < f.s < b for a, b in roofs):
            pieces.append(['stop_hanger', side * off, up, z])
        else:
            pieces.append(['stop_pipe', side * (off + 0.62), HIGH, z, 180 if side > 0 else 0])
        known = r['station'] == '新守山' and r['track'] == 't023' and r['cars'] == 6 or r['station'] == '春日井' and r['cars'] == 6 and r['dir'] > 0
        sign('停止位置目標', f, pieces, [[f"stop:{r['cars']}", side * off, up, z - (0.034 if lit else 0.008), size, size]], '確認済み' if known else '推定', cars=r['cars'])


def beacons():
    """地上子 before every signal."""
    for g in MADE['signals']:
        t = TRACKS[g['track']]
        for d in (1, 30, 180, 600):
            own = g['own'] - g['turn'] * d
            if 5 < own < t.length - 5:
                f = Frame(g['track'], None, SIGN[g['dir']], own)
                sign('地上子', f, [['beacon', 0.0, 0.0, 0.0]], [])


KM0 = 390130                                                               # metres from Tokyo at s = 0 (notes/signals.md 5)


def distances():
    """距離標 on the left of the up track, the way the numbers grow."""
    for m in range(math.ceil((KM0 - DOWN.length) / 100) * 100, int(KM0 - DOWN.start), 100):
        s = KM0 - m
        at = beside('up', s, -1, [2.35, 2.55, 2.8, 3.1, 3.4, 2.15], reach=4)
        if not at:
            continue
        f, off = at
        if m % 1000 == 0:
            text = f'down:{m // 1000}'
            sign('距離標', f, [['km_post', off, FOOT, 0]], [[text, off, FOOT + 0.86, z, 0.13, 0.36, yaw] for z, yaw in ((-0.056, 0), (0.056, 180))], km=m / 1000)
        elif m % 500 == 0:
            sign('距離標', f, [['km_half', off, FOOT, 0]], [['flat:1/2', off, FOOT + 0.80, z, 0.12, 0.09, yaw] for z, yaw in ((-0.046, 0), (0.046, 180))], km=m / 1000)
        else:
            sign('距離標', f, [['km_tenth', off, FOOT, 0]], [[f'flat:{m // 100 % 10}', off, FOOT + 0.94, z, 0.13, 0.12, yaw] for z, yaw in ((-0.006, 0), (0.006, 180))], km=m / 1000)


def grades():
    """勾配標 on the left of the down track where the slope changes."""
    step = 50
    n = int(DOWN.length // step)
    y = np.array([DOWN.at(i * step)[0][1] for i in range(n + 1)])
    slope = np.convolve(np.diff(y) / step * 1000, np.ones(5) / 5, 'same')
    marks, last, start = [], None, 0
    i = 0
    while i < n:                                                           # stretches that keep within 1.6 per mille
        j = i + 1
        while j < n and abs(slope[j] - slope[i:j].mean()) < 1.6:
            j += 1
        if (j - i) * step >= 150:
            marks.append((i * step, float(slope[i:j].mean())))
        i = j
    value = lambda v: 'L' if abs(v) < 0.7 else f'{abs(v):.0f}' if abs(v) > 9.5 else f'{abs(v):.1f}'.removesuffix('.0')
    for (_, before), (s, after) in zip(marks, marks[1:]):
        if value(before) == value(after) and before * after > 0:
            continue
        at = beside('down', s, 1, [2.4, 2.6, 2.9, 3.2, 2.2], reach=15)
        if not at:
            continue
        f, off = at
        pieces, boards = [['grade_post', off, FOOT, 0]], []
        for v, ahead in ((before, -1), (after, 1)):                        # the arm on each side shows the slope that way, seen from the track
            tilt = 0 if value(v) == 'L' else (1 if v * ahead > 0 else -1) * 28
            pieces.append(['grade_arm', off, FOOT + 0.93, ahead * 0.06, -90 * ahead, tilt])
            boards.append([f'flat:{value(v)}', off, FOOT + 0.93, ahead * 0.06, 0.26, 0.12, -90 * ahead, tilt])
        sign('勾配標', f, pieces, boards, grade=[round(before, 1), round(after, 1)])


def bends(track, way):
    """(first metre, last metre, radius, left) of the curves of a main track, in the direction of travel."""
    t = TRACKS[track]
    step = 10
    n = int(t.length // step)
    head = np.unwrap([math.atan2(d[0], d[1]) for d in (t.at(i * step)[1] for i in range(n + 1))])
    k = np.convolve((head[4:] - head[:-4]) / (4 * step), np.ones(5) / 5, 'same')
    out, i = [], 0
    while i < len(k):
        if abs(k[i]) < 1 / 2400:
            i += 1
            continue
        j = i
        while j < len(k) and k[j] * k[i] > 0 and abs(k[j]) > 1 / 2400:
            j += 1
        if (j - i) * step >= 70:
            out.append(((i + 2) * step, (j + 2) * step, 1 / np.percentile(abs(k[i:j]), 80), k[i] * way > 0))
        i = j
    return out


def curves():
    """曲線標 at both ends of a curve; the yellow board of speeds where a curve keeps trains from running at full speed."""
    limits = OPERATION['limits']
    table, top, over = limits['curves'], limits['max'], limits['over']['383']
    for track, way in (('down', 1), ('up', -1)):
        for a, b, r, left in bends(track, way):
            nice = min((v for v in (200, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1200, 1400, 1600, 2000)), key=lambda v: abs(math.log(v / r)))
            first, last = (a, b) if way > 0 else (b, a)
            cant = int(min(105, max(10, round(11.8 * min(90, 4.2 * math.sqrt(nice)) ** 2 / nice * 0.55 / 5) * 5)))
            for own in (first, last):
                at = beside(track, None, way, [2.35, 2.55, 2.8, 3.1, 2.15], own=own, reach=8)
                if at:
                    f, off = at
                    sign('曲線標', f, [['stake', off, FOOT, 0]], [[f'down:R{nice}', off, FOOT + 1.0, -0.079, 0.10, 0.42], [f'down:C{cant}', off - 0.079, FOOT + 1.0, 0, 0.10, 0.34, -90]], radius=nice)
            row = next((v for radius, v in table if nice < radius * 1.06), None)
            i = next((i for i, (radius, v) in enumerate(table) if r < radius * 1.06), None)
            if i is None:
                continue
            v = table[i - 1][1] if i else 35                               # the rule of curveLimit() in src/train/driver.js
            if v >= top['211-5000']:
                continue
            at = beside(track, None, way, [2.6, 2.4, 2.9, 3.2, 2.2], own=first - way * 12, reach=14)
            if at:
                f, off = at
                sign('曲線の速度制限', f, [['sign_post', off, FOOT, 0], ['board_curve', off, 1.72, -0.07]], [[f"curve:{min(v + over, top['383'])}/{v}/{v - 10}/R={nice}", off, 1.72, -0.076, 0.5, 0.95]], limit=v)


def switches():
    """車両接触限界標 between two tracks that come together."""
    done = []
    main_ = {'down', 'up'} | {q[0] for d in SECTION['detours'].values() if isinstance(d, dict) for q in d['pieces']}
    names = [t for t in TRACKS if t in main_]
    for i, a in enumerate(names):
        for b in TRACKS:
            if a == b or (b in names and names.index(b) < i):
                continue
            t, u = TRACKS[a], TRACKS[b]
            gap = []
            for own in np.arange(0, u.length, 2.0):
                (x, _, z), _d = u.at(own)
                gap.append(t.nearest(x, z)[1] if ((t.xz - (x, z)) ** 2).sum(1).min() < 400 else 99)
            gap = np.array(gap)
            for k in np.flatnonzero((gap[:-1] - 3.7) * (gap[1:] - 3.7) < 0):
                lo, hi = (gap[max(0, k - 45):k + 1], gap[k:k + 46])
                if min(lo.min(), hi.min()) > 0.8:
                    continue
                own = (k + 0.5) * 2
                (x, y, z), _d = u.at(own)
                s, _d = t.nearest(x, z)
                (x2, _, z2), _d = t.at(s)
                x, z = (x + x2) / 2, (z + z2) / 2
                if any(math.hypot(x - p, z - q) < 6 for p, q in done) or on_platform(Frame(b, None, 1, own), 0):
                    continue
                done.append((x, z))
                f = Frame(a, None, 1, s)
                sign('車両接触限界標', f, [['stake_low', f.local(x, z)[0], -0.62, 0]], [])


def plates():
    """架線柱の番号, counted from station to station."""
    middles = [(p[0] + p[1]) / 2 for p in ([st['platforms'][0]['body'][0], st['platforms'][0]['body'][1]] for st in SECTION['stations'])]
    rows = []
    for x, z in POLES:
        s, d = DOWN.nearest(x, z)
        t = min(('down', 'up'), key=lambda n: TRACKS[n].nearest(x, z)[1])
        rows.append((s, t, x, z))
    count = {}
    for s, t, x, z in sorted(rows, key=lambda r: r[0]):
        way = SIGN[t]
        zone = sum(s > m for m in middles)
        count[zone, t] = n = count.get((zone, t), 0) + 1
        f = Frame(t, s, way)
        a, b = f.local(x, z)
        if abs(a) > 6:
            continue
        sign('架線柱番号', f, [], [[f'pole:{n}', a, 0.75, b - 0.215, 0.21, 0.147]])


def by_hand():
    for g in GIVEN.get('signs', []):
        way = SIGN[g['dir']]
        if g['kind'] == 'speed':
            at = beside(g['track'], g['s'], way, g.get('off', [2.5, 2.3, 2.7, 3.0, 2.1]), g.get('clear', 1.9), reach=12)
            if not at:
                print('no room', g)
                continue
            f, off = at
            sign('速度制限', f, [['sign_post', off, FOOT - 0.95, 0], ['board_speed', off, 1.3, -0.07]], [[f"speed:{g['value']}", off, 1.3, -0.076, 0.6, 0.5]], g['sure'])
        elif g['kind'] == 'release':
            at = beside(g['track'], g['s'], way, [2.5, 2.3, 2.7, 3.0, 2.1], reach=12)
            if at:
                f, off = at
                sign('速度制限解除', f, [['sign_post', off, FOOT - 0.95, 0], ['board_speed', off, 1.3, -0.07]], [['release:', off, 1.3, -0.076, 0.6, 0.5]], g['sure'])
        elif g['kind'] == 'section':
            f, off = beside(g['track'], g['s'], way, [3.0, 2.8, 3.3, 2.5], reach=10) or (Frame(g['track'], g['s'], way), 3.0)
            sign('電車線区分標', f, [['sign_post', off, FOOT, 0], ['board_square', off, 1.5, -0.07]], [[f"section:{g['value']}", off, 1.5, -0.076, 0.42, 0.42]], g['sure'])
        elif g['kind'] == 'alarm':
            for track, w in (('down', 1), ('up', -1)):
                at = beside(track, g['s'], w, [-2.0, 2.4, 2.7], reach=6)
                if at:
                    f, off = at
                    sign('非常通報灯', f, [['alarm_lamp', off, FOOT, 0]], [['down:非常通報灯', off, FOOT + 1.72, -0.012, 0.13, 0.58]], g['sure'])


def phones():
    """沿線電話機 beside the signals at the entrance of a station and between stations."""
    for g in MADE['signals']:
        if g['kind'] == '出発' or g['mount'] == 'gantry':
            continue
        f = Frame(g['track'], None, SIGN[g['dir']], g['own'] + g['turn'] * 2.4)
        off = g['off'] + 0.35 if g['off'] > 0 else g['off'] - 0.35
        if not free(f, off, 2.4, 0.5):
            continue
        yaw = 90 if off > 0 else -90                                       # opens toward the track
        km = round(KM0 - g['s'])
        sign('沿線電話機', f, [['phone_box', off, FOOT, 0, yaw]], [[f'phone:{km // 1000}K{km % 1000:03d}M', off - math.copysign(0.103, off), FOOT + 1.71, 0, 0.30, 0.40, yaw]], '確認済み' if abs(g['s'] - 8240) < 60 else '推定')


def main():
    beams = set()
    MADE['signals'] = [signal(g, beams) for g in GIVEN['signals']]
    MADE['repeaters'] = [repeater(g, beams) for g in GIVEN['repeaters']]
    MADE['wanted'] = list(WANTED)
    for make in (stopping, beacons, distances, grades, curves, switches, plates, phones, by_hand):
        before = len(SIGNS)
        make()
        print(make.__name__, len(SIGNS) - before)
    MADE['signs'] = SIGNS
    MADE['wantedSigns'] = list(WANTED_SIGNS)
    MADE['columns'] = {'pieces': ['部品', 'x', 'y', 'z', '向き (度、省けば0)', '傾き (度、省けば0)'], 'boards': ['絵', 'x', 'y', 'z', '幅', '高さ', '向き (度、省けば0)', '傾き (度、省けば0)']}
    save(DATA)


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
