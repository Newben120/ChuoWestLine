import { BufferAttribute, BufferGeometry } from 'three';
import { random } from '../textures.js';
import { BALCONY, FLAT, GALLERY, HIP, inside, SHED, triangles } from './plan.js';

// Turns a planned house into triangles. `full` adds what stands out of the plain body: eaves with a thickness, balconies,
// parapets, ridges, posts. Windows are pictures on the walls (material.js); near the eye real ones take their place (town.js).

export const MODE = { plain: 0, far: 1, near: 2, bars: 3, solar: 4, panel: 5, mesh: 6 };
const GREY = [176, 172, 163], WHITE = [214, 212, 206], DARK = [92, 90, 86];

export class Mould {
  constructor(sheets, room = 6000) {
    this.sheets = sheets;
    this.n = 0;
    this.i = 0;
    this.#grow(room);
    this.look = [0, 0, 0, 0];
    this.grid = [0, 0, 0, 0];
    this.paint = WHITE;
  }

  #grow(room) {
    const old = this;
    const make = (T, k, a) => { const t = new T(room * k); if (a) t.set(a); return t; };
    Object.assign(this, {
      room, position: make(Float32Array, 3, old.position), normal: make(Int8Array, 4, old.normal), uv: make(Float32Array, 2, old.uv), paints: make(Uint8Array, 4, old.paints),
      looks: make(Uint8Array, 4, old.looks), grids: make(Uint16Array, 4, old.grids), index: make(Uint32Array, 3, old.index),
    });
  }

  wear(sheet, paint, mode = 0, tall = 0) {
    this.look = [typeof sheet === 'number' ? sheet : this.sheets[sheet], mode, 0, 0];
    this.grid = [0, 0, Math.round(tall * 1000), 0];
    this.paint = paint;
    return this;
  }

  point(x, y, z, nx, ny, nz, u, v) {
    if (this.n >= this.room) this.#grow(this.room * 2);
    const n = this.n++;
    this.position.set([x, y, z], n * 3);
    this.normal.set([nx * 127, ny * 127, nz * 127, 0], n * 4);
    this.uv.set([u, v], n * 2);
    this.paints.set(this.paint, n * 4);
    this.looks.set(this.look, n * 4);
    this.grids.set(this.grid, n * 4);
    return n;
  }

  tri(a, b, c) {
    if (this.i + 3 > this.index.length) this.#grow(this.room * 2);
    this.index[this.i++] = a;
    this.index[this.i++] = b;
    this.index[this.i++] = c;
  }

  /** Corners anticlockwise seen from outside, each [x, y, z]; uv one pair for each corner. */
  face(points, normal, uv) {
    const f = this.n;
    points.forEach((p, k) => this.point(...p, ...normal, ...uv[k]));
    for (let k = 1; k < points.length - 1; k++) this.tri(f, f + k, f + k + 1);
  }

  /** A box standing along a direction: from the middle of its foot, `l` along t, `d` across, `h` up. */
  box(x, y, z, tx, tz, l, h, d, { top = true, bottom = true, ends = true } = {}) {
    const nx = -tz, nz = tx;
    const at = (a, up, c) => [x + tx * a + nx * c, y + up, z + tz * a + nz * c];
    const [a, c] = [l / 2, d / 2];
    const flat = [[0, 0], [l, 0], [l, h], [0, h]];
    this.face([at(-a, 0, c), at(a, 0, c), at(a, h, c), at(-a, h, c)], [nx, 0, nz], flat);
    this.face([at(a, 0, -c), at(-a, 0, -c), at(-a, h, -c), at(a, h, -c)], [-nx, 0, -nz], flat);
    if (ends) {
      const e = [[0, 0], [d, 0], [d, h], [0, h]];
      this.face([at(a, 0, c), at(a, 0, -c), at(a, h, -c), at(a, h, c)], [tx, 0, tz], e);
      this.face([at(-a, 0, -c), at(-a, 0, c), at(-a, h, c), at(-a, h, -c)], [-tx, 0, -tz], e);
    }
    const f = [[0, 0], [l, 0], [l, d], [0, d]];
    if (top) this.face([at(-a, h, c), at(a, h, c), at(a, h, -c), at(-a, h, -c)], [0, 1, 0], f);
    if (bottom) this.face([at(-a, 0, -c), at(a, 0, -c), at(a, 0, c), at(-a, 0, c)], [0, -1, 0], f);
  }

  /** A square bar from p to q. */
  beam(p, q, w, h) {
    const d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], l = Math.hypot(...d), g = Math.hypot(d[0], d[2]) || 1;
    const s = [-d[2] / g * w / 2, 0, d[0] / g * w / 2], up = [-d[0] * d[1] / l / g, g / l, -d[2] * d[1] / l / g];
    const at = (e, a, b) => [e[0] + s[0] * a + up[0] * b * h, e[1] + up[1] * b * h, e[2] + s[2] * a + up[2] * b * h];
    const f = [[0, 0], [l, 0], [l, h], [0, h]], n = [s[0] * 2 / w, 0, s[2] * 2 / w];
    this.face([at(p, 1, 0), at(q, 1, 0), at(q, 1, 1), at(p, 1, 1)], n, f);
    this.face([at(q, -1, 0), at(p, -1, 0), at(p, -1, 1), at(q, -1, 1)], n.map((v) => -v), f);
    this.face([at(p, 1, 1), at(q, 1, 1), at(q, -1, 1), at(p, -1, 1)], up, f);
  }

  geometry() {
    const g = new BufferGeometry(), n = this.n;
    g.setAttribute('position', new BufferAttribute(this.position.slice(0, n * 3), 3));
    g.setAttribute('normal', new BufferAttribute(this.normal.slice(0, n * 4), 4, true));
    g.setAttribute('uv', new BufferAttribute(this.uv.slice(0, n * 2), 2));
    g.setAttribute('paint', new BufferAttribute(this.paints.slice(0, n * 4), 4, true));
    g.setAttribute('look', new BufferAttribute(this.looks.slice(0, n * 4), 4));
    g.setAttribute('grid', new BufferAttribute(this.grids.slice(0, n * 4), 4));
    g.setIndex(new BufferAttribute(n > 65535 ? this.index.slice(0, this.i) : new Uint16Array(this.index.subarray(0, this.i)), 1));
    g.computeBoundingSphere();
    return g;
  }
}

