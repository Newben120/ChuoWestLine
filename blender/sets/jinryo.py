"""神領: island platform (2, 3) and side platform (1), the station of 2008 over the tracks, the white truss bridge and the Tomei
expressway (research/notes/stations_east.md chapter 3; photographs 2016-2023)."""
import math

from mathutils import Matrix, Vector

from . import _station_art as art
from ._station import H, Station
from ._station_east import UP, fence, flat, ibeam, slab, window

LOW, DECK, TOP = 6.55, 7.6, 12.6


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'じんりょう', '神領', 'Jinryō', '愛知県春日井市', ('かすがい', 'Kasugai'), ('こうぞうじ', 'Kōzōji'), '08', w=640)
    art.way_sign(a, 'way1', left=('1', art.NAGOYA), w=420)
    art.way_sign(a, 'way23', left=('3', art.TAJIMI), right=('2', art.TAJIMI), w=900)
    art.exit_sign(a, 'exit', [(0, 0.42, 'yellow', 0, '出口', 'Exit'), (0.42, 1, 'yellow', None, 'エレベーター', 'Elevator')], w=560)
    art.exit_sign(a, 'exit_esc', [(0, 0.42, 'yellow', 0, '出口', 'Exit'), (0.42, 1, 'yellow', None, 'エスカレーター', 'Escalator')], w=560)
    art.timetable(a, 'time2', '神領', '神領', [('down', '多治見・中津川方面')], w=300, h=440)
    art.timetable(a, 'time1', '神領', '神領', [('up', '名古屋方面')], w=300, h=440)
    art.poster_map(a, here='神領', w=440, h=300)
    art.info_poster(a, w=210, h=364)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 5, accent=(40, 110, 190), w=230, h=420)
    art.vending(a, 'drink2', '山の水', (214, 226, 236), 4, accent=(20, 80, 150), w=230, h=420)


