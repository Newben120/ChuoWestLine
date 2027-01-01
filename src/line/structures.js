import { BoxGeometry, BufferAttribute, BufferGeometry, Group, Matrix4, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';
import { sections, sweep } from './rails.js';
import { mottle } from './textures.js';

const without = (list, ranges) => list.flatMap((q) => ranges.reduce((left, [p, r]) => left.flatMap(([x, y]) => (r <= x || p >= y ? [[x, y]] : [[x, p], [r, y]].filter(([m, n]) => n - m > 4))), [q]));

// Plain platforms and bridges: right in place, length and height, not yet in their details.

const EDGE = 1.56;                       // from the middle of the track to the edge of a platform
const PITCH = 4;

function mesh(geometry, material, origin, shadow = true) {
  const m = new Mesh(geometry, material);
  m.position.copy(origin);
  m.castShadow = shadow;
  m.receiveShadow = true;
  return m;
}

/** Quads between rows of points; rows run toward the end, neighbours lie to the right. */
function skin(rows, tile = 3) {
  const position = [], uv = [], index = [];
  const m = rows[0].length;
  let along = 0;
  rows.forEach((row, j) => {
    if (j) along += Math.hypot(row[0][0] - rows[j - 1][0][0], row[0][2] - rows[j - 1][0][2]);
    let across = 0;
    row.forEach((p, i) => {
      if (i) across += Math.hypot(p[0] - row[i - 1][0], p[1] - row[i - 1][1], p[2] - row[i - 1][2]);
      position.push(...p);
      uv.push(across / tile, along / tile);
      if (j && i) {
        const k = j * m + i;
        index.push(k - m - 1, k - m, k - 1, k - m, k, k - 1);
      }
    });
  });
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

export class Structures {
  /** @param {{tracks: Map<string, Track>, section: object, built: Map<Track, number[][]>}} line built: ranges that have a set of their own */
  constructor({ tracks, section, built, own }) {
    this.group = new Group();
    this.group.name = 'structures';
    this.tracks = tracks;
    this.top = section.platformHeight.value;
    const spots = mottle(256, 21, [5, 13, 41, 90], 0.2);
    const stone = (color, roughness = 0.9) => {
      const m = new MeshStandardMaterial({ color, roughness });
      m.onBeforeCompile = (shader) => {
        shader.uniforms.spots = { value: spots };
        shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = uv;');
        shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vSpot;\nuniform sampler2D spots;')
          .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= 0.66 + 0.68 * texture2D(spots, vSpot).r;');
      };
      m.customProgramCacheKey = () => 'stone';
      return m;
    };
    this.materials = {
      asphalt: stone(0x6d6c69), coping: stone(0xaeaaa1), wall: stone(0x8f8b83), deck: stone(0x9c9a93), yellow: stone(0xd0a21c),
      white: stone(0xe6e5df), roof: stone(0xb9bdbd, 0.6), post: new MeshStandardMaterial({ color: 0xa7adac, roughness: 0.55, metalness: 0.3 }),
    };
    this.platforms = [];
    this.bridges = [];
    for (const station of section.stations) if (!own.has(station.name)) for (const p of station.platforms) this.#platform(p);
    for (const t of tracks.values()) for (const [a, b] of without(t.bridges, built.get(t) ?? [])) if (b - a > 4) this.#bridge(t, Math.max(a, t.start), Math.min(b, t.length));
    this.#gather();
  }

  /** Bridges of a square of 600 m become one mesh. */
  #gather() {
    const cells = new Map();
    for (const m of this.bridges) {
      const k = `${Math.floor(m.position.x / 600)},${Math.floor(m.position.z / 600)}`;
      (cells.get(k) ?? cells.set(k, []).get(k)).push(m);
    }
    for (const list of cells.values()) {
      const at = list[0].position.clone();
      const g = mergeGeometries(list.map((m) => m.geometry.translate(m.position.x - at.x, m.position.y - at.y, m.position.z - at.z)));
      this.group.add(mesh(g, this.materials.deck, at));
    }
  }

  /** Platforms are not drawn where they are too small to be seen. */
  update(eye) {
    for (const p of this.platforms) p.node.visible = p.at.distanceTo(eye) < 1900;
  }

  /** Edges of a platform at a place along the down track: left and right one seen toward Nakatsugawa, on its top. @returns {number[][]} two points on the line */
  edge(p, s) {
    const down = this.tracks.get('down');
    const q = down.at(s);
    const beside = (id, side, off) => {                                // side +1 = left of the track
      const t = this.tracks.get(id);
      const e = t.at(t.nearest(q.x, q.z).s);
      let [lx, lz] = left(e);
      const turn = e.tx * q.tx + e.tz * q.tz < 0 ? -1 : 1;             // the track may be laid out the other way
      lx *= turn * side;
      lz *= turn * side;
      return [e.x + lx * off, e.y + this.top, e.z + lz * off];
    };
    if (p.kind === 'island') return [beside(p.tracks[0], -1, EDGE), beside(p.tracks[1], 1, EDGE)];
    let w = p.width;
    if (p.widths) {                                                    // [[s, width], ...]
      const i = Math.max(1, p.widths.findIndex(([at]) => at >= s) + 1 || p.widths.length) - 1;
      const [a, b] = [p.widths[Math.max(i - 1, 0)], p.widths[i]];
      w = a[1] + (b[1] - a[1]) * Math.min(Math.max((s - a[0]) / (b[0] - a[0] || 1), 0), 1);
    }
    if (p.side === 'R') return [beside(p.tracks[0], -1, EDGE), beside(p.tracks[0], -1, EDGE + w)];
    return [beside(p.tracks[0], 1, EDGE + w), beside(p.tracks[0], 1, EDGE)];
  }

  #platform(p) {
    const down = this.tracks.get('down');
    const [s0, s1] = p.body;
    const n = Math.round((s1 - s0) / PITCH);
    const m = down.at((s0 + s1) / 2);
    const origin = new Vector3(m.x, m.y, m.z);
    const edges = Array.from({ length: n + 1 }, (_, i) => this.edge(p, s0 + (s1 - s0) * i / n).map((q) => [q[0] - origin.x, q[1] - origin.y, q[2] - origin.z]));
    const mix = (a, b, d) => {                                          // d metres from a, or from b when negative
      const l = Math.hypot(b[0] - a[0], b[2] - a[2]);
      const f = d >= 0 ? d / l : 1 + d / l;
      return a.map((v, i) => v + (b[i] - v) * f);
    };
    const low = (q, y) => [q[0], q[1] + y, q[2]];
    const node = new Group();
    const add = (rows, material, tile, shadow) => node.add(mesh(skin(rows, tile), this.materials[material], origin, shadow));
    const wide = (e) => Math.hypot(e[1][0] - e[0][0], e[1][2] - e[0][2]);
    const tracksides = [p.kind === 'island' || p.side === 'R', p.kind === 'island' || p.side === 'L'];
    const inner = tracksides.map((on) => (on ? 0.6 : 0.02));
    add(edges.map(([a, b]) => [mix(a, b, inner[0]), mix(a, b, -inner[1])]), 'asphalt', 4, false);
    for (const k of [0, 1]) {
      const at = (e, d) => mix(e[k], e[1 - k], d);                        // metres from this edge inward
      const order = (r) => (k ? r.reverse() : r);
      const drop = (q) => low(q, -2.1);
      if (tracksides[k]) {
        add(edges.map((e) => order([low(at(e, 0), -0.14), at(e, 0), at(e, inner[k])])), 'coping', 2);
        add(edges.map((e) => order([drop(at(e, 0.2)), low(at(e, 0.2), -0.14), low(at(e, 0), -0.14)])), 'wall', 3);
        const room = (e) => wide(e) > 3.4;
        const use = edges.filter((e, i) => { const s = s0 + (s1 - s0) * i / n; return room(e) && s >= p.use[0] - 2 && s <= p.use[1] + 2; });
        if (use.length > 1) {
          add(use.map((e) => order([low(at(e, 0.8), 0.006), low(at(e, 1.1), 0.006)])), 'yellow', 1, false);
          add(use.map((e) => order([low(at(e, 0.66), 0.005), low(at(e, 0.74), 0.005)])), 'white', 1, false);
        }
      } else add(edges.map((e) => order([drop(at(e, 0)), low(at(e, 0), 1.2), low(at(e, 0.12), 1.2), at(e, 0.12)])), 'wall', 3);
    }
    for (const [i, turn] of [[0, 1], [n, -1]]) {                         // ends
      const [a, b] = edges[i];
      const rows = [[a, b], [low(a, -2.1), low(b, -2.1)]];
      add(turn > 0 ? rows.reverse() : rows, 'wall', 3);
    }
    const canopy = [];
    for (const [ra, rb] of p.roof) {
      const cut = edges.filter((_, i) => { const s = s0 + (s1 - s0) * i / n; return s >= ra - 2 && s <= rb + 2; });
      const over = (e, y) => [low(mix(e[0], e[1], tracksides[0] ? 0.25 : 0), y), low(mix(e[0], e[1], tracksides[1] ? -0.25 : -0.01), y)];
      add(cut.map((e) => { const [u, v] = over(e, 3.75), [q, r] = over(e, 3.45); return [q, u, v, r, q]; }), 'roof', 6);
      for (let i = 1; i < cut.length; i += 2) {
        const w = wide(cut[i]);
        for (const f of p.kind === 'island' && w > 6 ? [0.36, 0.64] : [p.kind === 'island' ? 0.5 : p.side === 'R' ? 0.72 : 0.28]) {
          const [a, b] = cut[i];
          canopy.push(new BoxGeometry(0.2, 3.5, 0.2).translate(a[0] + (b[0] - a[0]) * f, a[1] + 1.75, a[2] + (b[2] - a[2]) * f));
        }
      }
    }
    if (canopy.length) node.add(mesh(mergeGeometries(canopy), this.materials.post, origin));
    this.group.add(node);
    this.platforms.push({ node, at: origin });
  }

  #bridge(t, a, b) {
    const long = b - a;
    const deep = long > 60 ? 2.0 : long > 25 ? 1.7 : 1.35;
    for (let from = a; from < b - 0.5; from += 100) {
      const to = Math.min(from + 100, b);
      const m = t.at((from + to) / 2);
      const origin = new Vector3(m.x, m.y, m.z);
      const secs = sections(t, from, to, 5, origin);
      const alone = [1, -1].map((side) => !this.#neighbour(t, (from + to) / 2, side));
      const parts = [];
      const l = alone[0] ? 2.75 : 2.05, r = alone[1] ? -2.75 : -2.05;
      parts.push(sweep(secs, [[l, -0.78], [r, -0.78], [r, -1.05], [-1.5, -deep], [1.5, -deep], [l, -1.05], [l, -0.78]], { tile: 3 }));
      if (long > 25) for (const [k, x] of [[0, l], [1, r]]) if (alone[k]) {
        const o = k ? 1 : -1;
        const wall = [[x, -0.8], [x, 0.35], [x + 0.14 * o, 0.35], [x + 0.14 * o, -0.8]];
        parts.push(sweep(secs, k ? wall.reverse() : wall, { tile: 3 }));
      }
      if (long > 60) for (let s = Math.ceil(from / 22) * 22; s < to; s += 22) {
        if (s < a + 8 || s > b - 8) continue;
        const [c] = sections(t, s, s + 0.01, 1, origin);
        const pier = new BoxGeometry(3.0, 12, 1.5).translate(0, -deep - 6, 0);
        parts.push(pier.applyMatrix4(new Matrix4().makeBasis(new Vector3(...c.l).setY(0).normalize(), new Vector3(0, 1, 0), new Vector3(...c.t).setY(0).normalize()).setPosition(c.x, c.y, c.z)));
      }
      this.bridges.push(mesh(mergeGeometries(parts), this.materials.deck, origin));
    }
  }

  /** Another track within 6 m on this side. */
  #neighbour(t, s, side) {
    const p = t.at(s);
    const [lx, lz] = left(p);
    const x = p.x + lx * side * 3.9, z = p.z + lz * side * 3.9;
    for (const o of this.tracks.values()) {
      if (o === t) continue;
      const q = o.nearest(x, z);
      if (q.distance < 2.2) return true;
    }
    return false;
  }
}

