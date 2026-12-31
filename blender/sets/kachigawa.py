"""勝川: two side platforms on a viaduct, steel portals from wall to wall with the roofs hung below them, louvred and glazed outer walls, and the empty bed
of the Johoku line between the platforms (research/notes/stations_west.md chapter 5; photographs 2012-2023)."""
from mathutils import Vector

from . import _station_art as art
from ._station import CONCRETE, H, LEVELS, Station
from ._station_east import UP, fence, flat, ibeam, slab

A, B = 8236.0, 8470.0
ROOF = (8286.5, 8409.5)
PORTALS = [8287, 8297.2, 8307.4, 8317.6, 8327.8, 8338, 8348.2, 8358.4, 8368.6, 8378.8, 8389, 8399.2, 8409.4, 8419.6, 8429.8, 8440, 8450.2, 8460.4]
MID = 7.7                                                               # from the track to the row of columns
WALL = 3.2                                                              # from the track to the wall outside
HIGH, SHOULDER, TOP = 6.95, 6.05, 6.1


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'かちがわ', '勝川', 'Kachigawa', '愛知県春日井市', ('しんもりやま', 'Shin-moriyama'), ('かすがい', 'Kasugai'), '06', w=640)
    art.way_sign(a, 'way1', left=('1', art.TAJIMI), w=520)
    art.way_sign(a, 'way2', left=('2', art.NAGOYA), w=520)
    art.exit_sign(a, 'exit', [(0, 1, 'yellow', None, '出口', 'Exit')], w=360)
    art.exit_sign(a, 'esc', [(0, 1, 'yellow', None, 'エスカレーター', 'Escalator')], w=330)
    art.exit_sign(a, 'lift', [(0, 1, 'yellow', None, 'エレベーター', 'Elevator')], w=330)
    art.timetable(a, 'time1', '勝川', '勝川', [('down', '多治見・中津川方面')], w=300, h=440)
    art.timetable(a, 'time2', '勝川', '勝川', [('up', '名古屋方面')], w=300, h=440)
    art.poster_map(a, here='勝川', w=440, h=300)
    art.info_poster(a, w=210, h=364)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 11, accent=(40, 110, 190), w=230, h=420)
    art.vending(a, 'drink2', '山の水', (238, 240, 242), 6, accent=(20, 80, 150), w=230, h=420)


class Side:
    """One of the two halves: x is measured from its track toward the middle of the station."""
    def __init__(self, S, P, g):
        self.S, self.P, self.g = S, P, g
        self.i = 0 if g < 0 else 1                                         # edge at the track

    def at(self, s, x):
        return self.P.edges(s)[self.i] + self.g * (x - 1.56)

    def turn(self, a):                                                     # what looks toward the track
        return a if self.g < 0 else a + 180

    def inner(self, s):
        return self.P.edges(s)[1 - self.i]


def build():
    S = Station('kachigawa', '勝川', A, B, {'1': 'down', '2': 'up'}, runs=False)
    art_of(S)
    st = S.st
    sides = (Side(S, S.platform('down'), -1), Side(S, S.platform('up'), 1))
    for q in sides:
        half(S, q)
    portals(S, *sides)
    middle(S, *sides)
    S.save()


