import { MathUtils, Vector3 } from 'three';
import { left } from '../line/track.js';
import { across, way } from './route.js';

const EYE = 1.6, PACE = 1.7, HURRY = 4;
const START = 0.13, STOP = 0.09;                     // seconds to reach a speed and to lose it
const TILES = [0.62, 1.12];                           // metres from the edge over the track: the rows of blocks to be felt
const BRIDGE = 1.7;                                   // a thing this wide is walked round without steering
const EDGE = 0.32, FENCE = 0.5;                       // how near the visitor gets to the edge over the track, and to walls
const BODY = 0.27;                                    // half the width of a visitor

/** The visitor on a platform. Nobody can leave it. */
export class Walker {
  /** @param {import('../line/structures.js').Structures} structures @param {Line} line @param {{station?: string, blocks?: number[][]}[]} sets */
  constructor(structures, line, sets = []) {
    Object.assign(this, { structures, line });
    this.blocks = new Map(sets.filter((q) => q.station).map((q) => [q.station, q.blocks]));       // things in the way, [s0, s1, off0, off1] along the down track
    this.keys = new Set();
    this.stick = [0, 0];                              // right, ahead: up to 1 for walking, beyond that for running
    this.speed = [0, 0];                              // east, south
    this.phase = 0;                                   // in steps
    this.pace = 0;                                    // metres per second made good
    this.path = [];                                   // corners of the way to the place that was tapped, [s, off]
    this.stepped = () => {};
    this.look = { yaw: 0, pitch: 0, zoom: 1 };
    this.eye = new Vector3();
    this.places = line.section.stations.flatMap((station) => station.platforms.map((p) => ({ station: station.name, p })));
    const on = (e, down) => {
      if (e.target.closest?.('input, select, dialog')) return;
      if (/^(Arrow|Key[WASDQE]$|Shift)/.test(e.code)) {
        this.keys[down ? 'add' : 'delete'](e.code);
        if (this.active && e.code.startsWith('Arrow')) e.preventDefault();
      }
    };
    addEventListener('keydown', (e) => on(e, true));
    addEventListener('keyup', (e) => on(e, false));
    addEventListener('blur', () => this.keys.clear());
  }

  /** @param {string} station @param {string} [id] of the platform @param {number} [s] place along the down track */
  stand(station, id, s) {
    const place = this.places.find((q) => q.station === station && q.p.id === id) ?? this.places.find((q) => q.station === station) ?? this.places[0];
    this.place = place;
    const { p } = place;
    this.s = MathUtils.clamp(s ?? p.use[0] + (p.use[1] - p.use[0]) * 0.55, p.use[0] + 1, p.use[1] - 1);
    this.f = p.kind === 'island' ? 0.42 : p.side === 'R' ? 0.35 : 0.65;
    this.#settle(null);
    this.#clear();
    const c = this.line.main.at(this.s);
    this.look.yaw = Math.atan2(c.tx, c.tz) + (p.kind === 'island' || p.side === 'R' ? 0.35 : -0.35);          // toward Nakatsugawa, a little to the track
    this.look.pitch = -0.04;
    this.look.zoom = 1;
    this.speed = [0, 0];
    this.path = [];
  }

  /** Stand where the visitor stood before the page was loaded again. */
  resume({ station, platform, s, f, yaw, pitch }) {
    this.stand(station, platform, s);
    this.f = f;
    this.#settle(null);
    if (this.#inside()) this.#clear();
    Object.assign(this.look, { yaw, pitch });
  }

  /** Stand beside a point of the line, two steps away from it. */
  beside(point, station) {
    let best = null;
    for (const q of this.places) {
      if (q.station !== station) continue;
      const s = this.line.main.nearest(point.x, point.z).s;
      const [a, b] = this.structures.edge(q.p, s);
      const d = Math.min(Math.hypot(a[0] - point.x, a[2] - point.z), Math.hypot(b[0] - point.x, b[2] - point.z));
      if (!best || d < best.d) best = { q, d, s, near: Math.hypot(a[0] - point.x, a[2] - point.z) < Math.hypot(b[0] - point.x, b[2] - point.z) };
    }
    this.stand(station, best.q.p.id, best.s);
    const [a, b] = this.structures.edge(this.place.p, this.s);
    const w = Math.hypot(b[0] - a[0], b[2] - a[2]);
    this.f = best.near ? 1.8 / w : 1 - 1.8 / w;
    this.#settle(null);
    this.#clear();
    this.look.yaw = Math.atan2(point.x - this.eye.x, point.z - this.eye.z);
  }

  /** Is there a thing where the visitor stands? */
  #inside(margin = BODY) {
    return this.things.some(([s0, s1, o0, o1]) => this.s > s0 - margin && this.s < s1 + margin && this.off > o0 - margin && this.off < o1 + margin);
  }

