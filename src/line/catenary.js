import { BufferAttribute, BufferGeometry, Color, Group, Matrix4, Mesh, MeshBasicMaterial, Vector2, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';

// Overhead line: supports placed from data/catenary.json with the parts of blender/parts/catenary.py, and the wires between them.

const CELL = 400;                        // metres of line built together
const SIGHT = 3200;
const NEAR = 85;                         // supports this near are shown with every insulator
const CLUSTER = 9;                       // tracks farther apart than this do not share a beam...
const SPAN = 24;                         // ...and a beam this long gets a pole in the middle, where there is room for one
const WIDE = 75;

const UP = new Vector3(0, 1, 0);

export class Catenary {
  /** @param {Line} line @param {Parts} parts @param {object} data data/catenary.json */
  constructor(line, parts, data) {
    this.group = new Group();
    this.group.name = 'catenary';
    this.line = line;
    this.parts = parts;
    this.data = data;
    this.size = data.sizes;
    this.poles = [];                                                       // { x, y, z }: also for whoever must not stand in one
    this.#place();
    this.cells = new Map();
    for (const u of this.supports) this.#cell(Math.floor(u.s / CELL)).supports.push(u);
    this.#string();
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
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 home;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          if (distance((modelMatrix * vec4(home, 1.0)).xyz, cameraPosition) < ${NEAR.toFixed(1)}) transformed *= 0.0;`);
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
      const a = t.at(Math.max(s - 15, 0)), b = t.at(Math.min(s + 15, t.length));
      return (a.tz * b.tx - a.tx * b.tz) / 30;
    };
    this.supports = down.map(([s, kind], n) => {
      const p = main.at(s);
      const [lx, lz] = left(p);
      const l = Math.hypot(p.tx, p.tz);
      const f = { x: p.x, y: p.y, z: p.z, lx, lz, tx: p.tx / l, tz: p.tz / l };
      const found = [];
      for (const t of tracks) {
        const q = t === main ? { s, distance: 0 } : t.nearest(p.x, p.z);
        if (q.distance > WIDE * 1.2) continue;
        let e = t.at(q.s);
        for (let k = 0; k < 2 && t !== main; k++) {                        // straight across the line, also where the tracks part
          const turned = e.tx * f.tx + e.tz * f.tz;
          q.s = Math.min(Math.max(q.s - ((e.x - p.x) * f.tx + (e.z - p.z) * f.tz) / (Math.abs(turned) > 0.5 ? turned : 1), 0), t.length);
          e = t.at(q.s);
        }
        const off = (e.x - p.x) * lx + (e.z - p.z) * lz, along = (e.x - p.x) * f.tx + (e.z - p.z) * f.tz;
        if (Math.abs(along) > 1.5 || Math.abs(off) > WIDE || Math.abs(e.y - p.y) > 2.2) continue;
        const lean = Math.sin(e.roll) * size.contact;                      // the wire follows the tilted pantograph
        const [ex, ez] = left(e);
        const bend = curve(t, q.s);
        const gap = 45;
        const own = Math.abs(bend) > 1 / 2500 ? -Math.sign(bend) * Math.min(0.32, Math.abs(bend) * gap * gap / 16 + 0.05) : (n % 2 ? 1 : -1) * size.stagger;
        const turn = Math.sign(ex * lx + ez * lz) || 1;
        found.push({ t, s: q.s, off, y: e.y - p.y, lean: lean * turn, bend, stagger: own * turn });
      }
      found.sort((a, b) => b.off - a.off);                                 // from the left
      const lead = (q) => q.t === main || q.t === up;
      const beam = (t) => {                                                // the tracks that share a beam with this one
        const at = found.findIndex((q) => q.t === t);
        if (at < 0) return [];
        let i = at, j = at;
        while (i > 0 && found[i - 1].off - found[i].off < this.#reach(found[i - 1], found[i], s)) i -= 1;
        while (j < found.length - 1 && found[j].off - found[j + 1].off < this.#reach(found[j], found[j + 1], s)) j += 1;
        return found.slice(i, j + 1).filter((q, k, list) => lead(q) || !list.some((o, m) => o !== q && Math.abs(o.off - q.off) < 0.9 && (lead(o) || m < k)));   // tracks that are still one at a turnout share a wire
      };
      const groups = [beam(main)];
      if (!groups[0].some((q) => q.t === up)) groups.push(beam(up));
      return {
        s, n, f, low: data.low.ranges.some(([a, b]) => s > a && s < b), side: { L: null, R: null }, list: [], wires: [], home: new Vector3(f.x, f.y, f.z),
        groups: groups.filter((g) => g.length).map((g) => ({ tracks: g, kind: g.every(lead) || kind === 'hang' ? kind : 'portal' })),
      };
    });
    for (const u of this.supports) for (const g of u.groups) this.#build(u, g);
  }

  /** How far apart two neighbours may lie to hang on one beam: platforms in between do not count. */
  #reach(a, b, s) {
    if (s > 7950 && s < 8800) return CLUSTER;                              // Kachigawa: the two tracks lie on viaducts of their own
    for (const station of this.line.section.stations) for (const p of station.platforms) {
      if (s > p.body[0] - 25 && s < p.body[1] + 25 && p.kind === 'island') return 26;
    }
    return a.off * b.off <= 0 && Math.min(Math.abs(a.off), Math.abs(b.off)) < 0.1 ? 26 : CLUSTER;
  }

  /** Room for a pole beside the outermost track. */
  #beside(q, side, s) {
    for (const station of this.line.section.stations) for (const p of station.platforms) {
      if (s < p.body[0] - 2 || s > p.body[1] + 2 || !p.tracks.includes(q.t.id) || p.kind !== 'side') continue;
      if ((p.side === 'L') === (side > 0)) return 1.56 + p.width + 0.55;
    }
    return this.size.pole;
  }

  /** Lists the parts of a support as [name, matrix], relative to its place on the down track. */
  #build(u, { tracks, kind }) {
    const { size } = this;
    const { f, list } = u;
    const main = tracks.find((q) => q.t === this.line.main), up = tracks.find((q) => q.t.id === 'up');
    // x = left, y = up, z = along the line; back = turned round
    const put = (name, x, y = 0, { back = false, scale = 1, z = 0 } = {}) => {
      const d = back ? -1 : 1;
      const m = new Matrix4().makeBasis(new Vector3(f.lx * d * scale, 0, f.lz * d * scale), UP, new Vector3(f.tx * d, 0, f.tz * d));
      m.setPosition(f.lx * x + f.tx * z, y, f.lz * x + f.tz * z);
      list.push([name, m]);
    };
    const spot = (x, y) => new Vector3(f.x + f.lx * x, f.y + y, f.z + f.lz * x);
    u.wires.push(...tracks.map((q) => ({ t: q.t, s: q.s, contact: spot(q.off + q.lean + q.stagger, q.y + size.contact), messenger: spot(q.off + q.lean * 1.15, q.y + size.messenger) })));
    const first = tracks[0], last = tracks.at(-1);
    const pole = (name, x, y = 0) => {
      put(name, x, y, { back: x < 0 });
      this.poles.push(spot(x, y));
    };

    if (kind === 'arm' || kind === 'slim' || kind === 'lattice') {
      const out = { arm: size.pole, slim: 3.35, lattice: 3.3 }[kind];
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

    if (kind !== 'hang') {
      const a = first.off + this.#beside(first, 1, u.s), b = last.off - this.#beside(last, -1, u.s);
      const stands = [a];
      for (let i = 0; i < tracks.length - 1; i++) {
        const gap = tracks[i].off - tracks[i + 1].off, mid = (tracks[i].off + tracks[i + 1].off) / 2;
        if (gap > 5.4 && stands.at(-1) - mid > 13 && mid - b > 9 && a - b > SPAN) stands.push(mid);
      }
      stands.push(b);
      stands.forEach((x) => pole('pole_concrete', x, 0));
      for (let i = 0; i < stands.length - 1; i++) {
        const l = stands[i], r = stands[i + 1];
        put('beam_end', l, 0, { back: true });
        put('beam_end', r);
        const room = l - r - 2 * size.bay, n = Math.max(1, Math.round(room / size.bay)), w = room / n;
        for (let k = 0; k < n; k++) {
          const x = r + size.bay + k * w;
          if (k < n / 2) put('beam_bay', x, 0, { scale: w / size.bay }); else put('beam_bay', x + w, 0, { back: true, scale: w / size.bay });
        }
      }
      if (main) this.#lines(u, put, spot, 1, a, 0, 'portal', main);
      if (up) this.#lines(u, put, spot, -1, b, 0, 'portal', up);
    }
    tracks.forEach((q, i) => {
      const inner = [tracks[i - 1], tracks[i + 1]].filter(Boolean).sort((p, r) => Math.abs(p.off - q.off) - Math.abs(r.off - q.off))[0];
      const to = inner ? Math.sign(inner.off - q.off) : -1;                // the bracket comes from the middle of the beam
      const gap = inner ? Math.abs(inner.off - q.off) : 4;
      const root = q.off + to * (gap < 5 ? gap / 2 : 1.9);
      put('drop', root, 0);
      const tip = q.off + q.lean + q.stagger, far = (tip - root) * -to;    // from the drop to the wire
      put('pipe', root, q.y, { back: to > 0, scale: far > 2 ? 1 : (far + 1.35) / 2.6 });
      put('pull', tip, q.y, { back: far > 2 ? to > 0 : to < 0 });
    });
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
    this.supports.forEach((u, i) => {
      const v = this.supports[i + 1];
      if (!v) return;
      for (const w of u.wires) {
        const next = v.wires.find((o) => o.t === w.t);
        if (next) span(u, w, next, u.s, v.s);
      }
      // a side track begins or ends between two supports: its wire comes from the track it leaves
      const join = (here, there, flip) => {
        for (const w of here.wires) {
          if (there.wires.some((o) => o.t === w.t)) continue;
          const ends = [w.t.at(0), w.t.at(w.t.length)].map((e) => new Vector3(e.x, e.y + size.contact, e.z));
          const end = ends.sort((a, b) => a.distanceTo(there.wires[0].contact) - b.distanceTo(there.wires[0].contact))[0];
          if (end.distanceTo(w.contact) > 260) continue;
          const host = [...there.wires].sort((a, b) => a.contact.distanceTo(w.contact) - b.contact.distanceTo(w.contact))[0];
          if (Math.abs(host.contact.clone().sub(w.contact).dot(new Vector3(here.f.lx, 0, here.f.lz))) > 4.6) continue;
          if (flip) span(u, host, w, u.s, v.s); else span(u, w, host, u.s, v.s);
        }
      };
      join(u, v, false);
      join(v, u, true);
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

  #ribbons(wires, origin) {
    const n = wires.length;
    const position = new Float32Array(n * 12), along = new Float32Array(n * 12), corner = new Float32Array(n * 8), color = new Float32Array(n * 12);
    const index = new Uint32Array(n * 6);
    wires.forEach(([kind, a, b], i) => {
      const d = b.clone().sub(a).normalize();
      const c = INK[kind];
      for (let k = 0; k < 4; k++) {
        const p = k < 2 ? a : b;
        position.set([p.x - origin.x, p.y - origin.y, p.z - origin.z], (i * 4 + k) * 3);
        along.set([d.x, d.y, d.z], (i * 4 + k) * 3);
        corner.set([k % 2 ? 1 : -1, this.thick[kind]], (i * 4 + k) * 2);
        color.set([c.r, c.g, c.b], (i * 4 + k) * 3);
      }
      index.set([0, 1, 2, 1, 3, 2].map((k) => i * 4 + k), i * 6);
    });
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(position, 3));
    g.setAttribute('along', new BufferAttribute(along, 3));
    g.setAttribute('corner', new BufferAttribute(corner, 2));
    g.setAttribute('color', new BufferAttribute(color, 3));
    g.setIndex(new BufferAttribute(index, 1));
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
      const m = new Mesh(this.#ribbons(cell.wires, at), this.wire);
      m.renderOrder = 5;
      cell.node.add(m);
    }
    this.group.add(cell.node);
    cell.node.updateMatrixWorld(true);
  }

  /** @param {Vector3} eye on the line @param {number} [budget] cells or supports built now @returns {boolean} nothing left to build */
  update(eye, budget = 1) {
    let left_ = budget, done = true;
    for (const cell of this.cells.values()) {
      const p = cell.supports[Math.floor(cell.supports.length / 2)]?.home ?? cell.wires[0]?.[1];
      if (!p) continue;
      const d = p.distanceTo(eye);
      if (d < SIGHT && !cell.node) {
        if (left_ > 0) { this.#raise(cell); left_ -= 1; } else done = false;
      } else if (d > SIGHT * 1.3 && cell.node) {
        cell.node.children.forEach((m) => m.geometry.dispose());
        cell.node.removeFromParent();
        cell.node = null;
      }
      if (d > CELL + NEAR) continue;
      for (const u of cell.supports) {
        const near = u.home.distanceTo(eye) < NEAR + 6;
        if (near && !this.shown.has(u)) {
          if (left_ <= 0) { done = false; continue; }
          left_ -= 1;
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

const INK = {
  contact: new Color(0.085, 0.062, 0.045), messenger: new Color(0.07, 0.072, 0.07), dropper: new Color(0.075, 0.075, 0.075),
  feeder: new Color(0.012, 0.012, 0.014), line: new Color(0.04, 0.042, 0.045), earth: new Color(0.09, 0.09, 0.09),
};

/** Ribbons that face the eye. A wire thinner than a pixel is drawn one pixel wide and paler instead of breaking into dots. */
function wireMaterial() {
  const m = new MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: 2 });
  m.userData.size = { value: new Vector2(1280, 720) };
  m.onBeforeCompile = (shader) => {
    shader.uniforms.size = m.userData.size;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 along;\nattribute vec2 corner;\nuniform vec2 size;\nvarying float vThin;\nvarying float vAcross;')
      .replace('#include <project_vertex>', `
        vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.0);
        vec3 run = normalize((modelViewMatrix * vec4(along, 0.0)).xyz);
        float depth = max(length(mvPosition.xyz), 0.05);
        float pixel = 2.0 * depth / (projectionMatrix[1][1] * size.y);
        float r = max(corner.y, 0.75 * pixel) + 0.5 * pixel;                                         // half a pixel on each side to fade out
        vec3 aside = cross(run, normalize(mvPosition.xyz));
        aside /= max(length(aside), 0.02);
        mvPosition.xyz += aside * corner.x * r;
        vAcross = corner.x * r / pixel;
        vThin = corner.y / pixel;                                                                     // half its true width in pixels
        gl_Position = projectionMatrix * mvPosition;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vThin;\nvarying float vAcross;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        float half_ = max(vThin, 0.75);
        diffuseColor.a *= clamp(half_ + 0.5 - abs(vAcross), 0.0, 1.0) * min(1.0, vThin / 0.75);`);
  };
  return m;
}
