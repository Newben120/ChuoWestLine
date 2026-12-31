"""千種: one island platform in the cutting, an M-shaped roof on two rows of beige posts, lift and footbridge at the Nagoya end, the way down to the
subway, the noodle stand, and the retaining walls on both sides (research/notes/stations_west.md chapter 2; photographs 2020-2022)."""
import math

from mathutils import Vector

from . import _station_art as art
from ._station import CONCRETE, H, LEVELS, Station
from ._station_east import UP, fence, flat, ibeam, slab, window
from .lineside_kit import Land, mossy, tufts

ROOF = (783.5, 964.5)
BRIDGE = (768.5, 773.5)
DECK = 6.15


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'ちくさ', '千種', 'Chikusa', '名古屋市千種区', ('つるまい', 'Tsurumai'), ('おおぞね', 'Ōzone'), '03', city=True, w=640)
    art.way_sign(a, 'way21', left=('2', art.TAJIMI), right=('1', art.NAGOYA), w=860)
    art.way_sign(a, 'way1', left=('1', art.NAGOYA), w=430)
    art.exit_sign(a, 'exit', [(0, 0.5, 'yellow', None, '↑ 出口', 'Exit'), (0.5, 1, 'yellow', None, 'エレベーター', 'Elevator')], w=600)
    art.exit_sign(a, 'subway', [(0, 0.36, 'yellow', None, '↓ 出口', 'Exit'), (0.36, 1, 'white', None, '地下鉄のりかえ', 'Transfer to Subway')], w=640)
    art.timetable(a, 'time2', '千種', '千種', [('down', '多治見・中津川方面')], w=290, h=425)
    art.timetable(a, 'time1', '千種', '千種', [('up', '名古屋方面')], w=290, h=425)
    art.poster_map(a, here='千種', w=400, h=270)
    art.info_poster(a, w=200, h=346)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 41, accent=(40, 110, 190), w=210, h=384)
    art.vending(a, 'drink2', 'ミドリ茶園', (40, 120, 80), 42, w=210, h=384)

    def noodles(d, w, h):                                                   # invented name over the stand
        art.box(d, 0, 0, w, h, (247, 248, 246))
        art.box(d, 0, h * 0.78, w, h, (120, 190, 214))
        art.text(d, (w * 0.5, h * 0.40), 'そば・きしめん', 'bold', h * 0.50, (24, 40, 74), spacing=0.12)
        art.text(d, (w * 0.90, h * 0.89), '立喰処', 'bold', h * 0.17, (255, 255, 255))
    a.draw('noodles', 560, 92, noodles)

    def corner(d, w, h):
        art.box(d, 0, 0, w, h, (22, 128, 126))
        art.text(d, (w * 0.5, h * 0.5), '自販機コーナー', 'bold', h * 0.52, (250, 250, 250), spacing=0.05)
    a.draw('corner', 300, 60, corner)

    def tickets(d, w, h):
        art.box(d, 0, 0, w, h, (236, 233, 224))
        for j in range(5):
            for i in range(3):
                x, y = w * (0.10 + 0.28 * i), h * (0.10 + 0.13 * j)
                art.box(d, x, y, x + w * 0.24, y + h * 0.10, ((206, 60, 44), (238, 190, 60), (60, 120, 90))[(i + j) % 3])
        art.box(d, w * 0.12, h * 0.80, w * 0.88, h * 0.90, (40, 40, 44))
    a.draw('tickets', 100, 170, tickets)