  get things() { return this.blocks.get(this.place.station) ?? []; }

  /** Go along the platform to the nearest place with nothing in it, with a little room if there is any. */
  #clear() {
    const { use } = this.place.p, from = this.s;
    for (const margin of [0.8, BODY]) for (let d = 0; d < 40; d += 0.5) for (const g of [1, -1]) {
      this.s = MathUtils.clamp(from + d * g, use[0] + FENCE, use[1] - FENCE);
      this.#settle(null);
      if (!this.#inside(margin)) return;
    }
    this.s = from;
    this.#settle(null);
  }

  /** Keeps the visitor on the platform and out of columns, benches, machines and stairs. The place itself is kept, not worked out anew
   * from the track: at sixty pictures a second a step is smaller than such roundings. @param {number[] | null} to wished place (x, z), or null for `s` and `f` */
  #settle(to) {
    const { main } = this.line, { use } = this.place.p;
    let [s, off] = to ? across(main, ...to, this.s) : [this.s, null];
    let kept = Boolean(to);
    const hold = (v, a, b) => { const w = MathUtils.clamp(v, a, b); if (w !== v) kept = false; return w; };
    s = hold(s, use[0] + FENCE, use[1] - FENCE);
    let reach = this.#reach(s);
    if (off === null) off = reach.edges[0] + (reach.edges[1] - reach.edges[0]) * this.f;
    off = hold(off, reach[0], reach[1]);
    if (to) {
      const near = this.things.filter(([s0, s1, o0, o1]) => s > s0 - 1 && s < s1 + 1 && off > o0 - 1 && off < o1 + 1);
      const deep = ([s0, s1, o0, o1]) => Math.min(s - s0 + BODY, s1 + BODY - s, off - o0 + BODY, o1 + BODY - off);
      for (let k = 0; k < 3; k++) for (const q of near) {
        const least = deep(q);
        if (least <= 1e-4) continue;
        const [s0, s1, o0, o1] = q;
        kept = false;
        if (least === s - s0 + BODY) s = s0 - BODY; else if (least === s1 + BODY - s) s = s1 + BODY; else if (least === off - o0 + BODY) off = o0 - BODY; else off = o1 + BODY;
      }
      if (!kept) {
        s = MathUtils.clamp(s, use[0] + FENCE, use[1] - FENCE);
        reach = this.#reach(s);
        off = MathUtils.clamp(off, reach[0], reach[1]);
        if (near.some((q) => deep(q) > 0.01)) return;                        // no room there
      }
    }
    const c = main.at(s), [lx, lz] = left(c), [o0, o1] = reach.edges;
    Object.assign(this, { s, off, f: (off - o0) / (o1 - o0) });
    this.eye.set(kept ? to[0] : c.x + lx * off, reach.heights[0] + (reach.heights[1] - reach.heights[0]) * this.f + EYE, kept ? to[1] : c.z + lz * off);
  }

  /** One step of the picture. Things in the way are passed on their nearer side. @param {number} dx @param {number} dz */
  #go(dx, dz) {
    const { x, z } = this.eye, want = Math.hypot(dx, dz);
    this.#settle([x + dx, z + dz]);
    const done = ((this.eye.x - x) * dx + (this.eye.z - z) * dz) / want;
    if (done > want * 0.5) return;
    const { main } = this.line, { s, off } = this, [t, p] = across(main, x + dx, z + dz, s), along = Math.abs(t - s) > Math.abs(p - off);
    const slip = BODY + 0.02, ahead = along ? [s + Math.sign(t - s) * 0.12, off] : [s, off + Math.sign(p - off) * 0.12];
    const b = this.things.find(([s0, s1, o0, o1]) => ahead[0] > s0 - slip && ahead[0] < s1 + slip && ahead[1] > o0 - slip && ahead[1] < o1 + slip);
    if (!b) return;
    let [lo, hi, at, reach] = along ? [b[2], b[3], this.off, this.#reach(this.s)] : [b[0], b[1], this.s, this.place.p.use];
    for (let k = 0; k < 3; k++) for (const q of this.things) {               // with what stands close beside it
      const [a0, a1, c0, c1] = along ? q : [q[2], q[3], q[0], q[1]], front = ahead[along ? 0 : 1];
      if (front > a0 - slip && front < a1 + slip + 0.3 && c0 < hi + 2 * slip && c1 > lo - 2 * slip) { lo = Math.min(lo, c0); hi = Math.max(hi, c1); }
    }
    const ways = [lo - slip - 0.02, hi + slip + 0.02].filter((v) => v > reach[0] && v < reach[1]).map((v) => v - at).sort((u, v) => Math.abs(u) - Math.abs(v));
    if (!ways.length || Math.abs(ways[0]) > BRIDGE) return;
    const c = main.at(this.s), [lx, lz] = left(c), step = Math.sign(ways[0]) * Math.min(Math.abs(ways[0]), want * 0.8), flat = Math.hypot(c.tx, c.tz);
    if (along) this.#settle([this.eye.x + lx * step, this.eye.z + lz * step]); else this.#settle([this.eye.x + c.tx / flat * step, this.eye.z + c.tz / flat * step]);
  }

  /** Least and largest distance to the left of the down track that a visitor can get to; `edges` and `heights` of the platform itself, from its first edge to its second. */
  #reach(s) {
    const c = this.line.main.at(s), [lx, lz] = left(c), { p } = this.place, ends = this.structures.edge(p, s);
    const edges = ends.map((e) => (e[0] - c.x) * lx + (e[2] - c.z) * lz), way = Math.sign(edges[1] - edges[0]);
    const a = edges[0] + way * (p.kind === 'island' || p.side === 'R' ? EDGE : FENCE), b = edges[1] - way * (p.kind === 'island' || p.side === 'L' ? EDGE : FENCE);
    return Object.assign(way > 0 ? [a, b] : [b, a], { edges, heights: ends.map((e) => e[1]) });
  }

  /** Walk to a place on the ground. @param {Vector3} ray unit vector from the eye @returns {Vector3 | null} the place, if one can get there */
  goTo(ray) {
    if (ray.y > -0.018) return null;
    const { main } = this.line, k = EYE / -ray.y;
    const [s, off] = across(main, this.eye.x + ray.x * k, this.eye.z + ray.z * k, this.s), { use } = this.place.p, reach = this.#reach(s);
    if (k > 95 || s < use[0] - 2 || s > use[1] + 2 || off < reach[0] - 1.4 || off > reach[1] + 1.4) return null;
    const to = [MathUtils.clamp(s, use[0] + FENCE, use[1] - FENCE), MathUtils.clamp(off, reach[0], reach[1])];
    this.path = way({ edge: (at) => this.#reach(at), blocks: this.things, room: BODY + 0.06, from: [this.s, this.off], to, use });
    this.stall = 0;
    return this.path.length ? this.#point(this.path.at(-1)) : null;
  }

  #point([s, off]) {
    const c = this.line.main.at(s), [lx, lz] = left(c);
    return new Vector3(c.x + lx * off, this.eye.y - EYE, c.z + lz * off);
  }

  /** What is under the feet. */
  get ground() {
    const { p } = this.place, { edges } = this.#reach(this.s), d = Math.min(p.kind === 'island' || p.side === 'R' ? Math.abs(this.off - edges[0]) : Infinity, p.kind === 'island' || p.side === 'L' ? Math.abs(this.off - edges[1]) : Infinity);
    return d < TILES[0] ? 'stone' : d < TILES[1] ? 'blocks' : 'asphalt';
  }

  update(dt) {
    if (!dt) return;
    const k = (...codes) => codes.some((c) => this.keys.has(c)), { look } = this;
    const turn = (k('ArrowLeft', 'KeyQ') ? 1 : 0) - (k('ArrowRight', 'KeyE') ? 1 : 0);
    this.turn = (this.turn ?? 0) + (turn * 1.9 - (this.turn ?? 0)) * (1 - Math.exp(-dt / 0.08));
    look.yaw += this.turn * dt / look.zoom;
    let [right, ahead] = this.stick, pace = 0;
    right += (k('KeyD') ? 1 : 0) - (k('KeyA') ? 1 : 0);
    ahead += (k('KeyW', 'ArrowUp') ? 1 : 0) - (k('KeyS', 'ArrowDown') ? 1 : 0);
    const l = Math.hypot(right, ahead);
    let wish = [0, 0];
    if (l > 0.1) {
      this.path = [];
      const push = this.stick.some(Boolean) ? l : 1;
      pace = k('ShiftLeft', 'ShiftRight') ? HURRY : push < 1 ? MathUtils.lerp(0.35, PACE, (push - 0.1) / 0.9) : MathUtils.lerp(PACE, HURRY, MathUtils.clamp((push - 1.15) / 0.35, 0, 1));
      const { yaw } = look;
      wish = [(Math.sin(yaw) * ahead - Math.cos(yaw) * right) / l * pace, (Math.cos(yaw) * ahead + Math.sin(yaw) * right) / l * pace];
    } else if (this.path.length) {
      const to = this.#point(this.path[0]), dx = to.x - this.eye.x, dz = to.z - this.eye.z, d = Math.hypot(dx, dz);
      let rest = d;
      for (let i = 1; i < this.path.length; i++) rest += Math.hypot(this.path[i][0] - this.path[i - 1][0], this.path[i][1] - this.path[i - 1][1]);
      pace = MathUtils.clamp(0.7 + rest * 0.55, 0.7, rest > 14 ? 3 : PACE);
      this.stall = this.pace < 0.25 ? this.stall + dt : 0;
      if (d < (this.path.length > 1 ? 0.3 : 0.12)) this.path.shift(); else if (this.stall > 0.9) this.path = []; else wish = [dx / d * pace, dz / d * pace];
    }
    const ease = 1 - Math.exp(-dt / (pace ? START : STOP));
    this.speed = this.speed.map((v, i) => v + (wish[i] - v) * ease);
    if (Math.hypot(...this.speed) < 0.04) { this.speed = [0, 0]; this.pace = 0; if (!pace) this.phase = Math.floor(this.phase) + 0.55; return; }
    const { x, z } = this.eye, parts = Math.ceil(Math.hypot(...this.speed) * dt / 0.12);
    for (let i = 0; i < parts; i++) this.#go(this.speed[0] * dt / parts, this.speed[1] * dt / parts);
    const v = Math.hypot(this.eye.x - x, this.eye.z - z) / dt;
    this.pace += (v - this.pace) * Math.min(1, dt / 0.1);
    const before = Math.floor(this.phase);
    this.phase += v * dt / (0.43 + 0.205 * v);
    if (Math.floor(this.phase) > before && v > 0.15) this.stepped({ ground: this.ground, pace: this.pace, foot: before % 2 ? 1 : -1 });
  }

  /** The head goes up and down with the steps. @returns {number} metres */
  get bob() {
    return this.calm ? 0 : Math.min(1, this.pace / 1.2) * (0.008 + 0.0035 * this.pace) * (Math.abs(Math.sin(this.phase * Math.PI)) - 0.5);
  }
}
