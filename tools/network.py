"""Track centre lines of the GSI vector tiles (optimal_bvmap-v1, zoom 16) as a graph."""
import glob
import math
import os
import re

import mapbox_vector_tile as mvt
import networkx as nx
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box

import geo

Z = 2 ** 16
BRIDGE, COVERED = 2803, 2802          # on a bridge or viaduct / below something
EAST, SOUTH = 57719, 25921            # last tiles whose tracks are used: they fix both ends of the section, and with them all distances


def tiles(folder):
    for f in sorted(glob.glob(os.path.join(folder, '*.pbf'))):
        x, y = map(int, re.findall(r'\d+', os.path.basename(f)))
        yield x, y, mvt.decode(open(f, 'rb').read(), default_options={'y_coord_down': True})


def plane(x, y, extent, p):
    return geo.en(*geo.ll((x + p[0] / extent) / Z, (y + p[1] / extent) / Z))


def read_segments(folder, rows=lambda y: y <= SOUTH):
    segs = []
    for x, y, t in tiles(folder):
        v = t.get('RailTrCL')
        if not v or x > EAST or not rows(y):
            continue
        frame = box(0, 0, v['extent'], v['extent'])
        for q in v['features']:
            code = q['properties']['vt_code']
            if code >= 2804:                                     # subway, guideway bus and others
                continue
            g = q['geometry']
            for line in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates']):
                if len(line) < 2:
                    continue
                r = LineString(line).intersection(frame)
                for s in getattr(r, 'geoms', [r]):
                    if s.geom_type == 'LineString' and s.length >= 0.5:
                        segs.append((code, [plane(x, y, v['extent'], p) for p in s.coords]))
    return segs


def build_graph(segs, snap=0.6):
    ends = np.array([p for _, s in segs for p in (s[0], s[-1])])
    near = nx.Graph()
    near.add_nodes_from(range(len(ends)))
    near.add_edges_from(cKDTree(ends).query_pairs(snap))
    node, pos = {}, []
    for i, group in enumerate(nx.connected_components(near)):
        for k in group:
            node[k] = i
        pos.append(tuple(ends[sorted(group)].mean(0)))
    g = nx.MultiGraph()
    seen = set()
    for i, (code, s) in enumerate(segs):
        a, b = node[2 * i], node[2 * i + 1]
        length = LineString(s).length
        key = (min(a, b), max(a, b), round(length))
        if a == b or key in seen:
            continue
        seen.add(key)
        g.add_edge(a, b, w=length, code=code, a=a, pts=[pos[a]] + [tuple(p) for p in s[1:-1]] + [pos[b]])
    keep = max(nx.connected_components(g), key=lambda c: sum(d['w'] for *_, d in g.subgraph(c).edges(data=True)))
    return g.subgraph(keep).copy(), pos


def heading(pts, dist=12):
    line = LineString(pts)
    q = line.interpolate(min(dist, line.length))
    v = np.array([q.x - pts[0][0], q.y - pts[0][1]])
    return v / np.linalg.norm(v)


def straightest(g, a, b):
    """Way from node a to node b that avoids turning at switches: [(u, v, key, points)]."""
    runs = []
    for u, v, k, d in g.edges(keys=True, data=True):
        p = d['pts'] if d['a'] == u else d['pts'][::-1]
        runs += [(u, v, k, p, d['w']), (v, u, k, p[::-1], d['w'])]
    out = {}
    for i, r in enumerate(runs):
        out.setdefault(r[0], []).append(i)
    h = nx.DiGraph()
    for i, (u, v, k, p, _) in enumerate(runs):
        t0 = -heading(p[::-1])
        for j in out.get(v, []):
            if runs[j][1] == u and runs[j][2] == k:
                continue
            turn = math.acos(max(-1, min(1, float(t0 @ heading(runs[j][3])))))
            if turn < math.radians(25):
                h.add_edge(i, j, w=runs[j][4] + 4000 * turn ** 2)
    best = None
    for i in out[a]:
        length, way = nx.single_source_dijkstra(h, i, weight='w')
        for j, d in length.items():
            if runs[j][1] == b and (best is None or d < best[0]):
                best = (d, way[j])
    return [runs[j][:4] for j in best[1]]


def join(way):
    pts = []
    for *_, p in way:
        pts += p if not pts else p[1:]
    return pts


def onward(segs, at, way):
    """Follows the track that goes on from a point in a direction, to where the map ends: points and [(code, length)]."""
    pts, codes, left = [tuple(at)], [], list(segs)
    while True:
        best = None
        for i, (code, s) in enumerate(left):
            for q in (s, s[::-1]):
                if math.hypot(q[0][0] - pts[-1][0], q[0][1] - pts[-1][1]) < 0.7:
                    k = float(heading(q) @ way)
                    if k > 0.95 and (best is None or k > best[0]):
                        best = k, i, q, code
        if not best:
            return pts, codes
        _, i, q, code = best
        left.pop(i)
        pts += [tuple(p) for p in q[1:]]
        codes.append((code, LineString(q).length))
        way = -heading(pts[::-1])


def chains(g):
    """Split what is left of the graph into tracks that run straight through their switches."""
    ends = {}
    for u, v, k, d in g.edges(keys=True, data=True):
        p = d['pts'] if d['a'] == u else d['pts'][::-1]
        ends.setdefault(u, []).append(((u, v, k) if d['a'] == u else (v, u, k), heading(p)))
        ends.setdefault(v, []).append(((u, v, k) if d['a'] == u else (v, u, k), heading(p[::-1])))
    partner = {}
    for n, items in ends.items():
        pairs = sorted((float(items[i][1] @ items[j][1]), i, j) for i in range(len(items)) for j in range(i))
        used = set()
        for dot, i, j in pairs:
            if dot < -0.94 and i not in used and j not in used:
                used |= {i, j}
                partner[n, items[i][0]] = items[j][0]
                partner[n, items[j][0]] = items[i][0]
    edges = {e: d for u, v, k, d in g.edges(keys=True, data=True) for e in [(u, v, k) if d['a'] == u else (v, u, k)]}
    done, result = set(), []

    def walk(e, n):
        """Follow from edge e leaving through node n."""
        way = []
        while (n, e) in partner:
            e = partner[n, e]
            if e in done:
                break
            done.add(e)
            forward = e[0] == n
            way.append((e, forward))
            n = e[1] if forward else e[0]
        return way, n
    for e in edges:
        if e in done:
            continue
        done.add(e)
        fw, end = walk(e, e[1])
        bw, start = walk(e, e[0])
        way = [(x, not f) for x, f in reversed(bw)] + [(e, True)] + fw
        pts, codes, nodes = [], [], [start]
        for x, f in way:
            nodes.append(x[1] if f else x[0])
            p = edges[x]['pts'] if f else edges[x]['pts'][::-1]
            codes.append((edges[x]['code'], LineString(p).length))
            pts += p if not pts else p[1:]
        result.append({'start': start, 'end': end, 'pts': pts, 'codes': codes, 'nodes': nodes})
    return result
