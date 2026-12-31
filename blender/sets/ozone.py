"""大曽根: one island platform on the bank, an M-shaped slate roof on two rows of posts, the stairs to the south exit and the long way to the north exit
(research/notes/stations_west.md chapter 3; photographs 2015-2023)."""
import math

from mathutils import Vector

from . import _station_art as art
from ._station import H, LEVELS, Station
from ._station_east import UP, fence, flat, ibeam, slab, window

ROOF = (3003.5, 3191.5)
WAY = (3192.0, 3313.0)


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'おおぞね', '大曽根', 'Ōzone', '名古屋市東区', ('ちくさ', 'Chikusa'), ('しんもりやま', 'Shin-moriyama'), '04', city=True, w=640)
    art.way_sign(a, 'way12', left=('1', art.TAJIMI), right=('2', art.NAGOYA), w=860)
    art.way_sign(a, 'way1', left=('1', art.TAJIMI), w=430)
    art.exit_sign(a, 'south', [(0, 1, 'yellow', None, '↓ 南口', 'South Exit')], w=420)
    art.exit_sign(a, 'north', [(0, 0.45, 'yellow', None, '↑ 北口', 'North Exit'), (0.45, 1, 'white', None, '地下鉄・名鉄線のりかえ', 'Transfer to Subway, Meitetsu')], w=700)
    art.timetable(a, 'time1', '大曽根', '大曽根', [('down', '多治見・中津川方面')], w=290, h=425)
    art.timetable(a, 'time2', '大曽根', '大曽根', [('up', '名古屋方面')], w=290, h=425)
    art.poster_map(a, here='大曽根', w=400, h=270)
    art.info_poster(a, w=200, h=346)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 31, accent=(40, 110, 190), w=210, h=384)
    art.vending(a, 'drink2', 'ミドリ茶園', (238, 240, 240), 32, accent=(120, 90, 190), w=210, h=384)


