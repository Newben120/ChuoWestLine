"""Signals, stopping marks, signs and beacons. Sizes come from data/signals.json (given.sizes, millimetres).

A part looks at the train with the side toward -z; the train runs toward +z, x is its left. y = 0 is the foot of a post (the
formation, 0.82 m under rail level), the fixing of whatever hangs, or the axis of the post at the middle of a head.
Lamps are not part of the meshes: build() writes their places, the corners of all lettered boards and the pictures of the
boards (public/parts/signals.webp) back into data/signals.json under "made".
"""
import json
import math
import os

from lib.atlas import Atlas, box as area, text
from lib.kit import ROOT, Part, triangles, turn

FILE = os.path.join(ROOT, 'data', 'signals.json')
DATA = json.load(open(FILE))
SIZE = DATA['given']['sizes']
MM = 0.001
FRONT = (0, 0, -1)
PARTS = {}                               # name: (function, what the page has to know of it)


def part(name, **facts):
    """Registers fn(p, near): draws the part for close range and for more than 100 m."""
    def keep(fn):
        PARTS[name] = (fn, facts)
        return fn
    return keep


def board(x, y, w, h, z):
    """Corners of a lettered board as the driver sees it: lower left, lower right, upper right, upper left."""
    return [[round(v, 4) for v in c] for c in ((x + w / 2, y - h / 2, z), (x - w / 2, y - h / 2, z), (x - w / 2, y + h / 2, z), (x + w / 2, y + h / 2, z))]


# ---------------------------------------------------------------- colour light signals

H = {k: v * MM for k, v in SIZE['head'].items() if isinstance(v, (int, float))}
ORDER = SIZE['head']['order']            # lamps from the top down
PLATE = -H['toPlate']                    # z of the front of the plate


def head_height(n):
    return (n - 1) * H['pitch'] + 2 * H['margin']


def lamp_places(n):
    return [(0.0, (n - 1) / 2 * H['pitch'] - i * H['pitch'], PLATE - 0.028, H['lens'] / 2) for i in range(n)]


def oval(w, h, n):
    r, s = w / 2, h / 2 - w / 2
    return [(r * math.cos(a), s + r * math.sin(a)) for a in (math.pi * i / n for i in range(n + 1))] + [(r * math.cos(a), -s + r * math.sin(a)) for a in (math.pi + math.pi * i / n for i in range(n + 1))]


def hood(p, x, y, z, r, length, n, reach=128):
    """Visor over a lamp: a piece of tube, open below and cut back toward its ends."""
    rings = []
    for i in range(n + 1):
        a = math.radians(-reach + 2 * reach * i / n)
        l = length * (0.42 + 0.58 * (0.5 + 0.5 * math.cos(a)) ** 0.6)
        c, s = math.sin(a), math.cos(a)
        rings.append([(x + c * r, y + s * r, z), (x + c * (r + 0.006), y + s * (r + 0.006), z), (x + c * (r + 0.006), y + s * (r + 0.006), z - l), (x + c * r, y + s * r, z - l)])
    p.loft(rings, 'paint_black', 1.6)


def clamp(p, y, r, near):
    p.lathe([(r, -0.035), (r + 0.012, -0.035), (r + 0.012, 0.035), (r, 0.035)], (0, y, 0), (0, 1, 0), 'galvanized', 14)
    for x in (-1, 1):
        p.box((x * (r + 0.03), y, 0), (0.05, 0.06, 0.02), 'galvanized')