def half(S, q):
    st, P, x, g = S.st, q.P, q.at, q.g
    n = '1' if g < 0 else '2'
    face = -1 if g < 0 else 1

    # ---- platform with the ways down
    def pit(s0, s1, x0, x1, mouth, parts, **more):
        a, b = x((s0 + s1) / 2, x0), x((s0 + s1) / 2, x1)
        o0, o1 = max(a, b), min(a, b)
        c = lambda t: x((s0 + s1) / 2, t)
        return S.pit(P, s0, s1, o0, o1, mouth, [(k, max(c(u), c(v)), min(c(u), c(v))) for k, u, v in (parts if g < 0 else parts[::-1])], glassy=True, wall='panel_white', **more)
    holes = [pit(8311.5, 8325.5, 4.0, 7.2, -1, [('stairs', 4.1, 7.1)], back='ad1'), pit(8350, 8363.5, 4.0, 6.9, 1, [('up', 4.15, 5.4), ('down', 5.5, 6.75)], back='ad2')]
    S.floor(P, 'kachigawa', 0.5, roofs=[ROOF], wall=CONCRETE, holes=holes, low=-0.4)
    S.blocks_across(P, 8456.0)
    S.lift(8339, 8341.8, x(8340, 4.5), x(8340, 7.0), H + 3.1, wall='panel_white', door=1)

    # ---- roof: a flat box over the columns and two thin wings that rise outward
    def wing(u, v, hu, hv):
        def f(s):
            r = [(x(s, u), hu), (x(s, v(s) if callable(v) else v), hv)]
            return r if r[0][0] > r[1][0] else r[::-1]
        return f
    deep = lambda s: abs(q.inner(s) - x(s, 0)) + 0.1
    for f in (wing(1.15, 6.7, 5.12, 4.72), wing(8.7, deep, 4.72, 4.86)):
        S.canopy([ROOF], f, 'folded', 'roof_white', 'steel_beige', 'steel_pale', columns=(), purlins=1, fascia=0.09, thick=0.05)
    for level in LEVELS:
        lo, hi = (6.7, 8.7) if g < 0 else (8.7, 6.7)
        st.sweep(level, *ROOF, lambda s: [(x(s, hi), 4.5), (x(s, lo), 4.5), (x(s, lo), 5.12), (x(s, hi), 5.12)], 'panel_white', 10.0)
        if level == 0:                                                      # fine boards of its underside
            for i in range(1, 10):
                e = 6.7 + 0.2 * i
                st.sweep(0, *ROOF, lambda s, e=e: [(x(s, e) - 0.007, 4.497), (x(s, e) + 0.007, 4.497), (x(s, e) + 0.007, 4.51), (x(s, e) - 0.007, 4.51)], 'steel_brown', 12.0)
            for e in (6.68, 8.72):                                          # the open joint beside it
                st.sweep(0, *ROOF, lambda s, e=e: [(x(s, e) - 0.02, 4.58), (x(s, e) + 0.02, 4.58), (x(s, e) + 0.02, 4.74), (x(s, e) - 0.02, 4.74)], 'paint_black', 12.0)
    under = lambda s, e: 5.12 - 0.40 * (e - 1.15) / 5.55
    for i in range(30):
        s = ROOF[0] + 2 + 4.1 * i
        S.lamp(s, x(s, 2.9), under(s, 2.9) - 0.34, 0.3)
        if i % 2 == 0:
            S.lamp(s, x(s, 9.0), 4.42, 0.25)
    for level in (0, 1):                                                    # rail that carries the lamps
        st.sweep(level, *ROOF, lambda s: [(x(s, 2.9) - 0.03, under(s, 2.9) - 0.31), (x(s, 2.9) + 0.03, under(s, 2.9) - 0.31), (x(s, 2.9) + 0.03, under(s, 2.9) - 0.26), (x(s, 2.9) - 0.03, under(s, 2.9) - 0.26)], 'steel_white', 12.0)
    row = [(s, x(s, MID)) for s in PORTALS]
    S.fixtures([c for c in row if c[0] < 8410], 0.36, 3, (-0.62 * g,), up=3.5, horn=4.05)
    for s in (8311.6, 8325.4, 8350.4, 8363.2):                              # second row beside the ways down
        for level in LEVELS:
            st.part(level, s).box((0, (H + 4.9) / 2, 0), (0.28, 4.9 - H, 0.28), 'steel_pale', matrix=st.frame(s, x(s, 3.86), 0))
        st.part(0, s).box((0, H + 0.03, 0), (0.5, 0.07, 0.5), 'concrete', matrix=st.frame(s, x(s, 3.86), 0))
        S.block(s - 0.2, s + 0.2, x(s, 3.86) - 0.2, x(s, 3.86) + 0.2)

    # ---- the inner edge: a concrete wall, farther on a black fence
    S.panel([(s, q.inner(s) - g * 0.10) for s in (8244, 8260, 8280, 8300, 8320, 8340, 8354)], -0.4, H + 1.22, 'concrete', 0.2, 'coping')
    for level in (0, 1):
        fence(st, level, 8355, 8456, lambda s: (q.inner(s) - g * 0.12, H), 1.38, 'paint_black', 2.0, 7, 9, 0.032)
    for a in range(8355, 8456, 8):
        b = min(a + 8, 8456)
        for dx, dy in ((0.05, 1.42), (-0.05, 1.42), (0, 1.47)):
            for level in (0, 1):
                st.part(level, (a + b) / 2).rod(st.point(a, q.inner(a) - g * 0.12 + dx, H + dy), st.point(b, q.inner(b) - g * 0.12 + dx, H + dy), 0.008, 'paint_black', 3)

    # ---- outside the track
    wall(S, q)

    # ---- signs
    for s in (8301, 8345.5, 8396):
        S.board(s, x(s, 4.4), 3.92, n, w=2.7, clock=False)
        S.clock(s, x(s, 4.4) + 1.72 * (1 if g < 0 else -1), 3.92, 0.60)
    for s in (8304.5, 8334.5, 8372, 8403):
        S.name_hang(s, x(s, 7.0), 3.62)
    for s in (8292, 8366.5, 8388):
        S.hung(s, x(s, 4.6), 3.92, 2.6, 0.57, 0.14, 'way' + n, 'way' + n, frame='aluminium', rods=0.45)
    S.hung(8309.6, x(8309, 5.6), 3.9, 1.8, 0.45, 0.12, 'exit', None, frame='plate_yellow', rods=0.5)
    S.hung(8337.4, x(8337, 5.6), 3.9, 1.65, 0.45, 0.12, 'lift', 'lift', frame='plate_yellow', rods=0.5)
    S.hung(8348.6, x(8348, 3.0), 4.0, 1.5, 0.42, 0.12, 'esc', None, frame='plate_yellow', rods=0.4)
    S.hung(8365.4, x(8365, 5.5), 3.9, 1.65, 0.45, 0.12, None, 'esc', frame='plate_yellow', rods=0.5)
    for s in (8299, 8346.5, 8392):
        S.stand(s, x(s, 6.6), ['time' + n, 'map'])
    S.stand(8382.5, x(8382, 7.0), ['map', 'info'])
    S.poster(8294, q.inner(8294) - g * 0.215, 2.0, 'info', 0.6, 1.04, 90 if g < 0 else -90)
    for i, s in enumerate((8330, 8344.5)):
        S.poster(s, q.inner(s) - g * 0.215, 1.85, f'ad{i + 3}', 1.35, 0.9, 90 if g < 0 else -90)

    # ---- furniture
    shelter(S, q, 8329.2, 8336.2)
    shelter(S, q, 8375.5, 8382)
    for i, k in enumerate(('drink1', 'drink2')):
        S.machine(8368.2 + 1.1 * i, x(8368, 8.4), k, turn=90 if g < 0 else -90)
    S.bins(8371.1, x(8371, 8.5), turn=90 if g < 0 else -90, n=3)
    S.cabinet(8306.5, x(8306, 8.1), 0.8, 1.7, 0.45, turn=90)
    for s in (8309.8, 8364.8):
        S.extinguisher(s, x(s, 7.3))
    for s in (8303, 8352, 8398):
        S.camera(s, x(s, 2.2), under(s, 2.2) - 0.25, 1)
        S.camera(s + 1, x(s, 2.2), under(s, 2.2) - 0.25, -1)
    for s in (8423.5, 8443.5):                                              # lamps on poles beyond the roof
        o = x(s, 5.2)
        for level in LEVELS:
            p, M = st.part(level, s), st.frame(s, o, H)
            p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 4.6, 0)), 0.045, 'steel_white', (12, 6, 4)[level])
            p.box((0, 4.62, 0), (0.62, 0.06, 0.16), 'steel_white', matrix=M)
        S.block(s - 0.12, s + 0.12, o - 0.12, o + 0.12)
    for s, d in ((8458.5, 1), (8244.4, -1)):                                # the ends are shut
        S.railing([(s, x(s, 1.75), H), (s, q.inner(s) - g * 0.1, H)], 1.3, 'steel_pale', 0.12, 2, 0.02, 1.6)
    S.doors(P, q.i, 8452 if g < 0 else 8252, 1 if g < 0 else -1, start=1.62)