def build():
    S = Station('ozone', '大曽根', 2932, 3400, {'1': 'down', '2': 'up'}, runs=False)
    art_of(S)
    st = S.st
    P = S.platform('1-2')
    L, R, m = (lambda s: P.edges(s)[0]), (lambda s: P.edges(s)[1]), P.mid
    c = m(3036)
    hole = S.pit(P, 3030, 3042.5, c + 2.2, c - 2.2, 1, [('stairs', c + 2.0, c - 2.0)], wall='brick', shaft='wall_cream', parapet='brick', cap='coping', back='ad1', depth=4.9)
    S.floor(P, 'ozone', 0.52, roofs=[(ROOF[0], 3253)], holes=[hole])
    S.blocks_across(P, 2961)
    # lift for wheelchairs along the stairs: two cream beams
    for h in (0.45, 1.02):
        S.panel([(3042.2, c - 1.86), (3034.2, c - 1.86)], [H + h - 0.12, H + h - 5.02], [H + h + 0.14, H + h - 4.76], 'wall_cream', 0.16, levels=(0, 1))

    # ---- roof
    def shape(s):
        a, b = L(s), R(s)
        k = m(s)
        return [(a - 0.10, 4.42), (k + 2.42, 3.98), (k, 4.55), (k - 2.42, 3.98), (b + 0.10, 4.42)]
    cols = [3004.2 + 11 * i for i in range(18)]
    cols = [s for s in cols if s < ROOF[1]]
    rows = [(s, m(s) + g * 2.42) for s in cols for g in (1, -1)]
    S.canopy([ROOF], shape, 'slate', 'slate_roof', 'slate_under', 'steel_white', columns=rows, purlins=2, fascia=0.16, beam=(0.26, 0.14), foot='mortar', column=0.22, half=True, tops=[(3021, 3031)], thick=0.05)
    for s, o in rows:                                                       # posts are pairs with a pipe between
        for level in (0, 1):
            ibeam(st.part(level, s), st.point(s + 0.34, o, H), st.point(s + 0.34, o, 3.9), 0.2, 0.16, 'steel_white', (st.point(s + 1, o, 0) - st.point(s, o, 0)).normalized(), plain=level > 0)
    n = 44
    for i in range(n):
        s = ROOF[0] + 2 + (ROOF[1] - ROOF[0] - 4) * i / (n - 1)
        for g in (1, -1):
            o = m(s) + g * 3.35
            S.lamp(s, o, S.under(shape(s), o) - 0.30, 0.25)
    S.fixtures(rows[::2], 0.24, 3, (0.62,), up=3.32, horn=3.62)
    S.fixtures(rows[1::2], 0.24, 3, (-0.62,), up=3.32, horn=3.62, shift=2)
    for s in (3036, 3086, 3136, 3186):                                      # white covers on the roof
        st.part(0, s).lathe([(0.0, 0.42), (0.22, 0.34), (0.30, 0.12), (0.24, 0.0)], st.point(s, -5.0, 4.5), UP, 'steel_white', 14)
    for s in cols[1::3]:
        S.number(s + 1, m(s) + 3.0, 3.32, '1')
        S.number(s + 1, m(s) - 3.0, 3.32, '2')

    # ---- signs
    for s in (3047, 3118, 3182):
        S.board(s, m(s), 3.62, '12')
    for s in (3010, 3056, 3098, 3142, 3174):
        S.name_hang(s, m(s) + 1.5, 3.42)
        S.name_hang(s + 5, m(s) - 1.5, 3.42)
    for s in (3064, 3108, 3156):
        S.hung(s, m(s), 3.62, 4.2, 0.57, 0.14, 'way12', None, frame='aluminium', rods=0.5)
    S.hung(3045, m(3045), 3.66, 1.95, 0.45, 0.13, None, 'south', frame='plate_yellow', rods=0.45)
    S.hung(3162, m(3162), 3.66, 3.1, 0.52, 0.13, 'north', None, frame='aluminium', rods=0.45)
    S.hung(3189, m(3189), 3.66, 3.1, 0.52, 0.13, 'north', None, frame='aluminium', rods=0.45)
    S.name_stand(2989, m(2989) + 0.6, frame='steel_pale')
    for s in (3052, 3128, 3168):
        S.stand(s, m(s), ['time1', 'time2', 'map'])
    S.stand(3018, m(3018), ['map', 'info'])
    S.clock(3024, m(3024), 3.55)

    # ---- furniture
    for s in (3060, 3069, 3092, 3112, 3134, 3148):
        S.bench(s, m(s), 4, 'plastic_blue' if s in (3069, 3112) else 'plastic_orange', double=True)
    for s in (3078, 3121):
        for i, k in enumerate(('drink1', 'drink2')):
            S.machine(s + 1.1 * i, m(s) + 0.42, k, turn=90)
            S.machine(s + 1.1 * i, m(s) - 0.42, ('drink2', 'drink1')[i], turn=-90)
        S.bins(s + 2.4, m(s), n=2)
    S.cabinet(3104, m(3104), 0.75, 2.05, 0.75, turn=0)
    S.cabinet(3104.8, m(3104) + 0.1, 0.62, 1.9, 0.7, turn=0)
    S.cabinet(3177, m(3177), 0.9, 1.8, 0.45)
    for s in (3029, 3074, 3138):
        S.extinguisher(s, m(s) + 0.5)
    for s in (3014, 3089, 3160):
        S.camera(s, L(s) - 1.3, 3.9, 1)
        S.camera(s, R(s) + 1.3, 3.9, -1)
    for s in (3052.5, 3102.5, 3153.5, 3002.5, 2952.5):                      # poles of the overhead line stand on the platform
        o = -4.1 if s > 2960 else -4.4
        S.block(s - 0.25, s + 0.25, o - 0.25, o + 0.25)
    S.doors(P, 0, 3176.5, 1, start=1.55, bent=0.8)
    S.doors(P, 1, 2976.5, -1, start=1.55, bent=0.8)

    # ---- the end toward Nagoya: hut, lamp of rusty pipe, fence
    for level in LEVELS:
        slab(st, level, 2966, 2973.5, -8.0, -3.5, H, 3.5, 'panel_white')
        M = st.frame(2969.75, -5.75, 0)
        p = st.part(level, 2969.75)
        p.loft([[M @ Vector(v) for v in ((-2.5, 3.44, z), (2.5, 3.44, z), (2.5, 3.52, z), (0, 4.35, z), (-2.5, 3.52, z))] for z in (-4.05, 4.05)], 'roof_dark')
        if level < 2:
            M = st.frame(2973.5, 0, H, turn=0)
            p = st.part(level, 2973.6)
            p.box((-5.0, 1.0, 0.02), (0.85, 2.0, 0.04), 'pole_grey', matrix=M)
            window(p, st.frame(2973.5, 0, H, turn=0), 5.9 - 12.9, 1.1, 1.2, 0.9, 2, 1, 'aluminium', 0.05, 0.03, level)
    S.block(2965.8, 2973.7, -8.2, -3.3)
    p, M = st.part(0, 2984), st.frame(2984, m(2984) - 0.4, H)
    for level in LEVELS:
        p = st.part(level, 2984)
        p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 5.3, 0)), 0.075, 'steel_rust', (14, 7, 4)[level])
        p.box((0, 4.9, 0), (1.3, 0.05, 0.05), 'steel_rust', matrix=M)
        for g in (-1, 1):
            p.box((g * 0.62, 4.84, 0), (0.55, 0.12, 0.3), 'pole_grey', matrix=M)
    st.part(0, 2984).box((0, 0.01, 0), (0.6, 0.02, 0.6), 'steel_rust', matrix=M)
    S.block(2983.8, 2984.2, m(2984) - 0.6, m(2984) - 0.2)
    S.railing([(2960.2, R(2960) + 1.2, H), (2960.2, L(2960) - 1.2, H)], 1.05, 'steel_pale', 0.13, 2, 0.02, 1.3)

    north(S, P)
    for level in (0, 1):                                                    # fence beyond the loop
        fence(st, level, 2934, 3390, lambda s: (7.6, -0.35), 1.9, 'pole_grey', 2.0, 7, 4, 0.03)
    S.save()


