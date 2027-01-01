import { BatchedMesh, BufferAttribute, BufferGeometry, CanvasTexture, Color, DataTexture, DoubleSide, Group, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, MeshStandardMaterial, RedFormat, SRGBColorSpace, Vector3 } from 'three';
import { forgetImage } from './lean.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { random } from './textures.js';
import { frontMaterial, leafMaterial, leafShade, townMaterial } from './town/material.js';
import { MODE, Mould } from './town/shape.js';
import { ribbons, wireMaterial } from './wires.js';

// What stands between the houses, from public/world/yards.bin (tools/build_yards.py): garden walls, utility poles and wires,
// parked cars, trees; and the weeds near the eye, which grow where the ground is green.

const LOW = 0, BLOCK = 2, HEDGE = 3, MESH = 4;                             // kinds of walls; 5: bars
const TREES = ['round', 'upright', 'conifer', 'bush'];
const SIZE = { round: { r: 3.0, y: 4.6, h: 2.6, side: 7.72 }, small: { r: 1.5, y: 2.3, h: 1.35, side: 3.92 }, upright: { r: 2.2, y: 5.0, h: 3.4, side: 9.08 }, conifer: { r: 1.7, y: 4.6, h: 4.2, side: 9.64 }, bush: { r: 1.0, y: 0.62, h: 0.72, side: 2.5 } };
const CARS = ['kei', 'compact', 'van', 'sedan', 'truck'];
const PAINTS = [0xe9ebec, 0xb4b8bb, 0x17181a, 0x1d2c4c, 0x7d1518, 0x5b5f63, 0xb9a88a, 0x7fa9bd].map((c) => new Color(c));
const THICK = { mains: 0.008, phone: 0.014 };
const M = new Matrix4(), WHITE = new Color(1, 1, 1);

/** Many copies of a few parts in one draw call. */
export class Pool {
  constructor(parts, material, room) {
    const count = (f) => [...parts.values()].reduce((s, g) => s + f(g), 0);
    this.mesh = new BatchedMesh(room, count((g) => g.attributes.position.count), count((g) => g.index.count), material);
    Object.assign(this.mesh, { sortObjects: false, frustumCulled: false, receiveShadow: true, castShadow: true });
    this.id = new Map([...parts].map(([name, g]) => [name, this.mesh.addGeometry(g)]));
    this.free = room;
  }

  add(name, matrix, tint = WHITE) {
    if (this.free <= 0) return -1;
    this.free -= 1;
    const i = this.mesh.addInstance(this.id.get(name));
    this.mesh.setMatrixAt(i, matrix);
    this.mesh.setColorAt(i, tint);
    return i;
  }

  grow(room) {
    const { maxInstanceCount: old } = this.mesh;
    if (room <= old) return;
    this.mesh.setInstanceCount(room);
    this.free += room - old;
  }

  swap(i, name) { this.mesh.setGeometryIdAt(i, this.id.get(name)); }

  drop(i) {
    if (i < 0) return;
    this.mesh.deleteInstance(i);
    this.free += 1;
  }
}

export class Yards {
  static async load(base, looks, ground, tracks, detail) {
    const picture = async (f) => createImageBitmap(await fetch(`${base}parts/${f}`).then((r) => r.blob()), { premultiplyAlpha: 'none' });
    const [index, bytes, gltf, leaves, trees] = await Promise.all([
      fetch(`${base}world/yards.json`).then((r) => r.json()), fetch(`${base}world/yards.bin`).then((r) => r.arrayBuffer()), new GLTFLoader().loadAsync(`${base}parts/yards.glb`), picture('leaves.webp'), picture('trees.webp'),
    ]);
    return new Yards(index, bytes, gltf.scene, [leaves, trees], looks, ground, tracks, detail);
  }

