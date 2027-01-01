import { Path, Track } from './track.js';
import { curveLimit } from '../train/driver.js';

/** Tracks, stations and paths of the section. */
export class Line {
  /** @param {object} route data/route.json @param {object} section data/section.json @param {object} operation data/operation.json @param {object} [structures] data/structures.json */
  constructor(route, section, operation, structures = { sets: {} }) {
    this.section = section;
    this.operation = operation;
    this.tracks = new Map(route.tracks.map((t) => [t.id, new Track(t)]));
    this.paths = new Map(Object.entries(section.paths).filter(([, v]) => Array.isArray(v)).map(([id, pieces]) => [id, new Path(this.tracks, pieces)]));
    this.beds = route.beds.map((t) => new Track(t));                       // ballast where a track used to lie
    this.main = this.tracks.get('down');
    this.built = this.#ranges(structures, (s) => [s.from, s.to]);
    this.own = new Set(Object.values(structures.sets).map((s) => s.station).filter(Boolean));       // stations built as a set
    this.decks = this.#ranges(structures, (s) => s.openDeck);
    this.slabs = this.#ranges(structures, (s) => s.slabTrack);                                      // sleepers in concrete, no ballast
  }

  /** Ranges along the down track, as ranges of every track beside it. @returns {Map<Track, number[][]>} */
  #ranges({ sets }, pick) {
    const map = new Map([...this.tracks.values()].map((t) => [t, []]));
    for (const range of Object.values(sets).map(pick).filter(Boolean)) {
      const [a, b] = range.map((s) => this.main.at(s));
      for (const [t, list] of map) {
        const [p, q] = [a, b].map((e) => t.nearest(e.x, e.z));
        if (t === this.main) list.push(range);
        else if (Math.min(p.distance, q.distance) < 30 && Math.abs(p.s - q.s) > 1) list.push([Math.min(p.s, q.s), Math.max(p.s, q.s)]);
      }
    }
    return map;
  }

  /** Path along a main track with some of the detours of data/section.json. @param {'down' | 'up'} main @param {string[]} via @returns {string} its id */
  compose(main, via = []) {
    const id = [main, ...via].join('+');
    if (!this.paths.has(id)) {
      const pieces = [];
      let at = null;
      for (const d of via.map((v) => this.section.detours[v]).sort((a, b) => a.from - b.from)) {
        if (d.main !== main) throw new RangeError(`${id}: a detour of the other track`);
        pieces.push([main, at, d.from], ...d.pieces);
        at = d.to;
        if (at === null) break;
      }
      if (at !== null || !pieces.length) pieces.push([main, at, null]);
      this.paths.set(id, new Path(this.tracks, pieces));
    }
    return id;
  }

  /** Points of any track within r of a place. */
  near(x, z, r) {
    const S = 20, key = (a, b) => a * 100003 + b;
    if (!this.places) {
      this.places = new Map();
      for (const t of this.tracks.values()) for (let s = t.start; s <= t.length; s += 1.5) {
        const p = t.at(s), k = key(Math.floor(p.x / S), Math.floor(p.z / S));
        (this.places.get(k) ?? this.places.set(k, []).get(k)).push([p.x, p.z]);
      }
    }
    const out = [];
    for (let i = Math.floor((x - r) / S); i <= (x + r) / S; i++) for (let j = Math.floor((z - r) / S); j <= (z + r) / S; j++) for (const p of this.places.get(key(i, j)) ?? []) if (Math.hypot(p[0] - x, p[1] - z) < r) out.push(p);
    return out;
  }

  /** Stops of a path: middle of the platform (d) and its side of the train. @returns {{name: string, track: string, d: number, side: 'L' | 'R', room: number}[]} */
  stops(path) {
    const list = [];
    for (const station of this.section.stations) {
      for (const p of station.platforms) {
        const c = this.main.at((p.use[0] + p.use[1]) / 2);
        for (const [id, side] of Object.entries(p.serves)) {
          const track = this.tracks.get(id);
          const q = track.at(track.nearest(c.x, c.z).s);
          const near = path.nearest(q.x, q.z);
          if (near.track === track && near.distance < 1) list.push({ name: station.name, track: id, d: near.d, side, room: p.use[1] - p.use[0] });
        }
      }
    }
    return list.sort((a, b) => a.d - b.d);
  }

  /**
   * What the driver needs to know of a path, in the direction of travel.
   * @param {Path} path @param {1 | -1} dir 1 = toward Nakatsugawa @param {number} length of the train @param {string} type for its highest speed
   */
  way(path, dir, length, type) {
    const { curves, max, over } = this.operation.limits;
    const step = 10;
    const n = Math.ceil(path.length / step) + 1;
    const own = Array.from({ length: n }, (_, i) => curveLimit(path.curvature(Math.min(i * step, path.length)), curves, max[type], over?.[type]));
    const tail = Math.ceil(length / step);
    const place = (u) => (dir > 0 ? u : path.length - u);
    const limit = (u) => {                                                 // the whole train has to be out of the curve
      const i = Math.round(place(u) / step);
      let v = max[type];
      for (let k = 0; k <= tail; k++) v = Math.min(v, own[Math.min(Math.max(i - k * dir, 0), n - 1)]);
      return v;
    };
    const grade = (u) => {
      const p = path.at(place(u) - (dir * length) / 2);
      return p.ty * dir * 1000;
    };
    return { limit, grade, length: path.length, place, u: place };
  }
}