def build():
    S = Station('chikusa', '千種', 704, 1004, {'1': 'up', '2': 'down'})
    art_of(S)
    st = S.st
    P = S.platform('1-2')
    L, R, m = (lambda s: P.edges(s)[0]), (lambda s: P.edges(s)[1]), P.mid
    c = m(835)
    hole = S.pit(P, 829, 842, c + 2.35, c - 2.35, 1, [('stairs', c + 2.1, c - 2.1)], wall='tile_pale', shaft='wall_cream', parapet='tile_pale', high=1.0, back='ad3', depth=4.8)
    S.floor(P, 'chikusa', 0.5, roofs=[(774, ROOF[1])], holes=[hole])
    S.panel([(828.9, c + 2.35), (828.9, c - 2.35)], H, H + 0.72, 'brick', 0.2, 'stainless')
    S.panel([(828.9, c + 2.4), (828.9, c - 2.4)], H + 0.74, H + 1.02, 'stainless', 0.24)
    for s in P.use:
        S.blocks_across(P, s, 0.95)

    # ---- roof
    half = lambda s: min(2.8, (L(s) - R(s)) * 0.275)

    def shape(s):
        a, b, k, w = L(s), R(s), m(s), half(s)
        return [(a + 0.12, 5.10), (k + w, 4.42), (k, 5.26), (k - w, 4.42), (b - 0.12, 5.10)]
    cols = [789 + 8 * i for i in range(22)]
    rows = [(s, m(s) + g * half(s)) for s in cols for g in (1, -1)]
    look = dict(cover='folded', mat='roof_white', under='steel_beige', steel='steel_taupe', foot='mortar', beam=(0.24, 0.13), column=0.22, purlins=3, thick=0.05)
    S.canopy([ROOF], shape, columns=rows, half=True, fascia=0.12, tops=[(790, 793.5), (829.5, 840.5)], **look)
    for lo, hi in ((0, 1), (3, 4)):                                          # beside the stairs only the wings go on
        S.canopy([(762, ROOF[0])], lambda s, lo=lo, hi=hi: [shape(s)[lo], shape(s)[hi]], columns=[(s, shape(s)[1 if lo == 0 else 3][0]) for s in (764, 773.4, 781.5)], fascia=0.12, **look)
    for i, (s, o) in enumerate(rows):                                       # slender posts of several bars, with a pipe
        for level in (0, 1):
            ibeam(st.part(level, s), st.point(s - 0.26, o, H), st.point(s - 0.26, o, 4.35), 0.16, 0.14, 'steel_taupe', (st.point(s + 1, o, 0) - st.point(s, o, 0)).normalized(), plain=level > 0)
    n = 46
    for i in range(n):
        s = ROOF[0] + 2 + (ROOF[1] - ROOF[0] - 4) * i / (n - 1)
        for g in (1, -1):
            o = m(s) + g * (half(s) + 0.95)
            S.lamp(s, o, S.under(shape(s), o) - 0.52, 0.45)
        if i % 3 == 1:
            S.lamp(s, m(s), 4.45, 0.6)
    S.fixtures(rows[::2], 0.24, 3, (0.62,), up=3.45, horn=3.95)
    S.fixtures(rows[1::2], 0.24, 3, (-0.62,), up=3.45, horn=3.95, shift=2)
    for s, o in rows[2::6]:
        S.poster(s, o, H + 2.0, 'mind', 0.27, 1.35, 0, z=-0.13)
        S.poster(s, o, H + 2.0, 'mind', 0.27, 1.35, 180, z=-0.13)

    up_end(S, P, shape)

    # ---- signs
    for s in (816, 872, 931):
        S.board(s, m(s), 3.92, '21')
    for s in (800, 822, 852, 868, 886, 912, 944):
        S.name_hang(s, m(s) + 1.2 * (1 if int(s) % 4 else -1), 3.58)
    for s in (806, 860, 918, 950):
        S.hung(s, m(s), 3.95, 4.2, 0.57, 0.14, 'way21', None, frame='aluminium', rods=0.6)
    S.hung(787.5, m(787), 3.92, 2.9, 0.55, 0.14, None, 'exit', frame='plate_yellow', rods=0.6)
    S.hung(845.5, m(845), 3.92, 3.4, 0.58, 0.14, None, 'subway', frame='aluminium', rods=0.6)
    for s in (884, 940):
        S.number(s, m(s) + half(s) + 0.7, 3.62, '2')
        S.number(s, m(s) - half(s) - 0.7, 3.62, '1')
    for s in (855.5, 926):
        S.stand(s, m(s) + 0.6, ['time2', 'time1', 'map'])
    S.stand(796, m(796), ['map', 'info'])
    S.clock(907.5, m(907), 3.7)

    # ---- furniture
    for s in (858, 864.5, 883.5, 910.5, 920.5, 936, 947.5):
        S.bench(s, m(s), 4, 'plastic_orange', double=True)
        M = st.frame(s, m(s), H)
        for z in (-0.7, 0.7):
            st.part(0, s).box((0, 0.7, z), (0.04, 1.4, 0.04), 'stainless', matrix=M)
        S.poster(s, m(s), H + 1.2, f'ad{int(s) % 6 + 1}', 1.5, 0.5, 90, z=-0.02)
        S.poster(s, m(s), H + 1.2, f'ad{int(s + 3) % 6 + 1}', 1.5, 0.5, -90, z=-0.02)
    S.cabinet(828.3, m(828) + 1.7, 0.5, 1.75, 0.45, turn=180)               # defibrillator in front of the bricks
    st.part(0, 828).box((0, 1.32, -0.24), (0.36, 0.42, 0.02), 'plate_orange', matrix=st.frame(828.3, m(828) + 1.7, H))
    for i, k in enumerate(('drink1', 'drink2')):
        S.machine(874.5 + 1.1 * i, m(875), k, turn=90)
        S.machine(874.5 + 1.1 * i, m(875) - 0.8, ('drink2', 'drink1')[i], turn=-90)
    S.bins(877, m(877), n=3)
    for s in (846, 888.5, 953):
        S.extinguisher(s, m(s) + 0.3)
    for s in (795, 850, 902, 956):
        S.camera(s, L(s) - 1.35, 4.1, 1)
        S.camera(s, R(s) + 1.35, 4.1, -1)
    noodle_stand(S, P)

    # ---- open ends: lamps, hut, rail
    for s in (742, 754.5, 974, 986):
        o = m(s) + 0.3
        for level in LEVELS:
            p, M = st.part(level, s), st.frame(s, o, H)
            p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 4.8, 0)), 0.075, 'pole_grey', (12, 6, 4)[level], r2=0.055)
            p.box((0, 4.86, 0.12), (0.26, 0.14, 0.5), 'pole_grey', matrix=M)
        S.block(s - 0.12, s + 0.12, o - 0.12, o + 0.12)
    k = m(968.5)
    for level in LEVELS:
        slab(st, level, 966.5, 970.5, k - 1.65, k + 1.65, H, H + 3.2, 'panel_white')
        slab(st, level, 966.3, 970.7, k - 1.85, k + 1.85, H + 3.2, H + 3.4, 'steel_rust')
        slab(st, level, 971.3, 972.6, k - 0.9, k + 0.9, H, H + 1.5, 'pole_grey', 1.2)
    st.part(0, 970.5).box((0.4, 1.0, 0.02), (0.85, 2.0, 0.04), 'pole_grey', matrix=st.frame(970.5, k, H))
    S.block(966.2, 972.8, k - 1.9, k + 1.9)
    for s in (756.4, 979.6):
        S.railing([(s, R(s) + 1.4, H), (s, L(s) - 1.4, H)], 1.05, 'steel_pale', 0.0, 2, 0.02, 1.4)
    S.railing([(992.7, R(992) + 0.3, H), (992.7, L(992) - 0.3, H)], 1.05, 'steel_pale', 0.0, 2, 0.02, 1.4)
    S.doors(P, 0, 968, 1, start=1.62)
    S.doors(P, 1, 767.6, -1, start=1.62)
    walls(S)
    S.save()


