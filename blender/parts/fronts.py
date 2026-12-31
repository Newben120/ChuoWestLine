"""Everything that sits on the walls of the town: windows, doors, balconies, shop fronts, air conditioners.

Each part stands on a wall: x to the right seen from outside, y up from the floor of the storey, z out of the wall. The page puts
them up in full near the eye; blender/build_fronts.py takes a picture of each for the distance. Sizes are the common ones of
Japanese makers (estimates; checked against the photographs L1, L3, L4).
"""
import math

from lib.kit import Part

OPEN = 0.004                                                               # the room behind a pane, just off the wall
CURTAINS = ['curtain', 'curtain_warm', 'curtain_cool', 'curtain_green', 'room_dark']


def panel(p, x0, x1, y0, y1, z, mat, shade=None):
    p.sheet([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, shade=shade)


def folds(p, x0, x1, y0, y1, z, mat):
    """A curtain: strips that catch the light by turns."""
    n = max(2, round((x1 - x0) / 0.085))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        panel(p, a, b, y0, y1, z, mat, 0.62 + 0.38 * ((i * 7 + 3) % 5) / 4)


def frame(p, x0, x1, y0, y1, z0, z1, t, mat):
    zc, d = (z0 + z1) / 2, z1 - z0
    for x in (x0 + t / 2, x1 - t / 2):
        p.box((x, (y0 + y1) / 2, zc), (t, y1 - y0, d), mat)
    for y in (y0 + t / 2, y1 - t / 2):
        p.box(((x0 + x1) / 2, y, zc), (x1 - x0 - 2 * t, t, d), mat)


def sliding(p, x, y0, w, h, sash='sash_silver', look=0, panes=2, sill=True):
    """Sliding window of two or more leaves in a frame that stands out of the wall."""
    x0, x1, y1 = x - w / 2, x + w / 2, y0 + h
    frame(p, x0, x1, y0, y1, 0, 0.055, 0.035, sash)
    if sill:
        p.box((x, y0 - 0.012, 0.045), (w + 0.05, 0.024, 0.09), sash)
    l = (w - 0.07) / panes
    for i in range(panes):
        a, b = x0 + 0.035 + l * i, x0 + 0.035 + l * (i + 1)
        z = 0.030 if i % 2 else 0.012
        frame(p, a - (0.02 if i else 0), b + (0.02 if i < panes - 1 else 0), y0 + 0.035, y1 - 0.035, z, z + 0.018, 0.042, sash)
        panel(p, a, b, y0 + 0.05, y1 - 0.05, z + 0.009, 'glass')
    a, b, c, d = x0 + 0.035, x1 - 0.035, y0 + 0.035, y1 - 0.035
    if look == 0:                                                          # lace drawn, dark gap at one side
        folds(p, a, b - w * 0.16, c, d, OPEN, 'curtain')
        panel(p, b - w * 0.16, b, c, d, OPEN, 'room_dark')
    elif look == 1:                                                        # heavy curtains drawn aside, room dark
        panel(p, a, b, c, d, OPEN, 'room_dark')
        folds(p, a, a + w * 0.17, c, d, OPEN + 0.002, 'curtain_warm')
        folds(p, b - w * 0.17, b, c, d, OPEN + 0.002, 'curtain_warm')
    elif look == 2:
        folds(p, a, b, c, d, OPEN, 'curtain_cool')
    elif look == 3:                                                        # roller blind half down
        panel(p, a, b, c, d, OPEN, 'room_dark')
        panel(p, a, b, c + (d - c) * 0.45, d, OPEN + 0.002, 'curtain', 0.9)
    elif look == 4:                                                        # frosted
        panel(p, a, b, c, d, OPEN, 'curtain_cool', 1.15)
    else:
        folds(p, a, b, c, d, OPEN, 'curtain_green')


def fixed(p, x, y0, w, h, sash, look=0, bars=()):
    x0, x1, y1 = x - w / 2, x + w / 2, y0 + h
    frame(p, x0, x1, y0, y1, 0, 0.05, 0.035, sash)
    for b in bars:
        p.box((x0 + w * b, y0 + h / 2, 0.025), (0.035, h - 0.07, 0.04), sash)
    panel(p, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, 0.022, 'glass')
    panel(p, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, OPEN, ['room_dark', 'curtain_cool', 'curtain'][look], 1.0)


def grille(p, x, y0, w, h, mat='sash_silver', z=0.11, pitch=0.095):
    n = round(w / pitch)
    for i in range(n + 1):
        p.box((x - w / 2 + w * i / n, y0 + h / 2, z), (0.014, h, 0.022), mat)
    for y in (y0 + 0.05, y0 + h - 0.05):
        p.box((x, y, z - 0.012), (w + 0.04, 0.025, 0.012), mat)
        for s in (-1, 1):
            p.box((x + s * w / 2, y, z / 2), (0.025, 0.025, z), mat)


def cooler(p, x, y0, z=0.30, pipe=None):
    """Outdoor unit of an air conditioner."""
    p.box((x, y0 + 0.34, z), (0.78, 0.58, 0.28), 'appliance', bevel=0.012)
    p.lathe([(0.0, 0.0), (0.215, 0.0), (0.225, 0.012), (0.235, 0.0)], (x - 0.10, y0 + 0.34, z + 0.141), (0, 0, 1), 'appliance_dark', 18)
    for r in (0.07, 0.14, 0.205):
        p.lathe([(r - 0.004, 0.004), (r, 0.012), (r + 0.004, 0.004)], (x - 0.10, y0 + 0.34, z + 0.141), (0, 0, 1), 'appliance', 18)
    p.box((x + 0.29, y0 + 0.34, z + 0.143), (0.12, 0.42, 0.006), 'appliance', shade=0.86)
    for s in (-0.27, 0.27):
        p.box((x + s, y0 + 0.02, z), (0.05, 0.05, 0.34), 'appliance', shade=0.7)
    if pipe:
        p.tube([(x + 0.42, y0 + 0.22, z - 0.05), (x + 0.47, y0 + 0.24, 0.06), (x + 0.47, pipe - 0.1, 0.045), (x + 0.44, pipe, 0.02)], 0.032, 'pipe_beige', 6)


def hood(p, x, y, r=0.075):
    p.box((x, y, 0.045), (2 * r, 2 * r, 0.09), 'stainless', bevel=0.02)
    p.box((x, y - r * 0.6, 0.092), (2 * r - 0.03, r * 0.7, 0.004), 'appliance_dark')


def meter(p, x, y):
    p.box((x, y, 0.06), (0.17, 0.24, 0.12), 'appliance', bevel=0.015)
    p.box((x, y + 0.04, 0.122), (0.10, 0.08, 0.004), 'appliance_dark')


def rack(p, y, w, z=0.95, wash=True, y0=0.0):
    """Poles for the laundry, on arms that hang from the balcony above."""
    for s in (-1, 1):
        p.box((s * w * 0.36, y + 0.12, z - 0.35), (0.03, 0.28, 0.03), 'sash_silver')
    p.rod((-w * 0.46, y, z - 0.35), (w * 0.46, y, z - 0.35), 0.016, 'stainless', 6)
    if wash:
        for i, (m, q, h) in enumerate([('cloth_white', 0.42, 0.72), ('cloth_blue', 0.38, 0.55), ('cloth_white', 0.55, 0.62), ('cloth_pink', 0.36, 0.5)]):
            x = -w * 0.34 + i * w * 0.2
            p.box((x, y - h / 2 - 0.02, z - 0.35 + 0.012 * (i % 2)), (q, h, 0.012), m, shade=lambda v: 0.86 + 0.14 * math.sin(v.x * 26))


def door(p, x, w=0.86, h=2.05, mat='door_brown', y0=0.0, window=True, handle=1):
    frame(p, x - w / 2 - 0.045, x + w / 2 + 0.045, y0, y0 + h + 0.045, 0, 0.05, 0.045, 'sash_dark' if mat != 'door_steel' else 'door_steel')
    p.box((x, y0 + h / 2, 0.018), (w, h, 0.03), mat)
    if window:
        panel(p, x - 0.07, x + 0.07, y0 + 0.5, y0 + h - 0.25, 0.034, 'curtain_cool', 0.8)
        panel(p, x - 0.07, x + 0.07, y0 + 0.5, y0 + h - 0.25, 0.037, 'glass')
    p.box((x + handle * (w / 2 - 0.09), y0 + 1.0, 0.055), (0.03, 0.28, 0.03), 'stainless')


def slatted(p, x0, x1, y0, y1, z, mat, pitch=0.075):
    """Curtain of a roller shutter."""
    n = round((y1 - y0) / pitch)
    ring = lambda x: [(x, y0 + (y1 - y0) * i / n + (0.0 if k == 0 else (y1 - y0) / n * 0.86), z + (0.0 if k == 0 else 0.012)) for i in range(n) for k in (0, 1)]
    p.loft([ring(x0), ring(x1)], mat, lambda v: 0.9 + 0.12 * math.sin(v.y * 5 + v.x), caps=False, closed=False)


# ---- the parts: name, metres covered by its picture, joins its neighbours, maker

def win_silver(p): sliding(p, 0, 0.88, 1.65, 1.12, look=0)
def win_dark(p): sliding(p, 0, 0.88, 1.65, 1.12, 'sash_dark', look=1)
def win_white(p): sliding(p, 0, 0.98, 1.60, 1.02, 'sash_white', look=2)


def win_shutter(p):
    sliding(p, 0, 0.88, 1.65, 1.12, 'sash_dark', look=3)
    p.box((0, 2.12, 0.10), (1.78, 0.24, 0.20), 'sash_dark', bevel=0.015)
    for s in (-1, 1):
        p.box((s * 0.855, 1.44, 0.05), (0.05, 1.14, 0.09), 'sash_dark')


def win_amado(p):
    sliding(p, 0.2, 0.88, 1.65, 1.12, look=5)
    p.box((-1.06, 1.46, 0.075), (0.80, 1.24, 0.15), 'steel_beige', bevel=0.01, shade=lambda v: 0.86 + 0.1 * math.sin(v.x * 40))
    p.box((0.2, 2.06, 0.06), (1.74, 0.05, 0.13), 'sash_silver')


def win_slit(p):
    for s in (-0.42, 0.42):
        fixed(p, s, 0.86, 0.42, 1.18, 'sash_dark', 1)


def win_high(p): fixed(p, 0, 1.5, 1.5, 0.42, 'sash_dark', 1, (0.5,))


def win_bath(p):
    sliding(p, 0.1, 1.12, 0.76, 0.76, look=4)
    grille(p, 0.1, 1.08, 0.86, 0.84)
    hood(p, -0.62, 2.1)


def win_kitchen(p):
    sliding(p, 0, 1.12, 1.2, 0.72, look=4)
    grille(p, 0, 1.08, 1.3, 0.80)
    hood(p, 0.95, 2.05, 0.11)


def terrace(p):
    sliding(p, 0, 0.18, 1.72, 2.0, 'sash_dark', look=0, sill=False)
    p.box((0, 2.32, 0.08), (1.86, 0.24, 0.16), 'sash_dark', bevel=0.012)
    p.box((0, 0.10, 0.42), (1.9, 0.05, 0.80), 'door_brown')
    for s in (-0.8, 0.8):
        p.box((s, 0.03, 0.7), (0.07, 0.12, 0.07), 'door_brown', shade=0.7)


def terrace_old(p):
    sliding(p, 0, 0.25, 2.5, 1.9, look=1, panes=4, sill=False)
    p.box((0, 2.22, 0.45), (2.9, 0.04, 0.95), 'awning_green', shade=1.5)
    for s in (-1.35, 1.35):
        p.box((s, 2.10, 0.45), (0.04, 0.2, 0.9), 'sash_silver')


def balcony_house(p):
    """Balcony with a closed parapet in the colour of the house."""
    sliding(p, -0.1, 0.12, 1.72, 1.95, 'sash_dark', look=0, sill=False)
    p.box((0, -0.08, 0.50), (2.9, 0.18, 1.0), 'wall_tint')
    p.box((0, 0.52, 0.94), (2.9, 1.04, 0.12), 'wall_tint')
    for s in (-1, 1):
        p.box((s * 1.39, 0.52, 0.44), (0.12, 1.04, 0.88), 'wall_tint')
    p.box((0, 1.07, 0.94), (2.96, 0.05, 0.17), 'sash_dark')
    for s in (-1, 1):
        p.box((s * 1.39, 1.07, 0.43), (0.17, 0.05, 0.87), 'sash_dark')
    p.tube([(-1.3, 1.27, 0.94), (1.3, 1.27, 0.94)], 0.02, 'sash_dark', 6)
    for x in (-1.2, 0, 1.2):
        p.box((x, 1.17, 0.94), (0.03, 0.18, 0.03), 'sash_dark')
    rack(p, 1.72, 2.4, 1.0, True)


def balcony_rail(p):
    """Balcony with a railing of bars, on houses of the 1970s and 80s."""
    sliding(p, 0, 0.12, 1.72, 1.85, look=2, sill=False)
    p.box((0, -0.05, 0.45), (2.7, 0.10, 0.9), 'sash_silver')
    for y in (0.12, 1.08):
        p.box((0, y, 0.88), (2.7, 0.05, 0.05), 'sash_silver')
        for s in (-1, 1):
            p.box((s * 1.32, y, 0.44), (0.05, 0.05, 0.86), 'sash_silver')
    for i in range(23):
        p.box((-1.3 + 2.6 * i / 22, 0.6, 0.88), (0.018, 0.94, 0.018), 'sash_silver')
    for s in (-1, 1):
        for i in range(7):
            p.box((s * 1.32, 0.6, 0.08 + 0.12 * i), (0.018, 0.94, 0.018), 'sash_silver')
    rack(p, 1.72, 2.4, 1.0, True)


def door_house(p):
    door(p, 0, 0.92, 2.12, 'door_brown', 0.18)
    p.box((0, -0.21, 0.45), (1.5, 0.78, 0.95), 'coping', bevel=0.01)
    p.box((0, -0.40, 1.08), (1.5, 0.62, 0.34), 'coping', bevel=0.01)
    p.box((0, 2.62, 0.45), (1.7, 0.10, 0.95), 'sash_dark', bevel=0.01)
    p.box((0.68, 1.55, 0.03), (0.10, 0.17, 0.04), 'appliance')
    p.box((0.68, 2.05, 0.06), (0.09, 0.2, 0.1), 'curtain')


def door_slide(p):
    """Sliding front door of older houses."""
    frame(p, -0.90, 0.90, 0.15, 2.25, 0, 0.06, 0.05, 'sash_dark')
    for s in (-1, 1):
        x = s * 0.43
        panel(p, x - 0.41, x + 0.41, 0.2, 2.2, 0.012, 'curtain_warm', 0.8)
        panel(p, x - 0.41, x + 0.41, 0.2, 2.2, 0.03, 'glass')
        for i in range(8):
            p.box((x - 0.41 + 0.82 * i / 7, 1.2, 0.036), (0.02, 2.0, 0.015), 'sash_dark')
        p.box((x, 0.5, 0.036), (0.82, 0.03, 0.016), 'sash_dark')
    p.box((0, -0.24, 0.45), (2.1, 0.78, 0.9), 'coping')
    p.box((0, 2.52, 0.45), (2.3, 0.07, 0.95), 'tile_grey', shade=1.0)
    p.box((1.1, 1.6, 0.03), (0.12, 0.2, 0.05), 'appliance')


def garage(p):
    frame(p, -1.35, 1.35, 0, 2.45, 0, 0.08, 0.08, 'sash_silver')
    slatted(p, -1.27, 1.27, 0.02, 2.36, 0.02, 'steel_beige')
    p.box((0, 2.56, 0.13), (2.7, 0.24, 0.26), 'steel_beige', bevel=0.01)


def shop_glass(p):
    """Glass front with a sign board above; the boards get their colour from the page."""
    frame(p, -1.5, 1.5, 0.0, 2.35, 0, 0.07, 0.05, 'sash_silver')
    p.box((0, 0.16, 0.03), (2.9, 0.3, 0.05), 'sash_silver', shade=0.8)
    for x in (-0.5, 0.5):
        p.box((x, 1.2, 0.035), (0.05, 2.3, 0.06), 'sash_silver')
    panel(p, -1.46, 1.46, 0.3, 2.3, 0.03, 'glass')
    panel(p, -1.46, 1.46, 0.0, 2.32, OPEN, 'curtain_warm', 0.4)
    p.box((-0.95, 1.0, 0.012), (0.7, 0.9, 0.012), 'cloth_white', shade=0.75)
    p.box((0.98, 1.35, 0.012), (0.5, 0.7, 0.012), 'awning_red', shade=1.3)
    p.box((0, 2.68, 0.12), (3.0, 0.62, 0.24), 'wall_tint', bevel=0.01)


def awning(p, mat):
    shop_glass(p)
    n = 12
    for i in range(n):
        x0, x1 = -1.45 + 2.9 * i / n, -1.45 + 2.9 * (i + 1) / n
        m = mat if i % 2 == 0 else 'cloth_white'
        p.sheet([(x0, 1.98, 1.0), (x1, 1.98, 1.0), (x1, 2.42, 0.08), (x0, 2.42, 0.08)], m, both=True)
        p.sheet([(x0, 1.80, 1.0), (x1, 1.80, 1.0), (x1, 1.98, 1.0), (x0, 1.98, 1.0)], m, both=True)


def shop_red(p): awning(p, 'awning_red')
def shop_green(p): awning(p, 'awning_green')


def shop_shutter(p):
    slatted(p, -1.46, 1.46, 0.0, 2.35, 0.03, 'gas_grey', 0.085)
    frame(p, -1.5, 1.5, 0.0, 2.4, 0, 0.08, 0.05, 'sash_silver')
    p.box((0, 2.68, 0.12), (3.0, 0.62, 0.24), 'wall_tint', bevel=0.01)


def flat_wash(p):
    """Window onto the balcony of a block of flats; slab and parapet come from the page."""
    sliding(p, -0.12, 0.12, 1.75, 1.92, look=0, sill=False)
    cooler(p, 1.08, 0.0, 0.3, 2.2)
    rack(p, 1.78, 2.6, 1.05, True)


def flat_plain(p):
    sliding(p, 0.1, 0.12, 1.75, 1.92, look=1, sill=False)
    cooler(p, -1.08, 0.0, 0.3, 2.2)
    rack(p, 1.78, 2.6, 1.05, False)


def flat_wide(p):
    sliding(p, 0, 0.12, 2.55, 1.95, 'sash_dark', look=2, panes=3, sill=False)
    rack(p, 1.78, 2.6, 1.05, False)


def flat_door(p):
    """Side of the open corridor: steel door, window of the kitchen, meters."""
    door(p, 0.85, 0.82, 2.0, 'door_steel', 0.02, False, -1)
    sliding(p, -0.55, 1.05, 1.15, 0.82, look=4)
    grille(p, -0.55, 1.0, 1.25, 0.92, pitch=0.11)
    p.box((1.42, 1.0, 0.03), (0.12, 2.0, 0.06), 'pipe_beige')
    meter(p, -1.33, 1.6)


def flat_side(p): sliding(p, 0, 0.95, 0.85, 1.1, look=2)


def office_window(p): sliding(p, 0, 0.85, 1.85, 1.45, look=3)


def office_ribbon(p):
    frame(p, -1.5, 1.5, 0.9, 2.45, 0, 0.05, 0.035, 'sash_silver')
    for x in (-0.75, 0.0, 0.75):
        p.box((x, 1.67, 0.03), (0.04, 1.5, 0.05), 'sash_silver')
    panel(p, -1.5, 1.5, 0.92, 2.42, 0.02, 'glass')
    panel(p, -1.5, 1.5, 0.92, 2.42, OPEN, 'room_dark')
    for x0, x1, y in ((-1.46, -0.78, 1.4), (-0.72, -0.03, 1.9), (0.03, 0.72, 1.2), (0.78, 1.46, 1.65)):
        panel(p, x0, x1, y, 2.42, OPEN + 0.003, 'curtain', 0.8)


def office_door(p):
    frame(p, -1.4, 1.4, 0, 2.5, 0, 0.07, 0.05, 'sash_silver')
    for x in (-0.72, 0, 0.72):
        p.box((x, 1.2, 0.035), (0.05, 2.4, 0.05), 'sash_silver')
    panel(p, -1.36, 1.36, 0.02, 2.45, 0.02, 'glass')
    panel(p, -1.36, 1.36, 0.02, 2.45, OPEN, 'room_dark', 1.3)
    p.box((0, 2.68, 0.7), (3.2, 0.16, 1.4), 'aluminium', bevel=0.01)


def factory_window(p):
    frame(p, -1.4, 1.4, 1.2, 2.5, 0, 0.06, 0.05, 'sash_silver')
    for x in (-0.7, 0, 0.7):
        p.box((x, 1.85, 0.03), (0.04, 1.2, 0.05), 'sash_silver')
    p.box((0, 1.85, 0.03), (2.7, 0.04, 0.05), 'sash_silver')
    panel(p, -1.35, 1.35, 1.25, 2.45, 0.02, 'glass')
    panel(p, -1.35, 1.35, 1.25, 2.45, OPEN, 'curtain_cool', 0.8)


def factory_gate(p):
    """Big shutter: its picture covers five metres."""
    frame(p, -2.0, 2.0, 0, 4.0, 0, 0.12, 0.1, 'galvanized')
    slatted(p, -1.9, 1.9, 0.02, 3.9, 0.03, 'gas_grey', 0.1)
    p.box((0, 4.16, 0.2), (4.1, 0.34, 0.4), 'gas_grey', bevel=0.01)
    door(p, 2.3, 0.7, 1.95, 'door_steel', 0.02, False, -1)


def school_window(p):
    sliding(p, 0, 0.80, 2.85, 1.35, look=1, panes=4)
    frame(p, -1.43, 1.43, 2.16, 2.62, 0, 0.055, 0.035, 'sash_silver')
    panel(p, -1.4, 1.4, 2.18, 2.6, 0.02, 'glass')
    panel(p, -1.4, 1.4, 2.18, 2.6, OPEN, 'room_dark')


def wall_cooler(p):
    cooler(p, 0, 0.05, 0.32, 2.25)
    meter(p, -0.85, 1.65)
    p.rod((-0.85, 1.77, 0.05), (-0.85, 2.95, 0.05), 0.02, 'pipe_beige', 6)
    hood(p, 0.9, 2.15)


def wall_gas(p):
    """Water heater, gas meter and pipes at the back of a house."""
    p.box((0.2, 1.45, 0.11), (0.46, 0.62, 0.22), 'appliance', bevel=0.012)
    p.box((0.2, 1.32, 0.222), (0.2, 0.12, 0.006), 'appliance_dark')
    for i, x in enumerate((0.05, 0.13, 0.21, 0.29)):
        p.rod((x, 0.05, 0.07), (x, 1.14, 0.07), 0.013, 'pipe_beige', 5)
    p.box((-0.55, 0.55, 0.12), (0.26, 0.34, 0.18), 'gas_grey', bevel=0.02)
    p.rod((-0.62, 0.0, 0.1), (-0.62, 0.4, 0.1), 0.018, 'gas_grey', 6)
    hood(p, 0.95, 2.2)


FRONTS = [
    ('win_silver', 3, 0, win_silver), ('win_dark', 3, 0, win_dark), ('win_white', 3, 0, win_white), ('win_shutter', 3, 0, win_shutter), ('win_amado', 3, 0, win_amado),
    ('win_slit', 3, 0, win_slit), ('win_high', 3, 0, win_high), ('win_bath', 3, 0, win_bath), ('win_kitchen', 3, 0, win_kitchen),
    ('terrace', 3, 0, terrace), ('terrace_old', 3, 0, terrace_old), ('balcony_house', 3.1, 0, balcony_house), ('balcony_rail', 3.1, 0, balcony_rail),
    ('door_house', 3, 0, door_house), ('door_slide', 3, 0, door_slide), ('garage', 3, 0, garage),
    ('shop_glass', 3, 1, shop_glass), ('shop_red', 3, 1, shop_red), ('shop_green', 3, 1, shop_green), ('shop_shutter', 3, 1, shop_shutter),
    ('flat_wash', 3, 0, flat_wash), ('flat_plain', 3, 0, flat_plain), ('flat_wide', 3, 0, flat_wide), ('flat_door', 3, 0, flat_door), ('flat_side', 3, 0, flat_side),
    ('office_window', 3, 0, office_window), ('office_ribbon', 3, 1, office_ribbon), ('office_door', 3.2, 0, office_door),
    ('factory_window', 3, 0, factory_window), ('factory_gate', 5.2, 0, factory_gate), ('school_window', 3, 1, school_window),
    ('wall_cooler', 3, 0, wall_cooler), ('wall_gas', 3, 0, wall_gas),
]


# ---- what else stands on and round the houses; x right, y up, z out of the wall. Lengths of one metre are stretched by the page.

def bit_gutter(p):
    n = 7
    ring = lambda x: [(x, -0.05 * math.sin(math.pi * k / (n - 1)) - 0.0, 0.055 - 0.055 * math.cos(math.pi * k / (n - 1))) for k in range(n)]
    p.loft([ring(-0.5), ring(0.5)], 'gutter', caps=False, closed=False)
    p.loft([[(x, y, z) for x, y, z in reversed(ring(-0.5))], [(x, y, z) for x, y, z in reversed(ring(0.5))]], 'gutter', 0.7, caps=False, closed=False)


def bit_pipe(p):
    p.rod((0, 0, 0.07), (0, 1, 0.07), 0.032, 'gutter', 8)


def bit_ridge(p):
    """Cap of a ridge, one metre along x."""
    a = [(-0.13, -0.045), (-0.10, 0.03), (-0.04, 0.075), (0.04, 0.075), (0.10, 0.03), (0.13, -0.045)]
    p.loft([[(x, y, z) for z, y in a] for x in (-0.5, 0.5)], 'wall_tint', closed=False)


def bit_antenna(p):
    """Aerial of the terrestrial programmes on a mast with stays, and a dish on every other one."""
    p.rod((0, -0.2, 0), (0, 2.6, 0), 0.016, 'galvanized', 6)
    for a in (0.6, 2.7, 4.8):
        p.rod((0, 1.7, 0), (1.1 * math.cos(a), -0.35, 1.1 * math.sin(a)), 0.003, 'galvanized', 3)
    p.rod((-0.55, 2.45, 0), (0.75, 2.45, 0), 0.010, 'galvanized', 5)
    for i in range(13):
        x, l = -0.45 + i * 0.095, 0.30 - 0.008 * i
        p.rod((x, 2.45, -l / 2), (x, 2.45, l / 2), 0.005, 'galvanized', 4)
    p.box((-0.52, 2.45, 0), (0.02, 0.42, 0.26), 'galvanized')


def bit_dish(p):
    p.lathe([(0.02, 0.0), (0.12, 0.018), (0.20, 0.055), (0.235, 0.085), (0.237, 0.080), (0.20, 0.048), (0.02, -0.008)], (0, 0, 0.12), (0.35, 0.55, 0.76), 'appliance', 18)
    p.rod((0, -0.05, 0.12), (0.12, 0.10, 0.38), 0.008, 'galvanized', 5)
    p.box((0.13, 0.12, 0.40), (0.05, 0.05, 0.09), 'appliance')
    p.rod((0, 0, 0), (0, 0, 0.13), 0.017, 'galvanized', 6)


def bit_solar(p):
    """Panel of a solar roof, 0.99 by 1.65 m, lying in the xz plane."""
    p.box((0, 0.06, 0), (0.98, 0.035, 1.64), 'sash_dark')
    p.sheet([(-0.47, 0.079, 0.80), (0.47, 0.079, 0.80), (0.47, 0.079, -0.80), (-0.47, 0.079, -0.80)], 'solar')
    for i in range(1, 6):
        p.box((-0.47 + 0.94 * i / 6, 0.080, 0), (0.006, 0.003, 1.6), 'sash_silver', shade=0.6)


def bit_tank(p):
    """Water tank of panels on a block of flats."""
    for x in (-0.9, 0.9):
        p.box((x, 0.3, 0), (0.15, 0.6, 2.0), 'galvanized')
    for i in range(2):
        for j in range(2):
            for k in range(2):
                p.box((-0.5 + i, 1.1 + j, -0.5 + k), (0.985, 0.985, 0.985), 'curtain', bevel=0.04)
    p.lathe([(0, 0.12), (0.3, 0.10), (0.32, 0)], (0.4, 2.59, 0.4), (0, 1, 0), 'curtain', 12)
    for s in (-0.2, 0.2):
        p.rod((s, 0, 1.12), (s, 2.8, 1.12), 0.015, 'galvanized', 5)
    for i in range(9):
        p.rod((-0.2, 0.3 + i * 0.3, 1.12), (0.2, 0.3 + i * 0.3, 1.12), 0.010, 'galvanized', 4)


def bit_unit(p):
    """Large outdoor unit on the roof of an office."""
    p.box((0, 0.95, 0), (1.25, 1.65, 0.78), 'appliance', bevel=0.02)
    for s in (-0.31, 0.31):
        p.lathe([(0.0, 0.0), (0.24, 0.0), (0.27, 0.05), (0.29, 0.0)], (s, 1.78, 0), (0, 1, 0), 'appliance_dark', 16)
    p.box((0, 0.85, 0.392), (1.1, 1.1, 0.006), 'appliance_dark', shade=2.2)
    p.box((0, 0.06, 0), (1.3, 0.12, 0.5), 'coping')


def bit_stair(p):
    """Steel stairs outside a two storey block: one flight of 2.75 m along x, landing at the top, against the wall."""
    n = 14
    for i in range(n):
        x, y = -1.75 + 3.0 * i / n, 2.75 * (i + 1) / n
        p.box((x, y - 0.02, 0.62), (0.27, 0.035, 1.0), 'steel_beige', shade=0.8)
    for z in (0.10, 1.14):
        p.loft([[(-1.95, 0.0, z - 0.02), (-1.95, 0.26, z - 0.02), (-1.95, 0.26, z + 0.02), (-1.95, 0.0, z + 0.02)], [(1.25, 2.52, z - 0.02), (1.25, 2.78, z - 0.02), (1.25, 2.78, z + 0.02), (1.25, 2.52, z + 0.02)]], 'steel_beige')
    p.box((1.85, 2.70, 0.62), (1.2, 0.08, 1.08), 'steel_beige', shade=0.85)
    p.rod((2.35, 0, 1.1), (2.35, 2.7, 1.1), 0.045, 'steel_beige', 8)
    p.rod((-1.9, 1.05, 1.14), (1.25, 3.80, 1.14), 0.02, 'steel_beige', 6)
    p.rod((1.25, 3.80, 1.14), (2.42, 3.80, 1.14), 0.02, 'steel_beige', 6)
    p.rod((2.42, 3.80, 1.14), (2.42, 3.80, 0.1), 0.02, 'steel_beige', 6)
    for i in range(20):
        x = -1.85 + 3.1 * i / 19
        p.rod((x, 0.1 + 2.7 * i / 19, 1.14), (x, 1.08 + 2.72 * i / 19, 1.14), 0.008, 'steel_beige', 4)
    for i in range(8):
        p.rod((1.35 + 1.05 * i / 7, 2.74, 1.14), (1.35 + 1.05 * i / 7, 3.80, 1.14), 0.008, 'steel_beige', 4)


def bit_carport(p):
    """Roof for one car, 2.7 by 5 m: posts on the left, the drive runs along z."""
    for z in (-1.7, 1.7):
        p.box((-1.3, 1.15, z), (0.09, 2.3, 0.12), 'sash_silver')
    n = 8
    ring = lambda z: [(-1.4 + 2.75 * i / n, 2.28 + 0.34 * math.sin(math.pi * 0.62 * i / n), z) for i in range(n + 1)]
    p.loft([ring(-2.5), ring(2.5)], 'glass', caps=False, closed=False)
    for z in (-2.5, -1.25, 0, 1.25, 2.5):
        a = ring(z)
        p.tube(a, 0.022, 'sash_silver', 5)
    for i in (0, n):
        x, y, _ = ring(0)[i]
        p.box((x, y, 0), (0.06, 0.08, 5.04), 'sash_silver')


def bit_gas(p):
    """Two cylinders of propane against the wall."""
    for s in (-0.22, 0.22):
        p.lathe([(0, 0), (0.17, 0.01), (0.18, 0.06), (0.18, 1.02), (0.13, 1.14), (0.05, 1.17), (0.05, 1.26), (0, 1.27)], (s, 0, 0.26), (0, 1, 0), 'gas_grey', 14)
    p.box((0, 1.5, 0.05), (0.3, 0.22, 0.1), 'gas_grey')


def bit_planter(p):
    for i in range(3):
        x = -0.45 + 0.45 * i
        p.lathe([(0, 0), (0.12, 0), (0.16, 0.24), (0.17, 0.24), (0.14, 0.2), (0, 0.2)], (x, 0, 0.28), (0, 1, 0), ['door_brown', 'cloth_white', 'paving_red'][i], 12)
        for k in range(9):
            a, r = k * 2.4 + i, 0.10 + 0.03 * (k % 3)
            p.sheet([(x, 0.18, 0.28), (x + 0.05 * math.cos(a), 0.3, 0.28 + 0.05 * math.sin(a)), (x + r * 1.6 * math.cos(a), 0.44 + 0.04 * (k % 4), 0.28 + r * 1.6 * math.sin(a)), (x + r * math.cos(a + 0.5), 0.36, 0.28 + r * math.sin(a + 0.5))], 'leaf' if k % 2 else 'weed', both=True)


BITS = [bit_gutter, bit_pipe, bit_ridge, bit_antenna, bit_dish, bit_solar, bit_tank, bit_unit, bit_stair, bit_carport, bit_gas, bit_planter]


def build():
    out = []
    for name, _, _, make in FRONTS:
        p = Part(name)
        make(p)
        out.append(p.finish())
    for make in BITS:
        p = Part(make.__name__)
        make(p)
        out.append(p.finish())
    return out