def shelter(S, q, s0, s1):
    """Screen against the wind with a row of brown seats."""
    st, x = S.st, q.at
    m = (s0 + s1) / 2
    M = st.frame(m, x(m, 7.15), H)
    k = -q.g                                                               # toward the track (+x is left)
    long = s1 - s0
    for level in (0, 1):
        p = st.part(level, m)
        n = 4
        for i in range(n + 1):
            z = -long / 2 + long * i / n
            p.box((0, 1.2, z), (0.06, 2.4, 0.06), 'stainless', matrix=M)
        for y in (0.12, 1.05, 2.38):
            p.box((0, y, 0), (0.05, 0.05, long), 'stainless', matrix=M)
        p.box((0, 0.6, 0), (0.03, 0.86, long), 'panel_white', matrix=M)
        flat(p, [M @ Vector(c) for c in ((0, 1.08, -long / 2), (0, 1.08, long / 2), (0, 2.35, long / 2), (0, 2.35, -long / 2))], 'glass', both=True)
        for z in (-long / 2, long / 2):
            p.box((k * 1.15, 1.2, z), (0.06, 2.4, 0.06), 'stainless', matrix=M)
            for y in (0.12, 1.05, 2.38):
                p.box((k * 0.57, y, z), (1.15, 0.05, 0.05), 'stainless', matrix=M)
            p.box((k * 0.57, 0.6, z), (1.12, 0.86, 0.03), 'panel_white', matrix=M)
            flat(p, [M @ Vector(c) for c in ((0, 1.08, z), (k * 1.13, 1.08, z), (k * 1.13, 2.35, z), (0, 2.35, z))], 'glass', both=True)
    S.bench(m, x(m, 6.72), 8, 'seat_brown', turn=180 if q.g < 0 else 0, block=False)
    a, b = x(m, 6.0), x(m, 7.25)
    S.block(s0 - 0.05, s1 + 0.05, min(a, b), max(a, b))