def head(n):
    h = head_height(n)

    @part(f'signal_head{n}', lamps=[[c, *[round(v, 4) for v in q]] for c, q in zip(ORDER[str(n)], lamp_places(n))], size=[H['width'], round(h, 3)])
    def draw(p, near):
        w = H['width']
        p.prism(oval(w, h, 12 if near else 4), PLATE, PLATE + 0.004, 'paint_black', 1.3)
        p.prism(oval(w, h, 12 if near else 4), PLATE + 0.004, PLATE + 0.008, 'paint_white')
        if not near:
            for x, y, z, r in lamp_places(n):
                p.box((x, y + 0.03, PLATE - 0.12), (r * 2.4, r * 2.1, 0.24), 'paint_black', taper=(0.7, 1))
            return
        col = (n - 1) * H['pitch'] + 0.27
        p.box((0, 0, PLATE - 0.012), (0.27, col, 0.024), 'paint_black', bevel=0.004, shade=1.15)
        for x, y, z, r in lamp_places(n):
            p.lathe([(0, 0.0), (r * 0.6, -0.001), (r, -0.007), (r + 0.012, -0.007), (r + 0.012, -0.02)], (x, y, z + 0.004), FRONT, 'lens_dark', 20)
            hood(p, x, y, PLATE - 0.02, H['hoodRadius'], H['hoodLength'], 14)
        outline = oval(w - 0.05, h - 0.05, 4)
        for q in outline:
            p.lathe([(0, 0.006), (0.011, 0.004), (0.011, 0)], (q[0], q[1], PLATE), FRONT, 'galvanized', 6)
        # behind the plate: three angles across it, the cream coloured box of the lamps, two straps round the post
        for k in (-0.62, 0, 0.62):
            p.box((0, k * h / 2, PLATE + 0.026), (w * 0.86, 0.04, 0.036), 'paint_white', shade=0.85)
        p.box((0.055, 0, PLATE + 0.075), (0.23, col * 0.96, 0.11), 'steel_cream', bevel=0.008)
        for x in (-0.05, 0.16):
            for y in (-0.3, 0.3):
                p.box((x, y * col, PLATE + 0.135), (0.02, 0.05, 0.012), 'galvanized')
        for y in (h / 2 - 0.05, -h / 2 + 0.05):
            clamp(p, y, 0.098, near)
            p.box((0, y, PLATE + 0.066), (0.10, 0.05, 0.12), 'galvanized')
        p.tube([(0.055, -col * 0.48, PLATE + 0.08), (0.06, -col * 0.48 - 0.12, PLATE + 0.10), (0.10, -col * 0.48 - 0.30, -0.02), (0.105, -col * 0.48 - 0.7, 0.0)], 0.014, 'rubber', 6)


for lamps in (2, 3, 4, 5):
    head(lamps)

NAME = [v * MM for v in SIZE['namePlate']['size']]


@part('name_plate', boards={'text': board(0, 0, NAME[0], NAME[1], -0.0035)}, size=NAME)
def name_plate(p, near):
    p.box((0, 0, 0), (NAME[0], NAME[1], 0.004), 'paint_black', shade=1.2)
    if near:
        for y in (-0.36, 0.36):
            p.box((0, y * NAME[1], 0.03), (0.09, 0.04, 0.055), 'galvanized')


def concrete_post(p, near, length, foot=0.10, top=0.080):
    n = 16 if near else 5
    p.rod((0, -0.25, 0), (0, length, 0), foot, 'concrete_pole', n, top, shade=lambda v: 0.80 + 0.16 * min(1, max(0, v.y) / 1.2))


POSTS = SIZE['posts']
for name, length in POSTS.items():
    @part(name, height=length * MM)
    def post(p, near, length=length * MM):
        concrete_post(p, near, length)
        if near:
            p.lathe([(0, 0.02), (0.05, 0.012), (0.081, 0)], (0, length, 0), (0, 1, 0), 'concrete_dark', 16)


