"""高蔵寺: platforms 1-2, 3 and 5-6 with old slate roofs and ways down to the passage below the line (research/notes/stations_east.md
chapter 5; photographs 2012-2023)."""
from . import _station_art as art
from ._station import H, Station
from ._station_east import fence


def art_of(S):
    a = S.atlas
    near = ('じんりょう', 'Jinryō')
    art.name_signs(a, 'こうぞうじ', '高蔵寺', 'Kōzōji', '愛知県春日井市', near, ('じょうこうじ', 'Jōkōji'), '09', w=600)
    art.name_signs(a, 'こうぞうじ', '高蔵寺', 'Kōzōji', '愛知県春日井市', near, ('なかみずの', 'Naka-mizuno'), '09', w=600, key='aikan')
    AIKAN = ('岡崎', 'for Okazaki')
    art.way_sign(a, 'way6', left=('6', art.TAJIMI), w=520)
    art.way_sign(a, 'way5', left=('5', art.TAJIMI), w=520)
    art.way_sign(a, 'way3', left=('3', art.NAGOYA), w=420)
    art.way_sign(a, 'way2', left=('2', art.NAGOYA), w=420)
    art.way_sign(a, 'way1', left=('1', AIKAN), w=420)
    art.exit_sign(a, 'exit', [(0, 1, 'yellow', None, '出口', 'Exit')], w=480)
    art.exit_sign(a, 'exit_ac', [(0, 0.40, 'yellow', None, '出口', 'Exit'), (0.40, 1, 'white', None, '愛知環状鉄道のりかえ', 'Transfer to Aichi-kanjō Tetsudō')], w=640)
    art.exit_sign(a, 'esc', [(0, 1, 'yellow', None, 'エスカレーター', 'Escalator')], w=300)
    art.exit_sign(a, 'lift', [(0, 1, 'yellow', None, 'エレベーター', 'Elevator')], w=300)
    art.timetable(a, 'time_d', '高蔵寺', '高蔵寺', [('down', '多治見・中津川方面')], w=290, h=425)
    art.timetable(a, 'time_u', '高蔵寺', '高蔵寺', [('up', '名古屋方面')], w=290, h=425)
    art.poster_map(a, here='高蔵寺', w=400, h=270)
    art.info_poster(a, w=200, h=346)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 7, accent=(40, 110, 190), w=210, h=384)
    art.vending(a, 'drink2', 'ミドリ茶園', (30, 110, 70), 2, w=210, h=384)


