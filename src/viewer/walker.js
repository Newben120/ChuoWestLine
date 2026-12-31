import { MathUtils, Vector3 } from 'three';
import { left } from '../line/track.js';

const EYE = 1.6, PACE = 1.5, HURRY = 4;
const EDGE = 0.32, FENCE = 0.5;                       // how near the visitor gets to the edge over the track, and to walls
const BODY = 0.27;                                    // half the width of a visitor

/** The visitor on a platform. Nobody can leave it. */
export class Walker {
  /** @param {import('../line/structures.js').Structures} structures @param {Line} line @param {{station?: string, blocks?: number[][]}[]} sets */
  constructor(structures, line, sets = []) {
    Object.assign(this, { structures, line });
    this.blocks = new Map(sets.filter((q) => q.station).map((q) => [q.station, q.blocks]));       // things in the way, [s0, s1, off0, off1] along the down track
    this.keys = new Set();
    this.stick = [0, 0];                              // right, ahead: -1..1
    this.look = { yaw: 0, pitch: 0, zoom: 1 };
    this.eye = new Vector3();
    this.places = line.section.stations.flatMap((station) => station.platforms.map((p) => ({ station: station.name, p })));
    const on = (e, down) => {
      if (e.target.closest?.('input, select, dialog')) return;
      if (/^(Arrow|Key[WASD]$|Shift)/.test(e.code)) {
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
    const c = this.line.main.at(this.s), [lx, lz] = left(c), off = (this.eye.x - c.x) * lx + (this.eye.z - c.z) * lz;
    return (this.blocks.get(this.place.station) ?? []).some(([s0, s1, o0, o1]) => this.s > s0 - margin && this.s < s1 + margin && off > o0 - margin && off < o1 + margin);
  }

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

  /** Moves a wished place out of columns, benches, machines and stairs. @param {number[]} to (x, z) */
  #round(to) {
    const { main } = this.line;
    const blocks = this.blocks.get(this.place.station);
    if (!blocks) return to;
    const q = main.nearest(to[0], to[1], this.s - 30, this.s + 30);
    let { s } = q;
    const c = main.at(s), [lx, lz] = left(c);
    let off = (to[0] - c.x) * lx + (to[1] - c.z) * lz;
    let moved = false;
    for (let k = 0; k < 3; k++) for (const [s0, s1, o0, o1] of blocks) {
      const w = [s - s0 + BODY, s1 + BODY - s, off - o0 + BODY, o1 + BODY - off];
      const least = Math.min(...w);
      if (least <= 0) continue;
      moved = true;
      if (least === w[0]) s = s0 - BODY; else if (least === w[1]) s = s1 + BODY; else if (least === w[2]) off = o0 - BODY; else off = o1 + BODY;
    }
    if (!moved) return to;
    if (blocks.some(([s0, s1, o0, o1]) => s > s0 - BODY + 0.01 && s < s1 + BODY - 0.01 && off > o0 - BODY + 0.01 && off < o1 + BODY - 0.01)) return [this.eye.x, this.eye.z];
    const e = main.at(s), [mx, mz] = left(e);
    return [e.x + mx * off, e.z + mz * off];
  }

  /** Keeps the visitor on the platform. @param {number[] | null} to wished place (x, z) */
  #settle(to) {
    const { p } = this.place;
    if (to) to = this.#round(to);
    if (to) this.s = MathUtils.clamp(this.line.main.nearest(to[0], to[1], this.s - 30, this.s + 30).s, p.use[0] + FENCE, p.use[1] - FENCE);
    const [a, b] = this.structures.edge(p, this.s);
    const dx = b[0] - a[0], dz = b[2] - a[2], w = Math.hypot(dx, dz);
    if (to) this.f = ((to[0] - a[0]) * dx + (to[1] - a[2]) * dz) / (w * w);
    const open = [p.kind === 'island' || p.side === 'R', p.kind === 'island' || p.side === 'L'];
    this.f = MathUtils.clamp(this.f, (open[0] ? EDGE : FENCE) / w, 1 - (open[1] ? EDGE : FENCE) / w);
    this.eye.set(a[0] + dx * this.f, a[1] + (b[1] - a[1]) * this.f + EYE, a[2] + dz * this.f);
  }

  update(dt) {
    const k = (...codes) => codes.some((c) => this.keys.has(c));
    let right = this.stick[0] + (k('KeyD', 'ArrowRight') ? 1 : 0) - (k('KeyA', 'ArrowLeft') ? 1 : 0);
    let ahead = this.stick[1] + (k('KeyW', 'ArrowUp') ? 1 : 0) - (k('KeyS', 'ArrowDown') ? 1 : 0);
    const l = Math.hypot(right, ahead);
    if (l < 0.05 || !dt) return;
    if (l > 1) { right /= l; ahead /= l; }
    const pace = (k('ShiftLeft', 'ShiftRight') || Math.min(l, 1) > 0.92 && this.stick.some(Boolean) ? HURRY : PACE + 0.6) * dt;
    const { yaw } = this.look;
    this.#settle([this.eye.x + (Math.sin(yaw) * ahead - Math.cos(yaw) * right) * pace, this.eye.z + (Math.cos(yaw) * ahead + Math.sin(yaw) * right) * pace]);
  }
}
