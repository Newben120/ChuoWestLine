"""春日井: two platforms, the station of 2016 over the tracks (research/notes/stations_east.md chapter 2; photographs 2016-2023)."""
import math

from mathutils import Matrix

from . import _station_art as art
from ._station import H, Station
from ._station_east import UP, fence, flat, ibeam, ribs, slab, window

LOW, DECK, TOP = 6.55, 7.6, 13.4                                          # under side, floor and top of the station over the tracks


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'かすがい', '春日井', 'Kasugai', '愛知県春日井市', ('かちがわ', 'Kachigawa'), ('じんりょう', 'Jinryō'), '07', w=640)
    art.upright_name(a, 'かすがい')
    art.way_sign(a, 'way1', left=('1', art.TAJIMI), w=520)
    art.way_sign(a, 'way2', left=('2', art.NAGOYA), w=420)
    art.exit_sign(a, 'exit', [(0, 0.42, 'yellow', 0, '出口', 'Exit'), (0.42, 1, 'yellow', None, 'エレベーター', 'Elevator')], w=560)
    art.exit_sign(a, 'exit_esc', [(0, 0.42, 'yellow', 0, '出口', 'Exit'), (0.42, 1, 'yellow', None, 'エスカレーター', 'Escalator')], w=560)
    art.timetable(a, 'time1', '春日井', '春日井', [('down', '多治見・中津川方面')], w=300, h=440)
    art.timetable(a, 'time2', '春日井', '春日井', [('up', '名古屋方面')], w=300, h=440)
    art.poster_map(a, here='春日井', w=440, h=300)
    art.info_poster(a, w=210, h=364)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 3, accent=(40, 110, 190), w=230, h=420)
    art.vending(a, 'drink2', 'ミドリ茶園', (30, 110, 70), 8, w=230, h=420)