def wall(S, q):
    """Outer wall. Low concrete at the west end, then louvres between blue grey posts with some bays of glass."""
    st, x, g = S.st, q.at, q.g
    o = lambda s, d=0.0: x(s, -WALL - d)                                    # d: outward
    box = lambda s, d0, d1, y0, y1: (lambda a, b: [(min(a, b), y0), (max(a, b), y0), (max(a, b), y1), (min(a, b), y1)])(o(s, d0), o(s, d1))
    for level in LEVELS:
        st.sweep(level, A, 8262, lambda s: box(s, 0, 0.22, -1.3, 1.35), 'concrete', 8.0)
        st.sweep(level, 8262, B, lambda s: box(s, -0.12, 0.30, -1.3, 0.92), 'concrete', 8.0)
        if level < 2:
            st.sweep(level, 8262, B, lambda s: box(s, -0.16, 0.34, 0.92, 0.99), 'coping', 8.0, shade=0.8)
        for y0, y1 in ((TOP - 0.24, TOP), (3.46, 3.62)):
            st.sweep(level, 8262, B, lambda s, y0=y0, y1=y1: box(s, 0.02, 0.2, y0, y1), 'portal_blue', 8.0)
    glass = ((8294, 8309, 'glass'), (8309, 8324, 'pale')) if g < 0 else ((8300, 8315, 'glass'), (8318, 8333, 'glass'))
    if g < 0:
        glass += ((8262, 8282, 'grid'),)
    bays = [(8262 + 2.04 * i, 8262 + 2.04 * (i + 1)) for i in range(102)]
    for a, b in bays:
        m = (a + b) / 2
        what = next((k for u, v, k in glass if u <= m <= v), 'louvre')
        for level in LEVELS:
            p = st.part(level, m)
            M = st.frame(m, 0, 0)
            put = lambda d0, d1, y0, y1, z0, z1, mat, shade=None: p.box((o(m, (d0 + d1) / 2), (y0 + y1) / 2, (z0 + z1) / 2), (abs(d1 - d0), y1 - y0, z1 - z0), mat, matrix=M, shade=shade)
            put(0.0, 0.2, 0.95, TOP, -1.02 - 0.07, -1.02 + 0.07, 'portal_blue' if what in ('louvre', 'grid') else 'steel_white')
            if what == 'louvre':
                if level == 2:
                    put(0.08, 0.10, 0.99, TOP - 0.2, -1.02, 1.02, 'louvre', 0.72)
                    continue
                k = 14 if level == 0 else 6
                for y0, y1 in ((1.04, 3.44), (3.66, TOP - 0.28)):
                    d = (y1 - y0) / k
                    for i in range(k):
                        y = y0 + d * i
                        c = [M @ Vector((o(m, e), h, z)) for e, h, z in ((0.04, y + d * 0.95, -1.0), (0.04, y + d * 0.95, 1.0), (0.17, y + d * 0.1, 1.0), (0.17, y + d * 0.1, -1.0))]
                        flat(p, c, 'louvre', both=True)
            elif what == 'grid':
                put(0.09, 0.10, 0.99, TOP - 0.2, -1.02, 1.02, 'membrane', 0.75)
                if level < 2:
                    for z in (-0.5, 0, 0.5):
                        put(0.03, 0.08, 0.99, TOP - 0.2, z - 0.02, z + 0.02, 'portal_blue')
                    for y in (2.2, 4.8):
                        put(0.02, 0.08, y, y + 0.06, -1.02, 1.02, 'portal_blue')
            elif what == 'pale':
                put(0.09, 0.10, 0.99, TOP - 0.2, -1.02, 1.02, 'membrane', 0.85)
                if level < 2:
                    for z in (-0.34, 0.34):
                        put(0.03, 0.08, 0.99, TOP - 0.2, z - 0.025, z + 0.025, 'steel_white')
            else:
                c = [M @ Vector((o(m, 0.1), y, z)) for y, z in ((0.99, -1.02), (0.99, 1.02), (TOP - 0.24, 1.02), (TOP - 0.24, -1.02))]
                flat(p, c, 'glass', both=True)
                put(0.0, 0.2, 0.95, TOP, -0.06, 0.06, 'steel_white')

    # bed of the track without ballast, with a kerb along the wall
    for level in LEVELS:
        lo, hi = lambda s: (x(s, -WALL + 0.02), -0.262, 3.0), lambda s: (x(s, 1.5), -0.262, 7.7)
        S.strip(level, A, B, *((hi, lo) if g < 0 else (lo, hi)), CONCRETE, 4, 0.24)
        st.sweep(level, A, B, lambda s: (lambda a, b: [(min(a, b), -0.27), (max(a, b), -0.27), (max(a, b), 0.02), (min(a, b), 0.02)])(x(s, -2.1), x(s, -WALL + 0.1)), 'concrete', 8.0, shade=0.72)
        st.sweep(level, A, B, lambda s: (lambda a, b: [(min(a, b), -1.5), (max(a, b), -1.5), (max(a, b), -0.30), (min(a, b), -0.30)])(x(s, -WALL - 0.3), x(s, 1.7)), 'concrete', 10.0)
        if level < 2:
            st.sweep(level, A, B, lambda s: (lambda a, b: [(min(a, b), -0.27), (max(a, b), -0.27), (max(a, b), -0.09), (min(a, b), -0.09)])(x(s, -1.72), x(s, -1.52)), 'concrete', 8.0, shade=0.55)