@part('signal_step', reach=SIZE['step']['ladder'] * MM)
def signal_step(p, near):
    """Place to stand behind a head, with its rail, and the ladder up to it. y = 0 is the floor."""
    w, d, up = (SIZE['step'][k] * MM for k in ('width', 'depth', 'rail'))
    low = -SIZE['step']['ladder'] * MM
    steel = 'galvanized'
    back = 0.12 + d
    if not near:
        p.box((0, 0, 0.1 + d / 2), (w, 0.05, d), steel)
        for x in (-w / 2, w / 2):
            p.box((x, up / 2, back), (0.045, up, 0.03), steel)
        p.box((0, up, back), (w, 0.045, 0.03), steel)
        p.box((0, low / 2, 0.13), (0.24, -low, 0.02), steel, shade=0.7)
        return
    for z in (0.12, back):
        p.box((0, 0, z), (w, 0.05, 0.05), steel, bevel=0.004)
    for x in (-w / 2, w / 2):
        p.box((x, 0, 0.12 + d / 2), (0.05, 0.05, d), steel, bevel=0.004)
        p.box((x, up / 2, back), (0.045, up, 0.045), steel, bevel=0.004)
        p.rod((x, 0.0, back - 0.02), (x * 0.24, -0.95, 0.10), 0.011, steel, 6)
        p.rod((x, up, back), (x * 0.24, up * 0.94, 0.09), 0.011, steel, 6)
    p.box((0, up, back), (w, 0.045, 0.045), steel, bevel=0.004)
    p.box((0, up * 0.5, back), (w, 0.03, 0.02), steel)
    for i in range(1, 9):
        p.box((0, 0.018, 0.12 + d * i / 9), (w - 0.05, 0.02, 0.012), steel, shade=0.85)
    n = round((-low - 0.35) / 0.34)
    for i in range(n + 1):
        y = -0.30 - 0.34 * i
        p.rod((-0.17, y, 0.105), (0.17, y, 0.105), 0.010, steel, 6)
    for x in (-0.13, 0.13):
        p.rod((x, 0.0, 0.115), (x, low, 0.115), 0.012, steel, 6)
    for y in (-0.55, low * 0.5, low + 0.15):
        clamp(p, y, 0.10, near)


@part('signal_hanger', drop=SIZE['hanger']['drop'] * MM)
def signal_hanger(p, near):
    """Frame that carries a head under a beam: two uprights, the pipe between them, a small floor. y = 0 is the underside of the beam."""
    w, h = SIZE['hanger']['width'] * MM, SIZE['hanger']['drop'] * MM + 0.95
    steel = 'pole_grey'
    for x in (-w / 2, w / 2):
        p.box((x, -h / 2 + 0.2, 0), (0.09, h + 0.4, 0.05), steel, bevel=0.004 if near else 0)
    p.box((0, -h, 0.10), (w + 0.09, 0.05, 0.34), steel)
    p.rod((0, 0.1, 0), (0, -h, 0), 0.045, 'steel_white', 14 if near else 5)
    if near:
        p.lathe([(0.045, 0.16), (0.10, 0.0), (0, 0)], (0, -h + 0.025, 0), (0, 1, 0), 'steel_white', 14)
        for y in (-0.1, -SIZE['hanger']['drop'] * MM + 0.62, -h + 0.32):
            p.box((0, y, 0.03), (w, 0.06, 0.03), steel)
        for x in (-w / 2 - 0.02, w / 2 + 0.02):
            for y in (-0.12, -0.6, -1.2, -h + 0.2):
                p.box((x, y, -0.03), (0.03, 0.05, 0.02), 'galvanized')
        p.rod((w / 2 + 0.06, 0.1, 0.02), (w / 2 + 0.06, -h + 0.1, 0.02), 0.012, 'galvanized', 6)


@part('gantry_leg', height=SIZE['gantry']['height'] * MM)
def gantry_leg(p, near):
    h = SIZE['gantry']['height'] * MM
    p.rod((0, -0.25, 0), (0, h + 0.55, 0), 0.16, 'pole_grey', 18 if near else 6)
    if near:
        p.lathe([(0.16, 0.03), (0, 0.05)], (0, h + 0.52, 0), (0, 1, 0), 'pole_grey', 18)
        p.box((0, 0.02, 0), (0.62, 0.05, 0.62), 'pole_grey', bevel=0.006)
        for x in (-0.23, 0.23):
            for z in (-0.23, 0.23):
                p.lathe([(0, 0.06), (0.025, 0.055), (0.025, 0)], (x, 0.045, z), (0, 1, 0), 'galvanized', 6)