def build():
    S = Station('kasugai', '春日井', 11136, 11432, {'1': 'down', '2': 'up'})
    art_of(S)
    st = S.st
    p1, p2 = S.platform('1'), S.platform('2')
    S.floor(p1, 'east', 0.5, roofs=[(11174, 11376)])
    S.floor(p2, 'east', 0.47, roofs=[(11164, 11364)])
    for P in (p1, p2):
        for s in P.use:
            S.blocks_across(P, s, 1.24 if s == P.use[0] else 1.24)

    # ---- platform 2: one row of columns in the middle, arms to both sides
    def roof2(s):
        n = p2.edges(s)[0]                                                 # the edge at the track
        f = 6.7 if s < 11300 else 5.7
        m = f * 0.47
        return [(n - 0.45, 4.42), (n - m + 0.5, 4.24), (n - m - 0.5, 4.24), (n - f, 4.42)]
    mid2 = lambda s: (lambda q: (q[1][0] + q[2][0]) / 2)(roof2(s))
    col2 = [11167.2 + 7.5 * i for i in range(9)] + [11300.5 + 7.5 * i for i in range(9)]
    S.canopy([(11164, 11252), (11296.5, 11364)], roof2, 'folded', 'roof_dark', columns=[(s, mid2(s)) for s in col2 if s < 11231 or s > 11302], light=(), purlins=2, foot='mortar', beam=(0.32, 0.16), column=0.28)
    # ---- platform 1: the row stands away from the track
    def roof1(s):
        a = 0.95 + 1.0
        w = 4.7 if s < 11195 else 7.0 if s < 11252 else 5.6 if s < 11323 else 3.6
        c = a + min(w * 0.62, 3.6)
        return [(a - 1.0 + w + 0.9, 4.46), (c + 0.4, 4.26), (c - 0.4, 4.26), (a, 4.44)]
    mid1 = lambda s: (lambda q: (q[1][0] + q[2][0]) / 2)(roof1(s))
    spans1 = [(11175, 11195), (11195, 11252), (11296.5, 11323), (11323, 11376)]
    col1 = [11177.5, 11185, 11192.5, 11200, 11207.5, 11215, 11222.5, 11230, *(11303 + 7.4 * i for i in range(10))]
    S.canopy(spans1, roof1, 'folded', 'roof_dark', columns=[(s, mid1(s)) for s in col1], purlins=2, foot='mortar', beam=(0.32, 0.16), column=0.28)
    # rows of lamps under both edges, and the wind braces
    for spans, prof, at in (([(11164, 11252), (11296.5, 11364)], roof2, (0, 3)), (spans1, roof1, (0, 3))):
        for s0, s1 in spans:
            n = round((s1 - s0) / 3.7)
            for i in range(n):
                s = s0 + (s1 - s0) * (i + 0.5) / n
                q = prof(s)
                for k in at:
                    o = q[k][0] + (0.95 if k else -0.95)
                    S.lamp(s, o, S.under(q, o) - 0.42)
    cols = sorted(col2)
    for a, b in zip(cols, cols[1:]):
        if b - a > 8 or not (b < 11252 or a > 11300):
            continue
        p = st.part(0, (a + b) / 2)
        q, r = roof2(a), roof2(b)
        for i, j in ((0, 1), (2, 3)):
            p.rod(st.point(a, q[i][0] - (0.4 if i == 0 else 0), q[i][1] - 0.14), st.point(b, r[j][0], r[j][1] - 0.14), 0.008, 'steel_beige', 5)
            p.rod(st.point(a, q[j][0], q[j][1] - 0.14), st.point(b, r[i][0] - (0.4 if i == 0 else 0), r[i][1] - 0.14), 0.008, 'steel_beige', 5)

    # ---- the station over the tracks
    over(S, p1, p2)

    # ---- way up: stairs from the west, moving stairs from the east, lift under the building
    for P, o0, o1, face in ((p1, 5.0, 7.5, -1), (p2, -12.55, -15.05, 1)):
        S.block(11234, 11250, o0, o1)
        S.stairs(11234, 11240.4, o0, o1, H, H + 3.25)
        slab(st, 0, 11240.4, 11241.9, min(o0, o1), max(o0, o1), H + 3.0, H + 3.25, 'tile_grey')
        S.stairs(11241.9, 11248.3, o0, o1, H + 3.25, DECK)
        slab(st, 0, 11248.3, 11252.2, min(o0, o1), max(o0, o1), DECK - 0.25, DECK, 'tile_grey')
        stair_case(S, o0, o1)
        e = (o0 + o1) / 2
        for g, k in ((-0.62, 'plastic_blue'), (0.62, 'plastic_red')):
            S.escalator(11301.5, 11288.2, e + g, H, DECK, belt=k)
        S.lift(11257, 11259.8, min(o0, o1) + (0.1 if P is p2 else -0.3), max(o0, o1) + (0.1 if P is p2 else 0.0), LOW, 'panel_white')
        S.hung(11231.5, e, 3.75, 2.7, 0.56, 0.14, 'exit', None, frame='aluminium', rods=0.3)
        S.hung(11304, e, 3.75, 2.7, 0.56, 0.14, None, 'exit_esc', frame='aluminium', rods=0.3)

    # ---- boards
    n1, n2 = (lambda s: p1.edges(s)[1] + 2.0), (lambda s: p2.edges(s)[0] - 2.0)
    S.board(11228, n1(11228) + 0.7, 3.78, '1')
    S.board(11306.5, n1(11306) + 0.7, 3.78, '1')
    S.board(11228, n2(11228) - 0.3, 3.78, '2')
    S.board(11306.5, n2(11306) - 0.3, 3.78, '2')
    S.clock(11222, n1(11222) + 0.4, 3.72)
    S.clock(11314, n2(11314), 3.72)
    for s in (11189, 11318, 11352):
        S.number(s, n1(s) - 0.35, 3.85, '1')
    for s in (11180.5, 11211, 11336):
        S.number(s, n2(s) + 0.35, 3.85, '2')
    for s in (11210, 11329):
        S.hung(s, n1(s) + 0.2, 3.82, 2.55, 0.57, 0.14, 'way1', 'way1', frame='aluminium', rods=0.35)
    for s in (11219, 11343):
        S.hung(s, n2(s), 3.82, 2.06, 0.57, 0.14, 'way2', 'way2', frame='aluminium', rods=0.35)
    S.name_stand(11172.4, p1.mid(11172) + 0.8)
    S.name_hang(11204, mid1(11204) - 0.9, 3.55)
    S.name_hang(11281, 6.6, 3.7)
    S.name_hang(11340, mid1(11340) - 0.75, 3.55)
    S.name_stand(11169.2, p2.mid(11169, 0.56))
    S.name_hang(11200, mid2(11200) + 0.85, 3.5)
    S.name_hang(11321, mid2(11321) + 0.85, 3.5)
    S.stand(11213, p2.edges(11213)[1] + 1.35, ['time2', 'map_', 'info_'])
    S.stand(11352, p2.edges(11352)[1] + 1.35, ['time2', 'map_'])
    S.stand(11312, 7.55, ['time1', 'map_', 'info_'])
    S.stand(11188, 7.55, ['time1'])

    # ---- furniture
    S.lounge(11217.4, 11223.6, -16.05, -14.0, frame='stainless', seats='seat_brown')
    S.machine(11215.9, -14.6, 'drink1', turn=180)
    S.bins(11226.2, -15.9, turn=-90, n=2)
    S.bench(11268, 7.5, 4, 'seat_brown', turn=0)
    S.bench(11284, -15.9, 4, 'seat_brown', turn=180)
    for i, k in enumerate(('drink1', 'drink2', 'drink1')):
        S.machine(11273 + 1.12 * i, 7.55, k)
    S.bins(11277.6, 7.72, n=3)
    S.cabinet(11296, 7.6, 0.9, 1.7, 0.5)
    S.cabinet(11310, -15.9, 0.8, 1.5, 0.45, turn=-90)
    for i, s in enumerate(col2):
        if s < 11231 or s > 11302:
            if i % 3 == 1:
                S.band(s, mid2(s), 0.29, True)
                S.sos(s, mid2(s) + 0.62, 3.42)
            if i % 4 == 2:
                S.speaker(s + 0.4, mid2(s) + 0.5, 3.95, 1)
    for i, s in enumerate(col1):
        if i % 3 == 1:
            S.band(s, mid1(s), 0.29, True)
            S.sos(s, mid1(s) - 0.62, 3.42)
        if i % 4 == 2:
            S.speaker(s + 0.4, mid1(s) - 0.5, 3.95, 1)
    for s in (11224, 11330):
        S.camera(s, n1(s) - 0.5, 4.02, 1)
        S.camera(s + 3, n2(s) + 0.5, 4.02, -1)
    S.extinguisher(11230.6, 5.2)
    S.extinguisher(11230.4, -12.75)
    S.reaction(11186, -9.4, 4.1, 1)
    S.reaction(11199, -9.4, 4.1, 1)
    S.reaction(11331, 1.4, 4.1, -1)
    S.reaction(11351, 1.4, 4.1, -1)

    # ---- fences: black mesh behind both platforms
    for level in (0, 1):
        fence(st, level, 11171.5, 11252, lambda s: (7.95, H), 1.25, 'paint_black', 2.0, 9, 9.0)
        fence(st, level, 11297, 11380.5, lambda s: (7.95, H), 1.25, 'paint_black', 2.0, 9, 9.0)
        fence(st, level, 11160.5, 11252, lambda s: (p2.edges(s)[1] + 0.68, H), 1.25, 'paint_black', 2.0, 9, 9.0)
        fence(st, level, 11296.5, 11366.5, lambda s: (p2.edges(s)[1] + 0.68, H), 1.25, 'paint_black', 2.0, 9, 9.0)
    for P, s, d in ((p1, 11171.3, 0), (p1, 11380.3, 0), (p2, 11160.3, 0), (p2, 11366.8, 0)):      # yellow gates across the ends
        a, b = P.edges(s)
        lo, hi = (b + 1.25, a - 0.1) if P is p1 else (b + 0.68, a - 1.25)
        S.railing([(s, lo, H), (s, hi, H)], 1.05, 'plate_yellow', 0.13, 2, 0.02, 1.2)
    S.doors(p1, 1, 11377.5, 1, start=1.62)
    S.doors(p2, 0, 11159.6, -1, start=1.62)
    # green line on the floor toward the lift
    for P, side, g in ((p1, 1, 1), (p2, 0, -1)):
        for level in (0, 1):
            st.sweep(level, 11231, 11256, lambda s: (lambda o: [(o - 0.05, H + 0.002), (o + 0.05, H + 0.002), (o + 0.05, H + 0.006), (o - 0.05, H + 0.006)])(P.edges(s)[side] + g * 2.35), 'mesh_green')
    S.save()