/** The rectangles of the roof with their slopes: which way the ridge runs, how far the planes reach. */
export function slopes(b) {
  const [ux, uz] = b.u, main = b.rects[0];
  const across = b.ridge ? main.a : main.b;
  const p = b.roof === SHED ? b.rise / (2 * across) : b.rise / across;
  const over = { kawara: 0.6, slate: 0.45, tiles: 0.45, seam: 0.35, folded: 0.2, flat: 0.2 }[b.coverName];
  return b.rects.map((r, i) => {
    const turned = i === 0 ? b.ridge : r.b > r.a ? 1 : 0;
    const t = turned ? [-uz, ux] : [ux, uz];                              // along the ridge
    const [l, w] = turned ? [r.b, r.a] : [r.a, r.b];
    return { x: r.x, z: r.z, t, n: [-t[1], t[0]], l, w, p, over, hip: b.roof === HIP, shed: b.roof === SHED, rise: b.roof === SHED ? p * 2 * w : p * w };
  });
}

const THICK = 0.13;

function pitched(m, b, full) {
  const top = b.base + b.eaves;
  const kawara = b.coverName === 'kawara';
  for (const r of slopes(b)) {
    const { t, n, l, w, p, over, rise } = r;
    const at = (a, c, y) => [r.x + t[0] * a + n[0] * c, y, r.z + t[1] * a + n[1] * c];
    const g = Math.hypot(1, p);
    const y0 = top + THICK;
    const plane = (a0, a1, r0, r1, sign, from, to) => {                    // eave a0..a1 at distance `from` from the middle, ridge r0..r1 at `to`
      const y = (c) => y0 + (r.shed ? p * (c + w) : p * (w - Math.abs(c)));
      const c0 = sign * from, c1 = sign * to;
      const q = [[a0, c0], [a1, c0], [r1, c1], [r0, c1]];
      if (sign < 0) q.reverse();
      const len = Math.abs(from - to) * g;
      const uv = q.map(([a, c]) => [a * sign + 50, c === c0 ? 0 : len]);
      const up = r.shed ? [-n[0] * p / g, 1 / g, -n[1] * p / g] : [n[0] * sign * p / g, 1 / g, n[1] * sign * p / g];
      const seen = r0 === r1 ? [q[0], q[1], q[2]] : q;
      const uvs = r0 === r1 ? [uv[0], uv[1], uv[2]] : uv;
      if (r0 === r1 && sign < 0) { seen.splice(0, 3, q[1], q[2], q[3]); uvs.splice(0, 3, uv[1], uv[2], uv[3]); }
      m.wear(b.cover + 8, b.tiles);
      m.face(seen.map(([a, c]) => at(a, c, y(c))), up, uvs);
      if (full) {
        m.wear('mortar', b.style === 'siding' || b.style === 'modern' ? WHITE : [168, 158, 142]);
        m.face([...seen].reverse().map(([a, c]) => at(a, c, y(c) - THICK - 0.02)), up.map((v) => -v), [...uvs].reverse());
      }
      return y;
    };
    const verge = r.hip ? 0 : 0.32;
    const board = kawara ? [118, 104, 86] : b.style === 'mortar' ? [150, 140, 124] : [70, 62, 56];
    const edge = (a, c, a2, c2, ya, yb, nx, nz, h = THICK + 0.05) => {
      m.wear('mortar', board);
      const len = Math.hypot(a2 - a, c2 - c);
      m.face([at(a, c, ya - h), at(a2, c2, yb - h), at(a2, c2, yb + 0.015), at(a, c, ya + 0.015)], [nx, 0, nz], [[0, 0], [len, 0], [len, h], [0, h]]);
    };
    if (r.shed) {
      const y = plane(-l - verge, l + verge, -l - verge, l + verge, -1, w + over, -w - over);
      if (full) {
        const e = l + verge, c = w + over;
        edge(e, -c, -e, -c, y(-c), y(-c), -n[0], -n[1]);
        edge(-e, c, e, c, y(c), y(c), n[0], n[1]);
        edge(e, c, e, -c, y(c), y(-c), t[0], t[1]);
        edge(-e, -c, -e, c, y(-c), y(c), -t[0], -t[1]);
      }
      m.wear(b.wall, b.paint);
      const h = rise;
      m.face([at(-l, w, top), at(l, w, top), at(l, w, top + h), at(-l, w, top + h)], [n[0], 0, n[1]], [[0, b.eaves], [2 * l, b.eaves], [2 * l, b.eaves + h], [0, b.eaves + h]]);
      m.face([at(l, w, top), at(l, -w, top), at(l, w, top + h)], [t[0], 0, t[1]], [[0, b.eaves], [2 * w, b.eaves], [0, b.eaves + h]]);
      m.face([at(-l, -w, top), at(-l, w, top), at(-l, w, top + h)], [-t[0], 0, -t[1]], [[0, b.eaves], [2 * w, b.eaves], [2 * w, b.eaves + h]]);
      continue;
    }
    if (r.hip) {
      const k = Math.min(w, l), e = l + over, c = w + over, i = l - k;
      const y = plane(-e, e, -i, i, 1, c, 0);
      plane(-e, e, -i, i, -1, c, 0);
      for (const s of [1, -1]) {
        const q = [[s * e, s * c], [s * e, -s * c], [s * i, 0]];
        const up = [t[0] * s * p / g, 1 / g, t[1] * s * p / g];
        m.wear(b.cover + 8, b.tiles);
        m.face(q.map(([a, v], j) => at(a, v, j < 2 ? y(c) : y(0))), up, [[0, 0], [2 * c, 0], [c, c * g]]);
        if (full) {
          m.wear('mortar', WHITE);
          m.face([...q].reverse().map(([a, v], j) => at(a, v, (j > 0 ? y(c) : y(0)) - THICK - 0.02)), up.map((v) => -v), [[c, c * g], [2 * c, 0], [0, 0]]);
        }
      }
      if (full) {
        edge(-e, c, e, c, y(c), y(c), n[0], n[1]);
        edge(e, -c, -e, -c, y(c), y(c), -n[0], -n[1]);
        edge(e, c, e, -c, y(c), y(c), t[0], t[1]);
        edge(-e, -c, -e, c, y(c), y(c), -t[0], -t[1]);
        m.wear('mortar', b.tiles.map((v) => v * 0.88));
        const [rw, rh] = kawara ? [0.26, 0.20] : [0.15, 0.06];
        if (i > 0.1) m.beam(at(-i, 0, y(0) - 0.03), at(i, 0, y(0) - 0.03), rw, rh);
        for (const sa of [1, -1]) for (const sc of [1, -1]) m.beam(at(sa * e, sc * c, y(c) - 0.02), at(sa * i, 0, y(0) - 0.03), rw * 0.8, rh * 0.7);
      }
      continue;
    }
    const e = l + verge, c = w + over;
    const y = plane(-e, e, -e, e, 1, c, 0);
    plane(-e, e, -e, e, -1, c, 0);
    m.wear(b.wall, b.paint);
    for (const s of [1, -1]) m.face([at(s * l, s * w, top - 0.02), at(s * l, -s * w, top - 0.02), at(s * l, 0, top + rise)], [t[0] * s, 0, t[1] * s], [[0, b.eaves], [2 * w, b.eaves], [w, b.eaves + rise]]);
    if (full) {
      edge(-e, c, e, c, y(c), y(c), n[0], n[1]);
      edge(e, -c, -e, -c, y(c), y(c), -n[0], -n[1]);
      for (const s of [1, -1]) {
        edge(s * e, s * c, s * e, 0, y(c), y(0), t[0] * s, t[1] * s, THICK + 0.1);
        edge(s * e, 0, s * e, -s * c, y(0), y(c), t[0] * s, t[1] * s, THICK + 0.1);
      }
      m.wear('mortar', b.tiles.map((v) => v * 0.88));
      m.beam(at(-e, 0, y(0) - 0.03), at(e, 0, y(0) - 0.03), kawara ? 0.26 : 0.15, kawara ? 0.24 : 0.06);
    }
  }
}

