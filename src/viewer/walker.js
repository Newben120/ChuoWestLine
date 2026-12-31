import { MathUtils, Vector3 } from 'three';

const EYE = 1.6, PACE = 1.5, HURRY = 4;
const EDGE = 0.32, FENCE = 0.5;                       // how near the visitor gets to the edge over the track, and to walls

/** The visitor on a platform. Nobody can leave it. */
export class Walker {
  /** @param {import('../line/structures.js').Structures} structures @param {Line} line */
  constructor(structures, line) {
    Object.assign(this, { structures, line });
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
    this.look.yaw = Math.atan2(point.x - this.eye.x, point.z - this.eye.z);
  }

  /** Keeps the visitor on the platform. @param {number[] | null} to wished place (x, z) */
  #settle(to) {
    const { p } = this.place;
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