def north(S, P):
    """The way to the north exit between white sheet walls, and the building over the road."""
    st = S.st
    lo, hi = -9.0, -3.15
    drop = lambda s: H - max(0.0, s - 3254) / 59 * 1.3
    for level in LEVELS:
        st.sweep(level, 3253, WAY[1], lambda s: [(lo - 0.3, drop(s) - 1.4), (hi + 0.3, drop(s) - 1.4), (hi + 0.3, drop(s)), (lo - 0.3, drop(s))], 'asphalt', 6.0)
        for o, g in ((lo, -1), (hi, 1)):                                    # white sheets
            n = 30 if level == 0 else 12
            st.sweep(level, *WAY, lambda s, o=o: [(o - 0.02, drop(s) + 0.12), (o + 0.02, drop(s) + 0.12), (o + 0.02, drop(s) + 2.15), (o - 0.02, drop(s) + 2.15)], 'panel_white', 8.0)
            if level == 0:
                for i in range(round((WAY[1] - WAY[0]) / 0.36)):
                    s = WAY[0] + 0.2 + 0.36 * i
                    for e in (-0.03, 0.03):
                        st.part(0, s).box((o + e, drop(s) + 1.13, 0), (0.03, 2.02, 0.12), 'panel_white', matrix=st.frame(s, 0, 0))
            for h in (0.5, 1.7):
                if level < 2:
                    st.sweep(level, *WAY, lambda s, o=o, h=h, g=g: [(o - g * 0.09 - 0.03, drop(s) + h), (o - g * 0.09 + 0.03, drop(s) + h), (o - g * 0.09 + 0.03, drop(s) + h + 0.06), (o - g * 0.09 - 0.03, drop(s) + h + 0.06)], 'steel_white', 8.0)
        # roof
        k = lambda s: drop(s) + 2.75
        st.sweep(level, WAY[0], WAY[1] + 1, lambda s: [(-9.35, k(s)), (-6.1, k(s) + 0.62), (-2.85, k(s)), (-2.85, k(s) + 0.08), (-6.1, k(s) + 0.70), (-9.35, k(s) + 0.08)], 'slate_roof', 8.0)
    for i in range(25):
        s = WAY[0] + 1.6 + 4.9 * i
        for level in (0, 1):
            p, M = st.part(level, s), st.frame(s, 0, drop(s))
            for o in (lo + 0.22, hi - 0.22):
                p.box((o, 1.4, 0), (0.16, 2.8, 0.16), 'steel_white', matrix=M)
            for (a, h), (b, q) in zip(((-9.0, 2.62), (-7.6, 2.98), (-6.1, 3.16), (-4.6, 2.98)), ((-7.6, 2.98), (-6.1, 3.16), (-4.6, 2.98), (-3.2, 2.62))):
                ibeam(p, M @ Vector((a, h, 0)), M @ Vector((b, q, 0)), 0.24, 0.1, 'steel_white', plain=level > 0)
        if i % 2 == 0:
            S.lamp(s + 2.4, -6.1, drop(s + 2.4) + 2.85, 0.3)
        for o, t in ((lo + 0.17, 90), (hi - 0.17, -90)):                    # advertisements in navy frames
            for j in (0, 1):
                u = s + 1.3 + 2.1 * j
                if u < WAY[1] - 2:
                    M = st.frame(u, o, drop(u), turn=t)
                    st.part(0, u).box((0, 1.28, 0.0), (1.95, 1.5, 0.05), 'plate_navy', matrix=M)
                    S.poster(u, o, drop(u) + 1.28, f'ad{(i * 2 + j) % 6 + 1}', 1.8, 1.3, t, z=-0.03, levels=(0,))
    S.guide([(3185, -5.0), (3253, -5.0)], H)
    S.block(3192, 3253, hi - 0.35, P.edges(3220)[0])
    S.block(3192, 3253, P.edges(3220)[1], lo + 0.35)
    S.panel([(3192.2, hi), (3192.2, hi + 1.2)], H, H + 2.1, 'panel_white', 0.06)
    S.panel([(3192.2, lo), (3192.2, lo - 1.0)], H, H + 2.1, 'panel_white', 0.06)
    for level in LEVELS:                                                    # building between the tracks
        for a, b in ((3313, 3392),):
            slab(st, level, a, b, -8.5, -2.5, -0.6, 4.4, 'panel_white', 0.95)
            slab(st, level, a - 0.4, b + 0.4, -9.0, -2.0, 4.4, 4.75, 'roof_white')
            if level < 2:
                for o, t in ((-8.5, -90), (-2.5, 90)):
                    window(st.part(level, (a + b) / 2), st.frame((a + b) / 2, o, 0, turn=t), -36, 1.5, 72, 1.2, 36, 1, 'aluminium', 0.06, 0.05, level)
