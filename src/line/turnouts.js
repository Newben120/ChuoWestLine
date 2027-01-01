import { BoxGeometry, BufferAttribute, Group, Matrix4, Mesh, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';
import { random } from './textures.js';

// Turnouts where one track of data/route.json leaves another. Everything is laid out across the track that goes straight on
// (the host): `o` is how far the middle of the other track has moved aside, and all rails follow from it.

const HALF = 0.5335;                     // gauge face from the middle
const HEAD = 0.065;
const FLANGE = 0.045;                    // way for the flanges through the crossing
const GUARD = 0.042;
const STEP = 0.6;                        // also the pitch of the sleepers
const TOE = 0.006, SPLIT = 0.17, CLEAR = 2.12;
const CROSS = 2 * HALF;
const OPEN = 0.1;                        // a blade that lies away
const FACE = 0.0045;

/** @typedef {{host: Track, side: Track, end: 'from' | 'to', sign: 1 | -1, rows: {u: number, s: number, o: number}[], toe: number, clear: number}} Turnout */

/** @param {Map<string, Track>} tracks @returns {Turnout[]} */
export function plan(tracks) {
  const list = [];
  for (const side of tracks.values()) for (const end of ['from', 'to']) {
    const joint = side[end];
    if (!joint) continue;
    const host = tracks.get(joint[0]);
    const rows = [];
    let around = joint[1];
    for (let u = 0; u < Math.min(side.length, 60); u += STEP / 2) {
      const p = side.at(end === 'from' ? u : side.length - u);
      const q = host.nearest(p.x, p.z, around - 12, around + 12);
      around = q.s;
      const c = host.at(q.s), [lx, lz] = left(c);
      rows.push({ u, s: q.s, o: (p.x - c.x) * lx + (p.z - c.z) * lz });
      if (Math.abs(rows.at(-1).o) > CLEAR) break;
    }
    const last = rows.at(-1);
    if (Math.abs(last.o) < CROSS + 0.3) continue;                    // the tracks end in each other
    const sign = Math.sign(last.o);
    for (const r of rows) r.o *= sign;
    const start = Math.max(0, rows.findIndex((r) => r.o > TOE) - 1);
    list.push({ id: `${side.id}.${end}`, host, side, end, sign, rows: rows.slice(start), toe: rows[start].u, clear: last.u, way: Math.sign(last.s - rows[0].s) });
  }
  return list;
}

/** What the plain track leaves out because the turnout draws it. Keys: rail +1 (left) and -1, sleepers, ballast. */
export function gaps(turnouts) {
  const map = new Map();
  const add = (track, key, a, b) => {
    if (!map.has(track)) map.set(track, { 1: [], '-1': [], sleepers: [], ballast: [], wide: [] });
    map.get(track)[key].push(key === 'wide' ? a : [Math.min(a, b), Math.max(a, b)]);
  };
  for (const t of turnouts) {
    const first = t.rows[0], last = t.rows.at(-1);
    add(t.host, t.sign, first.s, last.s);
    add(t.host, 'sleepers', first.s - t.way * 1.2, last.s + t.way * 0.3);
    add(t.host, 'wide', t);
    const forward = (t.end === 'from' ? 1 : -1) * t.way;                // does the other track run the way of the host?
    const at = (u) => (t.end === 'from' ? u : t.side.length - u);
    add(t.side, -t.sign * forward, at(0), at(last.u));
    add(t.side, t.sign * forward, at(0), at(first.u));
    add(t.side, 'sleepers', at(-0.3), at(last.u + 0.3));
    add(t.side, 'ballast', at(0), at(last.u));
  }
  return map;
}

/** Parts of [a, b] outside a list of ranges. */
export function without([a, b], ranges) {
  let left = [[a, b]];
  for (const [p, q] of ranges) left = left.flatMap(([x, y]) => (q <= x || p >= y ? [[x, y]] : [[x, p], [q, y]].filter(([m, n]) => n - m > 0.02)));
  return left;
}

/** Rails of a turnout as runs of rows with the reach of the head across the host, in metres to the side of the turnout. */
function runs({ rows }) {
  const pick = (from, to, span) => rows.filter((r) => r.o >= from && r.o <= to).map((r) => ({ s: r.s, u: r.u, span: span(r) }));
  const cross = rows.find((r) => r.o > CROSS).u;
  const guard = (span) => rows.filter((r) => r.u > cross - 1.9 && r.u < cross + 1.3).map((r) => {
    const flare = Math.max(0, Math.abs(r.u - cross + 0.3) - 1.1) * 0.09;
    const [a, b, k] = span(r);
    return { s: r.s, u: r.u, span: [a + k * flare, b + k * flare] };
  });
  const wing = CROSS + 0.16;
  const closure = {
    main: (r) => (r.o < CROSS - FLANGE ? [HALF, HALF + Math.min(HEAD, Math.max(r.o, 0.004))] : [r.o - HALF + FLANGE, r.o - HALF + FLANGE + HEAD]),
    side: (r) => (r.o < CROSS - FLANGE ? [r.o - HALF - Math.min(HEAD, Math.max(r.o, 0.004)), r.o - HALF] : [HALF - FLANGE - HEAD, HALF - FLANGE]),
  };
  const length = rows.find((r) => r.o > SPLIT).u - rows[0].u;
  const blade = (span, shift) => pick(-1, SPLIT + 0.03, (r) => span(r).map((v) => v + shift * OPEN * Math.max(0, 1 - (r.u - rows[0].u) / length)));
  return {
    fixed: [
      pick(SPLIT, wing, closure.main), pick(SPLIT, wing, closure.side),
      pick(CROSS + 0.01, CROSS + 0.15, (r) => [HALF, r.o - HALF]),
      pick(CROSS + 0.13, 9, () => [HALF, HALF + HEAD]), pick(CROSS + 0.13, 9, (r) => [r.o - HALF - HEAD, r.o - HALF]),
      guard(() => [-HALF + GUARD, -HALF + GUARD + 0.05, 1]), guard((r) => [r.o + HALF - GUARD - 0.05, r.o + HALF - GUARD, -1]),
    ],
    straight: [blade(closure.main, 0), blade(closure.side, 1)],
    aside: [blade(closure.main, -1), blade(closure.side, 0)],
  };
}

/** Geometries of the running faces and of the sides of some runs. */
function rails(t, list, origin, sections, sweep) {
  const head = [], rust = [];
  for (const run of list) {
    if (run.length < 2) continue;
    const ordered = t.way > 0 ? run : run.slice().reverse();
    const secs = ordered.map((r) => sections(t.host, r.s, r.s + 0.01, 1, origin)[0]);
    const spans = ordered.map(({ span: [a, b] }) => (t.sign > 0 ? [a, b] : [-b, -a]));
    head.push(sweep(secs, [[1, 0], [-1, 0]], { rows: spans.map(([a, b]) => [[b - FACE, 0], [a + FACE, 0]]) }));
    const wall = (k) => spans.map(([a, b]) => {
      const m = (a + b) / 2, e = k > 0 ? b : a, w = Math.min(0.009, (b - a) / 2);
      const line = [[m + k * 0.06, -0.170], [m + k * 0.055, -0.155], [m + k * w, -0.142], [m + k * w, -0.06], [e, -0.045], [e, -0.006], [e - k * FACE, 0]];
      return k > 0 ? line : line.reverse();
    });
    for (const k of [1, -1]) {
      const rows = wall(k);
      for (let i = 0; i < rows[0].length - 1; i++) rust.push(sweep(secs, [[0, 1], [0, 0]], { rows: rows.map((r) => [r[i], r[i + 1]]) }));
    }
  }
  return { head: mergeGeometries(head), rust: mergeGeometries(rust) };
}

const paint = (g, c) => {
  const n = g.attributes.position.count;
  const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a.set(c, i * 3);
  g.deleteAttribute('uv');
  g.setAttribute('color', new BufferAttribute(a, 3));
  return g;
};

/** Long sleepers with the plates of all rails, and the rods of the point machine. */
function bed(t, origin, sections, machine) {
  const rnd = random(Math.round(t.rows[0].s * 13));
  const first = t.rows[0], length = t.clear - t.toe;
  const g = [];
  const at = (u) => {
    const i = Math.min(Math.max((u - t.toe) / (STEP / 2), 0), t.rows.length - 1.001);
    const a = t.rows[Math.floor(i)], b = t.rows[Math.floor(i) + 1], f = i - Math.floor(i);
    return u < t.toe ? { s: first.s - t.way * (t.toe - u), o: 0 } : { s: a.s + (b.s - a.s) * f, o: a.o + (b.o - a.o) * f };
  };
  const place = (geometry, u, across, y) => {
    const { s } = at(u);
    const [c] = sections(t.host, s, s + 0.01, 1, origin);
    const m = new Matrix4().makeBasis(new Vector3(...c.l), new Vector3(...c.u), new Vector3(...c.t)).setPosition(c.x, c.y, c.z);
    g.push(geometry.translate(across * t.sign, y, 0).applyMatrix4(m));
  };
  for (let u = t.toe - 0.9; u < t.toe + length + 0.2; u += STEP) {
    const { o } = at(u);
    const near = Math.abs(u - t.toe - 0.3) < 0.62 && machine;
    let a = -1.06 - rnd() * 0.05, b = Math.max(1.06, o + 1.04) + rnd() * 0.05;
    if (near) { if (machine > 0) b = Math.max(b, 2.15); else a = -2.15; }
    const v = 0.8 + rnd() * 0.4;
    place(paint(new BoxGeometry(b - a, 0.14, 0.225), [0.105 * v, 0.083 * v, 0.062 * v]), u, (a + b) / 2, -0.247);
    const plate = (x, w) => place(paint(new BoxGeometry(w, 0.012, 0.16), [0.085, 0.05, 0.032]), u, x, -0.171);
    if (o < 0.3) { plate(-HALF - 0.03 + o / 2, 0.36 + o); plate(HALF + 0.03 + o / 2, 0.36 + o); } else {
      plate(-HALF - 0.03, 0.28);
      plate(o + HALF + 0.03, 0.28);
      if (Math.abs(o - CROSS) < 0.3) plate(o / 2, 0.5 + Math.abs(o - CROSS));
      else { plate(HALF + 0.03, 0.28); plate(o - HALF - 0.03, 0.28); }
    }
  }
  if (machine) for (const [u, y] of [[t.toe + 0.12, -0.105], [t.toe + 0.62, -0.12]]) {
    const end = machine * 1.5;
    place(paint(new BoxGeometry(Math.abs(end) + 0.45, 0.03, 0.05), [0.06, 0.05, 0.045]), u, (end - machine * 0.45) / 2, y);
  }
  return mergeGeometries(g);
}

/** All turnouts of the section. Rails past the blades belong to the cells of the plain track; the rest is made near the eye. */
export class Turnouts {
  constructor(list, { sections, sweep, materials, parts, places }) {
    Object.assign(this, { list, sections, sweep, materials, parts });
    this.group = new Group();
    this.group.name = 'turnouts';
    for (const t of list) {
      const a = t.host.at(t.rows[0].s);
      t.at = new Vector3(a.x, a.y, a.z);
      t.aside = false;
      const [l, r] = places.beside(t.host, t.host.at(t.rows[0].s - t.way * 2));
      const away = [t.sign > 0 ? l : r, t.sign > 0 ? r : l];              // free room on the side of the turnout, and on the other
      t.machine = Math.max(...away) < 3 ? 0 : away[1] >= away[0] ? -1 : 1;
    }
    this.byId = new Map(list.map((t) => [t.id, t]));
  }

  /** Rails that do not move. */
  fixed(t, origin) {
    return rails(t, runs(t).fixed, origin, this.sections, this.sweep);
  }

  /** @param {string} id side track and its end, as "t012.from" @param {boolean} aside */
  set(id, aside) {
    const t = this.byId.get(id);
    if (!t || t.aside === aside) return;
    t.aside = aside;
    t.blades?.forEach((m) => { m.visible = m.userData.aside === aside; });
  }

  #make(t) {
    const node = new Group();
    node.position.copy(t.at);
    const all = runs(t);
    t.blades = [];
    for (const aside of [false, true]) {
      const g = rails(t, aside ? all.aside : all.straight, t.at, this.sections, this.sweep);
      for (const k of ['head', 'rust']) {
        const m = new Mesh(g[k], this.materials[k]);
        m.userData.aside = aside;
        m.visible = t.aside === aside;
        m.receiveShadow = true;
        t.blades.push(m);
        node.add(m);
      }
    }
    const wood = new Mesh(bed(t, t.at, this.sections, t.machine), this.parts.coat);
    wood.receiveShadow = true;
    node.add(wood);
    if (t.machine) {
      const m = this.parts.clone('point_machine');
      const [c] = this.sections(t.host, t.rows[0].s + t.way * 0.35, t.rows[0].s + t.way * 0.36, 1, t.at);
      const side = t.machine * t.sign;
      m.applyMatrix4(new Matrix4().makeBasis(new Vector3(...c.l).multiplyScalar(-side), new Vector3(...c.u), new Vector3(...c.t).multiplyScalar(-side)).setPosition(c.x, c.y, c.z));
      m.translateX(-1.78);
      m.translateY(-0.177);
      node.add(m);
    }
    this.group.add(node);
    return node;
  }

  update(eye, reach, budget) {
    for (const t of this.list) {
      const d = Math.hypot(t.at.x - eye.x, t.at.z - eye.z);
      if (d < reach && !t.node && budget > 0) {
        t.node = this.#make(t);
        budget -= 1;
      }
      if (t.node) t.node.visible = d < reach;
      if (t.node && d > Math.max(1500, reach * 1.3)) {
        t.node.removeFromParent();
        t.node.children.forEach((m) => { if (m.isMesh) m.geometry.dispose(); });
        t.node = t.blades = null;
      }
    }
    return budget;
  }
}