@part('gantry_beam', length=SIZE['gantry']['bay'] * MM)
def gantry_beam(p, near):
    """One bay of a wide beam with a walk on it; runs from x = 0 to its length. y = 0 is the underside."""
    l, d, h = (SIZE['gantry'][k] * MM for k in ('bay', 'depth', 'beam'))
    for z in (-d / 2, d / 2):
        for y in (0.04, h):
            p.box((l / 2, y, z), (l, 0.08, 0.08), 'pole_grey', bevel=0.004 if near else 0)
        if near:
            p.rod((0, 0.05, z), (l / 2, h, z), 0.022, 'pole_grey', 6)
            p.rod((l / 2, h, z), (l, 0.05, z), 0.022, 'pole_grey', 6)
            p.rod((0, h, z), (0, h + 1.0, z), 0.018, 'galvanized', 6)
            for y in (0.5, 1.0):
                p.rod((0, h + y, z), (l, h + y, z), 0.016, 'galvanized', 6)
        else:
            p.box((l / 2, h / 2, z), (0.05, h, 0.03), 'pole_grey')
    p.box((l / 2, h + 0.05, 0), (l, 0.03, d), 'galvanized', shade=0.8)


# ---------------------------------------------------------------- pictures

WHITE, BLACK, YELLOW = (236, 236, 230, 255), (18, 18, 19, 255), (232, 160, 18, 255)


def column(d, w, h, string, size, fill, gap=1.08):
    n = len(string)
    for i, c in enumerate(string):
        if c in '一ー':
            area(d, w / 2 - size * 0.045, h / 2 + (i - (n - 1) / 2) * size * gap - size * 0.36, w / 2 + size * 0.045, h / 2 + (i - (n - 1) / 2) * size * gap + size * 0.36, fill)
        else:
            text(d, (w / 2, h / 2 + (i - (n - 1) / 2) * size * gap), c, 'bold', size, fill)


def paint(atlas, name):
    """Draws the picture called `name`; the names are the ones tools/build_signals.py uses."""
    kind, _, value = name.partition(':')
    if kind == 'name':
        n = len(value)
        atlas.draw(name, 48, 112, lambda d, w, h: column(d, w, h, value, min(38, 100 / max(n, 2)), WHITE), BLACK)
    else:
        raise KeyError(name)


def build():
    atlas = Atlas(1024)
    for name in DATA['made']['wanted']:
        paint(atlas, name)
    if not atlas.items:
        paint(atlas, 'name:出')
    atlas.pack()
    atlas.save(os.path.join(ROOT, 'public', 'parts', 'signals.webp'), 90)
    objects, facts = [], {}
    for name, (fn, known) in PARTS.items():
        pair = []
        for near in (True, False):
            p = Part(f'{name}_{"near" if near else "far"}')
            fn(p, near)
            pair.append(p.finish())
        n, f = (triangles([o]) for o in pair)
        if f > n / 8 + 0.5 and f > 60:
            print(f'{name}: {f} of {n} triangles far away')
        facts[name] = {**known, 'triangles': [n, f]}
        objects += pair
    fresh = json.load(open(FILE))                             # the tool may have run since
    fresh['made']['parts'] = facts
    fresh['made']['atlas'] = {'image': 'parts/signals.webp', 'size': list(atlas.sheet.size), 'pictures': {k: [round(v, 5) for v in r] for k, r in atlas.rects.items()}}
    save(fresh)
    return objects


def save(data):
    """The same layout as tools/build_signals.py: one entry to a line."""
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