  constructor(index, bytes, scene, pictures, looks, ground, tracks, detail) {
    Object.assign(this, { index, bytes, ground, tracks });
    this.reach = detail;
    this.group = new Group();
    this.group.name = 'yards';
    this.sheets = Object.fromEntries(looks.sheets.map((s, i) => [s.name, i]));
    const blank = Object.assign(new DataTexture(new Uint8Array(4), 1, 1, RedFormat), { needsUpdate: true });
    this.wallWear = townMaterial(looks, blank);
    this.lineWear = new MeshStandardMaterial({ color: 0xc9c9c2, roughness: 0.75, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
    this.wire = wireMaterial();
    this.#pools(scene, pictures, detail);
    this.squares = index.chunks.map((c) => ({ c, x: (c[0] + 0.5) * index.chunk, z: (c[1] + 0.5) * index.chunk, data: null, things: null, trees: null }));
    this.tiles = new Map();
  }

  #pools(scene, [leaves, trees], detail) {
    const hard = new Map(), soft = new Map(), tmp = new Color();
    for (const node of scene.children) {
      node.updateMatrixWorld(true);
      const list = [];
      let leafy = false;
      node.traverse((o) => { if (o.isMesh && o.material.name === 'leaf_card') leafy = true; });
      node.traverse((o) => {
        if (!o.isMesh) return;
        const g = o.geometry.clone().applyMatrix4(o.matrixWorld), n = g.attributes.position.count, from = g.attributes.color, m = o.material, card = m.name === 'leaf_card';
        const color = new Float32Array(n * 3), finish = new Float32Array(n * 3), tint = m.name.endsWith('_tint');
        for (let i = 0; i < n; i++) {
          tmp.copy(m.color);
          if (tint) tmp.setRGB(1, 1, 1);
          color.set([tmp.r * from.getX(i), tmp.g * from.getY(i), tmp.b * from.getZ(i)], i * 3);
          finish.set([m.roughness, m.metalness, tint ? 1 : 0], i * 3);
          if (leafy && card) g.attributes.uv.setY(i, g.attributes.uv.getY(i) * 0.5);        // leaves fill the upper half of the common picture
          if (leafy && !card) g.attributes.uv.setXY(i, -1, -1);
        }
        for (const k of Object.keys(g.attributes)) if (!['position', 'normal', leafy ? 'uv' : ''].includes(k)) g.deleteAttribute(k);
        g.setAttribute('color', new BufferAttribute(color, 3));
        if (!leafy) g.setAttribute('finish', new BufferAttribute(finish, 3));
        list.push(g);
      });
      const g = mergeGeometries(list);
      if (leafy) this.#round(g, SIZE[node.name.replace(/_(near|far|box)$/, '')]);
      (leafy ? soft : hard).set(node.name, g);
    }
    // whole trees on two crossed cards
    Object.keys(SIZE).forEach((name, i) => {
      const s = SIZE[name].side, g = new BufferGeometry(), position = [], uv = [], normal = [], color = [], index = [];
      const u0 = (i % 4) / 4 + 0.002, u1 = u0 + 0.246, v0 = 0.5 + Math.floor(i / 4) / 4 + 0.002, v1 = v0 + 0.246;
      for (const [cx, cz] of [[1, 0], [0, 1]]) {
        const b = position.length / 3;
        for (const [a, h, u, v] of [[-0.5, 0, u0, v1], [0.5, 0, u1, v1], [0.5, 1, u1, v0], [-0.5, 1, u0, v0]]) {
          position.push(a * s * cx, h * s, a * s * cz);
          uv.push(u, v);
          normal.push(a * cx * 1.2, 0.35 + h * 0.8, a * cz * 1.2);
          color.push(1.25, 1.25, 1.25);
        }
        index.push(b, b + 1, b + 2, b, b + 2, b + 3);
      }
      for (const [k, a, n] of [['position', position, 3], ['uv', uv, 2], ['normal', normal, 3], ['color', color, 3]]) g.setAttribute(k, new BufferAttribute(new Float32Array(a), n));
      g.setIndex(index);
      soft.set(`${name}_card`, g);
    });
    const c = Object.assign(document.createElement('canvas'), { width: leaves.width, height: leaves.height * 2 }), x = c.getContext('2d');
    x.drawImage(leaves, 0, 0);
    x.drawImage(trees, 0, leaves.height, leaves.width, leaves.height);
    const map = Object.assign(new CanvasTexture(c), { flipY: false, colorSpace: SRGBColorSpace, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, anisotropy: 4, onUpdate: forgetImage });
    leaves.close();
    trees.close();
    for (const g of soft.values()) {                                       // full height, leaf or wood
      g.computeBoundingBox();
      const n = g.attributes.position.count, sway = new Float32Array(n * 2);
      for (let i = 0; i < n; i++) sway.set([g.boundingBox.max.y, g.attributes.uv.getX(i) < 0 ? 0 : 1], i * 2);
      g.setAttribute('sway2', new BufferAttribute(sway, 2));
    }
    this.hard = new Pool(hard, frontMaterial(), detail.hard);
    this.soft = new Pool(soft, leafMaterial(map, DoubleSide), detail.soft);
    this.soft.mesh.customDepthMaterial = leafShade(map, DoubleSide);
    this.group.add(this.hard.mesh, this.soft.mesh);
  }

  /** Leaves are lit as if the crown were one round body. */
  #round(g, size) {
    const p = g.attributes.position, n = g.attributes.normal, v = new Vector3();
    for (let i = 0; i < p.count; i++) {
      if (g.attributes.uv.getX(i) < 0) continue;
      if (size) v.set(p.getX(i) / size.r, (p.getY(i) - size.y) / size.h + 0.35, p.getZ(i) / size.r).normalize();
      else v.set(p.getX(i) * 0.4, 1, p.getZ(i) * 0.4).normalize();
      n.setXYZ(i, v.x, v.y, v.z);
    }
  }

