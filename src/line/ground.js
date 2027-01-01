import { BufferAttribute, BufferGeometry, Color, DataTexture, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, NoColorSpace, RepeatWrapping, SRGBColorSpace, Texture, Vector3 } from 'three';
import { keep, stack } from './lean.js';
import { leavesOpenings } from './pits.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { drawShade, light } from './shade.js';
import { layers, mottle, pixels } from './textures.js';
import { GUST, wind } from './wind.js';

// Ground and water from public/world (tools/build_terrain.py), in squares that load round the camera. Three small pictures of each
// square say what covers it (tools/build_ground.py); asphalt, soil, grass and crops are drawn from public/world/soils.webp.

const SEA = -50;
const SHADE = 512, LEAST = 192;          // pixels: the picture of the shade of a square, and the smallest picture of its cover
export class Ground {
  constructor(base, manifest, bytes, soils) {
    this.base = base;
    this.manifest = manifest;
    this.covers = new Map();
    this.things = () => null;                                               // set by the viewer: houses and trees of a square
    this.bytes = bytes;
    this.group = new Group();
    this.group.name = 'ground';
    this.detail = mottle(256, 5);
    this.soils = soils;
    this.water = leavesOpenings(new MeshStandardMaterial({ color: 0x4a5f58, roughness: 0.12, metalness: 0, envMapIntensity: 1.1 }));
    const one = (...rgb) => Object.assign(new DataTexture(new Uint8Array([...rgb, 255]), 1, 1), { needsUpdate: true });
    this.plain = this.#earth([one(0, 0, 0), one(90, 90, 90), one(130, 128, 128), one(255, 255, 255)]);
    this.chunks = manifest.chunks.map((c) => this.#chunk(c));
    this.busy = 0;
  }

  static async load(base, detail) {
    const [manifest, bytes, far, list, sheets] = await Promise.all([
      fetch(`${base}ground.json`).then((r) => r.json()),
      fetch(`${base}ground.bin`).then((r) => r.arrayBuffer()),
      fetch(`${base}far.bin`).then((r) => r.arrayBuffer()),
      fetch(`${base}soils.json`).then((r) => r.json()),
      stack('world/soils', true).then((t) => t ?? pixels(`${base}soils.webp`)),
    ]);
    const soils = sheets.isTexture ? sheets : Object.assign(layers(sheets, list.size, list.across, list.sheets.length, SRGBColorSpace), { wrapS: RepeatWrapping, wrapT: RepeatWrapping });
    const ground = new Ground(base, manifest, bytes, soils);
    ground.detail = detail;
    ground.#far(new Int16Array(far));
    return ground;
  }

  /** Material of the ground of one square, from its three pictures of the cover. */
  #earth(cover) {
    const m = leavesOpenings(new MeshStandardMaterial({ roughness: 0.96 }));
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, wind, light, { coverD: { value: cover[3] }, spots: { value: this.detail }, soils: { value: this.soils }, coverA: { value: cover[0] }, coverB: { value: cover[1] }, coverC: { value: cover[2] } });
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vPlace;\nvarying vec2 vCover;\nvarying vec2 vScene;\nvarying vec4 vBank;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPlace = position.xz;\nvCover = uv;\nvScene = (modelMatrix * vec4(position, 1.0)).xz;\nvBank = vec4(normal, position.y);');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', /* glsl */ `#include <common>
          varying vec2 vPlace;
          varying vec2 vCover;
          varying vec2 vScene;
          varying vec4 vBank;
          uniform sampler2D spots, coverA, coverB, coverC, coverD;
          uniform vec4 shadeSpot;
          ${GUST}
          float earthHigh = 0.0, earthBump = 0.0;
          float hash1(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
          float noise1(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash1(i), hash1(i + vec2(1, 0)), f.x), mix(hash1(i + vec2(0, 1)), hash1(i + vec2(1, 1)), f.x), f.y); }
          /** What years do to asphalt: mended places, cracks, the paler track of the wheels. */
          vec3 worn(vec3 c, float edge, float near) {
            vec2 w = vPlace;
            vec2 cell = floor(w / 9.0), f = fract(w / 9.0);
            float r = hash1(cell);
            vec2 size = vec2(0.12 + 0.3 * hash1(cell + 7.0), 0.10 + 0.22 * hash1(cell + 13.0));
            vec2 q = abs(f - 0.5) - size;
            float in_ = max(q.x, q.y) * 9.0;
            if (r > 0.72) { c *= mix(1.0, r > 0.86 ? 0.80 : 1.13, step(in_, 0.0)); c *= 1.0 - 0.4 * near * (1.0 - smoothstep(0.02, 0.05, abs(in_))); }
            vec2 bend = vec2(noise1(w * 1.7), noise1(w * 1.7 + 9.0)) * 0.35 + vec2(noise1(w * 6.0), noise1(w * 6.0 + 4.0)) * 0.10;
            float n = abs(noise1((w + bend) * vec2(0.31, 0.19)) - 0.5);
            float crack = (1.0 - smoothstep(0.0008, 0.0035, n)) * smoothstep(0.58, 0.78, noise1(w * 0.07 + 5.0)) * step(0.35, noise1(w * 2.3));
            c *= 1.0 - 0.38 * crack * near;
            earthHigh -= 0.02 * crack * near;
            c *= 1.0 + 0.10 * smoothstep(0.35, 0.65, noise1(w * 0.23));
            return c;
          }
          uniform sampler2DArray soils;
          float earthRough = 0.96;
          vec2 pdx, pdy;
          vec3 soil(float layer, float side) {                               // two sizes laid over each other hide the repeat
            vec3 a = textureGrad(soils, vec3(vPlace / side, layer), pdx / side, pdy / side).rgb;
            float far = side * 5.0;
            vec3 b = textureGrad(soils, vec3(vPlace.yx / far, layer), pdx.yx / far, pdy.yx / far).rgb;
            float k = clamp(length(pdx + pdy) * 0.9, 0.18, 0.55);
            return mix(a, b, k);
          }`)
        .replace('#include <map_fragment>', /* glsl */ `{
          pdx = dFdx(vPlace);
          pdy = dFdy(vPlace);
          vec3 a = vec3(texture2D(coverA, vCover).g, texture2D(coverB, vCover).g, 0.0);
          vec4 c3 = texture2D(coverC, vCover), b = vec4(smoothstep(0.62, 0.8, c3.b), smoothstep(0.38, 0.2, c3.b), c3.g, 1.0);
          a.b = c3.r;
          float spot = texture2D(spots, vPlace / 3.2).r - 0.5, broad = texture2D(spots, vPlace.yx / 25.0).r - 0.5;
          float edge = (a.r - 0.502) * 3.21;
          float px = max(length(vec2(dFdx(edge), dFdy(edge))), 0.03);
          float road = clamp(edge / px + 0.5, 0.0, 1.0);
          float tone = clamp(0.55 + b.b * 0.9, 0.6, 1.5);
          vec3 c = vec3(0.0);
          float away = length(vViewPosition), near = 1.0 - smoothstep(35.0, 75.0, away);
          if (road < 1.0) {
            float hard = a.b + spot * 0.16 + broad * 0.12;
            float gravel = smoothstep(0.26, 0.42, hard), paved = smoothstep(0.62, 0.74, hard);
            float plants = smoothstep(0.34, 0.58, a.g + spot * 0.42);
            float rice = smoothstep(0.4, 0.6, b.r), crop = smoothstep(0.4, 0.6, b.g);
            if (gravel < 1.0) c = soil(3.0, 2.5);
            if (gravel > 0.0 && paved < 1.0) c = mix(c, soil(2.0, 1.6), gravel);
            if (paved > 0.0) {
              float bitumen = smoothstep(-0.16, -0.06, broad * 0.8 + (0.52 - b.b) * 0.7);
              vec3 yard = vec3(0.0);
              if (bitumen < 1.0) yard = soil(1.0, 4.0) * 0.84;
              if (bitumen > 0.0) yard = mix(yard, soil(0.0, 2.0) * 1.25, bitumen);
              float steep = smoothstep(0.945, 0.90, normalize(vBank.xyz).y);
              if (steep > 0.0) {                                             // a slope faced with concrete: joints, and the marks of rain running down
                vec2 down = normalize(vBank.xz + 1e-5);
                float h = vBank.w, wide = max(fwidth(h), 0.004), runs = 0.0;
                vec3 skin = mix(soil(1.0, 3.0), vec3(0.36, 0.345, 0.32), 0.45) * 1.02;
                for (float i = -3.0; i < 3.5; i++) { vec2 at = vPlace + down * i * 0.55; runs += noise1(at * 2.1) * 0.6 + noise1(at * 5.3 + 7.0) * 0.4; }
                runs = (runs / 7.0 - 0.5) * 2.0 + 0.5;
                skin *= 1.0 - 0.34 * smoothstep(0.52, 0.86, runs) - 0.16 * smoothstep(-0.05, 0.2, broad);
                float joint = abs(fract(h / 1.6 + 0.3) - 0.5) * 1.6;         // 0.8 = at the joint
                skin *= 1.0 - 0.45 * near * (1.0 - smoothstep(0.012 + wide * 0.5, 0.02 + wide * 1.5, 0.8 - joint)) * clamp(0.03 / wide, 0.0, 1.0);
                yard = mix(yard, skin, steep);
              }
              c = mix(c, yard, paved);
            }
            float blowing = 0.5;
            if (rice > 0.0 || plants > 0.3) blowing = gust(vScene);
            if (plants > 0.0) c = mix(c, (0.93 + 0.14 * blowing) * mix(soil(4.0, 2.0), soil(5.0, 3.2), smoothstep(-0.1, 0.1, broad)) * (1.0 + broad * 0.5), plants);
            if (rice > 0.0) { c = mix(c, soil(6.0, 2.5) * (0.82 + 0.36 * blowing), rice); earthRough = mix(earthRough, 0.55, rice); }
            if (crop > 0.0) c = mix(c, soil(7.0, 2.5) * (0.9 + broad), crop);
            c *= tone;
            c *= 1.0 - 0.25 * smoothstep(-0.12, 0.0, edge);                    // the kerb's shadow
          }
          if (road > 0.0) {
            vec3 lane = soil(0.0, 2.0) * (0.92 + 0.5 * broad) * mix(1.0, tone, 0.4);
            if (near > 0.01) lane = worn(lane, edge, near);
            float gutter = 1.0 - smoothstep(0.34, 0.34 + px, edge);
            lane = mix(lane, soil(1.0, 4.0) * 0.82, gutter);
            lane *= 1.0 - 0.3 * exp(-pow((edge - 0.36) / max(0.03, px), 2.0)) ;
            c = mix(c, lane, road);
          }
          vec2 dim = texture2D(coverD, vCover).rg;
          float beyond = smoothstep(shadeSpot.z - 14.0, shadeSpot.z + 4.0, distance(vScene, shadeSpot.xy));
          earthHigh += dot(c, vec3(0.35, 0.5, 0.15)) * 0.12;
          earthBump = 1.0 - smoothstep(6.0, 28.0, away);
          c *= mix(1.0, mix(0.40, 1.0, dim.r), beyond) * mix(0.5, 1.0, dim.g);
          diffuseColor.rgb = c;
        }`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `if (earthBump > 0.0) {
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx);
          float det = dot(sx, r1);
          normal = normalize(abs(det) * normal - sign(det) * earthBump * (dFdx(earthHigh) * r1 + dFdy(earthHigh) * r2));
        }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = earthRough;');
    };
    m.customProgramCacheKey = () => 'earth';
    return m;
  }

  #chunk(c) {
    const { chunk, pad, margin } = this.manifest;
    const node = Object.assign(new Group(), { renderOrder: 2 });            // after the openings in it (pits.js)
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
    keep(g, ['position', 'index']);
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

  /** @param {{steps: number[], full: number, picture: number}} detail steps: from there on the pictures of the cover are half and a quarter as wide;
   *   full: farther off the ground is drawn with few points; picture: squares closer than this wear their picture */
  tune(detail) { this.detail = detail; }

  /** Fineness of the pictures of a square: 0 = full, 1 = half, 2 = a quarter. */
  #fineness(c, eye, slack = 1) {
    const off = Math.max(Math.abs(c.centre.x - eye.x), Math.abs(c.centre.z - eye.z)) - this.manifest.chunk / 2;
    return this.detail.steps.filter((d) => off > d * slack).length;
  }

  #strip(c) {
    c.picture.cover.forEach((t) => t.dispose());
    c.picture.dispose();
    c.picture = null;
  }

  async #dress(c, step) {
    this.busy += 1;
    c.waiting = true;
    try {
      const file = Math.floor(c.c[0] / 4);
      if (!this.covers.has(file)) this.covers.set(file, fetch(`${this.base}cover/${file}.bin`).then((r) => { if (!r.ok) throw new Error(`cover ${file}: ${r.status}`); return r.arrayBuffer(); }));
      const all = await this.covers.get(file);
      const bitmaps = await Promise.all(c.p.map(([at, size]) => createImageBitmap(new Blob([new Uint8Array(all, at, size)], { type: 'image/webp' }), { colorSpaceConversion: 'none' })));
      if (step) for (const [i, whole] of bitmaps.entries()) {
        const n = Math.max(LEAST, whole.width >> step);
        if (n >= whole.width) continue;
        bitmaps[i] = await createImageBitmap(whole, { resizeWidth: n, resizeHeight: n, resizeQuality: 'high' });
        whole.close();
      }
      if (step < 2) c.sample ??= this.#sample(bitmaps[0], bitmaps[1]);
      const cover = bitmaps.map((bitmap) => {
        const t = Object.assign(new Texture(bitmap), { flipY: false, colorSpace: NoColorSpace, anisotropy: 8, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, needsUpdate: true });
        t.onUpdate = () => bitmap.close();
        return t;
      });
      cover.push(drawShade(c.c, this.manifest, this.things, SHADE >> step));
      cover.forEach((t) => this.send?.(t));
      if (c.picture) this.#strip(c);
      c.picture = this.#earth(cover);
      c.step = step;
      c.picture.cover = cover;
      c.mesh.material = [c.picture, this.water];
    } catch (error) {
      console.warn(error);
      this.covers.delete(Math.floor(c.c[0] / 4));
    }
    c.waiting = false;
    this.busy -= 1;
  }

  /** The cover in squares of one metre, for what grows on it. */
  #sample(road, plants) {
    const n = Math.round(this.manifest.chunk + 2 * this.manifest.margin);
    const x = Object.assign(document.createElement('canvas'), { width: n, height: n }).getContext('2d', { willReadFrequently: true });
    const [a, b] = [road, plants].map((bitmap) => { x.drawImage(bitmap, 0, 0, n, n); return x.getImageData(0, 0, n, n).data; });
    const data = new Uint8Array(n * n);
    for (let i = 0; i < data.length; i++) data[i] = a[i * 4] > 112 ? 0 : b[i * 4];
    return { n, data };
  }

  /** Share of plants at a place, 0 on roads, null where the picture is not there yet. */
  plants(x, z) {
    const { chunk, margin } = this.manifest, cx = Math.floor(x / chunk), cz = Math.floor(z / chunk);
    const s = this.byPlace?.get(`${cx},${cz}`)?.sample;
    if (!s) return null;
    const k = (Math.min(s.n - 1, Math.floor(z - cz * chunk + margin)) * s.n + Math.min(s.n - 1, Math.floor(x - cx * chunk + margin)));
    return s.data[k] / 255;
  }

  /** For the distance: the ground on a lattice of 40 m whose points all squares share, so that no cracks open between them. */
  #coarse(c) {
    const { chunk, margin } = this.manifest, S = 40;
    if (!this.lattice) {
      this.lattice = new Map();
      for (const q of this.chunks) {
        const p = q.mesh.geometry.attributes.position.array, ox = q.c[0] * chunk, oz = q.c[1] * chunk;
        for (let i = 0; i < p.length; i += 3) {
          const x = p[i] + ox, z = p[i + 2] + oz, a = Math.round(x / S), b = Math.round(z / S), d = (x - a * S) ** 2 + (z - b * S) ** 2, k = a * 100003 + b, e = this.lattice.get(k);
          if (!e || d < e[0]) this.lattice.set(k, [d, x, p[i + 1], z]);
        }
      }
    }
    const { geometry } = c.mesh, p = geometry.attributes.position.array, index = geometry.index.array, ox = c.c[0] * chunk, oz = c.c[1] * chunk;
    const position = [], uv = [], number = new Map(), out = [], groups = [];
    const key = (i) => Math.round((p[i * 3] + ox) / S) * 100003 + Math.round((p[i * 3 + 2] + oz) / S);
    for (const g of geometry.groups) {
      const from = out.length, seen = new Set();
      for (let i = g.start; i < g.start + g.count; i += 3) {
        const k = [key(index[i]), key(index[i + 1]), key(index[i + 2])];
        if (k[0] === k[1] || k[1] === k[2] || k[0] === k[2]) continue;
        const name = [...k].sort((x, y) => x - y).join();
        if (seen.has(name)) continue;
        seen.add(name);
        for (const q of k) {
          if (!number.has(q)) {
            const [, x, y, z] = this.lattice.get(q);
            number.set(q, position.length / 3);
            position.push(x - ox, y, z - oz);
            uv.push((x - ox + margin) / (chunk + 2 * margin), (z - oz + margin) / (chunk + 2 * margin));
          }
          out.push(number.get(q));
        }
      }
      if (out.length > from) groups.push([from, out.length - from, g.materialIndex]);
    }
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
    g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
    g.setIndex(out);
    g.computeVertexNormals();
    keep(g, ['position', 'normal', 'uv', 'index']);
    groups.forEach((q) => g.addGroup(...q));
    const mesh = new Mesh(g, c.mesh.material);
    mesh.receiveShadow = false;
    c.node.add(mesh);
    return mesh;
  }

  /** Squares that wear no picture because they are far away, five by five in one mesh. @returns {Set<object>} those that are drawn this way */
  #join(eye) {
    if (!this.blocks) {
      this.blocks = new Map();
      for (const c of this.chunks) {
        const k = `${Math.floor(c.c[0] / 5)},${Math.floor(c.c[1] / 5)}`;
        (this.blocks.get(k) ?? this.blocks.set(k, { list: [], mesh: null }).get(k)).list.push(c);
      }
    }
    const out = new Set(), { picture: PICTURE } = this.detail;
    for (const b of this.blocks.values()) {
      const far = b.list.every((c) => !c.picture && Math.hypot(c.centre.x - eye.x, c.centre.z - eye.z) > PICTURE);
      if (far && !b.mesh) {
        const { chunk } = this.manifest, [o] = b.list, parts = [[], []];
        for (const c of b.list) {
          c.coarse ??= this.#coarse(c);
          for (const g of c.coarse.geometry.groups) {
            const own = c.coarse.geometry.clone();
            own.setIndex(Array.from(c.coarse.geometry.index.array.slice(g.start, g.start + g.count)));
            own.clearGroups();
            parts[g.materialIndex].push(own.translate((c.c[0] - o.c[0]) * chunk, 0, (c.c[1] - o.c[1]) * chunk));
          }
        }
        b.mesh = Object.assign(new Group(), { renderOrder: 2 });
        b.mesh.position.set(o.c[0] * chunk, 0, o.c[1] * chunk);
        parts.forEach((list, i) => { if (list.length) b.mesh.add(new Mesh(mergeGeometries(list), i ? this.water : this.plain)); });
        this.group.add(b.mesh);
        b.mesh.updateMatrixWorld(true);
      }
      if (b.mesh) b.mesh.visible = far;
      if (far) b.list.forEach((c) => out.add(c));
    }
    return out;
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
    this.left = this.busy;
    const { full: FULL, picture: PICTURE } = this.detail;
    const list = this.chunks.map((c) => [Math.hypot(c.centre.x - eye.x, c.centre.z - eye.z), c]).sort((a, b) => a[0] - b[0]);
    const joined = this.#join(eye);
    for (const [d, c] of list) {
      const far = d > FULL;
      c.node.visible = !joined.has(c);
      if (joined.has(c)) continue;
      if (far) c.coarse ??= this.#coarse(c);
      c.mesh.visible = !far;
      if (c.coarse) { c.coarse.visible = far; c.coarse.material = c.mesh.material; }
      if (c.waiting) continue;
      if (d < PICTURE) {
        const step = this.#fineness(c, eye);
        if (!c.picture || step < c.step || this.#fineness(c, eye, 1.4) > c.step) {
          if (!c.picture || step < c.step) { complete = false; this.left += 1; }
          if (this.busy < 4) this.#dress(c, step);
        }
      } else if (d > PICTURE * 1.35 && c.picture) {
        c.mesh.material = [this.plain, this.water];
        this.#strip(c);
        c.sample = null;
      }
    }
    this.settled = !list.some(([d, c]) => d < 420 && !c.sample);
    return complete;
  }
}