/** The ring drawn in by d, corner by corner. */
function inset(b, d) {
  const n = b.walls.length;
  return b.walls.map((w, i) => {
    const o = b.walls[(i + n - 1) % n];
    const k = 1 + w.nx * o.nx + w.nz * o.nz;
    const f = Math.min(d / Math.max(k, 0.25), d * 2);
    return [w.p[0] - (w.nx + o.nx) * f, w.p[1] - (w.nz + o.nz) * f];
  });
}

function flat(m, b, full) {
  const top = b.base + b.eaves, { ring } = b;
  const cut = b.triangles ??= triangles(ring);
  const deck = full ? top - (b.eaves > 8 ? 0.75 : 0.35) : top;
  const lay = (points, y, up) => {
    const f = m.n;
    for (const [x, z] of points) m.point(x, y, z, 0, up, 0, x, z);
    for (const t of cut) m.tri(f + t[0], f + (up > 0 ? t[1] : t[2]), f + (up > 0 ? t[2] : t[1]));
  };
  m.wear(b.cover + 8, b.tiles);
  lay(ring, deck, 1);
  if (b.style === 'open') {
    m.wear('ribbed', WHITE);
    lay(ring, top - 0.3, -1);
    return;
  }
  if (!full) return;
  const small = b.style === 'shed' || b.style === 'modern';
  const inner = inset(b, small ? 0.12 : 0.22);
  const n = ring.length;
  ring.forEach((p, i) => {
    const w = b.walls[i], j = (i + 1) % n, q = ring[j], a = inner[i], c = inner[j];
    if (w.l < 0.05) return;
    m.wear(b.wall, b.paint);
    m.face([[c[0], deck, c[1]], [a[0], deck, a[1]], [a[0], top, a[1]], [c[0], top, c[1]]], [-w.nx, 0, -w.nz], [[0, deck - b.base], [w.l, deck - b.base], [w.l, b.eaves], [0, b.eaves]]);
    m.wear('mortar', small ? DARK : WHITE);
    m.face([[p[0], top, p[1]], [q[0], top, q[1]], [c[0], top, c[1]], [a[0], top, a[1]]], [0, 1, 0], [[0, 0], [w.l, 0], [w.l, 0.2], [0, 0.2]]);
  });
  if ((b.style === 'mansion' || b.style === 'office' || b.style === 'public') && b.storeys > 2 && b.radius > 6 && inside(ring, b.x, b.z)) {
    const s = b.walls[b.south] ?? b.walls[0];                              // house of the lift and the stairs
    m.wear(b.wall, b.paint);
    m.box(b.x, deck, b.z, s.tx, s.tz, 5.2, 3.3, 3.4, { bottom: false });
  }
}

