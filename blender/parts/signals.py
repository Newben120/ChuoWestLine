"""Signals, stopping marks, signs and beacons. Sizes come from data/signals.json (given.sizes, millimetres).

A part looks at the train with the side toward -z; the train runs toward +z, x is its left. y = 0 is the foot of a post (the
formation, 0.82 m under rail level), the fixing of whatever hangs, or the axis of the post at the middle of a head.
Lamps are not part of the meshes: build() writes their places, the corners of all lettered boards and the pictures of the
boards (public/parts/signals.webp) back into data/signals.json under "made".
"""
import json
import math
import os

from lib.atlas import SCALE, Atlas, box as area, font, text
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


# ---------------------------------------------------------------- repeaters, flashing lamp

R = {k: v * MM for k, v in SIZE['repeater'].items() if isinstance(v, (int, float))}


def repeater_lamps():
    """Middle, and three pairs: upright (V), slanting (D), level (H)."""
    r, z, l = R['ring'], -0.128, R['lens'] / 2
    q = r * math.sqrt(0.5)
    return [['C', 0, 0, z, l], ['V', 0, r, z, l], ['V', 0, -r, z, l], ['H', r, 0, z, l], ['H', -r, 0, z, l], ['D', round(-q, 4), round(q, 4), z, l], ['D', round(q, 4), round(-q, 4), z, l]]


@part('repeater_head', lamps=repeater_lamps(), size=[R['diameter'], R['diameter']])
def repeater_head(p, near):
    r = R['diameter'] / 2
    n = 40 if near else 10
    disc = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    p.prism(disc, -0.10, -0.094, 'paint_black', 1.3)
    if not near:
        return
    p.lathe([(r - 0.02, 0.012), (r + 0.004, 0.012), (r + 0.004, -0.012), (r - 0.02, -0.012)], (0, 0, -0.10), FRONT, 'paint_black', 40)
    for _, x, y, z, l in repeater_lamps():
        p.lathe([(0, 0.002), (l * 0.7, 0), (l, -0.006), (l + 0.012, -0.006), (l + 0.012, -0.028)], (x, y, z + 0.004), FRONT, 'lens_dark', 18)
        hood(p, x, y, -0.10, l + 0.02, R['hoodLength'], 10)
    p.lathe([(0, 0.13), (0.20, 0.12), (0.24, 0.0)], (0, 0, -0.092), (0, 0, 1), 'paint_grey', 18)
    for y in (-0.16, 0.16):
        clamp(p, y, 0.09, near)
        p.box((0, y, -0.02), (0.08, 0.05, 0.14), 'galvanized')


@part('repeater_post', height=5.3)
def repeater_post(p, near):
    p.rod((0, -0.25, 0), (0, 5.25, 0), 0.082, 'steel_white', 18 if near else 6)
    if near:
        p.lathe([(0, 0.16), (0.03, 0.10), (0.086, 0.0)], (0, 5.25, 0), (0, 1, 0), 'steel_white', 18)
        p.box((0, 0.02, 0), (0.36, 0.04, 0.36), 'galvanized', bevel=0.005)


FLASH = [[round(0.165 * math.sin(2 * math.pi * i / 5), 4), round(0.165 * math.cos(2 * math.pi * i / 5), 4)] for i in range(5)]


@part('flasher', lamps=[['F', x, y, -0.075, 0.034] for x, y in FLASH])
def flasher(p, near):
    """特殊信号発光機: five sided black board, a white square in the middle, five red lamps that run round when something is in the way."""
    r = 0.29
    p.prism([(r * math.sin(2 * math.pi * i / 5), r * math.cos(2 * math.pi * i / 5)) for i in range(4, -1, -1)], -0.03, -0.024, 'paint_black', 1.2)
    p.box((0, 0, -0.034), (0.13, 0.13, 0.008), 'paint_white')
    if near:
        for x, y in FLASH:
            p.lathe([(0, 0.044), (0.024, 0.036), (0.034, 0.012), (0.034, 0)], (x, y, -0.03), FRONT, 'lamp_red', 12)
        p.box((0, 0, 0.0), (0.16, 0.20, 0.05), 'paint_grey', bevel=0.006)
    p.box((0, 0, 0.045), (0.05, 0.5, 0.03), 'galvanized')


@part('arm', length=1.0)
def arm(p, near):
    """Level arm of one metre from a post toward +x; stretched by the page."""
    p.rod((0, 0, 0.02), (1, 0, 0.02), 0.024, 'galvanized', 10 if near else 4)


# ---------------------------------------------------------------- stopping marks

