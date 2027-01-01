"""Shared by the viaducts: deck with walls, rigid frames on columns, girders over the roads, and decks without a track.
Offsets are metres to the left of the down track, heights are from its rail level."""
import math

from mathutils import Vector

from sets.lineside_kit import rain, swept

WALL, THICK, HIGH = 3.2, 0.2, 1.25                                      # wall: from the track, its thickness, its height
DEEP = -1.25                                                            # underside of the deck at its edge
BEAM = -2.35                                                            # underside of the beams between the columns
JOINT = 5.0


def rect(x0, x1, y0, y1):
    return [(min(x0, x1), y0), (max(x0, x1), y0), (max(x0, x1), y1), (min(x0, x1), y1)]


def wall(st, levels, a, b, off, out, high=HIGH, low=DEEP, seed=0, joints=True, poles=(), mat='concrete'):
    """Concrete wall from s = a to b; off(s) is its face to the track, out = +1 when it stands on the left of the track."""
    stain, back = rain(seed, 0.60), rain(seed + 5, 0.50)
    h = high if callable(high) else lambda s: high
    for level in levels:
        k = (0.0, 0.12, 0.4, 1.0) if level < 2 else (0.0, 1.0)
        step = (1.6, 3.2, 8.0)[level]
        n = len(k)
        face = lambda s: [(off(s), h(s) - (h(s) + 0.85) * u) for u in k]
        rear = lambda s: [(off(s) + out * THICK, h(s) - (h(s) - low) * u) for u in k]
        turn = lambda f, flip: (lambda s: f(s)[::-1]) if flip else f
        tone = lambda g, flip: (lambda s, i: g(s, k[n - 1 - i] if flip else k[i]))
        swept(st, level, a, b, turn(face, out < 0), mat, step, tone(stain, out < 0))
        swept(st, level, a, b, turn(rear, out > 0), mat, step, tone(back, out > 0))
        cap = (lambda s: [(off(s) + out * THICK, h(s)), (off(s), h(s))]) if out > 0 else (lambda s: [(off(s), h(s)), (off(s) + out * THICK, h(s))])
        swept(st, level, a, b, cap, mat, step, lambda s, i: 0.62 + 0.1 * math.sin(s * 0.7))
        for s, d in ((a, -1), (b, 1)):
            M = st.frame(s, off(s) + out * THICK / 2, 0)
            st.part(level, min(max(s, a + 0.5), b - 0.5)).box((0, (h(s) + low) / 2, d * 0.01), (THICK, h(s) - low, 0.02), mat, shade=0.7, matrix=M)
    if joints and 0 in levels:
        s = math.ceil(a / JOINT) * JOINT
        while s < b - 0.5:
            M = st.frame(s, off(s) + out * THICK / 2, 0)
            p = st.part(0, s)
            p.box((0, (h(s) + low) / 2, 0), (THICK + 0.012, h(s) - low, 0.022), 'concrete_dark', shade=0.9, matrix=M)
            if round(s / JOINT) % 2 == 0:                                # holes of the shuttering
                for z in (-1.9, -0.7, 0.7, 1.9):
                    for y in (-0.1, 0.75):
                        p.box((0, y, z), (THICK + 0.008, 0.04, 0.04), 'concrete_dark', matrix=M)
            s += JOINT
    for s in poles:                                                     # bracket that carries a pole of the overhead line
        if not a < s < b:
            continue
        M = st.frame(s, off(s), 0)
        for level in levels:
            p = st.part(level, s)
            if level == 2:
                continue
            x = out * (THICK + 0.22)
            p.box((x, -0.55, 0), (0.62, 1.5, 0.8), 'concrete', shade=lambda v: 0.72 + 0.1 * math.sin(v.y * 3), matrix=M)
            c = [(out * THICK, -1.3), (out * (THICK + 0.53), -1.3), (out * THICK, -1.95)]
            p.loft([[M @ Vector((u, y, z)) for u, y in (c if out < 0 else c[::-1])] for z in (-0.4, 0.4)], 'concrete', shade=0.62)