function terraces(m, b) {
  const rnd = random(b.seed * 3 + 5);
  const kind = b.style === 'apartment' ? (rnd() < 0.7 ? 'bars' : 'wall') : rnd() < 0.5 ? 'wall' : rnd() < 0.5 ? 'panel' : 'bars';
  const tint = rnd() < 0.5 ? [150, 172, 178] : [186, 192, 194];
  const deep = b.style === 'apartment' ? 1.0 : 1.45;
  for (const w of b.walls) {
    if (w.kind === 0 || w.l < 2.6) continue;
    const l = w.l - 0.5, d = w.kind === GALLERY ? deep - 0.1 : deep;
    const at = (a, c) => [w.p[0] + w.tx * a + w.nx * c, w.p[1] + w.tz * a + w.nz * c];
    const [mx, mz] = at(w.l / 2, d / 2);
    for (let j = 1; j <= b.storeys; j++) {
      const y = b.base + b.lift + j * b.h;
      if (j === b.storeys) {                                              // cover over the uppermost
        if (b.roof !== FLAT) break;
        m.wear('concrete', WHITE).box(mx, y - 0.32, mz, w.tx, w.tz, l + 0.1, 0.16, d + 0.05);
        break;
      }
      m.wear('concrete', b.style === 'apartment' ? GREY : WHITE).box(mx, y - 0.17, mz, w.tx, w.tz, l, 0.17, d);
      const tall = w.kind === GALLERY ? 1.2 : 1.15;
      const look = w.kind === GALLERY && b.style === 'mansion' ? 'wall' : kind;
      if (look === 'wall') m.wear(b.wall, b.paint);
      else m.wear('mortar', look === 'bars' ? (b.style === 'apartment' ? [196, 188, 170] : [150, 150, 148]) : tint, look === 'bars' ? MODE.bars : MODE.panel, tall);
      const thick = look === 'wall' ? 0.13 : 0.04;
      const [fx, fz] = at(w.l / 2, d - thick / 2);
      m.box(fx, y, fz, w.tx, w.tz, l, tall, thick, { bottom: false });
      for (const e of [0.25 + thick / 2, w.l - 0.25 - thick / 2]) {
        const [ex, ez] = at(e, d / 2);
        m.box(ex, y, ez, w.nx, w.nz, d - thick, tall, thick, { bottom: false });
      }
      if (w.kind === BALCONY) {                                           // boards between the flats
        m.wear('mortar', WHITE);
        for (let i = 1; i < w.bays; i++) {
          if (w.w < 4 && i % 2) continue;
          const [ex, ez] = at(i * w.w, d / 2 - 0.05);
          m.box(ex, y, ez, w.nx, w.nz, d - 0.22, Math.min(2.0, b.h - 0.35), 0.03, { bottom: false });
        }
      }
    }
    if (b.style === 'apartment') {                                        // posts down to the ground
      m.wear('mortar', [168, 160, 142]);
      const n = Math.max(1, Math.round(l / 6.6));
      for (let i = 0; i <= n; i++) {
        const [ex, ez] = at(0.3 + (w.l - 0.6) * i / n, d - 0.06);
        m.box(ex, b.base - 0.6, ez, w.tx, w.tz, 0.11, b.lift + (b.storeys - 1) * b.h + 0.6, 0.11, { top: false, bottom: false });
      }
    }
  }
}

