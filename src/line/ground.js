import { BufferAttribute, BufferGeometry, Color, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, SRGBColorSpace, Texture, Vector3 } from 'three';
import { mottle } from './textures.js';

// Ground and water from public/world (tools/build_terrain.py), in squares that load round the camera.

const PICTURE = 1700;                    // squares closer than this wear their picture
const SEA = -50;
export class Ground {
  constructor(base, manifest, bytes) {
    this.base = base;
    this.manifest = manifest;
    this.bytes = bytes;
    this.group = new Group();
    this.group.name = 'ground';
    this.detail = mottle(256, 5);
    this.water = new MeshStandardMaterial({ color: 0x4a5f58, roughness: 0.12, metalness: 0, envMapIntensity: 1.1 });
    this.plain = this.#earth(null);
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
    return { ...c, node, mesh, centre: new Vector3((c.c[0] + 0.5) * chunk, 0, (c.c[1] + 0.5) * chunk), picture: null };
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
  update(eye) {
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
    }
    return complete;
  }
}
