import { BatchedMesh, BufferAttribute, Color, DataTexture, Group, Matrix4, Mesh, NearestFilter, RedFormat, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { finishes } from './finish.js';
import { random } from './textures.js';
import { decode, FLAT, inside, layOut } from './town/plan.js';
import { Mould, raise, slopes } from './town/shape.js';
import { frontMaterial, loadLooks, townMaterial } from './town/material.js';

// The town along the line: 67 000 houses from the city models of Nagoya and Kasugai (tools/build_town.py).
// Three steps by distance: the plain body with pictures of its windows; eaves, balconies and parapets as solid parts;
// close to the eye the windows, doors and pipes themselves.

const SHARE = 2;                         // squares are cut into 2 x 2 fields for the middle step

export class Town {
  static async load(base, detail) {
    const [town, bytes, looks, gltf] = await Promise.all([
      fetch(`${base}world/town.json`).then((r) => r.json()), fetch(`${base}world/town.bin`).then((r) => r.arrayBuffer()), loadLooks(base), new GLTFLoader().loadAsync(`${base}parts/fronts.glb`),
    ]);
    return new Town(town, bytes, looks, gltf.scene, detail);
  }

  constructor(town, bytes, looks, parts, detail) {
    this.reach = detail;
    this.town = town;
    this.bytes = bytes;
    this.looks = looks;
    this.group = new Group();
    this.group.name = 'town';
    this.number = Object.fromEntries(looks.fronts.map((f, i) => [f.name, i + 1]));
    this.sheets = Object.fromEntries(looks.sheets.map((s, i) => [s.name, i]));
    this.chunks = town.chunks.map((c) => ({ c, x: (c[0] + 0.5) * town.chunk, z: (c[1] + 0.5) * town.chunk, body: null, fields: null }));
    this.#parts(parts);
  }

  // ---- the parts for close by, all in two meshes

  #parts(scene) {
    const solid = [], glass = [], tmp = new Color();
    this.pieces = new Map();
    for (const node of scene.children) {
      node.updateMatrixWorld(true);
      const list = { solid: [], glass: [] };
      node.traverse((o) => {
        if (!o.isMesh) return;
        const g = o.geometry.clone().applyMatrix4(o.matrixWorld), n = g.attributes.position.count, from = g.attributes.color, m = o.material;
        const color = new Float32Array(n * 3), finish = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) {
          tmp.copy(m.color);
          color.set([tmp.r * (from?.getX(i) ?? 1), tmp.g * (from?.getY(i) ?? 1), tmp.b * (from?.getZ(i) ?? 1)], i * 3);
          if (m.name === 'wall_tint') color.set([from?.getX(i) ?? 1, from?.getY(i) ?? 1, from?.getZ(i) ?? 1], i * 3);
          finish.set([m.roughness, m.metalness, m.name === 'wall_tint' ? 1 : 0], i * 3);
        }
        for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
        g.setAttribute('color', new BufferAttribute(color, 3));
        g.setAttribute('finish', new BufferAttribute(finish, 3));
        list[m.name === 'glass' ? 'glass' : 'solid'].push(g);
      });
      const piece = {};
      for (const [k, all] of [['solid', solid], ['glass', glass]]) if (list[k].length) all.push([piece, k, mergeGeometries(list[k])]);
      this.pieces.set(node.name, piece);
    }
    const make = (all, material, room) => {
      const count = (f) => all.reduce((s, [, , g]) => s + f(g), 0);
      const mesh = new BatchedMesh(room, count((g) => g.attributes.position.count), count((g) => g.index.count), material);
      for (const [piece, k, g] of all) piece[k] = mesh.addGeometry(g);
      Object.assign(mesh, { sortObjects: false, frustumCulled: false, receiveShadow: true });
      this.group.add(mesh);
      return mesh;
    };
    this.solid = make(solid, frontMaterial(), this.reach.room);
    this.solid.castShadow = true;
    this.glass = make(glass, finishes().glass, this.reach.room);
    this.glass.renderOrder = 2;
    this.spare = { solid: this.reach.room, glass: this.reach.room };
    this.room = this.reach.room;
  }

  /** Takes other distances. */
  tune(detail) {
    if (detail.room > this.room) {
      for (const k of ['solid', 'glass']) { this[k].setInstanceCount(detail.room); this.spare[k] += detail.room - this.room; }
      this.room = detail.room;
    }
    this.span = Math.max(this.reach.real, detail.real);                    // what was put up farther away has to be found once more
    this.reach = detail;
    this.last = null;
  }

  /** Puts up one part. @returns the numbers of its instances */
  #place(name, matrix, tint) {
    const piece = this.pieces.get(name), out = [];
    for (const k of ['solid', 'glass']) {
      if (piece[k] === undefined || this.spare[k] <= 0) continue;
      const id = this[k].addInstance(piece[k]);
      this[k].setMatrixAt(id, matrix);
      if (k === 'solid') this[k].setColorAt(id, tint);
      this.spare[k] -= 1;
      out.push([k, id]);
    }
    return out;
  }

  #remove(list) {
    for (const [k, id] of list) {
      this[k].deleteInstance(id);
      this.spare[k] += 1;
    }
  }

  /** Outlines and heights of the houses of a square. */
  houses(cx, cz) {
    const q = this.chunks.find((o) => o.c[0] === cx && o.c[1] === cz);
    return q ? q.houses ?? decode(this.bytes, q.c, this.town) : [];
  }

  // ---- squares

  #open(q) {
    const { town } = this;
    q.houses = decode(this.bytes, q.c, town);
    let fields = 0;
    for (const b of q.houses) {
      b.coverName = town.roofs[b.cover];
      layOut(b, this.number);
      for (const w of b.walls) {
        w.offset = Math.min(fields, 65535);
        fields += w.ids.length;
      }
    }
    const rows = Math.max(1, Math.ceil(fields / 128));
    q.plan = new Uint8Array(rows * 128);
    for (const b of q.houses) for (const w of b.walls) q.plan.set(w.ids, w.offset);
    q.texture = Object.assign(new DataTexture(q.plan, 128, rows, RedFormat), { magFilter: NearestFilter, minFilter: NearestFilter, unpackAlignment: 1, needsUpdate: true });
    q.material = townMaterial(this.looks, q.texture);
    q.node = new Group();
    q.node.position.set(q.c[0] * town.chunk, 0, q.c[1] * town.chunk);
    // houses in the order of the fields, so that one field can be left out of the plain bodies
    const side = town.chunk / SHARE, at = (v) => Math.min(SHARE - 1, Math.max(0, Math.floor(v / side)));
    q.fields = Array.from({ length: SHARE * SHARE }, (_, i) => ({ houses: [], x: q.c[0] * town.chunk + (i % SHARE + 0.5) * side, z: q.c[1] * town.chunk + (Math.floor(i / SHARE) + 0.5) * side, full: null }));
    for (const b of q.houses) q.fields[at(b.z) * SHARE + at(b.x)].houses.push(b);
    const m = new Mould(this.sheets, q.houses.length * 40);
    for (const f of q.fields) {
      f.start = m.i;
      for (const b of f.houses) raise(m, b, false);
      f.count = m.i - f.start;
    }
    q.body = new Mesh(m.geometry(), q.material);
    q.body.receiveShadow = true;
    q.node.add(q.body);
    this.group.add(q.node);
    q.node.updateMatrixWorld(true);
    q.units = this.#units(q);
  }

  #close(q) {
    for (const u of q.units) if (u.up) this.#lower(u);
    for (const f of q.fields) f.full?.geometry.dispose();
    q.body.geometry.dispose();
    q.texture.dispose();
    q.material.dispose();
    q.node.removeFromParent();
    q.body = q.fields = q.houses = q.units = null;
  }

  #detail(q, f) {
    const m = new Mould(this.sheets, f.houses.length * 260 + 64);
    for (const b of f.houses) raise(m, b, true);
    f.full = new Mesh(m.geometry(), q.material);
    f.full.castShadow = f.full.receiveShadow = true;
    q.node.add(f.full);
    f.full.updateMatrixWorld(true);
  }

  /** Which fields the plain bodies still have to show. */
  #groups(q) {
    const g = q.body.geometry;
    g.clearGroups();
    const left = q.fields.filter((f) => !f.full?.visible);
    q.body.visible = left.length > 0;
    if (left.length === q.fields.length) { q.body.material = q.material; return; }
    for (const f of left) {
      const last = g.groups.at(-1);
      if (last && last.start + last.count === f.start) last.count += f.count;
      else g.addGroup(f.start, f.count, 0);
    }
    q.body.material = [q.material];
  }

  // ---- close by: walls by pieces of a few fields each, and what stands on the roofs

  #units(q) {
    const units = [], ox = q.node.position.x, oz = q.node.position.z;
    for (const b of q.houses) {
      for (const w of b.walls) {
        const rows = b.walls.length && w.bays ? Math.max(1, Math.floor(18 / w.bays)) : 1;
        for (let j = 0; j < b.storeys && w.bays; j += rows) {
          const to = Math.min(b.storeys, j + rows);
          let any = false;
          for (let k = j * w.bays; k < to * w.bays; k++) if (w.ids[k]) { any = true; break; }
          if (!any) continue;
          units.push({ q, b, w, j, to, x: ox + w.p[0] + w.tx * w.l / 2, y: b.base + b.lift + (j + to) / 2 * b.h, z: oz + w.p[1] + w.tz * w.l / 2, r: Math.hypot(w.l, (to - j) * b.h) / 2, up: null });
        }
      }
      if (b.style !== 'open') units.push({ q, b, w: null, x: ox + b.x, y: b.base + b.eaves / 2, z: oz + b.z, r: b.radius, up: null });
    }
    return units;
  }

  #lift(u) {
    const { q, b, w } = u;
    const ox = q.node.position.x, oz = q.node.position.z;
    const tint = b.tint ??= new Color().setRGB(...b.paint.map((v) => v / 255), SRGBColorSpace);
    u.up = [];
    if (w) {
      for (let j = u.j; j < u.to; j++) for (let i = 0; i < w.bays; i++) {
        const id = w.ids[j * w.bays + i];
        if (!id) continue;
        const info = this.looks.fronts[id - 1], s = info.joins ? w.w / info.span : 1, a = (i + 0.5) * w.w;
        M.set(w.tx * s, 0, w.nx, ox + w.p[0] + w.tx * a, 0, 1, 0, b.base + b.lift + j * b.h, w.tz * s, 0, w.nz, oz + w.p[1] + w.tz * a, 0, 0, 0, 1);
        const made = this.#place(info.name, M, tint);
        if (!made.length) continue;
        u.up.push(...made);
        q.plan[w.offset + j * w.bays + i] = 0;
      }
    } else this.#trims(u, ox, oz, tint);
    q.texture.needsUpdate = true;
  }

  #lower(u) {
    this.#remove(u.up);
    u.up = null;
    const { q, w } = u;
    if (!w) return;
    for (let k = u.j * w.bays; k < u.to * w.bays; k++) q.plan[w.offset + k] = w.ids[k];
    q.texture.needsUpdate = true;
  }

  /** Gutters, pipes, aerials and machines. */
  #trims(u, ox, oz, tint) {
    const { b } = u, rnd = random(b.seed * 5 + 9);
    const put = (name, x, y, z, tx, tz, sx = 1, sy = 1) => {
      M.set(tx * sx, 0, -tz, ox + x, 0, sy, 0, y, tz * sx, 0, tx, oz + z, 0, 0, 0, 1);
      u.up.push(...this.#place(name, M, tint));
    };
    const top = b.base + b.eaves;
    const house = b.style === 'siding' || b.style === 'mortar' || b.style === 'modern';
    if (b.roof !== FLAT && b.rects.length) {
      slopes(b).forEach((r, i) => {
        const e = r.l + (r.hip ? r.over : 0.32), c = r.w + r.over, y = top + 0.13 - r.p * r.over - 0.03;
        const at = (a, d) => [r.x + r.t[0] * a + r.n[0] * d, r.z + r.t[1] * a + r.n[1] * d];
        const run = (a, d, tx, tz, len) => { const [x, z] = at(a, d); put('bit_gutter', x, y, z, tx, tz, len); };
        if (!r.shed) run(0, c, ...r.t, 2 * e);
        run(0, -c, -r.t[0], -r.t[1], 2 * e);
        if (r.hip) {
          run(e, 0, -r.n[0], -r.n[1], 2 * c);
          run(-e, 0, r.n[0], r.n[1], 2 * c);
        }
        if (i === 0 && house && !r.shed) {
          const high = top + r.rise, [x, z] = at(r.hip ? 0 : r.l * 0.5, 0);
          if (rnd() < 0.62) put('bit_antenna', x, high, z, ...r.t);
        }
      });
    }
    // pipes at two corners, a dish, bottles of gas, flower pots
    const long = b.walls.filter((w) => w.l > 2.4);
    long.slice(0, 3).forEach((w) => put('bit_pipe', w.p[0] + w.tx * 0.14, b.base, w.p[1] + w.tz * 0.14, w.tx, w.tz, 1, b.eaves - 0.12));
    if (!long.length) return;
    const wall = () => long[Math.floor(rnd() * long.length)];
    const free = (test) => { const list = long.filter(test); return list.length ? list[Math.floor(rnd() * list.length)] : null; };
    if (house && rnd() < 0.3) {
      const w = free((o) => o.nz > 0.3) ?? wall();
      put('bit_dish', w.p[0] + w.tx * (w.l - 0.5), top - 0.8, w.p[1] + w.tz * (w.l - 0.5), w.tx, w.tz);
    }
    const front = b.walls[b.front] ?? long[0];
    if (house && rnd() < 0.45) {
      const w = free((o) => o !== front) ?? wall(), a = 0.9 + rnd() * (w.l - 1.8);
      put('bit_gas', w.p[0] + w.tx * a, b.base, w.p[1] + w.tz * a, w.tx, w.tz);
    }
    if ((house || b.style === 'shop') && rnd() < 0.6 && front.l > 3) put('bit_planter', front.p[0] + front.tx * (0.9 + rnd() * 0.6), b.base, front.p[1] + front.tz * 1.1, front.tx, front.tz);
    if (b.style === 'apartment' && b.storeys === 2) {
      const g = b.walls.find((w) => w.kind === 2);
      if (g && g.l > 5) put('bit_stair', g.p[0] + g.tx * (g.l + 1.7) + g.nx * 0.05, b.base + b.lift + b.h - 2.74, g.p[1] + g.tz * (g.l + 1.7) + g.nz * 0.05, -g.tx, -g.tz);
    }
    if (b.roof === FLAT && b.eaves > 8 && inside(b.ring, b.x, b.z)) {
      const s = b.walls[b.south] ?? long[0];
      if (b.style === 'mansion') {
        const x = b.x + s.tx * 4.4, z = b.z + s.tz * 4.4;
        if (inside(b.ring, x, z)) put('bit_tank', x, top - 0.75, z, s.tx, s.tz);
      } else if (b.style === 'office' || b.style === 'public') for (let i = 0; i < 4; i++) {
        const x = b.x - s.tx * (4 + i * 1.7) + s.nx * 1.5, z = b.z - s.tz * (4 + i * 1.7) + s.nz * 1.5;
        if (inside(b.ring, x, z)) put('bit_unit', x, top - 0.75, z, s.tx, s.tz);
      }
    }
  }

  /** @param {import('three').Vector3} eye in the frame of the line @returns {boolean} everything near is there */
  update(eye, budget = 1) {
    let complete = true;
    this.left = 0;
    const { full, real, sight: FAR } = this.reach, side = this.town.chunk;
    const near = (x, z, half) => Math.hypot(Math.max(0, Math.abs(x - eye.x) - half), Math.max(0, Math.abs(z - eye.z) - half));
    const list = this.chunks.map((q) => [near(q.x, q.z, side / 2), q]).sort((a, b) => a[0] - b[0]);
    for (const [d, q] of list) {
      if (!q.body) {
        if (d > FAR) break;
        complete = false;
        this.left += 1;
        if (budget <= 0) continue;
        this.#open(q);
        budget -= 1;
      }
      if (d > full * 1.3 && !q.detailed) continue;
      let changed = false;
      q.detailed = false;
      for (const f of q.fields) {
        const e = near(f.x, f.z, side / SHARE / 2);
        if (e < full && !f.full && f.houses.length) {
          complete = false;
          this.left += 1;
          if (budget <= 0) continue;
          this.#detail(q, f);
          budget -= 1;
          changed = true;
        } else if (e > full * 1.5 && f.full) {
          f.full.geometry.dispose();
          f.full.removeFromParent();
          f.full = null;
          changed = true;
        }
        if (f.full) q.detailed = true;
      }
      if (changed) this.#groups(q);
    }
    for (const [d, q] of list) if (d > FAR * 1.3 && q.body) this.#close(q);
    if (!this.last || Math.hypot(eye.x - this.last[0], eye.z - this.last[1], eye.y - this.last[2]) > 3 || !complete) {
      this.last = [eye.x, eye.z, eye.y];
      const wanted = [];
      for (const [d, q] of list) {
        if (d > Math.max(real, this.span ?? 0) + 80) break;
        if (!q.units) continue;
        for (const u of q.units) {
          const e = Math.hypot(u.x - eye.x, u.y - eye.y, u.z - eye.z) - u.r;
          const faces = !u.w || (eye.x - u.x) * u.w.nx + (eye.z - u.z) * u.w.nz > -1.5;
          if (u.up) { if (e > real * 1.15 || !faces) this.#lower(u); } else if (faces && e < real) wanted.push([e, u]);
        }
      }
      this.span = real;
      wanted.sort((a, b) => a[0] - b[0]);
      for (const [, u] of wanted) this.#lift(u);
    }
    return complete;
  }
}

const M = new Matrix4();