def deck(st, levels, a, b, left, right, seed=0, trough=(True, True), floor=True):
    """Slab between the faces of the walls left(s) and right(s), a trough for the cables along each wall, ballast between them."""
    under = lambda s, i: (0.60, 0.52, 0.48, 0.48, 0.52, 0.60)[i] if i < 6 else 0.6
    for level in levels:
        swept(st, level, a, b, lambda s: (lambda l, r: [(r - THICK, DEEP + 0.02), (r - THICK, DEEP - 0.02), (r + 0.9, DEEP - 0.3), (l - 0.9, DEEP - 0.3), (l + THICK, DEEP - 0.02), (l + THICK, DEEP + 0.02)])(left(s), right(s)),
              'concrete', 6.0, under)
        if floor:
            swept(st, level, a, b, lambda s: [(left(s), -0.79), (right(s), -0.79)], 'concrete', 6.0, 0.62)
        if level == 2:
            continue
        for on, x, g in ((trough[0], left, -1), (trough[1], right, 1)):
            if on:
                w = 0.74
                o = (lambda s, x=x, g=g: [(x(s), -0.36), (x(s) + g * w, -0.36), (x(s) + g * w, -0.80)]) if g < 0 else (lambda s, x=x, g=g: [(x(s) + g * w, -0.80), (x(s) + g * w, -0.36), (x(s), -0.36)])
                swept(st, level, a, b, o, 'concrete', 4.0, lambda s, i: 0.72 + 0.10 * math.sin(s * 0.43 + seed))
                if level == 0:
                    for e in (0.16, 0.58):                               # edges of its covers
                        swept(st, 0, a, b, lambda s, x=x, g=g, e=e: (lambda c: [(c + 0.012, -0.355), (c - 0.012, -0.355)])(x(s) + g * e), 'concrete_dark', 5.0, 1.0)
                    s = a + 0.5
                    while s < b - 0.3:
                        st.part(0, s).box((0, -0.357, 0), (0.42, 0.006, 0.02), 'concrete_dark', matrix=st.frame(s, x(s) + g * 0.37, 0))
                        s += 1.0


def column(p, M, foot, top, wide=0.8, level=0, seed=0.0):
    shade = lambda v: 0.74 + 0.10 * math.sin(v.y * 1.1 + seed) * math.sin(seed * 3 + v.x)
    p.box((0, (foot + top) / 2, 0), (wide, top - foot, wide), 'concrete', shade=shade, matrix=M)


def frames(st, levels, land, a, b, rows, bay=9.5, beam=BEAM, top=DEEP - 0.25):
    """Rigid frame from s = a to b on rows of columns; rows: functions of s (offsets), from left to right."""
    n = max(1, round((b - a - 0.8) / bay))
    at = [a + 0.45 + (b - a - 0.9) * i / n for i in range(n + 1)]
    for level in levels:
        for i, s in enumerate(at):
            if level == 2 and i % 2:
                continue
            o = [r(s) for r in (rows if level < 2 else (rows[0], rows[-1]))]
            p, M = st.part(level, s), st.frame(s, 0, 0)
            for x in o:
                column(p, st.frame(s, x, 0), land.at(s, x) - 0.5, top, 0.8, level, s)
            if level < 2:
                p.box(((o[0] + o[-1]) / 2, (beam + top) / 2, 0), (o[0] - o[-1], top - beam, 0.7), 'concrete', shade=0.58, matrix=M)
        for r in rows if level < 2 else ():
            swept(st, level, a + 0.1, b - 0.1, lambda s: (lambda x: [(x + 0.32, top), (x + 0.32, beam), (x - 0.32, beam), (x - 0.32, top)])(r(s)), 'concrete', 8.0, 0.6)