def up_end(S, P, shape):
    """Lift, footbridge and the stairs up to it."""
    st, m = S.st, P.mid
    a, b = BRIDGE
    c = m(779) - 0.35
    line = S.climb(785.4, 773.6, c + 2.45, c - 2.45, H, DECK, rest=1.2, mat='concrete', middle=True)
    S.housing(line, c + 2.45, c - 2.45, 782.6, wall='panel_white', roof='panel_grey', clear=2.7, sill=0.75, least=5.35)
    S.lift(763.6, 768.4, m(766) + 1.55, m(766) - 1.55, DECK + 4.6, door=-1)
    left, right = c + 2.9, -27.5
    for level in LEVELS:
        slab(st, level, a, b, right, left, DECK - 0.75, DECK, 'wall_cream', 0.92)
        slab(st, level, a, b, right, left, DECK, DECK + 1.15, 'wall_cream')
        slab(st, level, a, b, right, left, DECK + 2.25, DECK + 2.6, 'wall_cream')
        slab(st, level, a - 0.25, b + 0.25, right, left + 0.25, DECK + 2.6, DECK + 2.78, 'panel_grey', 0.85)
        slab(st, level, a + 0.12, b - 0.12, right, left - 0.1, DECK + 1.1, DECK + 2.3, 'room_dark', 1.6)
        for s, turn, g in ((a, 180, -1), (b, 0, 1)):
            n = round((left - right) / 2.05)
            for i in range(n + 1):
                o = right + (left - right) * i / n
                st.part(level, s).box((o, DECK + 1.7, -g * 0.08), (0.16 if i % 2 == 0 else 0.07, 1.12, 0.16), 'wall_cream', matrix=st.frame(s, 0, 0))
            q = [st.point(s - g * 0.06, o, h) for o, h in ((right, DECK + 1.15), (left, DECK + 1.15), (left, DECK + 2.25), (right, DECK + 2.25))]
            flat(st.part(level, s), q, 'glass', both=True)
        for o in (P.edges(771)[1] + 1.35, -15.9):                           # what carries it
            for s in (a + 0.6, b - 0.6):
                st.part(level, s).box((0, (DECK - 0.75) / 2 - 0.3, 0), (0.42, DECK - 0.15, 0.42), 'wall_cream', shade=0.9, matrix=st.frame(s, o, 0))
    for s in (a, b):
        S.block(s - 0.9, s + 0.9, P.edges(771)[1] + 1.1, P.edges(771)[1] + 1.6)


