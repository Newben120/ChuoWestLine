import { BatchedMesh, Box3, BufferAttribute, BufferGeometry, Color, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Sphere, Vector2, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';
import { random } from './textures.js';
import { gaps, plan, Turnouts, without } from './turnouts.js';

// Rails, sleepers and ballast of every track. Heads of rails and ballast are always there; webs, feet and sleepers
// are built near the camera only.

const PIECE = 200;                       // metres of track built at a time
const CELL = 500;                        // tracks of a square this wide are drawn together
const SIGHT = 3400;                      // farther away a track is thinner than a pixel
const NEAR = 100;
const TILE = 1.6;                        // side of the picture of the ballast (blender/ballast.py)
const HEAD = { half: 0.0325, flat: 0.028, thick: 0.045 };
const DUST = [1, 0.92, 0.9, 0.72, 0.8, 0.8, 0.72, 0.9, 0.92, 1];          // darkened by brake dust near the rails
const APART = [2, 6.4];                  // a track this far beside another shares its ballast

/** Cross-sections along a track: position, and unit vectors to the left and up, tilted by the cant. */
export function sections(track, a, b, step, origin) {
  const n = Math.max(1, Math.round((b - a) / step));
  return Array.from({ length: n + 1 }, (_, i) => {
    const s = a + (b - a) * i / n;
    const p = track.at(s);
    const [lx, lz] = left(p);
    const c = Math.cos(p.roll), q = Math.sin(p.roll);
    return { s, x: p.x - origin.x, y: p.y - origin.y, z: p.z - origin.z, l: [lx * c, -q, lz * c], u: [lx * q, c, lz * q], t: [p.tx, p.ty, p.tz] };
  });
}

/**
 * Sweeps an open outline along a track. The outline runs so that its outside lies to the right of its direction, seen toward the end.
 * @param {object[]} secs @param {[number, number][]} line points (left, up) @param {{sharp?: boolean, paint?: (k: number, s: number) => number[], tile?: number, rows?: [number, number][][]}} options sharp: an edge at every point; rows: an outline of its own for every section
 */
export function sweep(secs, line, { sharp = true, paint, tile = 1, rows } = {}) {
  const strips = sharp ? line.slice(1).map((p, i) => [line[i], p]) : [line];
  const position = [], normal = [], uv = [], color = [], index = [];
  let k0 = 0;
  for (const strip of strips) {
    const across = [0];
    for (let i = 1; i < strip.length; i++) across.push(across[i - 1] + Math.hypot(strip[i][0] - strip[i - 1][0], strip[i][1] - strip[i - 1][1]));
    const facing = strip.map((_, i) => {
      const p = strip[Math.max(i - 1, 0)], q = strip[Math.min(i + 1, strip.length - 1)];
      const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
      return [(q[1] - p[1]) / l, -(q[0] - p[0]) / l];
    });
    const base = position.length / 3;
    secs.forEach((c, j) => (rows ? rows[j] : strip).forEach(([a, b], i) => {
      position.push(c.x + c.l[0] * a + c.u[0] * b, c.y + c.l[1] * a + c.u[1] * b, c.z + c.l[2] * a + c.u[2] * b);
      const [na, nb] = facing[i];
      normal.push(c.l[0] * na + c.u[0] * nb, c.l[1] * na + c.u[1] * nb, c.l[2] * na + c.u[2] * nb);
      uv.push((sharp ? line[0][0] + across[i] : a) / tile, c.s / tile);
      if (paint) color.push(...paint(k0 + i, c.s));
    }));
    const m = strip.length;
    for (let j = 0; j < secs.length - 1; j++) for (let i = 0; i < m - 1; i++) {
      const p = base + j * m + i;
      index.push(p, p + 1, p + m, p + 1, p + m + 1, p + m);
    }
    k0 += m - 1;
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('normal', new BufferAttribute(new Float32Array(normal), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  if (paint) g.setAttribute('color', new BufferAttribute(new Float32Array(color), 3));
  g.setIndex(index);
  return g;
}

const EDGE = new Vector3();
const shift = (line, x) => line.map(([a, b]) => [a + x, b]);

/** Matrix of a section: x to the left, y up, z along the track. */
function stand(c, skew = 0) {
  const m = new Matrix4().makeBasis(new Vector3(...c.l).addScaledVector(new Vector3(...c.t), skew), new Vector3(...c.u), new Vector3(...c.t).addScaledVector(new Vector3(...c.l), -skew));
  return m.setPosition(c.x, c.y, c.z);
}

/** Shows instances only on one side of a distance from the eye, so that a coarse and a fine set complete each other. */
function sieve(material, distance, inside, matrix = 'instanceMatrix') {
  const m = material.clone();
  m.onBeforeCompile = (shader) => {
    shader.uniforms.sieve = distance;
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nuniform float sieve;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        if (distance((modelMatrix * ${matrix} * vec4(0.0, 0.0, 0.0, 1.0)).xyz, cameraPosition) ${inside ? '>=' : '<'} sieve) transformed *= 0.0;`);
  };
  m.customProgramCacheKey = () => `sieve${inside}${matrix}`;
  return m;
}

/** Tracks by place, to find neighbours quickly. */
class Places {
  constructor(tracks, size = 16) {
    this.size = size;
    this.map = new Map();
    for (const t of tracks) for (let i = 0; i < t.count; i++) {
      const k = this.#key(t.x[i], t.z[i]);
      if (!this.map.has(k)) this.map.set(k, []);
      this.map.get(k).push(t, i);
    }
  }

  #key(x, z) { return Math.floor(x / this.size) * 100003 + Math.floor(z / this.size); }

  /** Sideways distance to the nearest other track on each side of a place of a track. @returns {[number, number]} left, right */
  beside(track, p) {
    const [lx, lz] = left(p);
    const found = [Infinity, Infinity];
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
      const list = this.map.get(this.#key(p.x + a * this.size, p.z + b * this.size));
      if (!list) continue;
      for (let k = 0; k < list.length; k += 2) {
        const t = list[k], i = list[k + 1];
        if (t === track) continue;
        const dx = t.x[i] - p.x, dz = t.z[i] - p.z;
        if (Math.abs(dx * p.tx + dz * p.tz) > t.step * 0.75 || Math.abs(t.y[i] - p.y) > 0.6) continue;
        const off = dx * lx + dz * lz;
        const side = off > 0 ? 0 : 1;
        found[side] = Math.min(found[side], Math.abs(off));
      }
    }
    return found;
  }
}

export class Rails {
  /** @param {Track[]} laid @param {Track[]} beds ballast without a track @param {Parts} parts @param {object} spec data/track.json @param {{fine: number, stones: number}} reach metres round the eye with every bolt, and with loose stones @param {Map<Track, number[][]>} [decks] ranges of bridges without ballast and sleepers @param {Map<Track, number[][]>} [slabs] ranges without ballast only */
  constructor(laid, beds, parts, spec, detail, decks = new Map(), slabs = new Map()) {
    this.group = new Group();
    this.group.name = 'rails';
    const tracks = [...laid, ...beds];
    this.tracks = tracks;
    this.red = new Set(spec.red.tracks);
    this.reach = detail;
    this.edge = { fine: { value: detail.fine }, stones: { value: detail.stones } };
    this.shelves = parts.track.ballast;
    this.kinds = Object.fromEntries(Object.entries(spec.kinds).map(([id, k]) => {
      const r = spec.rails[k.rail];
      const outline = parts.track.rails[k.rail];
      const under = outline.slice(0, outline.length / 2 + 1).filter(([, y]) => y < -HEAD.thick);
      return [id, { pitch: k.pitch / 1000, x: (spec.gauge + r.head) / 2000, under }];
    }));
    this.places = new Places(tracks);
    const normalMap = parts.picture('ballast_normal.webp', { srgb: false });
    this.materials = {
      ballast: new MeshStandardMaterial({ map: parts.picture('ballast.webp'), normalMap, normalScale: new Vector2(0.9, 0.9), roughness: 0.97, vertexColors: true }),
      head: new MeshStandardMaterial({ color: 0xa9adb0, metalness: 0.9, roughness: 0.28 }),
      rust: new MeshStandardMaterial({ color: 0x5a4030, roughness: 0.85, metalness: 0.1 }),
      coarse: sieve(parts.coat, this.edge.fine, false),
    };
    this.sleepers = { main: parts.merged('sleeper_pc_far'), side: parts.merged('sleeper_wood_far') };
    const pool = (names, distance, room) => {                                // only what stands before the eye is drawn, all in one call
      const all = names.map((n) => parts.merged(n)), count = (f) => all.reduce((s, g) => s + f(g), 0);
      const mesh = new BatchedMesh(room, count((g) => g.attributes.position.count), count((g) => g.index?.count ?? 0), sieve(parts.coat, distance, true, 'batchingMatrix'));
      Object.assign(mesh, { sortObjects: false, frustumCulled: false, receiveShadow: true });
      this.group.add(mesh);
      const p = { mesh, id: Object.fromEntries(all.map((g, i) => [names[i], mesh.addGeometry(g)])), used: 0, room: 0, limit: room };
      p.put = (name, matrix, tint) => {
        if (p.used >= p.limit) return;
        if (p.used === p.room) { mesh.addInstance(p.id[name]); p.room += 1; }
        mesh.setGeometryIdAt(p.used, p.id[name]);
        mesh.setMatrixAt(p.used, matrix);
        mesh.setColorAt(p.used, tint);
        mesh.setVisibleAt(p.used, true);
        p.used += 1;
      };
      return p;
    };
    this.fine = pool(['sleeper_pc', 'sleeper_wood_a', 'sleeper_wood_b'], this.edge.fine, detail.room[0]);
    this.loose = pool(['stones_a', 'stones_b'], this.edge.stones, detail.room[1]);
    const turnouts = plan(new Map(tracks.map((t) => [t.id, t])));
    this.gaps = gaps(turnouts);
    for (const t of beds) this.gaps.set(t, Object.fromEntries([1, -1, 'sleepers'].map((k) => [k, [[-1, t.length + 1]]])));
    for (const [map, kinds] of [[decks, ['sleepers', 'ballast']], [slabs, ['ballast', 'stones']]]) for (const [t, ranges] of map) {
      if (!ranges.length) continue;
      if (!this.gaps.has(t)) this.gaps.set(t, {});
      const g = this.gaps.get(t);
      for (const kind of kinds) g[kind] = [...(g[kind] ?? []), ...ranges];
    }
    this.turnouts = new Turnouts(turnouts, { sections, sweep, materials: this.materials, parts, places: this.places });
    this.group.add(this.turnouts.group);
    this.near = [];
    this.cells = new Map();
    for (const t of tracks) {
      for (let a = t.start; a < t.length - 1; a += PIECE) {
        const b = Math.min(a + PIECE, t.length), cell = this.#cell(t.at((a + b) / 2));
        cell.pieces.push([t, a, b]);
        for (const s of [a, (a + b) / 2, b]) { const { x, y, z } = t.at(s); cell.box.expandByPoint(EDGE.set(x, y, z)); }
      }
      const n = Math.max(1, Math.round((t.length - t.start) / NEAR));
      for (let i = 0; i < n; i++) {
        const a = t.start + (t.length - t.start) * i / n, b = t.start + (t.length - t.start) * (i + 1) / n;
        const p = t.at((a + b) / 2);
        this.near.push({ track: t, a, b, at: new Vector3(p.x, p.y, p.z), node: null });
      }
    }
    for (const t of turnouts) {
      this.#cell(t.host.at(t.rows[0].s)).turnouts.push(t);
    }
    for (const c of this.cells.values()) {
      const ball = c.box.expandByScalar(4).getBoundingSphere(new Sphere());
      c.middle = ball.center;
      c.radius = ball.radius;
    }
  }

  /** The tracks of a square, near or thin. They are made when they come into sight and given up behind. */
  #build(c, thin) {
    const parts = { ballast: [], head: [], rust: [] };
    for (const p of c.pieces) this.#far(...p, c.origin, parts, thin);
    if (!thin) for (const t of c.turnouts) {
      const g = this.turnouts.fixed(t, c.origin);
      parts.head.push(g.head);
      parts.rust.push(g.rust);
    }
    const node = new Group();
    node.position.copy(c.origin);
    for (const [name, list] of Object.entries(parts)) {
      if (!list.length) continue;
      const mesh = new Mesh(mergeGeometries(list), this.materials[name]);
      list.forEach((g) => g.dispose());
      mesh.receiveShadow = true;
      mesh.geometry.computeBoundingSphere();
      node.add(mesh);
    }
    this.group.add(node);
    return node;
  }

  #cell(m) {
    const key = `${Math.floor(m.x / CELL)}_${Math.floor(m.z / CELL)}`;
    if (!this.cells.has(key)) this.cells.set(key, { origin: new Vector3(m.x, m.y, m.z), pieces: [], turnouts: [], box: new Box3(), node: null, thin: null });
    return this.cells.get(key);
  }

  /** Left out of the plain track within a range: kind is 1 or -1 for a rail, 'sleepers' or 'ballast'. */
  #runs(t, kind, a, b) {
    return without([a, b], this.gaps.get(t)?.[kind] ?? []);
  }

  #far(t, a, b, origin, parts, thin) {
    const some = (list) => list.filter((_, i) => i % 5 === 0 || i === list.length - 1), half_ = (list) => list.filter((_, i) => i % 2 === 0);
    const step = t.kind === 'main' ? 4 : 5;
    const add = (geometry, name) => parts[name].push(geometry);
    const old = t.kind === 'main' ? 1 : 0.86, red = this.red.has(t.id);
    const shelf = this.shelves[t.kind];
    const wide = [...shelf.map(([x, y]) => [x, y]).reverse(), ...shelf.slice(1).map(([x, y]) => [-x, y])];
    const forks = this.gaps.get(t)?.wide ?? [];
    for (const [from, to] of this.#runs(t, 'ballast', a, b)) {
      const secs = sections(t, from, to, step, origin);
      const rows = secs.map((c) => {
        const p = t.at(c.s);
        const near = this.places.beside(t, p);
        const half = (side) => {
          let line = shelf;
          const gap = near[side];
          if (gap > APART[0] && gap < APART[1]) line = shelf.map(([x, y], i) => (i < 3 ? [x, y] : i === 3 ? [Math.max(shelf[2][0] + 0.05, gap / 2 - 0.5), y - 0.015] : [Math.max(shelf[2][0] + 0.2, gap / 2), shelf[3][1] - 0.05]));
          for (const f of forks) {                                    // the bed widens where another track leaves
            if (f.sign !== (side ? -1 : 1)) continue;
            const u = (c.s - f.rows[0].s) * f.way, end = (f.rows.at(-1).s - f.rows[0].s) * f.way;
            if (u < 0 || u > end + step) continue;
            const { o } = f.rows[Math.min(f.rows.length - 1, Math.round(u / end * (f.rows.length - 1)))];
            line = shelf.map(([x, y], i) => [x + (i > 1 ? o : 0), y]);
          }
          return line;
        };
        return [...half(0).slice().reverse(), ...half(1).slice(1).map(([x, y]) => [-x, y])];
      });
      const paint = (k, d) => {
        const v = DUST[Math.min(k, 9)] * old * (0.94 + 0.06 * Math.sin(d * 0.11 + k)) * 1.12;
        const rusty = k > 1 && k < 7;
        return red ? [v * 1.02, v * 0.84, v * 0.74] : [v, v * (rusty ? 0.93 : 0.985), v * (rusty ? 0.84 : 0.965)];
      };
      add(thin ? sweep(some(secs), half_(wide), { sharp: false, tile: TILE, rows: some(rows).map(half_), paint: (k, d) => paint(k * 2, d) }) : sweep(secs, wide, { sharp: false, tile: TILE, rows, paint }), 'ballast');
    }
    const { x } = this.kinds[t.kind];
    const { half: h, flat, thick } = HEAD;
    for (const k of [1, -1]) for (const [from, to] of this.#runs(t, k, a, b)) {
      const secs = sections(t, from, to, step, origin);
      add(sweep(thin ? some(secs) : secs, shift([[flat, 0], [-flat, 0]], k * x)), 'head');
      if (thin) continue;
      add(sweep(secs, shift([[-flat, 0], [-h, -0.006], [-h, -thick]], k * x)), 'rust');
      add(sweep(secs, shift([[h, -thick], [h, -0.006], [flat, 0]], k * x)), 'rust');
    }
  }

  #close(piece) {
    const { track: t, a, b, at } = piece;
    const node = new Group();
    node.position.copy(at);
    const { x, under } = this.kinds[t.kind];
    const right = [[HEAD.half, -HEAD.thick], ...under];
    const webs = [1, -1].flatMap((k) => this.#runs(t, k, a, b).flatMap(([from, to]) => {
      const secs = sections(t, from, to, 5, at);
      return [sweep(secs, shift(right.map(([p, y]) => [-p, y]), k * x)), sweep(secs, shift(right.slice().reverse(), k * x))];
    }));
    if (webs.length) {
      const rust = new Mesh(mergeGeometries(webs), this.materials.rust);
      rust.receiveShadow = true;
      node.add(rust);
    }
    const list = this.#row(piece);
    const mesh = new InstancedMesh(this.sleepers[t.kind], this.materials.coarse, list.length);
    const m = new Matrix4();
    list.forEach(({ matrix, tint }, i) => {
      mesh.setMatrixAt(i, m.copy(matrix).setPosition(matrix.elements[12] - at.x, matrix.elements[13] - at.y, matrix.elements[14] - at.z));
      mesh.setColorAt(i, tint);
    });
    mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    node.add(mesh);
    this.group.add(node);
    return node;
  }

  /** Places of the sleepers of a piece, in the frame of the line. */
  #row(piece) {
    if (piece.row) return piece.row;
    const { track: t, a, b } = piece;
    const n = Math.round((b - a) / this.kinds[t.kind].pitch);
    const rnd = random(Math.round(a * 7 + t.length));
    const zero = { x: 0, y: 0, z: 0 };
    const { sleepers: out = [], stones: clean = [] } = this.gaps.get(t) ?? {};
    const places = Array.from({ length: n }, (_, i) => a + (i + 0.5) * (b - a) / n).filter((s) => !out.some(([p, q]) => s > p && s < q));
    piece.row = places.map((s) => {
      const matrix = stand(sections(t, s, s + 0.01, 1, zero)[0], t.kind === 'side' ? (rnd() - 0.5) * 0.05 : 0);
      return { matrix, tint: new Color().setScalar(0.86 + rnd() * 0.26), kind: t.kind, stones: !clean.some(([p, q]) => s > p && s < q) };
    });
    return piece.row;
  }

  /** Takes other distances. */
  tune(detail) {
    this.reach = detail;
    this.edge.fine.value = detail.fine;
    this.edge.stones.value = detail.stones;
    [this.fine, this.loose].forEach((p, i) => { if (detail.room[i] > p.limit) p.mesh.setInstanceCount(p.limit = detail.room[i]); });
    this.centre = null;
  }

  /** Fills the sets with every detail round the eye again after it has moved a little. */
  #fine(eye) {
    if (this.centre && this.centre.distanceTo(eye) < 4) return;
    this.centre = eye.clone();
    const zero = new Vector3(Math.round(eye.x), Math.round(eye.y), Math.round(eye.z));
    const m = new Matrix4();
    const far = this.reach.fine + 5, some = this.reach.stones + 5;
    const pools = [this.fine, this.loose];
    for (const p of pools) { p.used = 0; p.mesh.position.copy(zero); }
    let k = 0;
    for (const piece of this.near) {
      if (Math.hypot(piece.at.x - eye.x, piece.at.z - eye.z) > NEAR + far) continue;
      for (const { matrix, tint, kind, stones } of this.#row(piece)) {
        k += 1;
        const e = matrix.elements;
        const d = Math.hypot(e[12] - eye.x, e[13] - eye.y, e[14] - eye.z);
        if (d > far) continue;
        m.copy(matrix).setPosition(e[12] - zero.x, e[13] - zero.y, e[14] - zero.z);
        this.fine.put(kind === 'main' ? 'sleeper_pc' : k % 2 ? 'sleeper_wood_a' : 'sleeper_wood_b', m, tint);
        if (stones && d < some) this.loose.put(k % 2 ? 'stones_a' : 'stones_b', m, tint);
      }
    }
    for (const p of pools) for (let i = p.used; i < p.room; i++) p.mesh.setVisibleAt(i, false);
  }

  /** Show sleepers round the camera; a few pieces are built per call. @param {Vector3} eye in the frame of the line */
  update(eye, budget = 3) {
    const { plain: PLAIN, sleepers: REACH } = this.reach, given = budget;
    this.#fine(eye);
    for (const c of this.cells.values()) {
      const d = Math.hypot(c.middle.x - eye.x, c.middle.z - eye.z) - c.radius;
      const plain = d >= PLAIN;
      if (d < (plain ? SIGHT : PLAIN)) {
        const k = plain ? 'thin' : 'node';
        if (!c[k] && (budget > 0 || d < 80)) { c[k] = this.#build(c, plain); budget -= plain ? 0.5 : 1; }
      }
      if (c.node) c.node.visible = !plain || (!c.thin && d < SIGHT);
      if (c.thin) c.thin.visible = d < SIGHT && !c.node?.visible;
      for (const [k, limit] of [['node', PLAIN + 300], ['thin', SIGHT + 600]]) if (c[k] && d > limit) {
        c[k].removeFromParent();
        c[k].children.forEach((m) => m.geometry.dispose());
        c[k] = null;
      }
    }
    for (const p of this.near) {
      const d = Math.hypot(p.at.x - eye.x, p.at.z - eye.z);
      const on = d < REACH && Math.abs(eye.y - p.at.y) < 140;
      if (on && !p.node && budget > 0) {
        p.node = this.#close(p);
        budget -= 1;
      }
      if (p.node) p.node.visible = on;
      if (p.node && d > Math.max(1500, REACH * 1.3)) {
        p.node.removeFromParent();
        for (const c of p.node.children) (c.isInstancedMesh ? c : c.geometry).dispose();
        p.node = null;
      }
    }
    this.left = given - this.turnouts.update(eye, REACH, budget);                                  // pieces built now: none when all is there
  }
}