def girders(st, levels, land, a, b, left, right, deep=1.9, piers=(True, True), steel=None):
    """A span over a road: beams side by side on walls that stand on the ground."""
    n = max(2, round((left(a) - right(a) - 1.0) / 1.7))
    top, low = DEEP - 0.25, DEEP - 0.25 - deep
    mat = steel or 'concrete'
    for level in levels:
        for i in range(n if level < 2 else 2):
            f = (i + 0.5) / n if level < 2 else (0.5 + (n - 1) * i) / n
            x = lambda s: (right(s) + 0.5) + (left(s) - right(s) - 1.0) * f
            swept(st, level, a + 0.06, b - 0.06, lambda s: [(x(s) + 0.3, top), (x(s) + 0.3, low), (x(s) - 0.3, low), (x(s) - 0.3, top)], mat, 8.0, lambda s, i: (0.70, 0.66, 0.60, 0.66)[i])
        if level < 2:
            k = max(2, round((b - a) / 7))
            for i in range(k + 1):
                s = a + 0.3 + (b - a - 0.6) * i / k
                l, r = left(s) - 0.9, right(s) + 0.9
                st.part(level, s).box(((l + r) / 2, (top + low + 0.3) / 2, 0), (l - r, top - low - 0.3, 0.3), mat, shade=0.55, matrix=st.frame(s, 0, 0))
        for s, d, on in ((a, -1, piers[0]), (b, 1, piers[1])):
            if not on:
                continue
            s += d * 0.1
            l, r = left(s) - 0.35, right(s) + 0.35
            M = st.frame(s, (l + r) / 2, 0)
            p = st.part(level, s)
            foot = min(land.at(s, o) for o in (l, (l + r) / 2, r)) - 0.6
            stain = rain(round(s), 0.55)
            shade = lambda v: stain(v.x * 0.7 + v.z * 0.4, min(1, max(0, (low - v.y) / 4)))
            p.box((0, low - 0.7, 0), (l - r, 1.2, 1.9), 'concrete', shade=shade, matrix=M)
            p.box((0, (low - 1.3 + foot) / 2, 0), ((l - r) * 0.62, low - 1.3 - foot, 1.5), 'concrete', shade=shade, matrix=M)
            if level < 2:
                for i in range(n):
                    p.box(((l - r - 0.3) * ((i + 0.5) / n - 0.5), low - 0.05, -d * 0.45), (0.5, 0.12, 0.45), 'paint_black', matrix=M)


def bank_end(st, levels, land, s, ahead, o0, o1, step=2.0):
    """Wall that holds the bank where a viaduct begins; ahead: +1 when the viaduct lies ahead."""
    at = [o1 + (o0 - o1) * i / max(1, round((o0 - o1) / step)) for i in range(max(1, round((o0 - o1) / step)) + 1)]
    top = [land.at(s - ahead * 9, o) + 0.18 for o in at]
    foot = [min(land.at(s + ahead * 7, o), t) - 0.8 for o, t in zip(at, top)]
    stain = rain(round(s), 0.5)
    for level in levels:
        p = st.part(level, s)
        for i in range(len(at) - 1):
            if top[i] - foot[i] < 1.0 and top[i + 1] - foot[i + 1] < 1.0:
                continue
            c = lambda j, y, z: st.point(s + z, at[j], y)
            z0, z1 = ahead * 0.35, -ahead * 0.35
            q = [(i, foot[i]), (i + 1, foot[i + 1]), (i + 1, top[i + 1]), (i, top[i])]
            front = [c(j, y, z0) for j, y in q]
            back = [c(j, y, z1) for j, y in q]
            if ahead > 0:
                front, back = back, front
            m = lambda v: stain(at[i], 0.5)
            p.loft([front[::-1], back[::-1]], 'concrete', shade=m)