def build():
    S = Station('jinryo', '神領', 13866, 14160, {'1': 'up', '2': 'down', '3': 't096'})
    art_of(S)
    st = S.st
    isl, side = S.platform('down'), S.platform('up')
    roofs = [(13931, 14094)]
    for P, t in ((isl, 0.5), (side, 0.48)):
        S.floor(P, 'east', t, roofs=[(13931, 14137)])
        S.blocks_across(P, P.use[0])
        S.blocks_across(P, P.use[1])

    def roof23(s):
        a, b = isl.edges(s)
        l, r = min(a - 0.35, 9.0), b - 0.45
        m = (l + r) / 2
        return [(l, 4.62), (m + 0.45, 4.36), (m - 0.45, 4.36), (r, 4.62)]

    def roof1(s):
        n = side.edges(s)[0]
        w = 4.7 if s < 13952 or s > 14040 else 6.4
        return [(n - 0.35, 4.66), (n - 0.35 - w * 0.5, 4.5), (n - 0.35 - w, 4.34)]
    hole = (13969.5, 13998.5)
    spans = [(13931.5, hole[0]), (hole[1] + 7, 14094)]
    cols = [s for s in (13934.5 + 8 * i for i in range(20)) if s < 13967 or 14007 < s < 14093]
    rows = [(s, m) for s in cols for m in ((lambda q: (q[0][0] - 2.0, q[3][0] + 2.0))(roof23(s)))]
    S.canopy(spans, roof23, 'folded', 'roof_white', 'steel_pale', 'steel_pale', columns=rows, purlins=2, foot='base', beam=(0.30, 0.15), column=0.26)
    one = [(s, side.edges(s)[0] - 4.1) for s in cols]
    S.canopy(spans, roof1, 'folded', 'roof_white', 'steel_pale', 'steel_pale', columns=one, purlins=2, foot='base', beam=(0.30, 0.15), column=0.26)
    for a, b in ((13931.5, 13969), (14006, 14094)):
        n = round((b - a) / 4)
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            for prof, o in ((roof23, roof23(s)[0][0] - 1.15), (roof23, roof23(s)[3][0] + 1.15), (roof1, roof1(s)[0][0] - 1.15)):
                S.lamp(s, o, S.under(prof(s), o) - 0.42)
    S.fixtures([r for i, r in enumerate(rows) if i % 2], 0.27, 4, (-0.6,))
    S.fixtures([r for i, r in enumerate(rows) if not i % 2], 0.27, 4, (0.6,), shift=3)
    S.fixtures(one, 0.27, 3, (0.62,))
    ladder(S, 13932.6, rows[0][1] - 0.5)

    # ---- ways up: stairs from the west, moving stairs from the east
    for o0, o1, lift in ((3.6, 6.6, (3.8, 6.4)), (-8.3, -11.0, (-11.0, -8.5))):
        line = S.climb(13948, 13963.0, o0, o1, H, DECK, middle=o0 > 0)
        slab(st, 0, 13963, 13969.6, min(o0, o1), max(o0, o1), DECK - 0.25, DECK, 'tile_grey')
        S.housing([*line, (13969.6, DECK)], o0, o1, 13951.0)
        e = (o0 + o1) / 2
        for g, k in ((-0.62, 'plastic_blue'), (0.62, 'plastic_red')):
            S.escalator(14011, 13998.0, e + g, H, DECK, belt=k)
        S.lift(13973, 13975.8, lift[0], lift[1], LOW)
        S.hung(13944.5, e, 3.82, 2.7, 0.56, 0.14, 'exit', None, frame='aluminium', rods=0.3)
        S.hung(14013.5, e, 3.82, 2.7, 0.56, 0.14, None, 'exit_esc', frame='aluminium', rods=0.3)

    # ---- boards
    c = lambda s: (lambda q: (q[1][0] + q[2][0]) / 2)(roof23(s))
    S.board(13940.5, c(13940), 3.80, '32')
    S.board(14017, c(14017), 3.80, '32')
    S.board(13940.5, side.edges(13940)[0] - 2.4, 3.80, '1')
    S.board(14017, side.edges(14017)[0] - 2.4, 3.80, '1')
    for s in (13956, 14034, 14072):
        S.number(s, isl.edges(s)[1] + 1.75, 3.9, '2')
        S.number(s, isl.edges(s)[0] - 1.75, 3.9, '3')
        S.number(s + 3, side.edges(s)[0] - 1.75, 3.9, '1')
    for s in (14026, 14060):
        S.hung(s, c(s), 3.88, 4.4, 0.57, 0.14, 'way23', None, frame='aluminium', rods=0.35)
        S.hung(s, side.edges(s)[0] - 2.4, 3.88, 2.06, 0.57, 0.14, 'way1', 'way1', frame='aluminium', rods=0.35)
    for s in (14022, 14052, 14082):
        S.name_hang(s, c(s), 3.62)
        S.name_hang(s, side.edges(s)[0] - 4.6, 3.62)
    S.name_stand(13920.5, isl.mid(13920, 0.45))
    S.name_stand(13920.5, side.mid(13920, 0.62))
    S.name_stand(14126, isl.mid(14126, 0.5))
    S.clock(14048, c(14048), 3.75)
    S.stand(14038, 5.2, ['time2', 'map', 'info'])
    S.stand(13943, -11.0, ['time1', 'map'])
    S.stand(14038, -11.0, ['time1', 'map', 'info'])

    # ---- furniture
    for s, o in ((14044, 5.2), (14064, 5.2), (14086, 5.2)):
        S.bench(s, o, 4, 'seat_brown', double=True)
    for s in (14028, 14058, 14080):
        S.bench(s, -11.05, 4, 'seat_brown', turn=180)
    for i, k in enumerate(('drink1', 'drink2')):
        S.machine(14020 + 1.12 * i, -10.95, k, turn=-90)
    S.bins(14022.9, -11.1, turn=-90, n=3)
    S.machine(14032, 5.2, 'drink1')
    S.cabinet(13985, 5.2, 0.9, 1.7, 0.5)
    S.extinguisher(13946.5, 6.9)
    S.extinguisher(13946.5, -8.0)
    for s in (13942, 14050, 14090):
        S.camera(s, isl.edges(s)[1] + 1.5, 4.0, 1)
        S.camera(s + 2, side.edges(s)[0] - 1.5, 4.0, -1)
    for s, o, f in ((13952, side.edges(13952)[0] - 0.5, 1), (13971, side.edges(13971)[0] - 0.5, 1), (14078, isl.edges(14078)[1] + 0.4, -1), (14098, isl.edges(14098)[1] + 0.4, -1)):
        if s < 13969 or 14006 < s < 14093:
            S.reaction(s, o, 4.2, f)
    # lamps on poles where there is no roof
    for P, spots in ((isl, (13889, 13907)), (side, (13889, 13907))):
        for s in spots:
            o = P.mid(s, 0.5)
            for level in (0, 1, 2):
                p, M = st.part(level, s), st.frame(s, o, H)
                p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 4.9, 0)), 0.055, 'pole_grey', (12, 6, 4)[level], r2=0.04)
                p.box((0, 4.93, 0), (0.5, 0.06, 0.26), 'steel_white', matrix=M)
            S.block(s - 0.12, s + 0.12, o - 0.12, o + 0.12)
    for P in (isl, side):                                                   # thin bars at the end of the use
        a, b = P.edges(13927)
        for i in range(4):
            o = b + 1.4 + (a - b - 2.8) * i / 3 if P is isl else b + 0.3 + (a - b - 1.7) * i / 3
            p = st.part(0, 13927.4)
            q = st.point(13927.4, o, H)
            p.rod(q, q + UP * 1.0, 0.017, 'stainless', 8)

    # ---- fence behind platform 1
    for level in (0, 1):
        for a, b in ((13882, 13969.5), (14005.5, 14146)):
            fence(st, level, a, b, lambda s: (side.edges(s)[1] + 0.12, H), 1.15, 'steel_brown', 2.0, 6, 0.01)
    S.doors(isl, 1, 14130, 1, start=1.62)
    S.doors(isl, 0, 14130, 1, start=1.62)
    S.doors(side, 0, 13925.1, -1, start=1.62)
    over(S)
    expressway(S)
    S.save()