S = {k: v * MM for k, v in SIZE['stop'].items() if isinstance(v, (int, float))}
D = S['diagonal']


def diamond(p, y, near, z=0.0):
    d = D / 2
    p.prism([(0, y - d), (d, y), (0, y + d), (-d, y)], z - 0.004, z + 0.004, 'paint_black')
    if near:
        p.box((0, y, z + 0.018), (0.05, D * 0.8, 0.024), 'galvanized')


@part('stop_pipe', height=2.75, reach=0.62)
def stop_pipe(p, near):
    """Pipe that stands on the platform at x = 0 and bends over toward the track (+x); the mark hangs 0.62 m out."""
    n = 14 if near else 5
    if near:
        arc = [(0.16 - 0.16 * math.cos(a), 2.59 + 0.16 * math.sin(a), 0) for a in (math.pi / 2 * i / 6 for i in range(7))]
        p.tube([(0, 0, 0)] + arc + [(0.80, 2.75, 0)], 0.030, 'pole_grey', n)
        p.lathe([(0, 0.02), (0.09, 0.016), (0.095, 0)], (0, 0, 0), (0, 1, 0), 'galvanized', 16)
        for x in (0.52, 0.72):
            p.box((x, 2.70, 0), (0.03, 0.13, 0.012), 'galvanized')
    else:
        p.rod((0, 0, 0), (0, 2.75, 0), 0.03, 'pole_grey', n)
        p.rod((0, 2.75, 0), (0.8, 2.75, 0), 0.03, 'pole_grey', n)


@part('stop_hanger', height=1.5)
def stop_hanger(p, near):
    """Rod from a roof; y = 0 is the middle of the mark."""
    p.rod((0, 0.1, 0.02), (0, 1.5, 0.02), 0.019, 'pole_grey', 10 if near else 4)
    if near:
        p.tube([(0.03, 0.05, 0.03), (0.035, 0.7, 0.03), (0.03, 1.5, 0.03)], 0.006, 'rubber', 5)


@part('stop_post', height=2.9)
def stop_post(p, near):
    """Post beside the track, for tracks without a platform on that side."""
    p.rod((0, -0.25, 0), (0, 3.6, 0), 0.038, 'pole_grey', 14 if near else 5)
    if near:
        p.lathe([(0, 0.02), (0.04, 0)], (0, 3.6, 0), (0, 1, 0), 'pole_grey', 14)
        for y in (3.18, 3.42):
            p.box((0, y, -0.03), (0.09, 0.03, 0.05), 'galvanized')


@part('stop_mark', size=[D, D])
def stop_mark(p, near):
    diamond(p, 0, near)


@part('stop_box', size=[D, D])
def stop_box(p, near):
    """The same with a lamp inside (春日井)."""
    d = D / 2
    p.prism([(0, -d), (d, 0), (0, d), (-d, 0)], -0.03, 0.05, 'paint_black')


# ---------------------------------------------------------------- signs beside the track

@part('sign_post', height=2.6)
def sign_post(p, near):
    p.rod((0, -0.25, 0), (0, 2.6, 0), 0.030, 'pole_grey', 12 if near else 4)
    if near:
        p.lathe([(0, 0.015), (0.031, 0)], (0, 2.6, 0), (0, 1, 0), 'pole_grey', 12)


@part('sign_post_white', height=3.6)
def sign_post_white(p, near):
    p.rod((0, -0.25, 0), (0, 3.6, 0), 0.038, 'steel_white', 12 if near else 4)
    if near:
        p.lathe([(0, 0.015), (0.039, 0)], (0, 3.6, 0), (0, 1, 0), 'steel_white', 12)


def panel(name, w, h, back):
    @part(name, size=[w, h])
    def draw(p, near):
        p.box((0, 0, 0), (w, h, 0.004), back, shade=0.9)
        if near:
            for y in (-0.3, 0.3):
                p.box((0, y * h, 0.012), (w * 0.9, 0.035, 0.02), 'galvanized')
                p.box((0, y * h, 0.045), (0.09, 0.035, 0.05), 'galvanized')


panel('board_speed', 0.60, 0.50, 'steel_white')
panel('board_curve', 0.50, 0.95, 'paint_black')
panel('board_small', 0.30, 0.30, 'steel_white')
panel('board_square', 0.42, 0.42, 'steel_white')


@part('stake', height=1.52)
def stake(p, near):
    """曲線標: white square post with a pointed head, 0.7 m above the ballast."""
    p.box((0, 0.63, 0), (0.15, 1.42, 0.15), 'plate_white', bevel=0.006 if near else 0)
    p.box((0, 1.375, 0), (0.15, 0.07, 0.15), 'plate_white', taper=(0.05, 0.05))


