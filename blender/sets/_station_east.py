"""Shared by the sets from Kasugai to Kozoji: sheets with ribs, windows, trusses, fences, hedges."""
import math
import random

from mathutils import Matrix, Vector

UP = Vector((0, 1, 0))


def tone(*key):
    """A steady random number from 0 to 1 for a place."""
    return random.Random(repr(key)).random()


def mottled(k, spread=0.12):
    return lambda v: k * (1 - spread / 2 + spread * (0.5 + 0.5 * math.sin(v.x * 1.31 + v.y * 2.7 + v.z * 0.83) * math.sin(v.x * 0.37 - v.z * 0.61)))


def ribs(p, a, b, lift, mat, pitch=0.2, depth=0.03, shade=None, top=None, wide=0.3, slope=0.2, plain=False, both=None, lift_b=None):
    """Sheet with ribs along `lift`, seen with a at the lower left and b at the lower right. top(t): share of `lift` reached at t = 0..1.
    wide, slope: parts of the pitch taken by the crest and by each flank. both: material of the other side."""
    a, b, lift = Vector(a), Vector(b), Vector(lift)
    along = b - a
    long = along.length
    n = along.cross(lift).normalized()
    if plain:
        ts = [(0, 0), (1, 0)] if not top else [(i / 12, 0) for i in range(13)]
    else:
        k = max(1, round(long / pitch))
        ts, low = [], 1 - wide - 2 * slope
        for i in range(k):
            ts += [((i + u) / k, d) for u, d in ((0, 0), (low, 0), (low + slope, depth), (low + slope + wide, depth))]
        ts.append((1, 0))
    end = Vector(lift_b) if lift_b is not None else lift                   # `lift` at b, when the sheet fans out along a curve
    low = [a + along * t + n * d for t, d in ts]
    high = [a + along * t + n * d + lift.lerp(end, t) * (top(t) if top else 1) for t, d in ts]
    p.loft([low, high], mat, shade, closed=False)
    if both:
        p.loft([[q - n * 0.004 for q in reversed(low)], [q - n * 0.004 for q in reversed(high)]], both, shade, closed=False)


def flat(p, corners, mat, shade=None, both=False):
    """Plain piece; corners as for Part.sheet."""
    c = [Vector(q) for q in corners]
    p.loft([[c[0], c[1]], [c[3], c[2]]], mat, shade, closed=False)
    if both:
        p.loft([[c[1], c[0]], [c[2], c[3]]], mat, shade, closed=False)