def build():
    S = Station('kozoji', '高蔵寺', 17104, 17400, {'1': 't113', '2': 'up', '3': 't103', '5': 't111', '6': 'down'})
    art_of(S)
    st = S.st
    p56, p3, p12 = S.platform('5-6'), S.platform('3'), S.platform('1-2')

    def gable(P, half, over=0.3, base=4.28, ridge=4.95):
        def f(s):
            a, b = P.edges(s)
            m = (a + b) / 2
            h = min(half, (a - b) / 2 - 1.5)
            return [(a - over, base + 0.17), (m + h, base), (m, ridge), (m - h, base), (b + over, base + 0.17)]
        return f

    def flat_(P, over=0.35, up=4.5):
        def f(s):
            a, b = P.edges(s)
            m = (a + b) / 2
            return [(a - over, up + 0.08), (m, up - 0.06), (b + over, up + 0.08)]
        return f
    g56, g12 = gable(p56, 3.45), gable(p12, 2.75)
    f56, f12 = flat_(p56), flat_(p12)
    SL = dict(cover='slate', mat='slate_roof', under='slate_under', steel='steel_pale', foot='mortar', beam=(0.26, 0.14), column=0.32, half=True, purlins=3, fascia=0.10, thick=0.05)
    FO = dict(cover='folded', mat='roof_white', under='steel_pale', steel='steel_pale', foot='mortar', beam=(0.30, 0.15), column=0.30, purlins=2)

    # ---- platforms 5 and 6
    S.h = H
    hole = []
    m = lambda s: p56.mid(s)
    c = m(17232)
    hole.append(S.pit(p56, 17226, 17239.5, c + 2.55, c - 2.55, -1, [('stairs', c + 2.3, c + 0.35), ('down', c + 0.25, c - 0.95), ('up', c - 1.05, c - 2.25)], back='ad2'))
    c = m(17266)
    hole.append(S.pit(p56, 17259, 17272, c + 1.75, c - 1.75, 1, [('stairs', c + 1.5, c - 1.5)], back='ad3'))
    S.lift(17246.5, 17249.2, m(17248) - 1.3, m(17248) + 1.3, H + 2.75)
    S.floor(p56, 'east', 0.5, roofs=[(17182, 17384)], holes=hole)
    rows = lambda P, half, places: [(s, P.mid(s) + g * half) for s in places for g in (1, -1)]
    old = [17227 + 10 * i for i in range(11)]
    S.canopy([(17222, 17332)], g56, columns=rows(p56, 3.45, old), **SL)
    new = [17186, 17195, 17204, 17213, 17336.5, 17345.5, 17354.5, 17363.5, 17372.5, 17381]
    S.canopy([(17182, 17222), (17332, 17384)], f56, columns=[(s, p56.mid(s) + g * min(3.2, (p56.edges(s)[0] - p56.edges(s)[1]) / 2 - 1.6)) for s in new for g in (1, -1)], **FO)
    dress(S, p56, '65', [(17222, 17332, g56), (17182, 17222, f56), (17332, 17384, f56)], ('6', '5'), old)

    # ---- platforms 1 and 2
    hole = []
    c = p12.mid(17232)
    hole.append(S.pit(p12, 17226, 17239.5, c + 2.55, c - 2.55, -1, [('stairs', c + 2.3, c + 0.35), ('down', c + 0.25, c - 0.95), ('up', c - 1.05, c - 2.25)], back='ad4'))
    c = p12.mid(17266)
    hole.append(S.pit(p12, 17259, 17272, c + 1.75, c - 1.75, 1, [('stairs', c + 1.5, c - 1.5)], back='ad5'))
    S.lift(17246.5, 17249.2, p12.mid(17248) - 1.3, p12.mid(17248) + 1.3, H + 2.75)
    S.floor(p12, 'east', 0.5, roofs=[(17119, 17324)], holes=hole)
    old = [17175 + 9.2 * i for i in range(17)]
    S.canopy([(17170, 17324)], g12, columns=rows(p12, 2.75, old), **SL)
    S.canopy([(17119, 17170)], f12, columns=[(s, p12.mid(s) + g * 2.4) for s in (17122, 17131, 17140, 17149, 17158, 17167) for g in (1, -1)], **FO)
    dress(S, p12, '21', [(17170, 17324, g12), (17119, 17170, f12)], ('2', '1'), old, 'aikan')

    # ---- platform 3: narrow, with a wide middle
    S.h = H + p3.rail(17260)
    e3 = lambda s: p3.edges(s)[1]
    hole = [S.pit(p3, 17231, 17243, e3(17237) + 5.6, e3(17237) + 2.6, -1, [('stairs', e3(17237) + 5.35, e3(17237) + 2.85)], back='ad6')]
    S.lift(17282, 17284.7, e3(17283) + 3.2, e3(17283) + 5.8, S.h + 2.75)
    S.floor(p3, 'east', 0.52, roofs=[(17150, 17354)], holes=hole, wall=3)

    def y3(w, over=0.3):
        def f(s):
            a, b = p3.edges(s)
            c = b + 1.75
            r = S.h - H
            return [(b + min(a - b + 0.1, w), 4.66 + r), (c, 4.36 + r), (b + over, 4.56 + r)]
        return f

    def wide3(s):
        a, b = p3.edges(s)
        r = S.h - H
        return [(a - 0.1, 4.55 + r), (a - 1.9, 4.38 + r), ((a + b) / 2, 4.95 + r), (b + 1.75, 4.38 + r), (b + 0.3, 4.55 + r)]
    one = lambda places: [(s, e3(s) + 1.75) for s in places]
    S.canopy([(17150, 17180)], y3(4.2), columns=one((17153, 17161, 17169, 17177)), **FO)
    S.canopy([(17180, 17221.5)], y3(5.6), columns=one((17184, 17193, 17202, 17211, 17219)), **SL)
    two = [17226 + 9.2 * i for i in range(5)]
    S.canopy([(17222, 17272)], wide3, columns=[(s, o) for s in two for o in (e3(s) + 1.75, p3.edges(s)[0] - 1.9)], **SL)
    S.canopy([(17272, 17302)], lambda s: [(p3.edges(s)[0] - 0.1, 4.7 + S.h - H), (p3.mid(s), 4.6 + S.h - H), (e3(s) + 0.3, 4.7 + S.h - H)], columns=[(s, o) for s in (17275, 17287, 17299) for o in (e3(s) + 1.75, p3.edges(s)[0] - 1.2)], **FO)
    S.canopy([(17302, 17354)], y3(4.6), columns=one([17306 + 8.8 * i for i in range(6)]), **FO)
    S.fixtures(one((17153, 17161, 17169, 17177, 17184, 17193, 17202, 17211, 17219, *two, *(17306 + 8.8 * i for i in range(6)))), 0.32, 3, (0.62,))
    for s in (17158, 17190, 17226, 17262, 17296, 17328, 17350):
        S.number(s, e3(s) + 1.25, S.h + 2.62, '3', turn=0)
    for i in range(48):
        s = 17152 + 4.2 * i
        if s < 17353:
            S.lamp(s, e3(s) + 1.1, S.h + 3.0)
    for s in (17224, 17290):
        S.board(s, e3(s) + 2.6, S.h + 2.66, '3')
    for s in (17200, 17252, 17320):
        S.hung(s, e3(s) + 2.4, S.h + 2.72, 2.06, 0.57, 0.14, 'way3', 'way3', frame='aluminium', rods=0.4)
    for s in (17172, 17215, 17256, 17312, 17343):
        S.name_hang(s, e3(s) + 2.7, S.h + 2.45)
    S.hung(17229.6, e3(17230) + 4.1, S.h + 2.7, 2.3, 0.56, 0.14, 'exit', None, frame='plate_yellow', rods=0.4)
    S.hung(17279.5, e3(17280) + 4.5, S.h + 2.7, 1.45, 0.56, 0.14, 'lift', 'lift', frame='plate_yellow', rods=0.4)
    S.bench(17218, p3.edges(17218)[0] - 0.75, 4, 'steel_pale', turn=180)
    S.bench(17252, p3.edges(17252)[0] - 0.75, 4, 'seat_brown', turn=180)
    S.bench(17326, p3.edges(17326)[0] - 0.75, 3, 'seat_brown', turn=180)
    S.stand(17208, p3.edges(17208)[0] - 0.4, ['time_u', 'map'])
    S.machine(17292, p3.edges(17292)[0] - 0.8, 'drink1', turn=90)
    S.railing([(s, p3.edges(s)[0] - 0.15, S.h) for s in range(17150, 17357, 9)] + [(17355.5, p3.edges(17355)[0] - 0.15, S.h)], 1.1, 'steel_pale', 0.12, 1, 0.022, 2.0)
    S.doors(p3, 1, 0, 1, places=doors_of(st, 't103', 360, 1), bent=0.8)

    # ---- ends
    S.h = H
    ends(S, p56, 17179.6, 17385)
    ends(S, p12, None, 17328.5)
    for level in (0, 1):
        fence(st, level, 17135, 17178, lambda s: (p56.mid(s), H), 1.1, 'steel_brown', 2.0, 6, 0.01)
        fence(st, level, 17330, 17360, lambda s: (p12.edges(s)[1] + 0.3, H), 1.1, 'steel_pale', 2.0, 3, 0.01)
    S.doors(p56, 0, 17382, 1, bent=0.8)
    S.doors(p56, 1, 0, 1, places=doors_of(st, 't111', 389, 1), bent=0.8)
    S.doors(p12, 0, 17131.1, -1, bent=0.8)
    S.save()


