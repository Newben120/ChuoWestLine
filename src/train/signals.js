// The signals of the section and what they let the trains do. Without pictures, so that tools/check_day.mjs can run it too.
//
// The way between two signals is given to one train at a time. A train asks for it some kilometres ahead (a standing one shortly
// before it leaves), holds it as squares of track ten metres long and gives them back behind its last car. Squares of two tracks
// that meet or cross shut each other out. Signals of stations stand at stop until a train has got the way behind them; block
// signals show whether the way is free.

const CELL = 10;
const FOUL = 3.4;                        // tracks nearer than this cannot be used at the same time
const AHEAD = 2600;                      // how far ahead ways are asked for
const SOON = 75;                         // seconds before it leaves a train asks for the way out of a station
const GAP = 18;                          // stops this far before a signal at stop
const EASE = 1.9;                        // km/h/s, toward a signal at stop

export const STOP = 'R', CAUTION = 'Y', CLEAR = 'G';

export class Signals {
  /** @param {Line} line @param {object[]} signals data/signals.json made.signals @param {number} caution km/h past a signal at caution */
  constructor(line, signals, caution = 55) {
    Object.assign(this, { line, caution });
    this.list = signals.map((s) => ({ ...s, aspect: STOP, head: 0 }));
    this.ways = new Map();
    this.held = new Map();
    this.next = 0;
    this.changed = new Set();
    this.#fouls();
    this.main = { 1: this.#way('down', 1), '-1': this.#way('up', -1) };
  }

  /** Squares of different tracks that shut each other out. */
  #fouls() {
    const used = new Set();
    for (const path of this.line.paths.values()) for (const p of path.pieces) used.add(p.track);
    for (const d of Object.values(this.line.section.detours)) for (const p of d.pieces ?? []) used.add(this.line.tracks.get(p[0]));
    const S = 8, grid = new Map(), key = (a, b) => a * 100003 + b;
    const points = [];
    for (const t of used) for (let s = t.start + 1; s < t.length; s += 2) {
      const p = t.at(s), q = { t, k: `${t.id}/${Math.floor(s / CELL)}`, x: p.x, y: p.y, z: p.z };
      points.push(q);
      const g = key(Math.floor(p.x / S), Math.floor(p.z / S));
      (grid.get(g) ?? grid.set(g, []).get(g)).push(q);
    }
    this.fouls = new Map();
    for (const p of points) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      for (const q of grid.get(key(Math.floor(p.x / S) + i, Math.floor(p.z / S) + j)) ?? []) {
        if (q.t === p.t || (q.x - p.x) ** 2 + (q.z - p.z) ** 2 > FOUL ** 2 || Math.abs(q.y - p.y) > 3) continue;
        (this.fouls.get(p.k) ?? this.fouls.set(p.k, new Set()).get(p.k)).add(q.k);
      }
    }
  }

  /** The signals along a path in the direction of travel, and the squares behind each. */
  #way(id, dir) {
    const key = `${id} ${dir}`;
    if (this.ways.has(key)) return this.ways.get(key);
    const path = this.line.paths.get(id), place = (u) => (dir > 0 ? u : path.length - u);
    const cells = [];
    for (let u = CELL / 2; u < path.length; u += CELL) {
      const d = place(u), p = path.piece(d);
      cells.push(`${p.track.id}/${Math.floor((p.back ? p.a - d + p.from : p.a + d - p.from) / CELL)}`);
    }
    const on = [];
    for (const sig of this.list) {
      if (sig.dir !== (dir > 0 ? 'down' : 'up')) continue;
      const p = this.line.tracks.get(sig.track).at(sig.own), near = path.nearest(p.x, p.z);
      if (near.track.id === sig.track && near.distance < 0.6) on.push({ sig, u: place(near.d) });
    }
    on.sort((a, b) => a.u - b.u);
    on.forEach((o, i) => {
      const tracks = new Set(cells.slice(Math.floor(o.u / CELL), Math.floor((on[i + 1]?.u ?? path.length) / CELL) + 1).map((c) => c.split('/')[0]));
      const head = o.sig.heads.findIndex((h) => h.to !== (dir > 0 ? 'down' : 'up') && tracks.has(h.to));
      o.head = head >= 0 ? head : Math.max(0, o.sig.heads.findIndex((h) => tracks.has(h.to)));
    });
    const way = { path, cells, on };
    this.ways.set(key, way);
    return way;
  }

  /** @returns {Service | null} who else has one of the squares from u to v */
  #taken(way, u, v, who) {
    for (let i = Math.max(0, Math.floor(u / CELL)); i <= Math.min(way.cells.length - 1, Math.floor(v / CELL)); i++) {
      const c = way.cells[i], h = this.held.get(c);
      if (h && h !== who) return h;
      for (const f of this.fouls.get(c) ?? []) { const g = this.held.get(f); if (g && g !== who) return g; }
    }
    return null;
  }

  #hold(way, u, v, who) {
    for (let i = Math.max(0, Math.floor(u / CELL)); i <= Math.min(way.cells.length - 1, Math.floor(v / CELL)); i++) this.held.set(way.cells[i], who);
  }

  /** Forget the ways given out, after a jump in time. */
  reset() { this.next = 0; }

  /** @param {Service[]} services @param {number} now seconds after midnight */
  update(services, now) {
    if (now < this.next && now > this.next - 5) return;
    this.next = now + 0.4;
    this.held.clear();
    for (const s of services) {
      const way = s.signalWay ??= this.#way(s.pathId, s.dir), u = s.train.u;
      let k = way.on.findIndex((o) => o.u > u);                              // the next signal
      if (k < 0) k = way.on.length;
      if (s.passed !== undefined && k > s.passed) s.slow = way.on[k - 1].sig.aspect === CAUTION && s.passed === k - 1;
      s.passed = k;
      s.given = Math.max(s.given ?? k, k);                                   // the first signal the train may not pass
      this.#hold(way, u - s.consist.total, way.on[s.given]?.u - 1 || way.path.length, s);
    }
    const order = [...services].sort((a, b) => (a.phase === 'running' ? 0 : 1) - (b.phase === 'running' ? 0 : 1));
    for (let round = 0; round < 5; round++) for (const s of order) {
      const way = s.signalWay, o = way.on[s.given];
      if (!o || o.u - s.train.u > AHEAD) continue;
      // it will stand before this signal, or stands there now
      if (s.stops.some((q, i) => !q.pass && i >= (s.phase === 'running' ? s.goal : s.at) && q.u - 5 < o.u && (q.dep === undefined || now < q.dep - SOON || this.#overtaken(s, q, services)))) continue;
      const end = way.on[s.given + 1]?.u - 1 || way.path.length;
      if (s.waitsFor = this.#taken(way, o.u, end, s)) continue;
      this.#hold(way, o.u, end, s);
      s.given += 1;
    }
    this.#show(services);
    for (const s of services) {
      const o = s.signalWay.on[s.given];
      s.held = !!o && s.given === s.passed && o.sig.kind === '出発' && s.phase !== 'running';
      const stop = s.phase === 'running' ? s.next : null;                    // a platform may end just before its signal
      s.train.signal = { u: !o ? Infinity : stop && stop.u < o.u ? Math.max(o.u - GAP, stop.u + 1) : o.u - GAP, top: s.slow ? this.caution : Infinity };
    }
  }

  /** Another train is to pass first, on another track of the station. */
  #overtaken(s, stop, services) {
    return services.some((o) => {
      if (o === s || o.dir !== s.dir) return false;
      const k = o.stops.findIndex((q) => q.name === stop.name), q = o.stops[k];
      return q && q.track !== stop.track && (q.dep ?? Infinity) < stop.dep && (o.phase === 'running' ? o.train.u < q.u + 30 : o.at <= k);
    });
  }

  #show(services) {
    const set = (sig, aspect, head = 0) => {
      if (sig.aspect === aspect && sig.head === head) return;
      sig.aspect = aspect;
      sig.head = head;
      this.changed.add(sig);
    };
    const mine = new Set();
    for (const s of services) for (let i = s.passed; i < s.given; i++) {
      const o = s.signalWay.on[i];
      mine.add(o.sig);
      set(o.sig, i + 1 < s.given || !s.signalWay.on[i + 1] ? CLEAR : CAUTION, o.head);
    }
    for (const way of Object.values(this.main)) for (let i = way.on.length - 1; i >= 0; i--) {
      const { sig, u } = way.on[i];
      if (mine.has(sig)) continue;
      mine.add(sig);
      const after = way.on[i + 1];
      if (sig.kind !== '閉塞' || this.#taken(way, u, after?.u - 1 || way.path.length, null)) set(sig, STOP);
      else set(sig, after?.sig.aspect === STOP ? CAUTION : CLEAR);
    }
    for (const sig of this.list) if (!mine.has(sig)) set(sig, STOP);
  }
}

/** Speed at which a train may still run u metres before the place where it has to stop. */
export const toward = (left) => (left <= 0 ? 0 : Math.sqrt(2 * EASE * 3.6 * left));
