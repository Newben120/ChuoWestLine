"""勝川高架 outside the station: rigid frames and girders of 2006-2011 with plain concrete walls, both tracks on one deck up to s 7950 and from s 8760,
apart between them, with the decks that were cast for the Johoku line and never used (notes/lineside.md 3.3; aerial photograph of 2020, photographs of 2015-04 and 2023-01)."""
import json
import os

from lib import kit
from lib.sets import Set
from sets._station_east import gable
from sets.lineside_kit import Land, report, smooth
from sets.viaduct_kit import WALL, bank_end, bare, deck, frames, girders, net, wall

LEVELS = (0, 1, 2)
SLIM = [q[0] for q in json.load(open(os.path.join(kit.ROOT, 'data', 'catenary.json')))['supports'] if q[1] == 'slim']

# roads and the river below: (from, to, depth of the girders)
WEST = [(7139.3, 7151, 1.5), (7250, 7274.5, 1.9), (7274.5, 7307, 2.1), (7307, 7322, 1.5), (7457, 7472, 1.5), (7624, 7639.5, 1.5), (7639.5, 7676, 2.2), (7681, 7696, 1.5), (7811, 7826, 1.5), (8000.6, 8012.4, 1.4), (8177, 8189, 1.4)]
EAST = [(8583.5, 8611.5, 1.6), (8737, 8750, 0.7), (8911, 8925, 0.5)]
APART = (7950.0, 8762.0)                                                # walls also on the inner sides


def blocks(a, b, spans, size=30.0, extra=()):
    """Lengths of rigid frame between the girders."""
    cuts = sorted([a, b, *(v for s in spans for v in s[:2]), *extra])
    out = []
    for u, v in zip(cuts, cuts[1:]):
        m = (u + v) / 2
        if v - u < 2.5 or any(p <= m <= q for p, q, _ in spans):
            continue
        n = max(1, round((v - u) / size))
        out += [(u + (v - u) * i / n, u + (v - u) * (i + 1) / n) for i in range(n)]
    return out


def viaduct(name, a, b, spans, high, inner):
    st = Set(name, a, b)
    land = Land(a - 40, b + 40, st.tracks)
    up = lambda s: -st.tracks['up'].nearest(*st.down.at(s)[0][::2])[1]
    flat = lambda v: lambda s: v
    dl, dr, ul, ur = flat(WALL), flat(-WALL), lambda s: up(s) + WALL, lambda s: up(s) - WALL
    poles = [s for s in SLIM if a < s < b]
    p, q = max(a, APART[0]), min(b, APART[1])
    wall(st, LEVELS, a, b, dl, 1, seed=1, poles=poles)
    wall(st, LEVELS, a, b, ur, -1, seed=2, poles=poles)
    wall(st, LEVELS, p, q, dr, -1, high=inner, seed=3)
    wall(st, LEVELS, p, q, ul, 1, high=inner, seed=4)
    for u, v in ((a, p), (q, b)):
        if v - u > 1:
            deck(st, LEVELS, u, v, dl, ur)
    deck(st, LEVELS, p, q, dl, dr)
    deck(st, LEVELS, p, q, ul, ur)

    def sides(u, v):
        """Decks that carry this length: [(left, right)]"""
        m = (u + v) / 2
        return [(dl, dr), (ul, ur)] if p + (50 if name == 'kachi_west' else 0) < m < q else [(dl, ur)]
    for u, v, deep in spans:
        for l, r in sides(u, v):
            girders(st, LEVELS, land, u, v, l, r, deep)
    for u, v in blocks(a, b, spans, extra=(p, q)):
        m = (u + v) / 2
        ground = land.at(m, 0)
        beam = min(-1.75, max(-2.35, ground + 1.5))
        for l, r in sides(u, v):
            rows = [lambda s, l=l: l(s) - 1.3, lambda s, r=r: r(s) + 1.3]
            if l(m) - r(m) > 12:
                rows[1:1] = [lambda s: -2.0, lambda s: up(s) + 2.0]
            frames(st, LEVELS, land, u, v, rows, beam=beam)
    return st, land, up


