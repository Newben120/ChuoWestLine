import { BufferAttribute, BufferGeometry, Color, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, SRGBColorSpace, Texture, Vector3 } from 'three';
import { facades, mottle, random } from './textures.js';

// Ground, water and buildings from public/world (tools/build_terrain.py), in squares that load round the camera.

const PICTURE = 1700;                    // squares closer than this wear their picture
const HOUSES = 2300;
const SEA = -50;
const HOUSE = 0, ROBUST = 1, TOWER = 2, OPEN = 3, OVER = 4;     // OVER: stands above the tracks

const WALLS = {
  [HOUSE]: [0xe9e2d3, 0xd9cdb8, 0xf1eee6, 0xc9b79c, 0xb9b2a6, 0xdcd8cf, 0xa58d74, 0xe5d9c4, 0x9a9a98, 0xefe8da],
  [ROBUST]: [0xe7e2d8, 0xd4cfc4, 0xc7b9a6, 0xefece5, 0xb9a48f, 0xcfd3d4],
  [TOWER]: [0xe5dfd3, 0xd8d2c8],
  [OPEN]: [0x9aa0a2, 0x8a8f90],
  [OVER]: [0xc9ccca],
};
const ROOFS = {
  [HOUSE]: [0x3f4347, 0x4d5054, 0x5a4a42, 0x39404a, 0x6b4a3d, 0x474747, 0x5c6066, 0x7a7d7e],
  [ROBUST]: [0x9b9b97, 0x8a8c8b, 0xa9a69e, 0x7e8586],
  [TOWER]: [0x9b9b97],
  [OPEN]: [0xb4b8b9, 0x8f9698, 0x77848c],
  [OVER]: [0x9b9f9e],
};