def bare(st, levels, land, a, b, left, right, up=-0.2, seed=0, kerbs=(0.0, 0.0), columns=True, bay=9.0, weeds=True):
    """Deck that never got its track, from s = a to b between left(s) and right(s)."""
    from sets.lineside_kit import tufts
    tone = lambda s, f: 0.74 + 0.13 * math.sin(s * 0.37 + seed + f * 2.1) * math.sin(s * 0.11 + f * 5.0) - (0.16 if f in (0.0, 1.0) else 0.0) - 0.10 * max(0.0, math.sin(s * 0.9 + f * 7 + seed)) ** 3
    for level in levels:
        k = (0.0, 0.08, 0.3, 0.5, 0.7, 0.92, 1.0) if level == 0 else (0.0, 0.5, 1.0)
        swept(st, level, a, b, lambda s: [(left(s) + (right(s) - left(s)) * f, up) for f in k], 'concrete', (1.5, 4, 8)[level], lambda s, i: tone(s, k[i]))
        swept(st, level, a, b, lambda s: [(right(s), up), (right(s), up - 0.4), (left(s), up - 0.4), (left(s), up)], 'concrete', 6.0, lambda s, i: (0.72, 0.5, 0.5, 0.72)[i])
        if level == 2:
            continue
        for s, d in ((a, 1), (b, -1)):
            l, r = left(s), right(s)
            M = st.frame(s, (l + r) / 2, 0)
            p = st.part(level, s + d)
            p.box((0, up - 0.55, d * 0.2), (l - r, 1.1, 0.4), 'concrete', shade=0.66, matrix=M)
            if level < 2:
                p.box((0, up + 0.11, d * 0.15), (l - r, 0.22, 0.3), 'concrete', shade=0.9, matrix=M)
        for x, h in zip((left, right), kerbs):
            if h:
                g = -1 if x is left else 1
                st.sweep(level, a, b, lambda s: rect(x(s), x(s) + g * 0.28, up - 0.05, up + h), 'concrete', 6.0, shade=0.86)
        if columns:
            n = max(1, round((b - a - 1.0) / bay))
            for i in range(n + 1):
                s = a + 0.6 + (b - a - 1.2) * i / n
                l, r = left(s), right(s)
                p = st.part(level, s)
                two = [l - 0.6, r + 0.6] if l - r > 5 else [(l + r) / 2]
                for x in two:
                    column(p, st.frame(s, x, 0), land.at(s, x) - 0.5, up - 0.4, 0.7, level, s)
                if level < 2:
                    p.box(((l + r) / 2, up - 0.95, 0), (l - r - 0.4, 1.1, 0.6), 'concrete', shade=0.55, matrix=st.frame(s, 0, 0))
    if weeds and 0 in levels:
        for x, g in ((left, -1), (right, 1)):
            tufts(st, 0, a + 0.5, b - 0.5, lambda s: (x(s) + g * 0.25, up), each=1.7, high=0.42, seed=round(a) + g)


def net(st, level, p, q, s, high=1.5, mat='net_green', pitch=2.0):
    """Green wire fence between two places (points of the set)."""
    if level == 2:
        return
    up = Vector((0, 1, 0))
    n = max(1, round((q - p).length / pitch))
    part = st.part(level, s)
    for i in range(n + 1):
        c = p.lerp(q, i / n)
        part.rod(c, c + up * high, 0.03 if level == 0 else 0.04, mat, 5 if level == 0 else 3)
    for h in ((0.06, high - 0.03) if level else (0.06, high * 0.5, high - 0.03)):
        part.rod(p + up * h, q + up * h, 0.02, mat, 4 if level == 0 else 3, caps=False)
    if level == 0:
        m = max(2, round((q - p).length / 0.16))
        k = high / ((q - p).length / m)
        for i in range(m):                                              # crossed wires
            for g in (1, -1):
                u = i / m
                v = u + g * 0.55 * high / (q - p).length
                if 0 <= v <= 1:
                    part.rod(p.lerp(q, u) + up * 0.06, p.lerp(q, v) + up * (high - 0.05), 0.006, mat, 3, caps=False)