def portals(S, d, u):
    """Frames across both tracks. The wires hang from them, and the roofs."""
    st = S.st
    M0 = lambda s: st.frame(s, 0, 0)
    for s in PORTALS:
        line = [(d.at(s, -WALL - 0.1), SHOULDER), (d.at(s, -0.2), HIGH), (u.at(s, -0.2), HIGH), (u.at(s, -WALL - 0.1), SHOULDER)]
        for level in LEVELS:
            p, M = st.part(level, s), M0(s)
            for (a, h), (b, k) in zip(line, line[1:]):
                ibeam(p, M @ Vector((a, h, 0)), M @ Vector((b, k, 0)), 0.36, 0.26, 'portal_blue', plain=level > 0)
            for q in (d, u):
                c = q.at(s, MID)
                p.box((c, (H + HIGH) / 2, 0), (0.36, HIGH - H - 0.18, 0.36), 'portal_blue' if s > 8410 else 'steel_pale', matrix=M)
                p.box((q.at(s, -WALL - 0.1), (SHOULDER - 0.4) / 2, 0), (0.32, SHOULDER + 0.7, 0.30), 'portal_blue', matrix=M)
                if level == 0:
                    p.box((c, H + 0.05, 0), (0.62, 0.10, 0.62), 'concrete', matrix=M, bevel=0.012)
                    for x0, h0 in ((MID, HIGH), (-0.2, HIGH), (13.0, HIGH)):         # joints with their bolts
                        o = q.at(s, x0)
                        p.box((o + 0.75 * (1 if q.g < 0 else -1), h0 - 0.0, 0), (0.55, 0.39, 0.29), 'portal_blue', matrix=M, shade=0.9)
                    p.box((q.at(s, -1.5), HIGH - 0.42, 0.14), (0.12, 0.2, 0.02), 'plate_orange', matrix=M)
                if s < 8410 and level < 2:                                  # hangers of the roof
                    for x0, h1 in ((3.0, 5.1), (5.2, 4.96), (9.5, 4.95)):
                        ibeam(p, M @ Vector((q.at(s, x0), h1, 0)), M @ Vector((q.at(s, x0), HIGH - 0.18, 0)), 0.14, 0.12, 'portal_blue', M.to_3x3() @ Vector((1, 0, 0)), plain=True)
                    p.rod(M @ Vector((q.at(s, 5.2), 5.0, 0)), M @ Vector((q.at(s, MID), HIGH - 0.2, 0)), 0.03, 'portal_blue', 5)
                    p.rod(M @ Vector((q.at(s, 3.0), 5.2, 0)), M @ Vector((q.at(s, 5.2), HIGH - 0.2, 0)), 0.03, 'portal_blue', 5)
        for q in (d, u):
            S.block(s - 0.3, s + 0.3, q.at(s, MID) - 0.3, q.at(s, MID) + 0.3)
            for level in LEVELS[:2]:
                M = M0(s)
                for t in (-1.0,):
                    st.part(level, s).box((q.at(s, 0), -4.9, 0), (6.2, 7.0, 1.0), 'concrete', matrix=M, shade=0.9)
    for a, b in zip(PORTALS, PORTALS[1:]):
        for level in LEVELS:
            p = st.part(level, (a + b) / 2)
            for q in (d, u):
                ibeam(p, st.point(a, q.at(a, MID), HIGH - 0.02), st.point(b, q.at(b, MID), HIGH - 0.02), 0.30, 0.2, 'portal_blue', plain=level > 0)
                if b < 8411 and level < 2:
                    for x0, h in ((3.0, 5.34), (5.2, 5.2), (9.5, 5.1)):
                        ibeam(p, st.point(a, q.at(a, x0), h), st.point(b, q.at(b, x0), h), 0.18, 0.12, 'portal_blue', plain=True)


