"""The other bridges of the line over roads, channels and small rivers (notes/lineside.md 3.1). Places and edges from the map and the aerial photograph of 2020;
what they are made of is known for few of them, so beams and railings are 推定."""
import math

from mathutils import Vector

from lib.sets import Set
from sets.lineside_kit import Land, fence, rain, report, swept
from sets.ozone_viaduct import guard

LEVELS = (0, 1, 2)
# name, from, to, left edge, right edge (from the outer track on that side, or a number of its own), depth, beams, railing, piers, yellow guards
STEEL, STONE = 'steel_pale', 'concrete'
BRIDGES = [
    ('br_2708', 2703.5, 2712.5, 3.1, ('t007', 3.1), 0.7, STONE, 'pipe', (), False),
    ('br_4041', 4028.1, 4054.5, 3.0, ('up', 3.0), 1.45, 'rail_green', 'pipe', (), True),
    ('br_4240', 4234.8, 4246.0, 3.0, ('up', 3.0), 0.9, 'rail_green', 'pipe', (), True),
    ('br_5052', 5040.8, 5062.7, 3.0, ('t023', 3.0), 1.3, STEEL, 'pipe', (), True),
    ('br_5960', 5944.9, 5976.4, 7.8, ('up', 3.0), 1.4, STONE, 'pipe', (5960.6,), True),
    ('br_9068', 9055.2, 9080.6, 3.2, ('up', 3.2), 1.5, STONE, 'pipe', (9068.0,), False),
    ('br_9592', 9586.6, 9597.5, 3.1, ('up', 3.1), 0.6, STONE, 'pipe', (), True),
    ('br_9651', 9645.8, 9657.6, 3.1, ('up', 3.1), 0.6, STONE, 'pipe', (), True),
    ('br_9990', 9978.9, 10001.9, 3.0, ('up', 3.0), 1.0, STONE, 'mint', (9990.4,), False),
    ('br_11996', 11993.6, 11998.0, 3.1, ('up', 3.1), 0.5, STONE, 'pipe', (), False),
    ('br_12625', 12622.2, 12628.0, 3.1, ('up', 3.1), 0.5, STONE, 'pipe', (), False),
    ('br_13259', 13257.4, 13260.5, 3.1, ('up', 3.1), 0.5, STONE, 'pipe', (), False),
    ('br_14930', 14899.8, 14959.6, 3.3, ('up', 3.5), 1.35, 'cream', None, (14926.0,), False),
    ('br_15632', 15629.8, 15634.6, 3.1, ('up', 3.1), 0.5, STONE, 'pipe', (), False),
    ('br_15853', 15847.8, 15859.5, 3.1, ('up', 3.1), 0.7, STONE, 'pipe', (), False),
    ('br_16692', 16685.3, 16699.0, 3.1, ('up', 3.1), 0.9, STONE, 'pipe', (), False),
    ('br_16745', 16733.0, 16756.1, 3.1, ('up', 3.1), 1.4, STONE, 'pipe', (), True),
    ('br_19142', 19129.0, 19156.0, 3.1, ('up', 3.1), 1.6, STONE, 'pipe', (), False),
]


def rail(st, level, a, b, place, out, kind):
    """Railing on a narrow walk outside the edge; place(s) is the edge."""
    mat = {'pipe': 'galvanized', 'mint': 'roof_mint'}[kind]
    swept(st, level, a, b, (lambda s: [(place(s) + 0.72, -0.30), (place(s), -0.30)]) if out > 0 else (lambda s: [(place(s), -0.30), (place(s) - 0.72, -0.30)]), 'concrete', 4.0, 0.82)
    swept(st, level, a, b, (lambda s: [(place(s) + 0.72, -0.45), (place(s) + 0.72, -0.30)]) if out > 0 else (lambda s: [(place(s) - 0.72, -0.30), (place(s) - 0.72, -0.45)]), 'concrete', 4.0, 0.75)
    swept(st, level, a, b, (lambda s: [(place(s), -0.45), (place(s) + 0.72, -0.45)]) if out > 0 else (lambda s: [(place(s) - 0.72, -0.45), (place(s), -0.45)]), 'concrete', 4.0, 0.5)
    if level < 2:
        fence(st, level, lambda s: (place(s) + out * 0.66, -0.30), a + 0.1, b - 0.1, 1.1, mat, mat, 1.6, 3, 7.0 if kind == 'mint' else 0)


