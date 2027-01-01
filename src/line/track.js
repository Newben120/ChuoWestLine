// Tracks of data/route.json as smooth curves, and paths of trains made of several of them.

const GAUGE = 1067;                      // mm; the cant is measured over it

export class Track {
  /** s runs from `start` (negative for the main lines, which go on to the west of where the counting begins) to `length`.
   * @param {{id: string, kind: string, start?: number, length: number, x: number[], y: number[], z: number[], cant?: number[]}} data */
  constructor(data) {
    Object.assign(this, { start: 0 }, data);
    this.count = data.x.length;
    this.step = (this.length - this.start) / (this.count - 1);
  }

  /** Place on the track. Direction and curvature belong to a journey toward the end of the track. @param {number} s */
  at(s, out = {}) {
    const u = Math.min(Math.max((s - this.start) / this.step, 0), this.count - 1);
    const i = Math.min(Math.floor(u), this.count - 2);
    const f = u - i;
    const value = (a, k) => (k < 0 ? 2 * a[0] - a[1] : k >= a.length ? 2 * a[a.length - 1] - a[a.length - 2] : a[k]);
    const curve = (a) => {
      const p0 = value(a, i - 1), p1 = a[i], p2 = a[i + 1], p3 = value(a, i + 2);
      const c1 = (p2 - p0) / 2, c2 = p0 - 2.5 * p1 + 2 * p2 - 0.5 * p3, c3 = (p3 - p0) / 2 + 1.5 * (p1 - p2);
      return [p1 + f * (c1 + f * (c2 + f * c3)), (c1 + f * (2 * c2 + 3 * f * c3)) / this.step];
    };
    const [x, dx] = curve(this.x);
    const [y, dy] = curve(this.y);
    const [z, dz] = curve(this.z);
    const l = Math.hypot(dx, dy, dz);
    Object.assign(out, { x, y, z, tx: dx / l, ty: dy / l, tz: dz / l });
    out.roll = this.cant ? (this.cant[i] * (1 - f) + this.cant[i + 1] * f) / GAUGE : 0;      // positive: right rail raised
    return out;
  }

  /** Distance along the track of the point nearest to (x, z), and how far away that is. */
  nearest(x, z, from = this.start, to = this.length) {
    let best = Infinity, k = 0;
    const last = Math.min(this.count - 1, Math.ceil((to - this.start) / this.step));
    for (let i = Math.max(0, Math.floor((from - this.start) / this.step)); i <= last; i++) {
      const d = (this.x[i] - x) ** 2 + (this.z[i] - z) ** 2;
      if (d < best) { best = d; k = i; }
    }
    const u = this.start + k * this.step, p = this.at(u);
    const s = Math.min(Math.max(u + (x - p.x) * p.tx + (z - p.z) * p.tz, Math.max(from, this.start)), Math.min(to, this.length));
    const q = this.at(s);
    return { s, distance: Math.hypot(q.x - x, q.z - z) };
  }

  /** On a bridge or viaduct. */
  aloft(s) {
    return this.bridges.some(([a, b]) => s > a && s < b);
  }
}

/** Unit vector to the left of a place, level (x, z). */
export const left = (p) => {
  const l = Math.hypot(p.tx, p.tz);
  return [p.tz / l, -p.tx / l];
};

/** The way of a train, always laid out toward Nakatsugawa. */
export class Path {
  /** @param {Map<string, Track>} tracks @param {[string, number | null, number | null][]} pieces null = from the start, to the end of the track */
  constructor(tracks, pieces) {
    let at = 0;
    this.pieces = pieces.map(([id, from, b]) => {
      const track = tracks.get(id);
      const a = from ?? track.start, end = b ?? track.length;
      const piece = { track, a, back: end < a, from: at, length: Math.abs(end - a) };
      at += piece.length;
      return piece;
    });
    this.length = at;
  }

  piece(d) {
    return this.pieces.find((p) => d < p.from + p.length) ?? this.pieces.at(-1);
  }

  at(d, out = {}) {
    const p = this.piece(d);
    p.track.at(p.back ? p.a - (d - p.from) : p.a + d - p.from, out);
    if (p.back) {
      out.tx *= -1; out.ty *= -1; out.tz *= -1; out.roll *= -1;
    }
    return out;
  }

  /** Distance along the path of the point nearest to (x, z). */
  nearest(x, z) {
    let best = { distance: Infinity };
    for (const p of this.pieces) {
      const end = p.back ? p.a - p.length : p.a + p.length;
      const q = p.track.nearest(x, z, Math.min(p.a, end), Math.max(p.a, end));
      if (q.distance < best.distance) best = { distance: q.distance, d: p.from + Math.min(Math.max(p.back ? p.a - q.s : q.s - p.a, 0), p.length), track: p.track };
    }
    return best;
  }

  /** Curvature in 1/m from the headings 6 m to both sides. */
  curvature(d) {
    const a = this.at(Math.max(d - 6, 0)), b = this.at(Math.min(d + 6, this.length));
    const cross = a.tx * b.tz - a.tz * b.tx;
    return Math.asin(Math.max(-1, Math.min(1, cross))) / 12;
  }
}