export class Ground {
  constructor(base, manifest, bytes) {
    this.base = base;
    this.manifest = manifest;
    this.bytes = bytes;
    this.group = new Group();
    this.group.name = 'ground';
    this.detail = mottle(256, 5);
    this.facade = facades();
    this.water = new MeshStandardMaterial({ color: 0x4a5f58, roughness: 0.12, metalness: 0, envMapIntensity: 1.1 });
    this.plain = this.#earth(null);
    this.walls = this.#wallMaterial();
    this.roofs = new MeshStandardMaterial({ vertexColors: true, roughness: 0.82 });
    this.chunks = manifest.chunks.map((c) => this.#chunk(c));
    this.busy = 0;
  }

  static async load(base) {
    const [manifest, bytes, far] = await Promise.all([
      fetch(`${base}ground.json`).then((r) => r.json()),
      fetch(`${base}ground.bin`).then((r) => r.arrayBuffer()),
      fetch(`${base}far.bin`).then((r) => r.arrayBuffer()),
    ]);
    const ground = new Ground(base, manifest, bytes);
    ground.#far(new Int16Array(far));
    return ground;
  }

  /** Material of the ground: its picture, and spots of two sizes that keep it from looking blurred nearby. */
  #earth(map) {
    const m = new MeshStandardMaterial({ map, color: map ? 0xffffff : 0x8d9276, roughness: 0.97 });
    m.onBeforeCompile = (shader) => {
      shader.uniforms.spots = { value: this.detail };
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vPlace;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPlace = position.xz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vPlace;\nuniform sampler2D spots;')
        .replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
          float spot = texture2D(spots, vPlace / 3.1).r * 0.55 + texture2D(spots, vPlace.yx / 17.0).r * 0.45;
          diffuseColor.rgb *= 0.55 + 0.9 * spot;`);
    };
    m.customProgramCacheKey = () => 'earth';
    return m;
  }

  #wallMaterial() {
    const m = new MeshStandardMaterial({ map: this.facade, vertexColors: true, roughness: 0.85 });
    m.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute float kind;\nvarying float vKind;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvKind = kind;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vKind;')
        .replace('#include <map_fragment>', /* glsl */ `
          vec2 slope = vec2(0.25, 1.0);
          vec2 wall = vec2((clamp(fract(vMapUv.x), 0.01, 0.99) + floor(vKind + 0.5)) * 0.25, vMapUv.y);
          diffuseColor.rgb *= textureGrad(map, wall, dFdx(vMapUv) * slope, dFdy(vMapUv) * slope).rgb;`);
    };
    return m;
  }

  #chunk(c) {
    const { chunk, pad, margin } = this.manifest;
    const node = new Group();
    node.position.set(c.c[0] * chunk, 0, c.c[1] * chunk);
    const raw = new Uint16Array(this.bytes, c.v[0], c.v[1] * 3);
    const n = c.v[1];
    const position = new Float32Array(n * 3);
    const uv = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      const x = raw[i * 3] / 100 - pad, y = raw[i * 3 + 1] / 100 + SEA, z = raw[i * 3 + 2] / 100 - pad;
      position.set([x, y, z], i * 3);
      uv.set([(x + margin) / (chunk + 2 * margin), (z + margin) / (chunk + 2 * margin)], i * 2);
    }
    const index = n > 65535 ? new Uint32Array(this.bytes, c.i[0], c.i[1]) : new Uint16Array(this.bytes, c.i[0], c.i[1]);
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(position, 3));
    g.setAttribute('uv', new BufferAttribute(uv, 2));
    g.setIndex(new BufferAttribute(index, 1));
    g.computeVertexNormals();
    g.clearGroups();
    g.addGroup(0, c.i[2], 0);
    if (c.i[1] > c.i[2]) g.addGroup(c.i[2], c.i[1] - c.i[2], 1);
    const mesh = new Mesh(g, [this.plain, this.water]);
    mesh.receiveShadow = true;
    node.add(mesh);
    this.group.add(node);
    return { ...c, node, mesh, centre: new Vector3((c.c[0] + 0.5) * chunk, 0, (c.c[1] + 0.5) * chunk), houses: null, picture: null };
  }

  #houses(c) {
    const { pad } = this.manifest;
    const [at, size, count] = c.b;
    if (!count) return new Group();
    const view = new DataView(this.bytes, at, size);
    const wall = { position: [], normal: [], uv: [], color: [], kind: [], index: [] };
    const roof = { position: [], normal: [], color: [], index: [] };
    const tint = new Color();
    let o = 0;
    for (let k = 0; k < count; k++) {
      const n = view.getUint8(o), kind = view.getUint8(o + 1);
      const base = view.getUint16(o + 2, true) / 100 + SEA, tall = view.getUint16(o + 4, true) / 100;
      o += 6;
      const ring = [];
      for (let i = 0; i < n; i++, o += 4) ring.push([view.getUint16(o, true) / 100 - pad, view.getUint16(o + 2, true) / 100 - pad]);
      const rnd = random(Math.round((ring[0][0] + c.c[0] * 400) * 13 + (ring[0][1] + c.c[1] * 400) * 71));
      const pick = (list) => tint.setHex(list[Math.floor(rnd() * list.length)]).multiplyScalar(0.72 + rnd() * 0.18).toArray();
      const wallColor = pick(WALLS[kind]), roofColor = pick(ROOFS[kind]);
      const hip = kind === HOUSE ? hipped(ring) : null;
      const eaves = base + (hip ? tall - hip.rise : tall);
      const area = Math.abs(ring.reduce((s, p, i) => s + p[0] * ring[(i + 1) % n][1] - p[1] * ring[(i + 1) % n][0], 0)) / 2;
      const look = kind === HOUSE ? (area > 420 ? 3 : 0) : kind === OPEN ? 3 : area < 700 ? 1 : 2;
      const storeys = Math.max(1, Math.round((eaves - base) / 3));
      const bottom = kind === OPEN ? eaves - 0.5 : kind === OVER ? base : base - 1;
      ring.forEach((p, i) => {
        const q = ring[(i + 1) % n];
        const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        if (l < 0.05) return;
        const nx = -(q[1] - p[1]) / l, nz = (q[0] - p[0]) / l;            // rings run clockwise seen from above
        const bays = Math.max(1, Math.round(l / (look === 2 ? 5 : 4)));
        const b = wall.position.length / 3;
        for (const [r, u] of [[p, 0], [q, bays]]) for (const [y, v] of [[bottom, (bottom - base) / (eaves - base) * storeys], [eaves, storeys]]) {
          wall.position.push(r[0], y, r[1]);
          wall.normal.push(nx, 0, nz);
          wall.uv.push(l < 1.6 ? 0.02 : u, v);
          wall.color.push(...wallColor);
          wall.kind.push(look);
        }
        wall.index.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
      });
      const face = (points, normal) => {
        const b = roof.position.length / 3;
        for (const p of points) {
          roof.position.push(...p);
          roof.normal.push(...normal);
          roof.color.push(...roofColor);
        }
        for (let i = 1; i < points.length - 1; i++) roof.index.push(b, b + i, b + i + 1);
      };
      if (hip) hip.faces(eaves).forEach(([points, normal]) => face(points, normal));
      else {
        const b = roof.position.length / 3;
        for (const p of ring) {
          roof.position.push(p[0], eaves, p[1]);
          roof.normal.push(0, 1, 0);
          roof.color.push(...roofColor);
        }
        const flat = triangles(ring);
        for (const t of flat) roof.index.push(b + t[0], b + t[1], b + t[2]);
        if (kind === OVER) {
          const c0 = roof.position.length / 3;
          for (const p of ring) {
            roof.position.push(p[0], base, p[1]);
            roof.normal.push(0, -1, 0);
            roof.color.push(...roofColor);
          }
          for (const t of flat) roof.index.push(c0 + t[0], c0 + t[2], c0 + t[1]);
        }
      }
    }
    const make = (a, material) => {
      const g = new BufferGeometry();
      for (const [name, items] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3], ['kind', 1]]) if (a[name]) g.setAttribute(name, new BufferAttribute(new Float32Array(a[name]), items));
      g.setIndex(a.index);
      const mesh = new Mesh(g, material);
      mesh.castShadow = mesh.receiveShadow = true;
      return mesh;
    };
    return new Group().add(make(wall, this.walls), make(roof, this.roofs));
  }

  #far(heights) {
    const { step, n } = this.manifest.far;
    const half = step * (n - 1) / 2;
    const position = new Float32Array(n * n * 3);
    const color = new Float32Array(n * n * 3);
    const wood = new Color(0x3f5a34), town = new Color(0x8c8f84), c = new Color();
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const k = j * n + i;
      const y = heights[k] / 10;
      position.set([-half + i * step, y, -half + j * step], k * 3);
      const slope = Math.max(Math.abs(y - heights[Math.max(k - 1, 0)] / 10), Math.abs(y - heights[Math.max(k - n, 0)] / 10)) / step;
      c.copy(town).lerp(wood, Math.min(1, Math.max(0, (slope - 0.02) * 14, (y - 90) / 80)));
      color.set(c.toArray(), k * 3);
    }
    const index = new Uint32Array((n - 1) ** 2 * 6);
    let o = 0;
    for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) {
      const p = j * n + i;
      index.set([p, p + n, p + 1, p + 1, p + n, p + n + 1], o);
      o += 6;
    }
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(position, 3));
    g.setAttribute('color', new BufferAttribute(color, 3));
    g.setIndex(new BufferAttribute(index, 1));
    g.computeVertexNormals();
    const mesh = new Mesh(g, new MeshStandardMaterial({ vertexColors: true, roughness: 1 }));
    mesh.name = 'far';
    this.group.add(mesh);
  }

  async #dress(c) {
    this.busy += 1;
    c.picture = 'loading';
    try {
      this.pictures ??= fetch(`${this.base}pictures.bin`).then((r) => r.arrayBuffer());
      const bytes = new Uint8Array(await this.pictures, ...c.p);
      const bitmap = await createImageBitmap(new Blob([bytes], { type: 'image/webp' }));
      const t = Object.assign(new Texture(bitmap), { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, needsUpdate: true });
      t.onUpdate = () => bitmap.close();
      c.picture = this.#earth(t);
      c.mesh.material = [c.picture, this.water];
    } catch (error) {
      console.warn(error);
      c.picture = null;
      this.pictures = null;
    }
    this.busy -= 1;
  }

  /** Height of the ground at a place, null outside the squares. */
  height(x, z) {
    const { chunk } = this.manifest;
    this.byPlace ??= new Map(this.chunks.map((c) => [c.c.join(), c]));
    const cx = Math.floor(x / chunk), cz = Math.floor(z / chunk);
    const c = this.byPlace.get(`${cx},${cz}`);
    if (!c) return null;
    const p = c.mesh.geometry.attributes.position.array, index = c.mesh.geometry.index.array;
    const CELL = 10, n = Math.ceil(chunk / CELL);
    if (!c.cells) {                                                   // triangles by square of 10 m
      c.cells = Array.from({ length: n * n }, () => []);
      const at = (v) => Math.min(n - 1, Math.max(0, Math.floor(v / CELL)));
      for (let t = 0; t < index.length; t += 3) {
        const [a, b, d] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
        const i1 = at(Math.max(p[a], p[b], p[d])), j1 = at(Math.max(p[a + 2], p[b + 2], p[d + 2]));
        for (let i = at(Math.min(p[a], p[b], p[d])); i <= i1; i++) for (let j = at(Math.min(p[a + 2], p[b + 2], p[d + 2])); j <= j1; j++) c.cells[j * n + i].push(t);
      }
    }
    const u = x - cx * chunk, v = z - cz * chunk;
    let best = null;
    for (const t of c.cells[Math.min(n - 1, Math.floor(v / CELL)) * n + Math.min(n - 1, Math.floor(u / CELL))]) {
      const [a, b, d] = [index[t] * 3, index[t + 1] * 3, index[t + 2] * 3];
      const x1 = p[b] - p[a], z1 = p[b + 2] - p[a + 2], x2 = p[d] - p[a], z2 = p[d + 2] - p[a + 2], q = x1 * z2 - x2 * z1;
      if (Math.abs(q) < 1e-9) continue;
      const r = ((u - p[a]) * z2 - x2 * (v - p[a + 2])) / q, s = (x1 * (v - p[a + 2]) - (u - p[a]) * z1) / q;
      if (r < -1e-4 || s < -1e-4 || r + s > 1.0001) continue;
      const y = p[a + 1] + r * (p[b + 1] - p[a + 1]) + s * (p[d + 1] - p[a + 1]);
      if (best === null || y > best) best = y;
    }
    return best;
  }

  /** @param {Vector3} eye in the frame of the line @returns {boolean} everything near is there */
  update(eye, budget = 1) {
    let complete = this.busy === 0;
    const list = this.chunks.map((c) => [Math.hypot(c.centre.x - eye.x, c.centre.z - eye.z), c]).sort((a, b) => a[0] - b[0]);
    for (const [d, c] of list) {
      if (d < PICTURE && !c.picture) {
        complete = false;
        if (this.busy < 6) this.#dress(c);
      } else if (d > PICTURE * 1.35 && c.picture?.isMaterial) {
        c.mesh.material = [this.plain, this.water];
        c.picture.map.dispose();
        c.picture.dispose();
        c.picture = null;
      }
      if (d < HOUSES && !c.houses) {
        complete = false;
        if (budget > 0) {
          c.houses = this.#houses(c);
          c.node.add(c.houses);
          budget -= 1;
        }
      } else if (d > HOUSES * 1.3 && c.houses) {
        c.houses.traverse((o) => o.geometry?.dispose());
        c.houses.removeFromParent();
        c.houses = null;
      }
    }
    return complete;
  }
}

/** Roof of a house whose plan nearly fills a rectangle: ridge along the longer side, all four sides sloping or two of them. */
function hipped(ring) {
  let best = null;
  const n = ring.length;
  let area = 0;
  for (let i = 0; i < n; i++) {
    const p = ring[i], q = ring[(i + 1) % n];
    area += p[0] * q[1] - p[1] * q[0];
    const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (l < 1) continue;
    const u = [(q[0] - p[0]) / l, (q[1] - p[1]) / l];
    const a = ring.map((r) => r[0] * u[0] + r[1] * u[1]), b = ring.map((r) => -r[0] * u[1] + r[1] * u[0]);
    const box = [Math.min(...a), Math.max(...a), Math.min(...b), Math.max(...b)];
    const size = (box[1] - box[0]) * (box[3] - box[2]);
    if (!best || size < best.size) best = { size, u, box };
  }
  area = Math.abs(area) / 2;
  if (!best || area / best.size < 0.8 || area > 420) return null;
  let { u, box } = best;
  if (box[3] - box[2] > box[1] - box[0]) {
    u = [-u[1], u[0]];
    box = [box[2], box[3], -box[1], -box[0]];
  }
  const over = 0.45;
  const [a0, a1, b0, b1] = [box[0] - over, box[1] + over, box[2] - over, box[3] + over];
  const w = (b1 - b0) / 2;
  const rise = w * 0.45;
  const cut = Math.min(w, (a1 - a0) / 2);
  const inset = (Math.round(a0 * 10) & 1) ? cut : 0;                 // hipped or gabled
  const at = (a, b, y) => [a * u[0] - b * u[1], y, a * u[1] + b * u[0]];
  return {
    rise,
    faces: (y) => {
      const m = (b0 + b1) / 2, top = y + rise;
      const slope = (da, db) => {                                      // outward direction in the plan, 0.45 up
        const v = at(da, db, 0);
        const l = Math.hypot(1, 0.45);
        return [v[0] * 0.45 / l, 1 / l, v[2] * 0.45 / l];
      };
      const r0 = at(a0 + inset, m, top), r1 = at(a1 - inset, m, top);
      const c = [at(a0, b0, y), at(a1, b0, y), at(a1, b1, y), at(a0, b1, y)];
      const end = (da) => (inset ? slope(da, 0) : at(da, 0, 0));
      return [
        [[c[0], r0, r1, c[1]], slope(0, -1)], [[c[2], r1, r0, c[3]], slope(0, 1)],
        [[c[1], r1, c[2]], end(1)], [[c[3], r0, c[0]], end(-1)],
      ];
    },
  };
}

/** Ear clipping of a simple ring; triangles face up. */
function triangles(ring) {
  const left = ring.map((_, i) => i);
  const out = [];
  const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  let turn = 0;
  for (let i = 0; i < ring.length; i++) turn += ring[i][0] * ring[(i + 1) % ring.length][1] - ring[i][1] * ring[(i + 1) % ring.length][0];
  const sign = Math.sign(turn) || 1;
  let guard = 0;
  while (left.length > 3 && guard++ < 400) {
    let cut = false;
    for (let i = 0; i < left.length; i++) {
      const [p, q, r] = [left[(i + left.length - 1) % left.length], left[i], left[(i + 1) % left.length]];
      const [a, b, c] = [ring[p], ring[q], ring[r]];
      if (cross(a, b, c) * sign <= 0) continue;
      if (left.some((k) => k !== p && k !== q && k !== r && cross(a, b, ring[k]) * sign >= 0 && cross(b, c, ring[k]) * sign >= 0 && cross(c, a, ring[k]) * sign >= 0)) continue;
      out.push(sign < 0 ? [p, q, r] : [p, r, q]);
      left.splice(i, 1);
      cut = true;
      break;
    }
    if (!cut) break;
  }
  if (left.length >= 3) for (let i = 1; i < left.length - 1; i++) out.push(sign < 0 ? [left[0], left[i], left[i + 1]] : [left[0], left[i + 1], left[i]]);
  return out;
}