def west():
    a, b = 7139.0, 8236.0
    st, land, up = viaduct('kachi_west', a, b, WEST, 1.25, lambda s: smooth([(8222, 1.25), (8230, 0.5)], s))
    l, r = lambda s: -WALL - 0.2, lambda s: up(s) + WALL + 0.2
    bank_end(st, LEVELS, land, a + 0.1, 1, 15, -24)
    for level in LEVELS:                                                 # the slab between them before the decks part
        bare(st, (level,), land, 7950.5, 8000.6, l, r, up=-0.3, columns=False, seed=1)
        for u, v, seed in ((8010, 8041, 2), (8050, 8080, 3)):
            bare(st, (level,), land, u, v, l, r, seed=seed, kerbs=(0.2, 0.2))
        for u, v, seed in ((8130, 8161, 4), (8169.5, 8179.5, 5), (8188, 8197.5, 6), (8205, 8236, 7)):      # ledges for the platforms of a station
            bare(st, (level,), land, u, v, l, lambda s: -7.4, seed=seed, bay=8)
            if v < 8230:
                bare(st, (level,), land, u, v, lambda s: r(s) + 3.0, r, seed=seed + 10, bay=8)
        # shops between the decks, their pale folded roofs below the walls
        for u, v, o0, o1, eave in ((8205.4, 8227.0, -8.0, -17.4, -3.0), (8227.3, 8235.6, -3.6, -21.5, -2.2), (8236.4, 8243.4, -7.6, -18.5, -3.0)):
            gable(st, level, u, v, o1, o0, land.at((u + v) / 2, (o0 + o1) / 2) - 0.4, eave, eave + 0.28, 'panel_white', 'roof_sheet', along=True, over=0.25, pitch=0.33, rshade=1.15)
        if level < 2:
            for i in range(5):                                           # outdoor units of the air conditioning
                M = st.frame(8208.5 + 1.15 * i, -9.1, 0)
                p = st.part(level, 8210)
                p.box((0, -2.18, 0), (0.42, 1.5, 0.98), 'roof_white', shade=0.9, matrix=M)
                p.box((0.212, -2.05, 0), (0.01, 1.0, 0.8), 'room_dark', matrix=M)
                p.box((-0.212, -2.05, 0), (0.01, 1.0, 0.8), 'room_dark', matrix=M)
            P = lambda s, o: st.point(s, o, -0.2)
            for s in (8000.3, 8010.3, 8040.7, 8050.3, 8079.7):
                net(st, level, P(s, l(s)), P(s, r(s)), s)
            for u, v in ((8130, 8161), (8169.5, 8179.5), (8188, 8197.5), (8205, 8236)):
                net(st, level, P(u + 0.3, -7.2), P(v - 0.3, -7.2), (u + v) / 2)
                for s in (u + 0.3, v - 0.3):
                    net(st, level, P(s, l(s)), P(s, -7.2), s)
                    if v < 8230:
                        net(st, level, P(s, r(s)), P(s, r(s) + 2.8), s)
                if v < 8230:
                    net(st, level, P(u + 0.3, r(u) + 2.8), P(v - 0.3, r(v) + 2.8), (u + v) / 2)
    report(st)
    st.save(ao=1.6)


def east():
    a, b = 8470.0, 8925.4
    st, land, up = viaduct('kachi_east', a, b, EAST, 1.25, lambda s: 0.5)
    l, r = lambda s: -WALL - 0.2, lambda s: up(s) + WALL + 0.2
    bank_end(st, LEVELS, land, b - 0.1, -1, 12, -18)
    north = lambda s: smooth([(8470, -9.9), (8521, -8.0), (8572, -6.0), (8583, -5.6)], s)
    south = lambda s: smooth([(8470, -18.6), (8521, -17.6), (8583, -16.2)], s)
    H = 0.12
    for level in LEVELS:
        for u, v, seed in ((8470, 8521, 1), (8531, 8572.5, 2), (8573, 8582.5, 3)):
            if u != 8531 or True:
                bare(st, (level,), land, u, v, l, north, up=H, seed=seed, kerbs=(0, 0.26))
                bare(st, (level,), land, u, v, south, r, up=H, seed=seed + 6, kerbs=(0.26, 0))
            bare(st, (level,), land, u, v, north, south, up=H, seed=seed + 3)
        bare(st, (level,), land, 8521, 8531, north, south, up=H, seed=9, columns=False)
        for u, v, seed in ((8583.5, 8588, 11), (8588.3, 8606, 12), (8606.3, 8624, 13), (8624.3, 8665, 14), (8665.4, 8673.4, 15), (8673.8, 8724.5, 16), (8731, 8739.5, 17), (8749.3, 8757, 18)):
            bare(st, (level,), land, u, v, l, r, up=H, seed=seed, columns=not 8583 < u < 8606 and not 8737 < (u + v) / 2 < 8750)
        if level < 2:
            P = lambda s, o: st.point(s, o, H)
            for s in (8520.7, 8531.3):
                net(st, level, P(s, l(s)), P(s, north(s)), s, 1.2)
                net(st, level, P(s, south(s)), P(s, r(s)), s, 1.2)
            for f in (north, south):
                net(st, level, P(8520.7, f(8520.7)), P(8531.3, f(8531.3)), 8526, 1.2)
            for s in (8724.2, 8731.3, 8739.2, 8749.6, 8756.7):
                net(st, level, P(s, l(s)), P(s, r(s)), s, 1.2)
    report(st)
    st.save(ao=1.6)


def build():
    west()
    east()