def stair_case(S, o0, o1):
    """Slanting housing of the stairs: glass between pale frames, a sheet roof of grey metal."""
    st = S.st
    lo, hi = min(o0, o1) - 0.12, max(o0, o1) + 0.12
    pts = [(11234.0, H), (11240.4, H + 3.25), (11241.9, H + 3.25), (11248.3, DECK), (11252, DECK)]
    for o in (lo, hi):
        S.panel([(s, o) for s, _ in pts], [h - 0.42 for _, h in pts], [h + 0.62 for _, h in pts], 'panel_white', 0.10, 'aluminium')
        for level in (0, 1):
            for (a, h), (b, k) in zip(pts, pts[1:]):
                p = st.part(level, (a + b) / 2)
                up = min(2.75, 99)
                n = max(1, round((b - a) / 1.55))
                for i in range(n):
                    u, v = i / n, (i + 1) / n
                    q = [(a + (b - a) * t, h + (k - h) * t) for t in (u, v)]
                    roof = [max(y + up, 4.0) for _, y in q]
                    if q[1][0] < 11237.5:
                        continue
                    flat(p, [st.point(q[0][0], o, q[0][1] + 0.67), st.point(q[1][0], o, q[1][1] + 0.67), st.point(q[1][0], o, roof[1]), st.point(q[0][0], o, roof[0])], 'glass')
                    p.rod(st.point(q[1][0], o, q[1][1] + 0.6), st.point(q[1][0], o, roof[1]), 0.035, 'steel_white', 4)
    for level in (0, 1, 2):
        line = [(11237.6, H + 1.83 + 2.75), (11240.4, H + 3.25 + 2.75), (11241.9, H + 3.25 + 2.75), (11248.3, DECK + 2.75), (11252, DECK + 2.75)]
        for (a, h), (b, k) in zip(line, line[1:]):
            p = st.part(level, (a + b) / 2)
            c = [st.point(a, lo - 0.25, h), st.point(b, lo - 0.25, k), st.point(b, hi + 0.25, k), st.point(a, hi + 0.25, h)]
            p.loft([[v - UP * 0.02 for v in c], [v + UP * 0.14 for v in c]], 'panel_white')
            if level < 2:
                ribs(p, c[0] + UP * 0.15, c[1] + UP * 0.15, c[3] - c[0], 'panel_grey', 0.42, 0.03)
        p = st.part(level, 11238)
        for o in (lo - 0.2, hi + 0.2):                                      # pale frames at the lower end
            p.box((0, (H + 5.4) / 2, 0), (0.16, 5.4 - H, 0.3), 'panel_white', matrix=st.frame(11237.7, o, 0.55))


