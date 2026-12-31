"""新守山: two island platforms with a gravel field between them, V-shaped roofs on one row of columns and a housing over the ways down at the far end
(research/notes/stations_west.md chapter 4; photographs 2020-2023)."""
from mathutils import Matrix, Vector

from . import _station_art as art
from ._station import CONCRETE, EDGE, H, LEVELS, Station
from ._station_east import UP, fence, flat, slab

ROOF = (5405.5, 5530.5)
HOUSE = (5530.5, 5547.0)


def art_of(S):
    a = S.atlas
    art.name_signs(a, 'しんもりやま', '新守山', 'Shin-moriyama', '名古屋市守山区', ('おおぞね', 'Ōzone'), ('かちがわ', 'Kachigawa'), '05', city=True, w=640)
    art.upright_name(a, 'しんもりやま')
    for n, to in (('1', art.TAJIMI), ('2', art.TAJIMI), ('3', art.NAGOYA), ('4', art.NAGOYA)):
        art.way_sign(a, 'way' + n, left=(n, to), w=430)
    art.exit_sign(a, 'exit', [(0, 0.55, 'yellow', None, '↑ エレベーター', 'Elevator'), (0.55, 1, 'yellow', None, '↓ 出口', 'Exit')], w=560)
    art.timetable(a, 'time_d', '新守山', '新守山', [('down', '多治見・中津川方面')], w=290, h=425)
    art.timetable(a, 'time_u', '新守山', '新守山', [('up', '名古屋方面')], w=290, h=425)
    art.poster_map(a, here='新守山', w=400, h=270)
    art.info_poster(a, w=200, h=346)
    art.adverts(a)
    art.vending(a, 'drink1', 'アオゾラ飲料', (244, 245, 246), 21, accent=(40, 110, 190), w=210, h=384)


def build():
    S = Station('shinmoriyama', '新守山', 5262, 5562, {'1': 't012', '2': 'down', '3': 't023', '4': 'up'}, runs=False)
    art_of(S)
    st = S.st
    a, b = S.platform('1-2'), S.platform('3-4')
    island(S, a, ('1', '2'), 'time_d', 5530, {0: 5530, 1: 5530}, 1)
    island(S, b, ('3', '4'), 'time_u', 5330, {0: 5330, 1: 5330}, -1)
    # stones between the platforms: kerbs of the sidings that were there
    lay = lambda o, d: (lambda s: (o(s), -0.36, d))
    near, far = (lambda s: -2.75), (lambda s: b.edges(s)[0] + EDGE + 2.75)
    for level in LEVELS:
        S.strip(level, 5264, 5560, lay(far, 6.0), lay(near, 0.0), CONCRETE, 9, 0.5, step=8.0)
    for level in (0, 1):
        for o0, o1, s0, s1 in ((-4.3, -4.42, 5290, 5540), (-8.6, -8.72, 5278, 5470)):
            st.sweep(level, s0, s1, [(o1, -0.5), (o0, -0.5), (o0, -0.14), (o1, -0.14)], 'concrete', 12.0, shade=0.8)
        fence(st, level, 5270, 5556, lambda s: (a.edges(s)[0] + 6.6, -0.3), 1.5, 'net_green', 2.0, 7, 5, 0.025)
        for h in (0.55, 1.05):                                              # white guard rail above the slope on the right
            for s in range(5276, 5548, 8):
                c = lambda q: st.point(q, b.edges(q)[1] - 5.3, h - 0.1)
                st.part(level, s + 4).rod(c(s), c(s + 8), 0.03, 'steel_white', 6 if level == 0 else 3)
        for s in range(5276, 5552, 2 if level == 0 else 4):
            c = st.point(s, b.edges(s)[1] - 5.3, -0.4)
            st.part(level, s).rod(c, c + UP * 1.4, 0.03, 'steel_white', 6 if level == 0 else 3)
    S.save()