def ibeam(p, a, b, h, w, mat, side=UP, web=0.012, flange=0.016, shade=None, plain=False):
    """H section from a to b; `side` is the direction of the height h."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    v = (Vector(side) - d * Vector(side).dot(d)).normalized()
    u = d.cross(v)
    if plain:
        o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    else:
        W, H, s, f = w / 2, h / 2, web / 2, flange
        o = [(-W, -H), (W, -H), (W, -H + f), (s, -H + f), (s, H - f), (W, H - f), (W, H), (-W, H), (-W, H - f), (-s, H - f), (-s, -H + f), (-W, -H + f)]
    p.loft([[c + u * x + v * y for x, y in o] for c in (a, b)], mat, shade)


def window(p, M, x, y, w, h, cols=2, rows=1, frame='aluminium', bar=0.05, deep=0.07, level=0, room='room_dark', shade=None, glass=True):
    """Window in the plane z = 0 of M, facing +z: x, y is its lower left corner."""
    at = lambda a, b, c=0.0: M @ Vector((a, b, c))
    flat(p, [at(x, y, -deep), at(x + w, y, -deep), at(x + w, y + h, -deep), at(x, y + h, -deep)], room, shade or 0.7 + 0.8 * tone(round(x, 1), round(y, 1)))
    if level > 1:
        return
    if glass:
        flat(p, [at(x, y, -deep * 0.4), at(x + w, y, -deep * 0.4), at(x + w, y + h, -deep * 0.4), at(x, y + h, -deep * 0.4)], 'glass')
    for i in range(cols + 1):
        p.box((x + w * i / cols, y + h / 2, -deep / 2), (bar, h, deep), frame, matrix=M)
    for i in range(rows + 1):
        p.box((x + w / 2, y + h * i / rows, -deep / 2 + 0.004), (w + bar, bar, deep), frame, matrix=M)


def truss(p, a, b, deep, mat, bays, r=0.05, sides=4, up=UP, kind='zigzag', shade=None):
    """Two chords and what stands between them; a, b: ends of the lower chord."""
    a, b = Vector(a), Vector(b)
    u = Vector(up) * deep
    p.rod(a, b, r, mat, sides, shade=shade)
    p.rod(a + u, b + u, r, mat, sides, shade=shade)
    d = (b - a) / bays
    for i in range(bays):
        q = a + d * i
        if kind == 'zigzag':
            p.rod(q, q + d * 0.5 + u, r * 0.6, mat, sides, caps=False, shade=shade)
            p.rod(q + d * 0.5 + u, q + d, r * 0.6, mat, sides, caps=False, shade=shade)
        else:
            p.rod(q, q + d + u if i % 2 else q + u + d, r * 0.6, mat, sides, caps=False, shade=shade)
            p.rod(q, q + u, r * 0.6, mat, sides, caps=False, shade=shade)
    p.rod(b, b + u, r * 0.6, mat, sides, caps=False, shade=shade)


def fence(st, level, a, b, place, high=1.2, mat='steel_brown', pitch=2.0, wires=6, bars=8.0, r=0.03, track='down', cap=True):
    """Posts, rails and thin upright bars from a to b; place(s) gives (off, up) of the foot."""
    if level > 1:
        return
    n = max(1, round((b - a) / pitch))
    at = [a + (b - a) * i / n for i in range(n + 1)]
    foot = [st.point(s, *place(s), track) for s in at]
    for i, (s, q) in enumerate(zip(at, foot)):
        p = st.part(level, s if track == 'down' else st.s_of(q))
        p.rod(q, q + UP * (high + (0.04 if cap else 0)), r, mat, 8 if level == 0 else 4)
        if i == n:
            break
        e = foot[i + 1]
        if level == 1:
            for h in (0.1, high / 2, high - 0.03):
                p.rod(q + UP * h, e + UP * h, 0.012, mat, 3, caps=False)
            continue
        for k in range(wires):
            h = 0.09 + (high - 0.12) * k / (wires - 1)
            p.rod(q + UP * h, e + UP * h, 0.0045 if 0 < k < wires - 1 else 0.007, mat, 3, caps=False)
        m = round((e - q).length * bars)
        for k in range(1, m):
            c = q.lerp(e, k / m)
            p.rod(c + UP * 0.05, c + UP * high, 0.0035, mat, 3, caps=False)


def blob(p, centre, size, mat='leaf', rows=6, sides=10, seed=0, rough=0.16):
    """Shrub: an uneven ball."""
    c = Vector(centre)
    R = random.Random(seed)
    rings = []
    for i in range(rows + 1):
        t = math.pi * i / rows
        ring = []
        for k in range(sides):
            w = 2 * math.pi * (k + 0.5 * (i % 2)) / sides
            q = 1 + (R.random() - 0.5) * 2 * rough if 0 < i < rows else 1
            ring.append(c + Vector((size[0] * math.sin(t) * math.cos(w) * q, -size[1] * math.cos(t) * (1 + (q - 1) * 0.5), size[2] * math.sin(t) * math.sin(w) * q)))
        rings.append(ring)
    top = c.y + size[1]
    p.loft(rings, mat, lambda v: (lambda k: (k * (0.9 + 0.5 * tone(round(v.x, 1), round(v.z, 1))), k * (0.95 + 0.25 * tone(round(v.z, 1), round(v.y, 1))), k))(0.55 + 0.75 * max(0, 1 - (top - v.y) / (2 * size[1]))), caps=False)


def hedge(st, level, a, b, off, up, wide=1.4, high=1.4, seed=0):
    """Row of shrubs from a to b. off, up: numbers or functions of s."""
    o = off if callable(off) else lambda s: off
    u = up if callable(up) else lambda s: up
    step = (0.62, 1.5, 6.0)[level] * max(1.0, high)
    n = max(1, round((b - a) / step))
    for i in range(n):
        s = a + (b - a) * (i + 0.5) / n
        q = tone(seed, i, 1)
        h = high * (0.86 + 0.28 * q)
        c = st.point(s, o(s) + (q - 0.5) * 0.25 * wide, u(s) + h * 0.47)
        blob(st.part(level, s), c, (wide / 2 * (0.95 + 0.2 * q), h * 0.55, max(step * 0.78, wide * 0.5)), rows=(7, 5, 3)[level], sides=(11, 7, 5)[level], seed=seed * 1000 + i, rough=(0.2, 0.14, 0.08)[level])


def gable(st, level, s0, s1, off0, off1, base, eave, ridge, wall, roof, along=True, over=0.35, pitch=0.25, wshade=None, rshade=None, thin=0.06):
    """Plain building with a ridge along the track (or across it). off0 < off1."""
    mid = (s0 + s1) / 2
    M = st.frame(mid, (off0 + off1) / 2, base)
    p = st.part(level, mid)
    L, W = (s1 - s0) / 2, (off1 - off0) / 2
    at = lambda x, y, z: M @ Vector((x, y, z))
    a, b = (W, L) if along else (L, W)                                        # half width across the ridge, half length
    P = (lambda x, y, z: at(x, y, z)) if along else (lambda x, y, z: at(z, y, -x))
    H, R = eave - base, ridge - base
    for q in (-1, 1):
        flat(p, [P(q * a, 0, q * b), P(q * a, 0, -q * b), P(q * a, H, -q * b), P(q * a, H, q * b)], wall, wshade)
        f = [P(-q * a, 0, q * b), P(q * a, 0, q * b), P(q * a, H, q * b), P(0, R, q * b), P(-q * a, H, q * b)]
        flat(p, [f[0], f[1], f[2], f[4]], wall, wshade)
        p.loft([[f[4], f[2]], [f[3], f[3] + (f[2] - f[4]) * 1e-4]], wall, wshade, closed=False)
    slope = (R - H) / a
    for q in (-1, 1):
        lo, hi = H - over * slope, R
        e0, e1 = P(q * (a + over), lo + thin, q * (b + over)), P(q * (a + over), lo + thin, -q * (b + over))
        up = P(0, hi + thin, q * (b + over)) - e0
        ribs(p, e0, e1, up, roof, pitch, 0.025, rshade, plain=level > 0)
        flat(p, [e1 - UP * thin * 2, e0 - UP * thin * 2, e0 - UP * thin * 2 + up, e1 - UP * thin * 2 + up], roof, 0.5)
        flat(p, [e0 - UP * thin * 2, e1 - UP * thin * 2, e1, e0], roof, 0.8)
        for end in (-1, 1):
            g0, g1 = P(q * (a + over), lo + thin, end * (b + over)), P(0, hi + thin, end * (b + over))
            flat(p, [g0 - UP * thin * 2, g1 - UP * thin * 2, g1, g0] if q * end < 0 else [g1 - UP * thin * 2, g0 - UP * thin * 2, g0, g1], roof, 0.8)
    return p, M


def slab(st, level, s0, s1, off0, off1, up0, up1, mat, shade=None, bevel=0.0):
    """Box given by its places along and across the line."""
    mid = (s0 + s1) / 2
    st.part(level, mid).box((0, 0, 0), (off1 - off0, up1 - up0, s1 - s0), mat, bevel=bevel, shade=shade, matrix=st.frame(mid, (off0 + off1) / 2, (up0 + up1) / 2))