  #read(q) {
    const [cx, cz, at, size, walls, poles, trees, cars, lines] = q.c, { chunk, pad } = this.index;
    const d = new DataView(this.bytes, at, size), ox = cx * chunk - pad, oz = cz * chunk - pad;
    let o = 0;
    const u8 = () => d.getUint8(o++), u16 = () => { o += 2; return d.getUint16(o - 2, true); }, i16 = () => { o += 2; return d.getInt16(o - 2, true); };
    const x = () => u16() / 100 + ox, z = () => u16() / 100 + oz;
    const many = (n, f) => Array.from({ length: n }, f);
    q.data = {
      walls: many(walls, () => [x(), z(), x(), z(), u8(), u8() / 10]),
      poles: many(poles, () => { const p = { x: x(), z: z(), a: i16() / 10000, wide: u8() }; p.to = many(u8(), () => [i16() / 100, i16() / 100]); return p; }),
      trees: many(trees, () => [x(), z(), u8() / 20, u8()]),
      cars: many(cars, () => [x(), z(), i16() / 10000, u8(), u8()]),
      lines: many(lines, () => [x(), z(), x(), z(), u8(), u8() / 20]),
    };
  }

  /** Trees of a square: x, z, radius, kind. */
  trees(cx, cz) {
    const q = this.squares.find((o) => o.c[0] === cx && o.c[1] === cz);
    if (!q) return [];
    if (!q.data) this.#read(q);
    return q.data.trees;
  }

  #h(x, z) { return this.ground.height(x, z) ?? 0; }

  /** Garden walls, road lines, wires, poles and cars of a square. */
  #things(q) {
    const { data } = q, ox = q.c[0] * this.index.chunk, oz = q.c[1] * this.index.chunk;
    const node = new Group();
    node.position.set(ox, 0, oz);
    const list = [];
    const m = new Mould(this.sheets, data.walls.length * 26 + 64);
    for (const [x0, z0, x1, z1, kind, h] of data.walls) this.#wall(m, x0 - ox, z0 - oz, this.#h(x0, z0), x1 - ox, z1 - oz, this.#h(x1, z1), kind, h, list, ox, oz);
    if (m.n) {
      const mesh = new Mesh(m.geometry(), this.wallWear);
      mesh.castShadow = mesh.receiveShadow = true;
      node.add(mesh);
    }
    if (data.lines.length) node.add(this.#marks(data.lines, ox, oz));
    const wires = [], ends = (p, y) => [[-0.62, 11.33], [0.32, 11.33], [0.86, 11.33], [0.17, 9.3], [0.17, 8.98], [0.17, 8.66], [0.2, 6.6], [0.2, 6.25], [0.2, 5.9]].map(([a, h]) => new Vector3(p.x - Math.sin(p.a) * a, y + h, p.z + Math.cos(p.a) * a));
    const at = new Vector3(ox, 0, oz);
    for (const p of data.poles) {
      const y = this.#h(p.x, p.z), rnd = random(Math.round(p.x * 31 + p.z * 17) >>> 0), r = rnd();
      M.makeRotationY(-p.a).setPosition(p.x, y, p.z);
      const name = r < 0.26 ? 'poletrans' : r < 0.62 ? 'polelamp' : 'pole';
      list.push({ x: p.x, y: y + 6, z: p.z, name, i: this.hard.add(`${name}_far`, M), level: 'far', pool: this.hard });
      const from = ends(p, y);
      for (const [dx, dz] of p.to) {
        const e = { x: p.x + dx, z: p.z + dz, a: p.a }, yy = this.#h(e.x, e.z), to = ends(e, yy), l = Math.hypot(dx, dz);
        from.forEach((a, k) => {
          if (k === 5 && r > 0.6) return;
          const b = to[k], sag = (k < 3 ? 0.00035 : 0.0006) * l * l * (1 + 0.3 * (k % 3)), n = 5;
          let last = a;
          for (let j = 1; j <= n; j++) {
            const f = j / n, next = a.clone().lerp(b, f);
            next.y -= sag * 4 * f * (1 - f);
            wires.push([k < 6 ? 'mains' : 'phone', last, next]);
            last = next;
          }
        });
      }
    }
    if (wires.length) {
      const mesh = new Mesh(ribbons(wires, at, THICK), this.wire);
      mesh.renderOrder = 3;
      node.add(mesh);
    }
    for (const [x, z, a, kind, tint] of data.cars) {
      const c = Math.cos(a), s = Math.sin(a), y0 = this.#h(x + c * 1.2, z + s * 1.2), y1 = this.#h(x - c * 1.2, z - s * 1.2), y = (y0 + y1) / 2, p = (y0 - y1) / 2.4, l = Math.hypot(1, p);
      M.set(c / l, -c * p / l, -s, x, p / l, 1 / l, 0, y + 0.02, s / l, -s * p / l, c, z, 0, 0, 0, 1);
      const name = CARS[kind];
      list.push({ x, y: y + 0.8, z, name, box: true, i: this.hard.add(`${name}_box`, M, PAINTS[tint]), level: 'box', pool: this.hard });
    }
    this.group.add(node);
    node.updateMatrixWorld(true);
    q.things = { node, list };
  }

  #wall(m, x0, z0, y0, x1, z1, y1, kind, h, list, ox, oz) {
    const l = Math.hypot(x1 - x0, z1 - z0), tx = (x1 - x0) / l, tz = (z1 - z0) / l, nx = -tz, nz = tx;
    const rnd = random(Math.round((x0 + ox) * 7 + (z0 + oz) * 13) >>> 0), r = rnd();
    const plate = (low, high, thick, deep) => {                            // two faces, a top and two ends that follow the ground
      const at = (e, y, c) => (e ? [x1 + nx * c, y1 + y, z1 + nz * c] : [x0 + nx * c, y0 + y, z0 + nz * c]);
      const c = thick / 2, uv = [[0, low - deep], [l, low - deep], [l, high], [0, high]];
      m.face([at(0, low - deep, c), at(1, low - deep, c), at(1, high, c), at(0, high, c)], [nx, 0, nz], uv);
      m.face([at(1, low - deep, -c), at(0, low - deep, -c), at(0, high, -c), at(1, high, -c)], [-nx, 0, -nz], uv);
      m.face([at(0, high, c), at(1, high, c), at(1, high, -c), at(0, high, -c)], [0, 1, 0], [[0, 0], [l, 0], [l, thick], [0, thick]]);
      m.face([at(1, low - deep, c), at(1, low - deep, -c), at(1, high, -c), at(1, high, c)], [tx, 0, tz], [[0, 0], [thick, 0], [thick, high], [0, high]]);
      m.face([at(0, low - deep, -c), at(0, low - deep, c), at(0, high, c), at(0, high, -c)], [-tx, 0, -tz], [[0, 0], [thick, 0], [thick, high], [0, high]]);
    };
    if (kind === BLOCK) {
      const tone = 150 + r * 50;
      m.wear(r < 0.8 ? 'block' : 'mortar', r < 0.8 ? [tone, tone * 0.985, tone * 0.94] : [206, 198, 182]);
      plate(0, h, 0.12, 0.4);
      m.wear('mortar', [tone * 0.92, tone * 0.9, tone * 0.86]);
      plate(h, h + 0.05, 0.16, 0);
    } else if (kind === HEDGE) {
      m.wear('hedge', [66, 88, 42]);
      plate(0.05, h * 0.86, 0.42, 0.2);
      const n = Math.max(1, Math.round(l / 0.75)), s = h / 1.34;
      for (let i = 0; i < n; i++) {
        const f = (i + 0.5) / n, x = x0 + (x1 - x0) * f + ox, z = z0 + (z1 - z0) * f + oz, y = y0 + (y1 - y0) * f, a = rnd() * 6.3, k = 0.5 + rnd() * 0.12;
        M.makeRotationY(a).scale(V.set(k, s * (0.92 + rnd() * 0.14), k)).setPosition(x, y, z);
        list.push({ x, y: y + h / 2, z, name: 'bush', i: this.soft.add('bush_card', M, this.#green(rnd)), level: 'card', pool: this.soft });
      }
    } else if (kind === LOW) {
      m.wear(r < 0.4 ? 'block' : r < 0.6 ? 'brick' : 'concrete', r < 0.4 ? [178, 174, 166] : r < 0.6 ? [142, 92, 70] : [180, 176, 166]);
      plate(0, h, 0.13, 0.4);
    } else {
      const foot = kind === MESH ? 0.2 + 0.4 * (r < 0.4) : 0.4;
      m.wear('block', [176, 172, 164]);
      plate(0, foot, 0.12, 0.4);
      const tone = kind === MESH ? (r < 0.5 ? [198, 202, 200] : r < 0.8 ? [96, 128, 104] : [120, 96, 74]) : r < 0.5 ? [70, 62, 56] : [168, 170, 170];
      const at = (e, y) => (e ? [x1, y1 + y, z1] : [x0, y0 + y, z0]), tall = h - foot;
      m.wear('mortar', tone, kind === MESH ? MODE.mesh : MODE.bars, tall);
      const uv = [[0.05, 0], [l, 0], [l, tall], [0.05, tall]];
      m.face([at(0, foot), at(1, foot), at(1, h), at(0, h)], [nx, 0, nz], uv);
      m.face([at(1, foot), at(0, foot), at(0, h), at(1, h)], [-nx, 0, -nz], uv);
      m.wear('mortar', tone);
      const n = Math.max(1, Math.round(l / 2));
      for (let i = 0; i <= n; i++) {
        const f = i / n;
        m.box(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f + foot - 0.05, z0 + (z1 - z0) * f, tx, tz, 0.045, tall + 0.08, 0.045, { bottom: false });
      }
    }
  }

  #marks(lines, ox, oz) {
    const position = [], index = [];
    const strip = (x0, z0, x1, z1, w) => {
      const l = Math.hypot(x1 - x0, z1 - z0) || 1, nx = -(z1 - z0) / l * w / 2, nz = (x1 - x0) / l * w / 2, n = Math.max(1, Math.ceil(l / 2.2)), b = position.length / 3;
      for (let i = 0; i <= n; i++) {
        const x = x0 + (x1 - x0) * i / n, z = z0 + (z1 - z0) * i / n, y = this.#h(x, z) + 0.025;
        position.push(x + nx - ox, y, z + nz - oz, x - nx - ox, y, z - nz - oz);
        if (i) index.push(b + 2 * i - 2, b + 2 * i, b + 2 * i - 1, b + 2 * i - 1, b + 2 * i, b + 2 * i + 1);
      }
    };
    for (const [x0, z0, x1, z1, kind, half] of lines) {
      const l = Math.hypot(x1 - x0, z1 - z0) || 1, nx = -(z1 - z0) / l, nz = (x1 - x0) / l;
      for (const s of [1, -1]) strip(x0 + nx * s * (half - 0.75), z0 + nz * s * (half - 0.75), x1 + nx * s * (half - 0.75), z1 + nz * s * (half - 0.75), 0.15);
      if (half > 2.7) strip(x0, z0, kind ? x1 : x0 + (x1 - x0) * 0.6, kind ? z1 : z0 + (z1 - z0) * 0.6, 0.15);
      if (kind) for (const s of [1, -1]) if (half > 6.4) strip(x0 + nx * s * half / 2, z0 + nz * s * half / 2, x0 + (x1 - x0) * 0.6 + nx * s * half / 2, z0 + (z1 - z0) * 0.6 + nz * s * half / 2, 0.15);
    }
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
    g.setAttribute('normal', new BufferAttribute(new Float32Array(position.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    g.setIndex(index);
    const mesh = new Mesh(g, this.lineWear);
    mesh.receiveShadow = true;
    return mesh;
  }

  #green(rnd) { return T.setRGB(0.95 + rnd() * 0.55, 0.95 + rnd() * 0.38, 0.8 + rnd() * 0.4); }

  #trees(q) {
    q.trees = q.data.trees.map(([x, z, r, kind]) => {
      const rnd = random(Math.round(x * 11 + z * 29) >>> 0);
      let name = TREES[kind];
      if (name === 'round' && r < 2.1) name = 'small';
      const k = r / SIZE[name].r, y = this.#h(x, z), tall = k ** (name === 'bush' ? 0.9 : 0.62) * (0.88 + rnd() * 0.26);
      M.makeRotationY(rnd() * 6.3).scale(V.set(k, tall, k)).setPosition(x, y, z);
      return { x, y: y + SIZE[name].y * tall, z, name, i: this.soft.add(`${name}_card`, M, this.#green(rnd)), level: 'card', pool: this.soft };
    });
  }

  #drop(list) { for (const t of list) t.pool.drop(t.i); }

  /** Weeds by tiles of 6 m, where the picture of the ground says plants. */
  #weeds(eye) {
    const R = this.reach.weeds, S = 6, wanted = new Set();
    for (let i = Math.floor((eye.x - R) / S); i <= (eye.x + R) / S; i++) for (let j = Math.floor((eye.z - R) / S); j <= (eye.z + R) / S; j++) {
      const x = (i + 0.5) * S, z = (j + 0.5) * S;
      if (Math.hypot(x - eye.x, z - eye.z) > R) continue;
      const k = `${i},${j}`;
      wanted.add(k);
      if (this.tiles.has(k)) continue;
      const list = [], rnd = random((i * 7349 + j * 9151) >>> 0), tracks = this.tracks(x, z, S + 4);
      for (let n = 0; n < 40; n++) {
        const px = (i + rnd()) * S, pz = (j + rnd()) * S, r = rnd(), a = rnd() * 6.3, s = 0.65 + rnd() * 0.7;
        const green = this.ground.plants(px, pz);
        if (green === null || green < 0.45 + rnd() * 0.3) continue;
        const d = Math.min(...tracks.map((t) => Math.hypot(t[0] - px, t[1] - pz)), 99);
        if (d < 2.3) continue;
        const patch = Math.sin(px * 0.11) + Math.sin(pz * 0.13 + 1.7) + Math.sin((px + pz) * 0.05);
        const wild = d < 14;                                              // banks of the line are left to grow
        const name = !wild ? 'grass' : patch > 1.0 ? (r < 0.7 ? 'reed' : 'grass') : patch < -0.9 ? (r < 0.6 ? 'creeper' : 'herb') : r < 0.62 ? 'grass' : r < 0.84 ? 'herb' : 'reed';
        const h = s * (wild ? Math.min(1, 0.35 + (d - 2.3) * 0.22) : 0.42);
        M.makeRotationY(a).scale(V.set(s, h, s)).setPosition(px, this.#h(px, pz), pz);
        list.push({ pool: this.soft, i: this.soft.add(name, M, this.#green(rnd)) });
      }
      this.tiles.set(k, list);
    }
    for (const [k, list] of this.tiles) if (!wanted.has(k)) { this.#drop(list); this.tiles.delete(k); }
  }

  /** Takes other distances. */
  tune(detail) {
    this.hard.grow(detail.hard);
    this.soft.grow(detail.soft);
    this.reach = detail;
    this.whole = false;
  }

  /** @param {Vector3} eye in the frame of the line @returns {boolean} everything near is there */
  update(eye, budget = 1) {
    let complete = true;
    this.left = 0;
    const half = this.index.chunk / 2, { things, trees, near, mid } = this.reach;
    const list = this.squares.map((q) => [Math.hypot(Math.max(0, Math.abs(q.x - eye.x) - half), Math.max(0, Math.abs(q.z - eye.z) - half)), q]).sort((a, b) => a[0] - b[0]);
    for (const [d, q] of list) {
      if (d < trees && !q.trees) {
        complete = false;
        this.left += 1;
        if (budget > 0) {
          if (!q.data) this.#read(q);
          this.#trees(q);
          budget -= 1;
        }
      }
      if (d < things && !q.things) {
        complete = false;
        this.left += 1;
        if (budget > 0) {
          this.#things(q);
          budget -= 1;
        }
      }
      if (d > things * 1.3 && q.things) {
        this.#drop(q.things.list);
        q.things.node.traverse((o) => o.geometry?.dispose());
        q.things.node.removeFromParent();
        q.things = null;
      }
      if (d > trees * 1.2 && q.trees) {
        this.#drop(q.trees);
        q.trees = q.data = null;
      }
    }
    if (this.last && this.last.distanceTo(eye) < 3 && complete && this.whole) return true;
    (this.last ??= new Vector3()).copy(eye);
    this.whole = complete;
    if (this.ground.settled) this.#weeds(eye);
    else this.whole = complete = false;
    for (const [d, q] of list) {
      if (d > Math.max(this.mid ?? 0, mid) + 60) break;
      for (const all of [q.trees, q.things?.list]) for (const t of all ?? []) {
        const e = Math.hypot(t.x - eye.x, t.y - eye.y, t.z - eye.z);
        const level = t.pool === this.hard ? (e < near ? 'near' : e < mid * 0.7 || !t.box ? 'far' : 'box') : e < near ? 'near' : e < mid ? 'far' : 'card';
        if (level === t.level || t.i < 0) continue;
        t.level = level;
        t.pool.swap(t.i, `${t.name}_${level}`);
      }
    }
    this.mid = complete ? mid : Math.max(this.mid ?? 0, mid);                   // after a change to shorter distances all have to be looked through once
    return complete;
  }
}

const V = new Vector3(), T = new Color();