def island(S, P, numbers, time, front, noses, way):
    st = S.st
    L, R = (lambda s: P.edges(s)[0]), (lambda s: P.edges(s)[1])
    m = P.mid
    left, right = numbers

    # ---- platform, the ways down in their housing
    c = m(5538)
    lo, hi = R(5538) + 0.86, L(5538) - 0.86                                 # inside of the housing
    part = lo + (hi - lo) * 0.56                                            # the flat way lies on the left, the stairs on the right
    hole = S.pit(P, 5532.2, 5542.5, part, lo - 0.02, -1, [('stairs', part - 0.1, lo + 0.08)], high=1.05, wall='panel_white', run=9.6, back='ad4', depth=5.0)
    S.floor(P, 'shin', 0.5, roofs=[ROOF, HOUSE], use=(5313, 5530), holes=[hole], low=-0.9)
    S.blocks_across(P, 5313, 0.85)
    for level in LEVELS:
        for o, d in ((lo, -1), (hi, 1)):
            st.sweep(level, HOUSE[0], HOUSE[1], [(min(o, o + d * 0.14), H), (max(o, o + d * 0.14), H), (max(o, o + d * 0.14), 4.42), (min(o, o + d * 0.14), 4.42)], 'panel_white', 6.0)
            for h in (0.9, 1.8, 2.7):
                if level == 0:
                    st.sweep(0, *HOUSE, [(o + d * 0.14 - 0.008, H + h), (o + d * 0.14 + 0.008, H + h), (o + d * 0.14 + 0.008, H + h + 0.015), (o + d * 0.14 - 0.008, H + h + 0.015)], 'panel_grey', 6.0)
        slab(st, level, HOUSE[1] - 0.14, HOUSE[1], lo, hi, H, 4.42, 'panel_white')
        M = st.frame(5538.8, m(5538), 0)
        w = (hi - lo) / 2 + 0.45
        long = HOUSE[1] - HOUSE[0] + 0.4
        p = st.part(level, 5538.8)
        p.loft([[M @ Vector(v) for v in ((-w, y0, z), (w, y0, z), (w, y0 + 0.16, z), (0, y0 + 0.42, z), (-w, y0 + 0.16, z))] for y0, z in ((4.42, -long / 2), (4.42, long / 2))], 'roof_blue')
        flat(p, [M @ Vector(v) for v in ((-w, 4.41, long / 2), (-w, 4.41, -long / 2), (w, 4.41, -long / 2), (w, 4.41, long / 2))], 'steel_pale', 0.7, both=True)
    S.panel([(5532.2, part + 0.02), (5542.5, part + 0.02)], H + 1.08, H + 1.12, 'stainless', 0.05)
    slab(st, 0, 5546.5, 5546.84, part + 0.15, hi - 0.1, H, H + 2.3, 'stainless')       # lift
    for g in (-0.27, 0.27):
        st.part(0, 5546).box((0, H + 1.05, 0), (0.44, 2.0, 0.03), 'glass', matrix=st.frame(5546.47, (part + hi) / 2 + g, 0))
    for s in (5534, 5540):
        S.lamp(s, part + 0.5, 4.2, 0.16)
        S.lamp(s, lo + 0.5, 4.2, 0.16)
    S.hung(5530.2, m(5530), 3.86, 2.7, 0.42, 0.14, 'exit', None, frame='plate_yellow', rods=0.3)
    S.block(5530.5, 5547, hi, L(5538) + 0.1)
    S.block(5530.5, 5547, R(5538) - 0.1, lo)
    S.block(5545.5, 5547, lo, hi)
    S.railing([(s, R(s) + 1.0, H) for s in (5521, 5524, 5527, 5530.4)], 1.08, 'steel_pale', 0.0, 3, 0.024, 1.6)
    mid = m(5528)
    top = H
    S.guide([(5508, mid + 0.95), (5527.5, mid + 0.95)], top)
    S.guide([(5527.5, mid + 0.8), (5530.6, hi - 0.55)], top)
    S.guide([(5527.5, mid - 0.95), (5531.8, lo + 0.75)], top)
    S.guide([(5527.8, L(5528) - 1.1), (5527.8, R(5528) + 1.1)], top)

    # ---- roof
    def vee(s):
        return [(L(s) + 0.05, 4.66), (m(s), 4.16), (R(s) - 0.05, 4.66)]
    cols = [5406.5, 5411.5, 5416.5, 5421, *(5431 + 10 * i for i in range(10))]
    S.canopy([(ROOF[0], 5416.8), (5416.8, ROOF[1])], vee, 'folded', 'roof_white', 'steel_beige', 'steel_pale', columns=[(s, m(s)) for s in cols], purlins=2, fascia=0.05, foot='base', column=0.25, beam=(0.26, 0.14), half=True)
    n = 30
    for i in range(n):
        s = ROOF[0] + 2.2 + (ROOF[1] - ROOF[0] - 3) * i / (n - 1)
        for o in (m(s) + 1.0, m(s) - 1.0):
            S.lamp(s, o, S.under(vee(s), o) - 0.24, 0.2)
    S.fixtures([(s, m(s)) for s in cols], 0.27, 2, (0.62, -0.62), up=3.55, horn=3.9)
    for s in cols[2::2]:
        S.number(s + 0.5, m(s) + 1.7, 3.62, left)
        S.number(s + 0.5, m(s) - 1.7, 3.62, right)
    for s in cols[1::3]:                                                    # tall name plates
        for t in (0, 180):
            S.poster(s, m(s), H + 1.75, 'upright', 0.2, 1.08, t, z=-0.15)

    # ---- signs
    S.board(5424, m(5424), 3.56, left + right, w=1.75)
    S.board(5503, m(5503), 3.56, left + right, w=1.75)
    for s in (5436, 5466, 5497, 5516):
        S.name_hang(s, m(s) + 0.9 * (1 if s in (5436, 5497) else -1), 3.62)
    for s in (5448, 5488):
        S.hung(s, m(s) + 1.3, 3.75, 1.95, 0.53, 0.14, 'way' + left, 'way' + left, frame='aluminium', rods=0.3)
        S.hung(s + 1, m(s) - 1.3, 3.75, 1.95, 0.53, 0.14, 'way' + right, 'way' + right, frame='aluminium', rods=0.3)
    S.name_stand(5355, m(5355), frame='steel_brown')
    S.clock(5476, m(5476), 3.6)
    S.stand(5414, m(5414), [time, 'map'])
    S.stand(5512, m(5512) + 0.1, [time, 'info'])

    # ---- screens against the wind, benches
    for s0, s1 in ((5451.5, 5461.5), (5481, 5493)):
        screen(S, s0, s1, m((s0 + s1) / 2), 1 if left == '3' else -1)
    for s in (5427, 5445, 5470):
        S.bench(s, m(s), 4, 'plastic_orange', double=True)
        for level in (0, 1):
            M = st.frame(s, m(s), H)
            p = st.part(level, s)
            for z in (-0.8, 0.8):
                p.box((0, 0.75, z), (0.04, 1.5, 0.04), 'stainless', matrix=M)
        S.poster(s, m(s), H + 1.3, 'ad5', 1.7, 0.5, 90, z=-0.02)
        S.poster(s, m(s), H + 1.3, 'ad6', 1.7, 0.5, -90, z=-0.02)
    S.machine(5518.5, m(5518), 'drink1', turn=90 if left == '1' else -90)
    S.extinguisher(5506, m(5506))

    # ---- beyond the roof: slim lamps, posts
    for s in (5324, 5363, 5389):
        o = m(s)
        for level in LEVELS:
            p, M = st.part(level, s), st.frame(s, o, H)
            p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 4.7, 0)), 0.05, 'steel_white', (12, 6, 4)[level])
            for g in (-1, 1):
                p.box((g * 0.35, 4.72, 0), (0.62, 0.07, 0.18), 'steel_white', matrix=M)
        S.block(s - 0.12, s + 0.12, o - 0.12, o + 0.12)
    for s in (5337, 5377, 5400.5):
        p, M = st.part(0, s), st.frame(s, m(s) - 0.5, H)
        p.rod(M @ Vector((0, 0, 0)), M @ Vector((0, 1.15, 0)), 0.06, 'steel_brown', 12)
        for i in range(3):
            p.rod(M @ Vector((0, 0.35 + 0.28 * i, 0)), M @ Vector((0, 0.49 + 0.28 * i, 0)), 0.063, 'plate_yellow', 12)
    for s, up in ((5293.8, 0), (5343.8, 0), (5394.2, 1), (5443.8, 0), (5495.2, 0)):   # poles of the overhead line on the platform
        o = 4.15 if left == '1' else -15.95
        S.block(s - 0.25, s + 0.25, o - 0.25, o + 0.25)
        if s < 5400:
            S.band(s, o, 0.40, True)
            S.sos(s, o + 0.62, 3.3)
            S.sos(s, o - 0.62, 3.3)
    for s in (5278.6, 5312.4):
        S.railing([(s, R(s) + 0.9, H), (s, L(s) - 0.9, H)], 1.05, 'steel_pale', 0.13, 2, 0.02, 1.3)
    for i in (0, 1):
        S.doors(P, i, noses[i], way, start=1.5)