def ladder(S, s, o):
    p, M = S.st.part(0, s), S.st.frame(s, o, H)
    for z in (-0.2, 0.2):
        p.rod(M @ Vector((0, 0.4, z)), M @ Vector((0, 4.6, z)), 0.02, 'steel_white', 6)
    for i in range(14):
        p.rod(M @ Vector((0, 0.6 + 0.29 * i, -0.2)), M @ Vector((0, 0.6 + 0.29 * i, 0.2)), 0.012, 'steel_white', 5)


def over(S):
    """The station: stacked boxes with a big window over the tracks; east of it the way across, a white truss."""
    st = S.st
    a, b = 13969.5, 13998.5
    for level in (0, 1, 2):
        slab(st, level, a, b, -12.8, 6.5, LOW + 0.5, DECK, 'panel_grey', 0.4)
        slab(st, level, a, b, -12.8, 6.5, DECK, DECK + 3.2, 'panel_white')
        slab(st, level, a + 1.4, b - 1, -11.4, 5.2, DECK + 3.2, TOP, 'panel_white', 0.97)
        slab(st, level, a + 1.0, b - 0.6, -11.8, 5.6, TOP, TOP + 0.3, 'panel_grey')
        slab(st, level, a + 7, b - 4, -9, 2, TOP + 0.3, TOP + 1.5, 'panel_white', 0.95)
        slab(st, level, a - 0.3, b, -13.1, 6.8, DECK + 3.05, DECK + 3.35, 'panel_grey', 0.9)
        M = st.frame(a, 0, DECK, turn=180)
        p = st.part(level, a + 0.1)
        for lo, hi, y, h, n, r in ((-7.2, 2.6, 0.5, 2.3, 8, 2), (-12.0, -8.2, 1.2, 1.3, 3, 1), (3.4, 6.0, 1.2, 1.3, 2, 1)):
            window(p, M, -hi, y, hi - lo, h, n, r, 'aluminium', 0.06, 0.05, level)
        M = st.frame(a + 1.4, 0, DECK, turn=180)
        window(p, M, -3.6, 3.55, 13.0, 0.75, 10, 1, 'aluminium', 0.06, 0.05, level)
        for o, d in ((-12.8, -1), (6.5, 1)):
            window(st.part(level, 13984), st.frame(13984, o, DECK, turn=90 * d), -11, 1.0, 22, 1.4, 11, 1, 'aluminium', 0.06, 0.05, level)
        if level < 2:
            for i in range(7):
                s = a + 0.6 + (b - a - 1.2) * i / 6
                ibeam(st.part(level, s), st.point(s, -12.8, LOW + 0.25), st.point(s, 6.5, LOW + 0.25), 0.5, 0.28, 'pole_grey', plain=level > 0, shade=0.45)
            M = st.frame(a, 0, DECK, turn=180)
            for y in (0.8, 1.6, 2.4):
                p.box((3.15, y, 0.011), (19.3, 0.016, 0.01), 'panel_grey', matrix=M, shade=0.75)
        for s in (a + 1.0, 13984, b - 1.0):
            for o in (-12.2, -6.9, 2.3, 7.2):
                st.part(level, s).box((0, (LOW + 0.5) / 2, 0), (0.62, LOW + 0.5, 0.62), 'panel_grey', matrix=st.frame(s, o, 0), shade=1.15)
        for o0, o1, g in ((-12.4, -12.3, 1),):                              # wall behind platform 1
            st.sweep(level, a, 14005.5, [(o0, H), (o1, H), (o1, LOW + 0.3), (o0, LOW + 0.3)], 'panel_white', 6)
    for s in (13979, 13986, 13992):
        S.poster(s, -12.28, 2.6, f'ad{int(s) % 6 + 1}', 1.8, 1.2, -90)
    for s in [13972 + 4.4 * i for i in range(8)]:
        for o in (3.0, 7.6, -7.2, -10.4):
            S.lamp(s, o, 4.75, 1.8)
    for o, i in ((2.3, 0), (-6.9, 1), (-12.2, 2)):
        for s in (a + 1.0, 13984, b - 1.0):
            S.block(s - 0.35, s + 0.35, o - 0.35, o + 0.35)

    # the way across
    c, half, w0, w1 = 14001.0, 4.4, -25, 118
    n = round((w1 - w0) / 4.8)
    for level in (0, 1, 2):
        cell = lambda o: st.part(level, c)
        p = cell(0)
        M = st.frame(c, 0, DECK - 0.4)
        at = lambda o, y, z: M @ Vector((o, y, z))
        p.box(((w0 + w1) / 2, -0.35, 0), (w1 - w0, 0.5, 2 * half), 'pole_grey', matrix=M, shade=0.5)
        for z in (-half, half):
            for y in (-0.1, 3.6):
                p.box(((w0 + w1) / 2, y, z), (w1 - w0, 0.4, 0.3), 'steel_white', matrix=M)
            if level < 2:
                for i in range(n):
                    u, v = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n
                    e = ((u, 0.1), (v, 3.4)) if i % 2 else ((u, 3.4), (v, 0.1))
                    ibeam(p, at(*e[0], z), at(*e[1], z), 0.24, 0.2, 'steel_white', plain=True)
                    p.box((u, 1.75, z), (0.18, 3.4, 0.22), 'steel_white', matrix=M)
            g = z * 0.93
            q = [at(w0, 0.1, g), at(w1, 0.1, g), at(w1, 3.4, g), at(w0, 3.4, g)]
            flat(p, q if z < 0 else [q[1], q[0], q[3], q[2]], 'glass' if level < 2 else 'panel_grey', shade=0.6)
        k = (10, 6, 4)[level]
        arch = lambda o: [at(o, 3.75 + 1.7 * math.sin(math.pi * i / k), -half * math.cos(math.pi * i / k)) for i in range(k + 1)]
        p.loft([arch(w0 - 0.4), arch(w1 + 0.4)], 'membrane')
        if level == 0:
            for i in range(0, n + 1, 1):
                o = w0 + (w1 - w0) * i / n
                p.loft([[v + UP * d for v in arch(o - e)] for e, d in ((0.06, 0.0), (0.06, 0.07), (-0.06, 0.07), (-0.06, 0.0))], 'steel_white', closed=False)
        for o in (-14.5, 7.2, 14.6, 26.6, 40.5, 56, 72, 90, 108):
            for z in (-2.6, 2.6):
                p.box((o, -(DECK - 0.4) / 2 - 0.4, z), (0.6, DECK - 0.4 + 0.8, 0.6), 'pole_grey', matrix=M, shade=0.95)