/** Sun panels on the slope that looks most to the south. */
function panels(m, b) {
  const rnd = random(b.seed * 11 + 3);
  if (!['siding', 'modern', 'mortar'].includes(b.style) || rnd() > (b.style === 'mortar' ? 0.07 : 0.2)) return;
  const r = slopes(b)[0], sign = r.shed ? -1 : Math.sign(r.n[1]) || 1;
  if (Math.abs(r.n[1]) < 0.45 || r.w < 2.2 || r.l < 2.6) return;
  const g = Math.hypot(1, r.p), up = [r.n[0] * sign * r.p / g, 1 / g, r.n[1] * sign * r.p / g];
  const y = (c) => b.base + b.eaves + THICK + 0.09 + (r.shed ? r.p * (c + r.w) : r.p * (r.w - Math.abs(c)));
  const half = (r.hip ? r.l - r.w * 0.75 : r.l - 0.5);
  if (half < 1.2) return;
  const [c0, c1] = r.shed ? [-r.w + 0.4, r.w - 0.5] : [r.w - 0.35, 0.5];
  const at = (a, c) => [r.x + r.t[0] * a + r.n[0] * c, y(c), r.z + r.t[1] * a + r.n[1] * c];
  m.wear('flat', [24, 30, 52], MODE.solar);
  const len = Math.abs(c1 - c0) * g, q = [at(-half, c0 * (r.shed ? 1 : sign)), at(half, c0 * (r.shed ? 1 : sign)), at(half, c1 * (r.shed ? 1 : sign)), at(-half, c1 * (r.shed ? 1 : sign))];
  const uv = [[0, 0], [2 * half, 0], [2 * half, len], [0, len]];
  const flip = r.shed || sign < 0;
  m.face(flip ? q.reverse() : q, up, flip ? uv.reverse() : uv);
}