def middle(S, d, u):
    """The bed between the platforms, never given its rails."""
    st = S.st
    for level in LEVELS:
        S.strip(level, 8244, B, lambda s: (u.inner(s), 0.12, 1.0), lambda s: (d.inner(s), 0.12, 9.0), CONCRETE, 4, 0.42, step=8.0)
        for q in (d, u):                                                    # low kerbs along both sides
            st.sweep(level, 8244, B, lambda s, q=q: (lambda a, b: [(min(a, b), 0.1), (max(a, b), 0.1), (max(a, b), 0.36), (min(a, b), 0.36)])(q.inner(s) + q.g * 0.02, q.inner(s) + q.g * 0.42), 'concrete', 10.0)
        slab(st, level, 8243.8, 8244.1, u.inner(8244), d.inner(8244), -1.4, 0.12, 'concrete')
    for level in (0, 1):
        fence(st, level, 8456.2, 8456.4, lambda s: (d.inner(s) if s < 8456.3 else u.inner(s), 0.12), 1.8, 'net_green', 40.0, 5, 6, 0.03)
    for i in range(6):
        a, b = u.inner(8244) + (d.inner(8244) - u.inner(8244)) * i / 5, 0
        st.part(0, 8244).rod(st.point(8244, a, 0.12), st.point(8244, a, 1.9), 0.03, 'net_green', 6)
