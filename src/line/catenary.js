import { BufferAttribute, Group, Matrix4, Mesh, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';
import { ribbons, wireMaterial } from './wires.js';

// Overhead line: supports placed from data/catenary.json with the parts of blender/parts/catenary.py, and the wires between them.

const CELL = 400;                        // metres of line built together
const SIGHT = 3200;
const CLUSTER = 9;                       // tracks farther apart than this do not share a beam...
const SPAN = 24;                         // ...and a beam this long gets a pole in the middle, where there is room for one
const WIDE = 75;

const UP = new Vector3(0, 1, 0);

export class Catenary {
  /** @param {Line} line @param {Parts} parts @param {object} data data/catenary.json @param {number} near metres up to which the supports are shown with every part */
  constructor(line, parts, data, near) {
    this.group = new Group();
    this.group.name = 'catenary';
    this.line = line;
    this.parts = parts;
    this.data = data;
    this.size = data.sizes;
    this.poles = [];                                                       // { x, y, z }: also for whoever must not stand in one
    this.#place();
    this.cells = new Map();
    for (const u of [...this.supports, ...this.yards.flat()]) this.#cell(Math.floor(u.s / CELL)).supports.push(u);
    this.#string();
    this.edge = { value: near };                                          // supports this near are shown with every insulator
    this.far = this.#sieve(parts.coat);
    this.wire = wireMaterial();
    this.shown = new Map();
  }

  #cell(k) {
    if (!this.cells.has(k)) this.cells.set(k, { supports: [], wires: [], node: null, at: null });
    return this.cells.get(k);
  }

  /** Coarse supports vanish where the fine ones stand. */
  #sieve(material) {
    const m = material.clone();
    m.onBeforeCompile = (shader) => {
      shader.uniforms.edge = this.edge;
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 home;\nuniform float edge;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          if (distance((modelMatrix * vec4(home, 1.0)).xyz, cameraPosition) < edge) transformed *= 0.0;`);
    };
    m.customProgramCacheKey = () => 'catenary far';
    return m;
  }

  // ---- where everything stands

  #place() {
    const { line, data, size } = this;
    const bare = new Set(data.unwired.tracks);
    const tracks = [...line.tracks.values()].filter((t) => !bare.has(t.id));
    const main = line.main, up = line.tracks.get('up');
    const down = data.supports;
    const curve = (t, s) => {                                              // positive: curves to the left
      const a = t.at(Math.max(s - 15, t.start)), b = t.at(Math.min(s + 15, t.length));
      return (a.tz * b.tx - a.tx * b.tz) / 30;
    };
    const across = (s, n, least, most, wide = WIDE) => {                   // where a support stands, and the tracks between two offsets
      const p = main.at(s);
      const [lx, lz] = left(p);
      const l = Math.hypot(p.tx, p.tz);
      const f = { x: p.x, y: p.y, z: p.z, lx, lz, tx: p.tx / l, tz: p.tz / l };
      const found = [];
      for (const t of tracks) {
        const q = t === main ? { s, distance: 0 } : t.nearest(p.x, p.z);
        if (q.distance > wide * 1.2) continue;
        let e = t.at(q.s);
        for (let k = 0; k < 2 && t !== main; k++) {                        // straight across the line, also where the tracks part
          const turned = e.tx * f.tx + e.tz * f.tz;
          q.s = Math.min(Math.max(q.s - ((e.x - p.x) * f.tx + (e.z - p.z) * f.tz) / (Math.abs(turned) > 0.5 ? turned : 1), t.start), t.length);
          e = t.at(q.s);
        }
        const off = (e.x - p.x) * lx + (e.z - p.z) * lz, along = (e.x - p.x) * f.tx + (e.z - p.z) * f.tz;
        if (Math.abs(along) > 1.5 || Math.abs(off) > wide || off < least || off > most || Math.abs(e.y - p.y) > 2.2) continue;
        const lean = Math.sin(e.roll) * size.contact;                      // the wire follows the tilted pantograph
        const [ex, ez] = left(e);
        const bend = curve(t, q.s);
        const gap = 45;
        const own = Math.abs(bend) > 1 / 2500 ? -Math.sign(bend) * Math.min(0.32, Math.abs(bend) * gap * gap / 16 + 0.05) : (n % 2 ? 1 : -1) * size.stagger;
        const turn = Math.sign(ex * lx + ez * lz) || 1;
        found.push({ t, s: q.s, off, y: e.y - p.y, lean: lean * turn, bend, stagger: own * turn });
      }
      found.sort((a, b) => b.off - a.off);                                 // from the left
      return { f, found };
    };
    const one = (list, lead) => list.filter((q, k) => lead(q) || !list.some((o, m) => o !== q && Math.abs(o.off - q.off) < 0.9 && (lead(o) || m < k)));   // tracks that are still one at a turnout share a wire
    this.supports = down.map(([s, kind], n) => {
      const yard = data.yards.find((y) => s > y.own[0] && s < y.own[1]);   // the depot has beams of its own
      const { f, found } = across(s, n, -Infinity, yard ? yard.own[2] : Infinity);
      const lead = (q) => q.t === main || q.t === up;
      const beam = (t) => {                                                // the tracks that share a beam with this one
        const at = found.findIndex((q) => q.t === t);
        if (at < 0) return [];
        let i = at, j = at;
        const reach = (a, b) => (kind === 'hang' ? CLUSTER : this.#reach(a, b, s));
        while (i > 0 && found[i - 1].off - found[i].off < reach(found[i - 1], found[i])) i -= 1;
        while (j < found.length - 1 && found[j].off - found[j + 1].off < reach(found[j], found[j + 1])) j += 1;
        return one(found.slice(i, j + 1), lead);
      };
      const groups = [beam(main)];
      if (!groups[0].some((q) => q.t === up)) groups.push(beam(up));
      const other = line.tracks.get(data.wide.beside[s]);
      if (other) groups.push(Object.assign(beam(other), { apart: true }));
      return {
        s, n, f, low: data.low.ranges.some(([a, b]) => s > a && s < b), side: { L: null, R: null }, list: [], wires: [], home: new Vector3(f.x, f.y, f.z),
        groups: groups.filter((g) => g.length).map((g) => ({ tracks: g, kind: !g.apart && (g.every(lead) || kind === 'hang') ? kind : 'portal' })),
      };
    });
    this.yards = data.yards.map((yard) => yard.supports.map(([s, from, to, base, tower], n) => {
      const { f, found } = across(s, n, from, to, 100);
      const tracks = one(found, () => false);
      const u = { s, n, f, from, low: false, side: {}, list: [], wires: [], frames: [], home: new Vector3(f.x, f.y, f.z), groups: [{ tracks, kind: 'yard' }] };
      this.#yard(u, tracks, from, to, base, tower);
      return u;
    }));
    for (const u of this.supports) for (const g of u.groups) this.#build(u, g);
  }

  /** How far apart two neighbours may lie to hang on one beam: platforms in between do not count. */
  #reach(a, b, s) {
    if (s > 7950 && s < 8800) return CLUSTER;                              // Kachigawa: the two tracks lie on viaducts of their own
    for (const station of this.line.section.stations) for (const p of station.platforms) {
      if (s > p.body[0] - 25 && s < p.body[1] + 25 && p.kind === 'island') return 26;
    }
    const wide = this.data.wide.ranges.find(([p, q]) => s >= p && s <= q)?.[2] ?? CLUSTER;
    return a.off * b.off <= 0 && Math.min(Math.abs(a.off), Math.abs(b.off)) < 0.1 ? 26 : wide;
  }

  /** Room for a pole beside the outermost track. */
  #beside(q, side, s) {
    for (const station of this.line.section.stations) for (const p of station.platforms) {
      if (s < p.body[0] - 2 || s > p.body[1] + 2 || !p.tracks.includes(q.t.id) || p.kind !== 'side') continue;
      if ((p.side === 'L') === (side > 0)) return 1.56 + p.width + 0.55;
    }
    return this.#out(s);
  }

  /** From the middle of a track to the poles beside it, farther out where a bridge has girders or walls there. */
  #out(s) {
    return this.data.outside.ranges.find(([a, b]) => s >= a && s <= b)?.[2] ?? this.size.pole;
  }

  /** Puts parts into the list of a support as [name, matrix], relative to its place on the down track: x = left, y = up, z = along the line; back = turned round. */
  #hand({ f, list }) {
    const put = (name, x, y = 0, { back = false, scale = 1, z = 0 } = {}) => {
      const d = back ? -1 : 1;
      const m = new Matrix4().makeBasis(new Vector3(f.lx * d * scale, 0, f.lz * d * scale), UP, new Vector3(f.tx * d, 0, f.tz * d));
      m.setPosition(f.lx * x + f.tx * z, y, f.lz * x + f.tz * z);
      list.push([name, m]);
    };
    const spot = (x, y) => new Vector3(f.x + f.lx * x, f.y + y, f.z + f.lz * x);
    const pole = (name, x, y = 0) => {
      put(name, x, y, { back: x < 0 });
      this.poles.push(spot(x, y));
    };
    const beam = (stands, y = 0) => {
      const { bay } = this.size;
      for (let i = 0; i < stands.length - 1; i++) {
        const l = stands[i], r = stands[i + 1];
        put('beam_end', l, y, { back: true });
        put('beam_end', r, y);
        const room = l - r - 2 * bay, n = Math.max(1, Math.round(room / bay)), w = room / n;
        for (let k = 0; k < n; k++) {
          const x = r + bay + k * w;
          if (k < n / 2) put('beam_bay', x, y, { scale: w / bay }); else put('beam_bay', x + w, y, { back: true, scale: w / bay });
        }
      }
    };
    const hang = (tracks, base = 0) => tracks.forEach((q, i) => {
      const inner = [tracks[i - 1], tracks[i + 1]].filter(Boolean).sort((p, r) => Math.abs(p.off - q.off) - Math.abs(r.off - q.off))[0];
      const to = inner ? Math.sign(inner.off - q.off) : -1;                // the bracket comes from the middle of the beam
      const gap = inner ? Math.abs(inner.off - q.off) : 4;
      const root = q.off + to * (gap < 5 ? gap / 2 : 1.9);
      put('drop', root, base);
      const tip = q.off + q.lean + q.stagger, far = (tip - root) * -to;    // from the drop to the wire
      put('pipe', root, q.y, { back: to > 0, scale: far > 2 ? 1 : (far + 1.35) / 2.6 });
      put('pull', tip, q.y, { back: far > 2 ? to > 0 : to < 0 });
    });
    const wires = (tracks) => tracks.map((q) => ({ t: q.t, s: q.s, contact: spot(q.off + q.lean + q.stagger, q.y + this.size.contact), messenger: spot(q.off + q.lean * 1.15, q.y + this.size.messenger) }));
    return { put, spot, pole, beam, hang, wires };
  }

  /** Beams of the depot: they stand on their own ground, apart from those of the main line. */
  #yard(u, tracks, from, to, base, tower) {
    const { put, spot, pole, beam, hang, wires } = this.#hand(u);
    u.wires.push(...wires(tracks));
    const stands = [to];
    const parts = Math.round((to - from) / 24);
    const gaps = tracks.slice(1).map((q, i) => ({ x: (q.off + tracks[i].off) / 2, w: tracks[i].off - q.off })).filter((g) => g.w > 4.5);
    for (let i = 1; i < parts; i++) {
      const want = to - (to - from) * i / parts;
      const best = gaps.filter((g) => stands.at(-1) - g.x > 9 && g.x - from > 9).sort((a, b) => Math.abs(a.x - want) - Math.abs(b.x - want))[0];
      if (best) stands.push(best.x);
    }
    stands.push(from);
    stands.forEach((x) => pole(tower && x === from ? 'pole_tower' : 'pole_concrete', x, base));
    beam(stands, base);
    hang(tracks, base);
    for (let x = from + 3.2; x < to - 2; x += 12.5) {
      put('yard_frame', x, base);
      u.frames.push([-0.6, 0, 0.6].map((d) => spot(x + d, base + this.size.beamHigh + 1.08)));
    }
  }

  /** The parts of a support of the main line. */
  #build(u, { tracks, kind }) {
    const { size } = this;
    const { f } = u;
    const main = tracks.find((q) => q.t === this.line.main), up = tracks.find((q) => q.t.id === 'up');
    const { put, spot, pole, beam, hang, wires } = this.#hand(u);
    u.wires.push(...wires(tracks));
    const first = tracks[0], last = tracks.at(-1);

    if (kind === 'arm' || kind === 'slim' || kind === 'lattice') {
      const out = { arm: this.#out(u.s), slim: 3.35, lattice: 3.3 }[kind];
      for (const q of tracks) {
        const side = q === up ? -1 : 1;
        const x = q.off + side * out, back = side > 0;
        pole({ arm: 'pole_concrete', slim: 'pole_slim', lattice: 'pole_lattice' }[kind], x, q.y);
        put('cantilever', x, q.y, { back, scale: (out - side * q.lean) / size.reach });
        const tip = q.off + q.lean + q.stagger, near = q.stagger * side > 0;
        put('arm_pull', tip, q.y, near ? { back, scale: 0.65 } : { back: !back });
        this.#lines(u, put, spot, side, x, q.y, kind, q);
      }
      return;
    }

    if (kind === 'slab') {                                                 // brackets right under the slab that carries the Meitetsu Seto line
      for (const q of tracks) {
        const tip = q.off + q.lean + q.stagger;
        put('pipe', q.off + 1.9, q.y, { scale: (1.9 - q.lean - q.stagger + 1.35) / 2.6 });
        put('pull', tip, q.y, { back: true });
      }
      if (main) this.#lines(u, put, spot, 1, main.off + 3.3, 0, kind, main);
      if (up) this.#lines(u, put, spot, -1, up.off - 3.3, 0, kind, up);
      return;
    }

    if (kind !== 'hang') {
      let a = first.off + this.#beside(first, 1, u.s);
      const mast = this.yards.flat().find((y) => Math.abs(y.s - u.s) < 3 && Math.abs(y.from - a) < 1.5);   // ends at a mast of the depot
      if (mast) a = mast.from;
      const b = last.off - this.#beside(last, -1, u.s);
      const stands = [a];
      for (let i = 0; i < tracks.length - 1; i++) {
        const gap = tracks[i].off - tracks[i + 1].off, mid = (tracks[i].off + tracks[i + 1].off) / 2;
        if (gap > 5.4 && stands.at(-1) - mid > 13 && mid - b > 9 && a - b > SPAN) stands.push(mid);
      }
      stands.push(b);
      const read = main && this.data.stands[u.s];
      if (read) stands.splice(1, stands.length - 2, ...(read.on ?? read));
      (read?.on ?? stands).forEach((x) => { if (!mast || x !== a) pole('pole_concrete', x, 0); });     // on: the beam juts out beyond its poles
      beam(stands);
      if (main) this.#lines(u, put, spot, 1, a, 0, 'portal', main);
      if (up) this.#lines(u, put, spot, -1, b, 0, 'portal', up);
    }
    hang(tracks);
  }

  /** Feeders and other lines on the outer side of the track. */
  #lines(u, put, spot, side, x, y, kind, track) {
    const { size } = this;
    const wires = {};
    if (u.low) {
      put('feeder_low', x, y, { back: side < 0 });
      size.feederLow.forEach((h, i) => { wires[`feeder${i}`] = spot(x - side * -0.49, y + h); });
      if (kind === 'portal' || kind === 'arm') wires.earth = spot(x, y + size.poleTop + 0.6);
      u.side[side > 0 ? 'L' : 'R'] = wires;
      return;
    }
    if (kind === 'portal') {
      const c = track.off + side * 0.6;
      put('feeder_frame', c, 0);
      for (const i of [0, 1]) wires[`feeder${i}`] = spot(c + side * (i ? -1 : 1) * size.feederGap / 2, size.beamHigh + 0.46);
    } else {
      put('feeder_arm', x, y, { back: side < 0 });
      wires.feeder0 = wires.feeder1 = spot(x + side * 0.72, y + size.feederArm - 0.02);
      if (kind === 'slim') put('crossarm', x, y - 1.5); else if (kind === 'lattice') wires.earth = spot(x, y + 10.7);
    }
    const drop = kind === 'slim' ? 1.5 : 0;
    if (kind === 'portal' || kind === 'arm') put('crossarm', x, y);
    if (kind !== 'lattice') {
      size.armWires.forEach((a, i) => { if (side > 0 ? i !== 2 : i % 3 === 0) wires[`line${i}`] = spot(x + side * a, y + size.poleTop - drop - 0.11); });
      wires.earth = spot(x, y + size.poleTop - drop + 0.6);
    } else size.armWires.forEach((a, i) => { if (side > 0 ? i !== 2 : i % 3 === 0) wires[`line${i}`] = spot(x + side * a * 0.8, y + 9.6); });
    u.side[side > 0 ? 'L' : 'R'] = wires;
  }

  // ---- wires

  #string() {
    const { size, data, line } = this;
    const { wires: thick } = size;
    const bridges = data.under.ranges;
    const add = (u, kind, from, to) => this.#cell(Math.floor(u.s / CELL)).wires.push([kind, from, to]);
    const span = (u, a, b, sa, sb) => {                                    // a contact wire with its messenger, from one support to the next
      const l = a.contact.distanceTo(b.contact);
      if (l > 95 || l < 2) return;
      const sag = 0.34 * (l / 50) ** 2;
      const near = bridges.filter(([p, q]) => q > Math.min(sa, sb) - 20 && p < Math.max(sa, sb) + 20);
      const high = (k) => {
        const s = sa + (sb - sa) * k;
        let h = -4 * sag * k * (1 - k);
        const base = size.messenger;
        for (const [p, q] of near) h = Math.min(h, data.under.clear - base + 0.07 * Math.max(0, p - s, s - q));
        return h;
      };
      const track = a.t === b.t ? a.t : null;
      const low = (k) => {                                                 // the wire keeps its height above the rail, also over a summit
        const p = a.contact.clone().lerp(b.contact, k);
        if (track) p.y = track.at(a.s + (b.s - a.s) * k).y + size.contact;
        return p;
      };
      const top = (k) => {
        const p = a.messenger.clone().lerp(b.messenger, k);
        p.y += high(k);
        return p;
      };
      const n = Math.max(2, Math.round(l / size.dropper));
      for (let i = 0; i < n; i++) {
        if (i % 2 === 0) add(u, 'contact', low(i / n), low(Math.min(1, (i + 2) / n)));
        add(u, 'messenger', top(i / n), top((i + 1) / n));
        const k = (i + 0.5) / n;
        add(u, 'dropper', low(k), top(i / n).lerp(top((i + 1) / n), 0.5));
      }
    };
    const between = (u, v) => {
      for (const w of u.wires) {
        const next = v.wires.find((o) => o.t === w.t);
        if (next) span(u, w, next, u.s, v.s);
      }
      ends(u, v);
    };
    const ends = (u, v) => {
      // a side track begins or ends between two supports: its wire comes from the track it leaves
      const join = (here, there, flip) => {
        for (const w of here.wires) {
          if (there.wires.some((o) => o.t === w.t)) continue;
          const ends = [w.t.at(w.t.start), w.t.at(w.t.length)].map((e) => new Vector3(e.x, e.y + size.contact, e.z));
          const end = ends.sort((a, b) => a.distanceTo(there.wires[0].contact) - b.distanceTo(there.wires[0].contact))[0];
          if (end.distanceTo(w.contact) > 260) continue;
          const host = [...there.wires].sort((a, b) => a.contact.distanceTo(w.contact) - b.contact.distanceTo(w.contact))[0];
          if (Math.abs(host.contact.clone().sub(w.contact).dot(new Vector3(here.f.lx, 0, here.f.lz))) > 4.6) continue;
          if (flip) span(u, host, w, u.s, v.s); else span(u, w, host, u.s, v.s);
        }
      };
      join(u, v, false);
      join(v, u, true);
    };
    this.supports.forEach((u, i) => {
      const v = this.supports[i + 1];
      if (!v) return;
      between(u, v);
      for (const side of ['L', 'R']) {
        const a = u.side[side], b = v.side[side];
        if (!a || !b) continue;
        for (const id of Object.keys(a)) {
          if (!b[id] || (id === 'feeder1' && a.feeder0 === a.feeder1 && b.feeder0 === b.feeder1)) continue;
          const l = a[id].distanceTo(b[id]);
          const kind = id.replace(/\d/, '');
          const sag = (kind === 'feeder' ? 0.7 : kind === 'earth' ? 0.35 : 0.5) * (l / 50) ** 2;
          const at = (k) => { const p = a[id].clone().lerp(b[id], k); p.y -= 4 * sag * k * (1 - k); return p; };
          for (let k = 0; k < 6; k++) add(u, kind, at(k / 6), at((k + 1) / 6));
        }
      }
    });
    const done = new Set();
    for (const yard of this.yards) {
      const all = [...this.yards.flat(), ...this.supports].filter((u) => u.s > yard[0].s - 95 && u.s < yard.at(-1).s + 95).sort((a, b) => a.s - b.s);
      const inner = new Set(yard);
      for (const t of new Set(yard.flatMap((u) => u.wires.map((w) => w.t)))) {
        const own = all.map((u) => ({ u, w: u.wires.find((w) => w.t === t) })).filter((q) => q.w);
        own.forEach(({ u, w }, i) => {                                     // from one support that holds this track to the next, whosever it is
          const next = own[i + 1];
          if (!next || !(inner.has(u) || inner.has(next.u)) || done.has(w)) return;
          done.add(w);
          span(u, w, next.w, u.s, next.u.s);
        });
      }
      yard.forEach((u, i) => {
        const v = yard[i + 1];
        if (!v) return;
        ends(u, v);
        u.frames.forEach((f, k) => v.frames[k]?.forEach((q, j) => {
          const p = f[j], sag = 0.5 * (p.distanceTo(q) / 50) ** 2;
          if (Math.abs(q.clone().sub(p).dot(new Vector3(u.f.lx, 0, u.f.lz))) > 9) return;
          const at = (e) => { const r = p.clone().lerp(q, e); r.y -= 4 * sag * e * (1 - e); return r; };
          for (let e = 0; e < 4; e++) add(u, 'line', at(e / 4), at((e + 1) / 4));
        }));
      });
    }
    this.thick = thick;
  }

  // ---- meshes

  #gather(supports, origin, far) {
    const list = [];
    for (const u of supports) {
      const shift = new Vector3().subVectors(u.home, origin);
      for (const [name, m] of u.list) {
        const g = this.parts.merged(name + (far ? '_far' : '')).clone();
        const place = m.clone();
        place.elements[12] += shift.x; place.elements[13] += shift.y; place.elements[14] += shift.z;
        g.applyMatrix4(place);
        if (far) {
          const n = g.attributes.position.count, home = new Float32Array(n * 3);
          for (let i = 0; i < n; i++) home.set([shift.x, shift.y, shift.z], i * 3);
          g.setAttribute('home', new BufferAttribute(home, 3));
        }
        list.push(g);
      }
    }
    const g = mergeGeometries(list);
    list.forEach((x) => x.dispose());
    return g;
  }

  #raise(cell) {
    const at = cell.supports[0]?.home.clone().round() ?? cell.wires[0][1].clone().round();
    cell.node = new Group();
    cell.node.position.copy(at);
    if (cell.supports.length) {
      const m = new Mesh(this.#gather(cell.supports, at, true), this.far);
      m.receiveShadow = true;
      cell.node.add(m);
    }
    if (cell.wires.length) {
      const m = new Mesh(ribbons(cell.wires, at, this.thick), this.wire);
      m.renderOrder = 5;
      cell.node.add(m);
    }
    this.group.add(cell.node);
    cell.node.updateMatrixWorld(true);
  }

  tune(near) { this.edge.value = near; }

  /** @param {Vector3} eye on the line @param {number} [budget] cells or supports built now @returns {boolean} nothing left to build */
  update(eye, budget = 1) {
    let left_ = budget, done = true;
    const { value: NEAR } = this.edge;
    this.left = 0;
    for (const cell of this.cells.values()) {
      const p = cell.supports[Math.floor(cell.supports.length / 2)]?.home ?? cell.wires[0]?.[1];
      if (!p) continue;
      const d = p.distanceTo(eye);
      if (d < SIGHT && !cell.node) {
        if (left_ > 0) { this.#raise(cell); left_ -= 1; } else { done = false; this.left += 1; }
      } else if (d > SIGHT * 1.3 && cell.node) {
        cell.node.children.forEach((m) => m.geometry.dispose());
        cell.node.removeFromParent();
        cell.node = null;
      }
      if (d > CELL + NEAR) continue;
      for (const u of cell.supports) {
        const near = u.home.distanceTo(eye) < NEAR + 6;
        if (near && !this.shown.has(u)) {
          if (left_ <= 0) { done = false; this.left += 1; continue; }
          left_ -= 0.25;
          const m = new Mesh(this.#gather([u], u.home, false), this.parts.coat);
          m.position.copy(u.home);
          m.castShadow = m.receiveShadow = true;
          this.group.add(m);
          m.updateMatrixWorld(true);
          this.shown.set(u, m);
        }
      }
    }
    const eyed = this.#world.copy(eye);
    for (const [u, m] of this.shown) {
      const d = u.home.distanceTo(eyed);
      m.visible = d < NEAR;
      if (d > NEAR * 2.5) { m.geometry.dispose(); m.removeFromParent(); this.shown.delete(u); }
    }
    return done;
  }

  #world = new Vector3();
}