/** @param {Mould} m @param {object} b planned @param {number} offset where its fields stand in the plan of the square */
export function raise(m, b, full) {
  const { base, eaves, storeys } = b;
  const grey = [b.wall, full ? MODE.near : MODE.far];
  if (b.style !== 'open') for (const w of b.walls) {
    if (w.l < 0.05) continue;
    const q = [w.p[0] + w.tx * w.l, w.p[1] + w.tz * w.l];
    m.look = [grey[0], w.kind === 0 ? 0 : grey[1], w.bays, storeys];
    m.grid = [w.offset, Math.round(w.w * 1000), Math.round(b.h * 1000), Math.round(b.lift * 1000)];
    m.paint = b.paint;
    m.face([[w.p[0], base - 1.2, w.p[1]], [q[0], base - 1.2, q[1]], [q[0], base + eaves, q[1]], [w.p[0], base + eaves, w.p[1]]], [w.nx, 0, w.nz], [[0, -1.2], [w.l, -1.2], [w.l, eaves], [0, eaves]]);
  }
  if (b.roof === FLAT || !b.rects.length) flat(m, b, full);
  else pitched(m, b, full);
  if (!full) return;
  if (b.style === 'apartment' || b.style === 'mansion') terraces(m, b);
  if (b.roof !== FLAT && b.rects.length) panels(m, b);
  if (b.style === 'open') {
    m.wear('mortar', [160, 162, 160]);
    for (const w of b.walls) {
      const n = Math.max(1, Math.round(w.l / 5));
      for (let i = 0; i < n; i++) m.box(w.p[0] + w.tx * w.l * i / n - w.nx * 0.15, base - 0.5, w.p[1] + w.tz * w.l * i / n - w.nz * 0.15, w.tx, w.tz, 0.13, eaves + 0.4, 0.13, { top: false, bottom: false });
    }
  }
}