def expressway(S):
    """Tomei expressway: three decks side by side at ten degrees to the line; green girders, white parapets, a tall fence."""
    st = S.st
    turn = math.radians(10)
    for level in (0, 1, 2):
        for k, (s0, s1) in enumerate(((14094.5, 14107.3), (14110.3, 14123.3), (14126.3, 14137.0))):
            c, w = (s0 + s1) / 2, (s1 - s0) * math.cos(turn)
            M = st.frame(c, 0, 0) @ Matrix.Rotation(turn, 4, 'Y')
            p = st.part(level, c)
            o0, o1 = -20.0, 46.0
            mid, long = (o0 + o1) / 2, o1 - o0
            low, deep = 6.9, 1.9
            for i in range(5):
                z = -w / 2 + 0.9 + (w - 1.8) * i / 4
                p.box((mid, low + deep / 2, z), (long, deep, 0.03 if level < 2 else 0.3), 'expressway_green', matrix=M)
                if level < 2:
                    for y in (low, low + deep):
                        p.box((mid, y, z), (long, 0.04, 0.42), 'expressway_green', matrix=M)
                    if i in (0, 4):
                        for j in range(round(long / 1.8)):
                            p.box((o0 + 0.9 + 1.8 * j, low + deep / 2, z + (-0.09 if i == 0 else 0.09)), (0.02, deep, 0.15), 'expressway_green', matrix=M, shade=0.92)
            if level < 2:
                for j in range(9):
                    o = o0 + 1 + (long - 2) * j / 8
                    for z in (0.35, 1.55):
                        p.box((o, low + z, 0), (0.15, 0.15, w - 1.8), 'expressway_green', matrix=M, shade=0.8)
            p.box((mid, low + deep + 0.14, 0), (long, 0.24, w), 'concrete', matrix=M, shade=1.1)
            for g in (-1, 1):
                p.box((mid, low + deep + 0.62, g * (w / 2 - 0.12)), (long, 1.1, 0.24), 'concrete', matrix=M, shade=1.45)
                if level < 2:
                    y = low + deep + 1.15
                    n = round(long / 2)
                    for j in range(n + 1):
                        p.box((o0 + long * j / n, y + 0.9, g * (w / 2 - 0.12)), (0.07, 1.8, 0.07), 'steel_white', matrix=M)
                    for h in (0.05, 0.9, 1.78):
                        p.box((mid, y + h, g * (w / 2 - 0.12)), (long, 0.05, 0.05), 'steel_white', matrix=M)
                    if level == 0:
                        for j in range(round(long / 0.3)):
                            p.box((o0 + 0.15 + 0.3 * j, y + 0.9, g * (w / 2 - 0.12)), (0.02, 1.75, 0.02), 'steel_white', matrix=M)
            for o in (o0, o1):                                              # abutments
                p.box((o + (0.9 if o > 0 else -0.9), 3.3, 0), (2.4, 8.2, w + 1.2), 'concrete', matrix=M, shade=0.95)