def build_one(name, a, b, left, right, deep, beams, railing, piers, guards):
    st = Set(name, a - 4, b + 4)
    land = Land(a - 30, b + 30, st.tracks)
    track, more = right
    R = lambda s: -min(40, st.tracks[track].nearest(*st.down.at(s)[0][::2])[1]) - more
    L = lambda s: left
    cream = beams == 'cream'
    mat = 'panel_cream' if cream else beams
    top = -1.02
    ground = min(land.at((a + b) / 2, o) for o in (L(a) - 1, 0, R(a) + 1))
    closed = ground > -1.6                                               # the survey knows nothing of the opening: only its edges show
    low = max(top - deep, ground + 1.3) if not closed else top - min(deep, 0.5)
    ends = [a, *piers, b]
    for level in LEVELS:
        # ballast trough
        swept(st, level, a, b, lambda s: [(L(s), -0.79), (R(s), -0.79)], 'concrete', 6.0, 0.6)
        if not cream:
            for x, g in ((L, 1), (R, -1)):
                o = (lambda s, x=x: [(x(s), top), (x(s), -0.12), (x(s) - 0.22, -0.12), (x(s) - 0.22, -0.8)]) if g > 0 else (lambda s, x=x: [(x(s) + 0.22, -0.8), (x(s) + 0.22, -0.12), (x(s), -0.12), (x(s), top)])
                swept(st, level, a, b, o, 'concrete', 4.0, lambda s, i, g=g: (0.66, 0.84, 0.9, 0.7)[i if g > 0 else 3 - i])
        swept(st, level, a, b, lambda s: [(R(s), top), (L(s), top)], 'concrete', 6.0, 0.52)
        for u, v in zip(ends, ends[1:]):
            width = L(u) - R(u)
            if cream:                                                    # concrete through beams, painted pale: both tracks between two deep sides
                for x, g in ((L, 1), (R, -1)):
                    stain = rain(5 + g, 0.72)
                    ring = lambda s: sorted([x(s) + g * 0.05, x(s) + g * 0.95])
                    st.sweep(level, u + 0.06, v - 0.06, lambda s: (lambda q: [(q[0], low - 0.2), (q[1], low - 0.2), (q[1], 0.95), (q[0], 0.95)])(ring(s)), 'panel_cream', 3.0,
                             shade=lambda v_: stain(v_.x * 0.8 + v_.z * 0.5, 0.35 + 0.3 * math.sin(v_.y * 2)))
                n = round((v - u) / 3)
                for i in range(n + 1 if level < 2 else 0):
                    s = u + 0.4 + (v - u - 0.8) * i / n
                    st.part(level, s).box(((L(s) + R(s)) / 2, (top + low) / 2, 0), (L(s) - R(s), top - low, 0.45), 'concrete', shade=0.6, matrix=st.frame(s, 0, 0))
                continue
            n = max(3, round(width / (1.9 if beams == STONE else 2.2))) if level < 2 else 2
            for i in range(n):
                f = (i + 0.3) / (n - 0.4)
                x = lambda s, f=f: L(s) - 0.15 + (R(s) - L(s) + 0.3) * f
                w = 0.26 if beams == STONE else 0.02
                swept(st, level, u + 0.05, v - 0.05, lambda s: [(x(s) + w, top), (x(s) + w, low), (x(s) - w, low), (x(s) - w, top)][::1], mat, 6.0, lambda s, i: (0.86, 0.8, 0.66, 0.8)[i])
                if beams != STONE:
                    swept(st, level, u + 0.05, v - 0.05, lambda s: [(x(s) - 0.2, low), (x(s) + 0.2, low)], mat, 6.0, 0.7)
                    if level == 0 and i in (0, n - 1):
                        k = max(2, round((v - u) / 1.4))
                        for j in range(k + 1):
                            s = u + 0.15 + (v - u - 0.3) * j / k
                            st.part(0, s).box((0, (top + low) / 2, 0), (0.3, top - low - 0.05, 0.014), mat, shade=0.9, matrix=st.frame(s, x(s), 0))
        if railing:
            rail(st, level, a - 1.5, b + 1.5, L, 1, railing)
            rail(st, level, a - 1.5, b + 1.5, R, -1, railing)
        stain = rain(round(a), 0.5)
        for s, d in ((a, 1), (b, -1)):                                   # abutments and their wings, which keep the bank back
            M = st.frame(s, (L(s) + R(s)) / 2, 0)
            wide = L(s) - R(s) + (1.9 if cream else 1.5)
            foot = min(ground, -2.2) - 0.8
            p = st.part(level, s)
            shade = lambda v: stain(v.x * 0.7 + v.z * 0.6, min(1, max(0, (top - v.y) / 4)))
            p.box((0, (foot + low) / 2, -d * 0.6), (wide, low - foot, 1.4), 'concrete', shade=shade, matrix=M)
            p.box((0, (low - 0.5) / 2, -d * 1.1), (wide, -low - 0.5, 0.4), 'concrete', shade=0.72, matrix=M)
            for x, g in ((wide / 2, 1), (-wide / 2, -1)):
                c = [(0.0, foot), (0.0, -0.45), (1.2, -0.45), (5.2, min(-1.2, ground * 0.7)), (5.2, foot)]
                rings = [[M @ Vector((x + e, y, -d * u)) for u, y in c] for e in ((-0.2, 0.15) if d > 0 else (0.15, -0.2))]
                p.loft(rings, 'concrete', shade=shade)
        for s in piers:
            l, r = L(s) - 0.4, R(s) + 0.4
            M, p = st.frame(s, (l + r) / 2, 0), st.part(level, s)
            foot = ground - 1.0
            p.box((0, (foot + low) / 2, 0), (l - r, low - foot, 1.1), 'concrete', bevel=0.3 if level == 0 else 0, shade=lambda v: stain(v.x * 0.7, min(1, max(0, (low - v.y) / 3))), matrix=M)
    if guards:
        m = (a + b) / 2
        long = min(b - a + 1, 14)
        for o in (L(m) + 1.5, R(m) - 1.5):
            guard(st, LEVELS, m, o, low - 0.05, long)
            for level in (0, 1):
                for s in (m - long / 2 + 0.3, m + long / 2 - 0.3):
                    st.part(level, s).box((0, low - 0.5 + (ground - low) / 2 + 0.25, 0), (0.25, low - ground + 0.6, 0.25), 'sign_yellow', shade=0.85, matrix=st.frame(s, o, 0))
    report(st)
    st.save(ao=1.3)


def build():
    for q in BRIDGES:
        build_one(*q)