def noodle_stand(S, P):
    st, m = S.st, P.mid
    a, b = 890.0, 905.0
    w = 1.5
    k = m((a + b) / 2)
    st_ = st.frame((a + b) / 2, k, H)
    long = b - a
    n = 9
    for level in LEVELS:
        p = st.part(level, (a + b) / 2)
        p.box((0, 2.56, 0), (2 * w + 0.12, 0.42, long + 0.1), 'paint_black', matrix=st_)
        p.box((0, 2.80, 0), (2 * w - 0.1, 0.08, long - 0.1), 'panel_grey', matrix=st_)
        if level == 2:
            p.box((0, 1.2, 0), (2 * w, 2.4, long), 'room_dark', matrix=st_, shade=2.0)
            continue
        for g in (-1, 1):
            for i in range(n + 1):
                p.box((g * w, 1.2, -long / 2 + long * i / n), (0.08, 2.4, 0.08), 'paint_black', matrix=st_)
            p.box((g * w, 0.42, 0.9), (0.05, 0.84, long - 1.8), 'panel_white', matrix=st_)
            p.box((g * w, 0.9, 0.9), (0.07, 0.07, long - 1.8), 'paint_black', matrix=st_)
            q = [st_ @ Vector(v) for v in ((g * w, 0.93, -long / 2 + 1.7), (g * w, 0.93, long / 2), (g * w, 2.36, long / 2), (g * w, 2.36, -long / 2 + 1.7))]
            flat(p, q, 'glass', both=True)
            p.box((g * (w - 0.35), 1.02, 1.2), (0.5, 0.05, long - 3.4), 'paint_black', matrix=st_)            # counters inside
        for z in (long / 2, -long / 2 + 1.7):
            p.box((0, 1.2, z), (2 * w, 2.4, 0.05), 'panel_white' if z < 0 else 'paint_black', matrix=st_)
        p.box((0, 0.02, 0), (2 * w, 0.04, long), 'paint_black', matrix=st_)
        p.box((0, 0.65, 1.6), (0.9, 1.2, long * 0.45), 'stainless', matrix=st_)                               # kitchen
        p.box((0, 1.85, 1.6), (1.1, 0.35, long * 0.45), 'panel_white', matrix=st_, shade=1.2)
    for i in range(4):
        S.lamp(a + 3 + 3.4 * i, k, H + 2.30, 0.05)
    for t in (90, -90):
        g = 1 if t == -90 else -1
        S.poster((a + b) / 2 + 1.0, k + g * (w + 0.07), H + 2.56, 'noodles', 2.5, 0.41, t, z=-0.01)
    S.poster(a, k, H + 2.56, 'corner', 2.0, 0.40, 0, z=-0.06)
    S.poster(b, k, H + 2.56, 'noodles', 2.5, 0.41, 180, z=-0.06)
    S.machine(a + 0.55, k + 0.86, 'drink1', turn=0, block=False)
    S.machine(a + 0.55, k - 0.30, 'drink2', turn=0, block=False)
    S.cabinet(a + 0.5, k - 1.15, 0.6, 1.75, 0.5, turn=0, block=False)
    S.poster(a + 0.24, k - 1.15, H + 0.95, 'tickets', 0.56, 1.4, 0, z=-0.01)
    S.block(a - 0.05, b + 0.05, k - w - 0.1, k + w + 0.1)