def screen(S, s0, s1, o, g):
    """Black frame with a white board below and glass above, open toward one side."""
    st = S.st
    M = st.frame((s0 + s1) / 2, o - g * 0.45, H)
    long = s1 - s0
    n = round(long / 1.35)
    for level in (0, 1):
        p = st.part(level, (s0 + s1) / 2)
        for i in range(n + 1):
            p.box((0, 1.1, -long / 2 + long * i / n), (0.05, 2.2, 0.05), 'paint_black', matrix=M)
        for y in (0.1, 0.98, 2.2):
            p.box((0, y, 0), (0.05, 0.05, long), 'paint_black', matrix=M)
        p.box((0, 0.55, 0), (0.025, 0.84, long), 'panel_white', matrix=M)
        flat(p, [M @ Vector(v) for v in ((0, 1.0, -long / 2), (0, 1.0, long / 2), (0, 2.18, long / 2), (0, 2.18, -long / 2))], 'glass', both=True)
        for z in (-long / 2, long / 2):
            p.box((g * 1.0, 0.95, z), (0.06, 1.9, 0.06), 'paint_black', matrix=M)
            for y in (0.1, 0.98):
                p.box((g * 0.5, y, z), (1.0, 0.06, 0.06), 'paint_black', matrix=M)
            p.box((g * 0.4, 2.2, z), (0.8, 0.06, 0.06), 'paint_black', matrix=M)
            p.rod(M @ Vector((g * 0.8, 2.2, z)), M @ Vector((g * 1.0, 1.9, z)), 0.03, 'paint_black', 4)
            p.box((g * 0.5, 0.55, z), (0.98, 0.84, 0.025), 'panel_white', matrix=M)
            flat(p, [M @ Vector(v) for v in ((0, 1.0, z), (g, 1.0, z), (g, 1.9, z), (0, 2.18, z))], 'glass', both=True)
    S.bench((s0 + s1) / 2, o - g * 0.1, int(long / 0.62) - 1, 'plastic_orange', turn=0 if g < 0 else 180, block=False)
    S.block(s0 - 0.05, s1 + 0.05, o - 0.55, o + 0.6)