@part('stake_low', height=0.95)
def stake_low(p, near):
    """車両接触限界標: white head, grey foot."""
    p.box((0, 0.33, 0), (0.12, 0.70, 0.12), 'concrete', bevel=0.005 if near else 0)
    p.box((0, 0.77, 0), (0.122, 0.20, 0.122), 'plate_white', bevel=0.004 if near else 0)
    p.box((0, 0.90, 0), (0.122, 0.06, 0.122), 'plate_white', taper=(0.05, 0.05))


@part('grade_post', height=1.15)
def grade_post(p, near):
    """勾配標: the arms (grade_arm) stand out along the track."""
    p.box((0, 0.44, 0), (0.12, 1.42, 0.12), 'plate_white', bevel=0.005 if near else 0)
    p.box((0, 0.06, 0), (0.124, 0.30, 0.124), 'paint_black')


@part('grade_arm', size=[0.60, 0.14])
def grade_arm(p, near):
    """Reaches from the post toward +x (the page turns it along the track)."""
    p.box((0.30, 0, 0), (0.60, 0.14, 0.03), 'plate_white', bevel=0.003 if near else 0)


@part('km_post', height=1.2)
def km_post(p, near):
    p.box((0, 0.50, 0), (0.16, 1.5, 0.10), 'plate_white', bevel=0.005 if near else 0)
    p.box((0, 1.275, 0), (0.16, 0.05, 0.10), 'plate_white', taper=(0.2, 0.05))


@part('km_half', height=0.9)
def km_half(p, near):
    p.box((0, 0.35, 0), (0.13, 1.2, 0.08), 'plate_white', bevel=0.005 if near else 0)


@part('km_tenth', height=0.7)
def km_tenth(p, near):
    p.rod((0, -0.25, 0.012), (0, 1.05, 0.012), 0.018, 'galvanized', 8 if near else 4)
    p.box((0, 0.94, 0), (0.15, 0.20, 0.004), 'plate_white')


@part('beacon', size=[0.45, 0.34])
def beacon(p, near):
    """地上子: flat box between the rails on two sleepers. y = 0 is rail level."""
    p.box((0, -0.105, 0), (0.45, 0.075, 0.34), 'plate_white', bevel=0.012 if near else 0, shade=0.92)
    if near:
        p.box((0, -0.155, 0), (0.50, 0.04, 0.30), 'paint_grey')
        for x in (-0.19, 0.19):
            for z in (-0.13, 0.13):
                p.lathe([(0, 0.010), (0.014, 0.008), (0.014, 0)], (x, -0.068, z), (0, 1, 0), 'galvanized', 8)
        p.tube([(0.22, -0.13, 0.05), (0.34, -0.15, 0.10), (0.50, -0.20, 0.16), (0.86, -0.21, 0.18)], 0.011, 'rubber', 6)


@part('phone_box', height=1.55)
def phone_box(p, near):
    """沿線電話機: green box on a post, a yellow band with the picture of a receiver."""
    p.rod((0, -0.25, 0.06), (0, 1.5, 0.06), 0.030, 'galvanized', 10 if near else 4)
    p.box((0, 1.72, 0), (0.34, 0.46, 0.20), 'mesh_green', bevel=0.012 if near else 0)
    p.box((0, 1.965, -0.02), (0.38, 0.03, 0.27), 'mesh_green')


@part('alarm_lamp', height=2.5, lamps=[['A', 0.0, 2.42, -0.075, 0.045]])
def alarm_lamp(p, near):
    """非常通報灯 at the end of a platform."""
    p.rod((0, -0.1, 0.03), (0, 2.5, 0.03), 0.026, 'pole_grey', 10 if near else 4)
    p.box((0, 2.30, 0), (0.17, 0.42, 0.10), 'paint_black', bevel=0.006 if near else 0)
    if near:
        p.lathe([(0, 0.03), (0.035, 0.02), (0.045, 0)], (0, 2.42, -0.05), FRONT, 'lamp_red', 14)
    p.box((0, 1.72, -0.005), (0.16, 0.62, 0.004), 'steel_white')


# ---------------------------------------------------------------- pictures

WHITE, BLACK, YELLOW = (236, 236, 230, 255), (18, 18, 19, 255), (240, 158, 14, 255)
CLEAR = (0, 0, 0, 0)


def fit(d, xy, string, kind, size, fill, width):
    """One line, narrowed until it fits."""
    while size > 6 and d.textlength(string, font=font(kind, size * SCALE)) > width * SCALE:
        size -= 1
    text(d, xy, string, kind, size, fill)