def walls(S):
    """Retaining walls: high and nearly upright on the right, with a pitched slope and a fence above; low and leaning on the left."""
    st = S.st
    land = Land(st.s0, st.s1, st.tracks)
    up = st.tracks['up']
    u = lambda s: -up.nearest(*st.down.at(s)[0][::2])[1]
    paint = mossy(st)
    g = lambda s, o: (lambda h: h if h == h else 0.0)(land.at(s, o))
    # right: 706-1000
    high = lambda s: 3.7 + 0.25 * math.sin(s * 0.013)
    toe = lambda s: u(s) - 3.32

    def right(s):
        t, h = toe(s), high(s)
        q = [(t, -0.95), (t - 0.10, 1.2), (t - 0.24, h), (t - 0.24, h + 0.16), (t - 0.62, h + 0.16), (t - 0.62, h + 0.02)]
        rise = [t - 0.62 - d for d in (1.4, 3.0, 4.8)]
        for i, o in enumerate(rise):
            q.append((o, max(h + 0.02 + (0.9, 2.0, 3.0)[i], g(s, o) + 0.12)))
        q.append((rise[-1] - 2.2, g(s, rise[-1] - 2.2) + 0.08))
        return q
    for level, step in ((0, 2.5), (1, 6.0), (2, 12.0)):
        for a, b in ((706, 790), (822, 1000)):
            kw = dict(step=step, closed=False)
            st.sweep(level, a, b, lambda s: right(s)[:3], 'wall_old', shade=paint, **kw)
            st.sweep(level, a, b, lambda s: right(s)[2:6], 'concrete', shade=0.62, **kw)
            st.sweep(level, a, b, lambda s: right(s)[5:9], 'wall_old', shade=lambda v: 0.95 + 0.35 * math.sin(v.x * 1.3) * math.sin(v.z * 1.1), **kw)
            st.sweep(level, a, b, lambda s: right(s)[8:], 'grass', shade=0.95, **kw)
        for o0, w0, h0, h1, r in ((0.5, 0.0, -0.6, -0.6, 0.07),):           # pipe along the foot
            for a in range(706, 1000, 8):
                st.part(level, a + 4).rod(st.point(a, toe(a) + 0.42, -0.28), st.point(min(a + 8, 1000), toe(min(a + 8, 1000)) + 0.42, -0.28), 0.06, 'pole_grey', (8, 5, 3)[level], caps=False)
    k = 0
    for i in range(29):                                                     # joints and drains
        s = 709 + 10 * i
        if 786 < s < 826:
            continue
        for level in (0, 1):
            p = st.part(level, s)
            f = lambda q, h: st.point(q, toe(q) - 0.10 * (h + 0.95) / 2.15 + 0.008, h)
            p.loft([[f(s, -0.9), f(s + 0.035, -0.9)], [f(s, high(s)), f(s + 0.035, high(s))]], 'paint_black', shade=2.0, closed=False)
        for j in range(1, 4):
            for h in (0.5, 2.0):
                q = s + 2.5 * j
                c = st.point(q, toe(q) - 0.08, h)
                st.part(0, q).rod(c, c + (st.point(q, toe(q) + 1, h) - c).normalized() * 0.12, 0.035, 'pole_grey', 8)
    for level in (0, 1):
        for a, b in ((708, 766), (775, 790), (824, 998)):
            fence(st, level, a, b, lambda s: (right(s)[8][0] - 0.3, right(s)[8][1] - 0.05), 1.5, 'net_green', 2.0, 6, 4, 0.03)
    # left: 818-923, earth and a green fence behind it
    def low(s):
        h = 1.55 * min(1, max(0.05, (s - 816) / 6), max(0.05, (925 - s) / 6))
        t = 3.55
        return [(t + 7.0, g(s, t + 7.0) - 0.15), (t + 3.6, max(h + 0.1, g(s, t + 3.6) + 0.06)), (t + 0.98, h + 0.12), (t + 0.98, h + 0.10), (t + 0.70, h + 0.10), (t + 0.62, h), (t, -0.95)]
    for level, step in ((0, 2.5), (1, 6.0), (2, 12.0)):
        kw = dict(step=step, closed=False)
        st.sweep(level, 818, 923, lambda s: low(s)[5:], 'wall_old', shade=paint, **kw)
        st.sweep(level, 818, 923, lambda s: low(s)[2:6], 'concrete', shade=0.8, **kw)
        st.sweep(level, 818, 923, lambda s: low(s)[:3], 'grass', shade=0.95, **kw)
        if level < 2:
            fence(st, level, 820, 921, lambda s: (low(s)[1][0], low(s)[1][1] - 0.05), 1.5, 'net_green', 2.0, 6, 4, 0.03)
            fence(st, level, 756, 772, lambda s: (7.4, g(s, 7.4)), 1.5, 'net_green', 2.0, 6, 4, 0.03)
            fence(st, level, 923, 1000, lambda s: (7.4, g(s, 7.4)), 1.5, 'net_green', 2.0, 6, 4, 0.03)
    tufts(st, 0, 822, 1000, lambda s: (toe(s) - 0.9, high(s) + 0.1), each=1.1, high=0.5, seed=5)
    tufts(st, 0, 820, 921, lambda s: (4.9, 1.6), each=0.5, high=0.8, seed=6)
    tufts(st, 0, 925, 998, lambda s: (4.6, -0.5), each=0.6, high=0.7, seed=7)
    tufts(st, 0, 706, 768, lambda s: (4.4, -0.6), each=0.8, high=0.7, seed=8)
    # boards along the walls, facing the platform
    for i, s in enumerate((727, 846, 856.5, 868, 880, 893, 906, 919, 932)):
        S.hung_board(s, toe(s) + 0.42, 2.0, f'ad{i % 6 + 1}', 3.0, 2.0, 1, -0.9)
    for i, s in enumerate((928, 941, 954)):
        S.hung_board(s, 5.6, 1.4, f'ad{(i + 2) % 6 + 1}', 3.0, 2.0, -1, -0.7)
    # building on the left at the Nagoya end
    for level in LEVELS:
        slab(st, level, 744.5, 753.5, 3.75, 9.0, -0.9, 3.7, 'wall_cream', 0.85)
        slab(st, level, 744.3, 753.7, 3.6, 9.2, 3.7, 3.9, 'wall_cream', 0.7)
        M = st.frame(749, 3.75, 0, turn=-90)
        p = st.part(level, 749)
        for x in (-3.4, 0.4):
            window(p, M, x, 0.9, 1.5, 1.0, 2, 1, 'steel_rust', 0.05, 0.05, level)
        for x in (-3.3, 1.9):
            window(p, M, x, 2.75, 1.1, 0.4, 4, 1, 'pole_grey', 0.05, 0.05, level)