def over(S, p1, p2):
    st = S.st
    a, b = 11252, 11296.5
    W0, W1 = -16.5, 14.0
    for level in (0, 1, 2):
        # floor and beams below it
        for s0, s1 in ((a, 11267), (11267, 11282), (11282, b)):
            slab(st, level, s0, s1, W0, W1, LOW + 0.55, DECK - 0.02, 'panel_grey', 0.35)
        if level < 2:
            for i in range(10):
                s = a + 0.6 + (b - a - 1.2) * i / 9
                p = st.part(level, s)
                ibeam(p, st.point(s, W0, LOW + 0.28), st.point(s, W1, LOW + 0.28), 0.55, 0.3, 'steel_brown', plain=level > 0, shade=2.2)
        # the box: panels with thin joints, a large window over the tracks, narrow rows elsewhere
        slab(st, level, a, b, W0, W1, DECK, TOP, 'panel_white', 0.02 + 0.98)
        slab(st, level, a - 0.05, b + 0.05, W0 - 0.05, W1 + 0.05, TOP, TOP + 0.35, 'panel_grey')
        slab(st, level, 11258, 11290, -12, 6, TOP + 0.35, TOP + 1.9, 'panel_grey', 0.9)
        for s, turn in ((a, 0), (b, 180)):
            M = st.frame(s, 0, DECK, turn=180 - turn) if s == a else st.frame(s, 0, DECK)
            p = st.part(level, s + (0.1 if s == a else -0.1))
            g = -1 if s == a else 1                                         # x of the frame against the offset
            at = lambda o: g * o
            for lo, hi, y, h, n, r in ((-8.6, 0.6, 0.9, 3.9, 6, 2), (3.0, 7.6, 2.9, 0.75, 3, 1), (3.0, 7.6, 0.9, 0.75, 3, 1), (-15.6, -10.4, 2.9, 0.75, 4, 1), (9.4, 13.2, 0.9, 3.0, 3, 2)):
                x = min(at(lo), at(hi))
                q = M @ Matrix.Translation((0, 0, 0.03))
                window(p, q, x, y, hi - lo, h, n, r, 'aluminium', 0.06, 0.06, level, 'room_dark')
            if level < 2:
                for y in (1.45, 2.9, 4.35):
                    p.box((0 - (W0 + W1) / 2 * (1 if g < 0 else -1), y, 0.012), (W1 - W0, 0.02, 0.012), 'panel_grey', matrix=M, shade=0.7)
                for i in range(1, 15):
                    p.box((at(W0 + (W1 - W0) * i / 15), 2.9, 0.012), (0.02, 5.8, 0.012), 'panel_grey', matrix=M, shade=0.75)
        for o, d in ((W0, -1), (W1, 1)):
            M = st.frame(11274, o, DECK, turn=90 * d)
            p = st.part(level, 11274)
            window(p, M, -18, 1.0, 14, 3.6, 7, 2, 'aluminium', 0.06, 0.05, level)
            window(p, M, 3, 1.0, 14, 1.2, 7, 1, 'aluminium', 0.06, 0.05, level)
        # round roof of the way across, on the north side
        n = (10, 8, 5)[level]
        ring = lambda s: [st.point(s, 24 - 9.6 * math.cos(math.pi * i / n), DECK + 3.4 + 4.6 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for s0, s1 in ((11262, 11279), (11279, 11295)):
            p = st.part(level, (s0 + s1) / 2)
            p.loft([ring(s0), ring(s1)], 'panel_grey')
            slab(st, level, s0, s1, 14.4, 33.6, DECK - 0.7, DECK + 3.4, 'panel_white')
        window(st.part(level, 11262), st.frame(11261.96, 24, DECK, turn=180), -8.6, 0.9, 17.2, 4.6, 9, 3, 'aluminium', 0.07, 0.05, level)
        window(st.part(level, 11295), st.frame(11295.04, 24, DECK), -8.6, 0.9, 17.2, 4.6, 9, 3, 'aluminium', 0.07, 0.05, level)
        # way across to the south
        slab(st, level, 11284.5, 11295, -34.5, W0, DECK - 0.9, DECK + 4.3, 'panel_white')
        for s, t in ((11284.5, 180), (11295, 0)):
            window(st.part(level, s), st.frame(s, -25.5, DECK, turn=t), -7.6, 0.9, 15.2, 0.85, 8, 1, 'aluminium', 0.06, 0.05, level)
            window(st.part(level, s), st.frame(s, -25.5, DECK, turn=t), -7.6, 2.7, 15.2, 0.6, 8, 1, 'aluminium', 0.06, 0.05, level)
        # columns: round ones between the tracks and the platforms, square ones behind
        for s in (11253.4, 11266.5, 11281, 11295.2):
            for o in (8.55, -16.35):
                st.part(level, s).box((0, (LOW + 0.5) / 2, 0), (0.75, LOW + 1.5, 0.75), 'panel_grey', matrix=st.frame(s, o, 0), shade=1.2)
        for s in (11262.5, 11285):
            for o in (4.6, -12.7):
                p = st.part(level, s)
                p.rod(st.point(s, o, H), st.point(s, o, LOW + 0.5), 0.46, 'panel_grey', (28, 12, 6)[level], shade=1.1)
        # walls behind the platforms under the building
        for o in (8.02, -16.02):
            st.sweep(level, a, b, [(o - 0.04, H), (o + 0.04, H), (o + 0.04, LOW + 0.3), (o - 0.04, LOW + 0.3)], 'panel_white', 6)
    for s in (11262.5, 11285):
        for o in (4.6, -12.7):
            S.block(s - 0.5, s + 0.5, o - 0.5, o + 0.5)
            S.later(lambda s=s, o=o: S.picture(st.part(0, s), st.frame(s, o, 0, turn=0), 'upright', 0.17, 0.92, y=2.6, z=-0.475))
    for i, s in enumerate((11261.5, 11264.5, 11270, 11280.5, 11291)):       # posters on the walls
        S.poster(s, 7.97, 2.65, f'ad{i % 6 + 1}', 1.8, 1.2, 90, z=0.0)
        S.poster(s, -15.97, 2.65, f'ad{(i + 3) % 6 + 1}', 1.8, 1.2, -90, z=0.0)
    for s in [11254 + 4.4 * i for i in range(10)]:                          # lamps below the building
        for o in (3.0, 6.4, -11.2, -14.6):
            S.lamp(s, o, 4.55, 1.9)