def doors_of(st, track, front, way):
    """Doors of a train of ten cars whose nose stands at `front` metres of another track: numbers and places along the down track."""
    from ._station import DOORS
    t = st.tracks[track]
    down = st.down
    turn = 1 if t.at(front)[1][0] * down.at(17280)[1][0] + t.at(front)[1][1] * down.at(17280)[1][1] > 0 else -1
    return [(3 * c + d + 1, st.down.nearest(*[t.at(front - way * turn * (20 * c + DOORS[d]))[0][i] for i in (0, 2)])[0]) for c in range(10) for d in range(3)]


def ends(S, P, west, east):
    for s in (west, east):
        if s:
            a, b = P.edges(s)
            S.railing([(s, b + 1.3, S.h), (s, a - 1.3, S.h)], 1.05, 'plate_yellow', 0.13, 2, 0.02, 1.2)


def dress(S, P, order, roofs, numbers, old, second=None):
    """Lamps, boards and furniture of an island platform. numbers: (track on the left, track on the right)."""
    left, right = numbers
    L, R = (lambda s: P.edges(s)[0]), (lambda s: P.edges(s)[1])
    m = P.mid
    a, b = min(r[0] for r in roofs), max(r[1] for r in roofs)
    for s0, s1, prof in roofs:
        n = round((s1 - s0) / 4)
        for i in range(n):
            s = s0 + (s1 - s0) * (i + 0.5) / n
            for o in (L(s) - 1.1, R(s) + 1.1):
                S.lamp(s, o, S.under(prof(s), o) - 0.42)
    at = [s for s in old if s < b]
    half = 3.45 if P.spec['id'] == '5-6' else 2.75
    S.fixtures([(s, m(s) + half) for s in at], 0.32, 3, (0.62,))
    S.fixtures([(s, m(s) - half) for s in at], 0.32, 3, (-0.62,), shift=2)
    for s in at[::2]:
        S.number(s, m(s) + half + 0.42, S.h + 2.75, left)
        S.number(s, m(s) - half - 0.42, S.h + 2.75, right)
    for s in (17222.8, 17275):
        S.board(s, m(s), S.h + 2.78, order, w=2.3)
    S.hung(17225.4, m(17225), S.h + 2.32, 2.3, 0.30, 0.12, 'exit', None, frame='plate_yellow', rods=1.0)
    S.hung(17225.4, m(17225) - 2.2, S.h + 2.42, 1.1, 0.38, 0.12, 'esc', None, frame='plate_yellow', rods=1.0)
    S.hung(17273, m(17273), S.h + 2.32, 2.3, 0.30, 0.12, None, 'exit', frame='plate_yellow', rods=1.0)
    S.hung(17243, m(17243), S.h + 2.5, 1.45, 0.45, 0.12, 'lift', 'lift', frame='plate_yellow', rods=0.8)
    for s in (17200, 17300):
        S.hung(s, m(s) + 1.7, S.h + 2.72, 2.4, 0.55, 0.14, 'way' + left, 'way' + left, frame='aluminium', rods=0.5)
        S.hung(s + 1.2, m(s) - 1.7, S.h + 2.72, 2.4, 0.55, 0.14, 'way' + right, 'way' + right, frame='aluminium', rods=0.5)
    for s in (17192, 17212, 17286, 17318, 17352, 17374, 17140, 17160):
        if a + 3 < s < b - 3:
            S.name_hang(s, m(s) + 1.3, S.h + 2.45)
            S.name_hang(s + 4, m(s) - 1.3, S.h + 2.45, key='aikan' if second else 'name')
    for s in (17207, 17290):
        S.stand(s, m(s), ['time_u' if left == '2' else 'time_d', 'map', 'info'])
    c = 17312 if left == '6' else 17184
    for i in range(2):
        S.machine(c + 1.1 * i, m(c) + 0.42, ('drink1', 'drink2')[i], turn=-90)
        S.machine(c + 1.1 * i, m(c) - 0.42, ('drink2', 'drink1')[i], turn=90)
    S.bins(c + 2.4, m(c), n=2)
    for s in (c - 2.6, 17296, 17326, 17346, 17366, 17196, 17150, 17132):
        if a + 2 < s < b - 2:
            S.bench(s, m(s), 4, 'seat_brown', double=True)
    for s in (17216, 17308):
        S.camera(s, L(s) - 1.2, S.h + 3.0, 1)
        S.camera(s, R(s) + 1.2, S.h + 3.0, -1)
    S.extinguisher(17224.6, m(17224) + 2.9)