def column(d, w, h, string, size, fill, gap=1.08):
    n = len(string)
    h -= size * 0.14                                              # the middle of a letter lies below the middle of its line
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
        atlas.draw(name, 48, 112, lambda d, w, h: column(d, w, h, value, min(38, 94 / max(n, 2)), WHITE), BLACK)
    elif kind == 'stop':
        def stop(d, w, h):
            k = SCALE
            for inset, fill in ((0, BLACK), (3.0, YELLOW)):
                d.polygon([(w / 2 * k, inset * k), ((w - inset) * k, h / 2 * k), (w / 2 * k, (h - inset) * k), (inset * k, h / 2 * k)], fill=fill)
            if value == '○':
                r = w * 0.17
                d.ellipse([(w / 2 - r) * k, (h / 2 - r) * k, (w / 2 + r) * k, (h / 2 + r) * k], outline=BLACK, width=round(w * 0.07 * k))
            else:
                text(d, (w / 2, h / 2), value, 'bold', h * (0.46 if len(value) == 1 else 0.38), BLACK, spacing=-0.04 if len(value) > 1 else 0)
        atlas.draw(name, 128, 128, stop, CLEAR)
    elif kind == 'speed':
        atlas.draw(name, 96, 80, lambda d, w, h: text(d, (w / 2, h / 2), value, 'bold', 62, BLACK), WHITE)
    elif kind == 'release':
        def release(d, w, h):
            d.polygon([(0, 0), (w * SCALE, 0), (0, h * SCALE)], fill=BLACK)
        atlas.draw(name, 96, 80, release, WHITE)
    elif kind == 'curve':                                         # 383系 / electric trains / others / radius
        rows = value.split('/')
        def curve(d, w, h):
            tall = [0.285, 0.285, 0.285, 0.145]
            y = 0
            for i, (row, part_) in enumerate(zip(rows, tall)):
                area(d, 1.5, h * y + 1.2, w - 1.5, h * (y + part_) - 1.2, YELLOW)
                text(d, (w / 2, h * (y + part_ / 2)), row, 'bold', h * part_ * (0.92 if i < 3 else 0.72), BLACK)
                y += part_
        atlas.draw(name, 88, 168, curve, BLACK)
    elif kind == 'down':                                          # black letters one below the other
        n = len(value)
        w, h = 30, max(44, 24 * n)
        atlas.draw(name, w, h, lambda d, w, h: column(d, w, h, value, min(24, h / n * 0.88), BLACK, 1.06), WHITE)
    elif kind == 'flat':                                          # a word on white, turned by the page
        atlas.draw(name, max(36, 20 * len(value) + 10), 30, lambda d, w, h: fit(d, (w / 2, h / 2), value, 'bold', 25, BLACK, w - 4), WHITE)
    elif kind == 'pole':
        atlas.draw(name, 40, 28, lambda d, w, h: fit(d, (w / 2, h / 2), value, 'bold', 22, BLACK, w - 4), (236, 150, 30, 255))
    elif kind == 'section':                                       # 電車線区分標: hourglass
        def glass(d, w, h):
            k = SCALE
            d.polygon([(0, 0), (w * k, 0), (w / 2 * k, h / 2 * k)], fill=BLACK)
            d.polygon([(0, h * k), (w * k, h * k), (w / 2 * k, h / 2 * k)], fill=BLACK)
        atlas.draw(name, 64, 64, glass, WHITE if value == 'white' else YELLOW)
    elif kind == 'phone':
        def phone(d, w, h):
            k = SCALE
            area(d, 0, h * 0.30, w, h * 0.68, (232, 190, 20, 255))
            d.arc([w * 0.22 * k, h * 0.36 * k, w * 0.78 * k, h * 0.80 * k], 200, 340, fill=BLACK, width=round(5 * k))
            for x in (0.25, 0.75):
                d.rounded_rectangle([(w * x - 6) * k, h * 0.46 * k, (w * x + 6) * k, h * 0.60 * k], 2 * k, fill=BLACK)
            text(d, (w / 2, h * 0.16), 'No.', 'bold', 13, WHITE)
            fit(d, (w / 2, h * 0.84), value, 'bold', 13, WHITE, w - 4)
        atlas.draw(name, 72, 96, phone, (52, 118, 92, 255))
    else:
        raise KeyError(name)


def build():
    atlas = Atlas(1024)
    for name in DATA['made']['wanted'] + [n for n in DATA['made'].get('wantedSigns', []) if n not in DATA['made']['wanted']]:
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
