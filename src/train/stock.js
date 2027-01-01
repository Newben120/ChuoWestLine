import {
  BufferAttribute, BufferGeometry, Color, DoubleSide, Group, InstancedMesh, Mesh, MeshDepthMaterial, MeshStandardMaterial, ShaderMaterial, SRGBColorSpace, TextureLoader, Vector2,
} from 'three';
import { MeshoptDecoder } from 'meshoptimizer';

// Light models of the vehicles for all trains but the nearest one; made by tools/light_trains.mjs.

const GLOW = { head: new Color(3.2, 2.62, 1.66), tail: new Color(1.5, 0.05, 0.03), side: new Color(1.15, 0.04, 0.017) };
const STRIDE = 20;
const FAR_ROOM = 90;

const VERTEX = `
attribute vec4 finish;
attribute float slide;
uniform vec2 uOpen;
uniform float uTilt;
varying vec4 vFinish;`;
const MOVE = `
#include <begin_vertex>
transformed.z += slide * (position.x > 0.0 ? uOpen.x : uOpen.y) / REACH;
{ float t = uTilt * finish.w; vec2 q = transformed.xy - vec2(0.0, 2.0 / REACH); transformed.xy = vec2(q.x * cos(t) - q.y * sin(t), q.x * sin(t) + q.y * cos(t)) + vec2(0.0, 2.0 / REACH); }`;

/** @param {object} own uniforms of one car */
function dress(material, own, reach) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, own);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n#define REACH ${reach.toFixed(1)}${VERTEX}`)
      .replace('#include <begin_vertex>', MOVE)
      .replace('#include <color_vertex>', '#include <color_vertex>\n#ifdef USE_COLOR_ALPHA\nvColor.rgb = pow(vColor.rgb, vec3(2.2));\n#endif\nvFinish = finish;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec4 vFinish;\nuniform vec3 uGlow[5];')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vFinish.y;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vFinish.x;')
      .replace('#include <emissivemap_fragment>', '{ int lamp = int(vFinish.z * 255.0 + 0.5); totalEmissiveRadiance += lamp == 3 ? uGlow[3] * diffuseColor.rgb : uGlow[lamp]; if (lamp == 1 || lamp == 2) diffuseColor.a = max(diffuseColor.a, min(1.0, uGlow[lamp].r)); }');
  };
  material.customProgramCacheKey = () => `light${material.name}`;
  return material;
}

/** Shape of a car seen from afar: [height, half width] of its side; the picture is laid on from the side. */
const SKIN = [[4.4, 0.55], [3.66, 0.8], [3.36, 1.05], [3.05, 1.38], [1.05, 1.42], [0.98, 1.24], [0.1, 1.22]];

function farCar(length, row, rows) {
  const P = [], N = [], U = [], I = [];
  const z = length / 2;
  const v = (sheet, y) => 1 - (row * 4 + sheet + Math.min(0.996, Math.max(0.004, y))) / rows;
  const strip = (pairs, normal) => {
    for (let i = 0; i < pairs.length - 1; i++) {
      const at = P.length / 3;
      for (const q of [...pairs[i], ...pairs[i + 1]]) { P.push(...q.slice(0, 3)); U.push(q[3], q[4]); N.push(...normal(i)); }
      I.push(at, at + 1, at + 2, at + 2, at + 1, at + 3);
    }
  };
  for (const k of [1, -1]) {
    // seen from +x the front (+z) is on the left of the picture, from -x on the right
    const line = SKIN.map(([y, w]) => {
      const a = [k * w, y, k * z, 0, v(k > 0 ? 0 : 1, 1 - y / 4.4)], b = [k * w, y, -k * z, 1, v(k > 0 ? 0 : 1, 1 - y / 4.4)];
      return [b, a];
    });
    strip(line, (i) => { const [y0, w0] = SKIN[i], [y1, w1] = SKIN[i + 1]; const l = Math.hypot(y0 - y1, w1 - w0); return [k * (y0 - y1) / l, (w1 - w0) / l, 0]; });
  }
  const top = (x) => [0, v(2, 0.5 + (x / 3.2))];
  strip([[1.3, 3.05], [0.95, 3.42], [-0.95, 3.42], [-1.3, 3.05]].map(([x, y]) => [[x, y, z, 1, top(-x)[1]], [x, y, -z, 0, top(-x)[1]]]), (i) => (i === 1 ? [0, 1, 0] : [i ? -0.7 : 0.7, 0.7, 0]));
  // both ends, from the last sheet: the front in its first 256 columns, the rear in the next
  for (const k of [1, -1]) {
    const w = 1.45, u0 = k > 0 ? 0 : 0.25, y0 = v(3, 1), y1 = v(3, 1 - 3.7 / 4.4);
    const x = (q) => u0 + 0.125 + (q / 4.4) * 0.25;
    strip([[[k * w, 0, k * z, x(w), y0], [-k * w, 0, k * z, x(-w), y0]], [[k * w, 3.7, k * z, x(w), y1], [-k * w, 3.7, k * z, x(-w), y1]]], () => [0, 0, k]);
  }
  for (let i = 0; i < I.length; i += 3) {
    const [a, b, c] = [I[i], I[i + 1], I[i + 2]].map((j) => P.slice(j * 3, j * 3 + 3));
    const e = b.map((q, j) => q - a[j]), f = c.map((q, j) => q - a[j]);
    const n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]];
    if (n.reduce((t, q, j) => t + q * N[I[i] * 3 + j], 0) < 0) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]];
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3));
  g.setAttribute('normal', new BufferAttribute(new Float32Array(N), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(U), 2));
  g.setIndex(I);
  return g;
}

/** All light models of one kind of vehicle. */
export class Stock {
  static async load(base, id) {
    const load = new TextureLoader();
    const [json, bin, atlas, far] = await Promise.all([
      fetch(`${base}${id}.json`).then((r) => r.json()), fetch(`${base}${id}.bin`).then((r) => r.arrayBuffer()),
      load.loadAsync(`${base}${id}.webp`), load.loadAsync(`${base}${id}_far.webp`), MeshoptDecoder.ready,
    ]);
    return new Stock(id, json, new Uint8Array(bin), atlas, far);
  }

  constructor(id, json, bytes, atlas, far) {
    Object.assign(this, { id, cars: json.cars, reach: json.reach, bytes });
    atlas.colorSpace = far.colorSpace = SRGBColorSpace;
    atlas.anisotropy = far.anisotropy = 4;
    atlas.flipY = false;
    this.materials = {
      solid: new MeshStandardMaterial({ name: 'solid', vertexColors: true }),
      glass: new MeshStandardMaterial({ name: 'glass', vertexColors: true, transparent: true, depthWrite: false }),
      decals: new MeshStandardMaterial({ name: 'decals', map: atlas, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }),
    };
    this.shapes = new Map();
    const skin = new MeshStandardMaterial({ map: far, alphaTest: 0.4, roughness: 0.55, metalness: 0.15, side: DoubleSide, shadowSide: DoubleSide });
    this.far = new Group();
    this.far.name = `far_${id}`;
    this.cars.forEach((c, i) => {
      const m = new InstancedMesh(farCar(c.length, i, this.cars.length * 4), skin, FAR_ROOM);
      m.count = 0;
      m.frustumCulled = false;
      m.castShadow = m.receiveShadow = true;
      this.far.add(m);
    });
  }

  #shape(car, kind) {
    const key = `${car}${kind}`;
    if (!this.shapes.has(key)) {
      const e = this.cars[car][kind];
      let g = null;
      if (e) {
        const raw = new Uint8Array(e.count * STRIDE), index = new Uint8Array(e.size * 4);
        MeshoptDecoder.decodeVertexBuffer(raw, e.count, STRIDE, this.bytes.subarray(e.v[0], e.v[0] + e.v[1]));
        MeshoptDecoder.decodeIndexBuffer(index, e.size, 4, this.bytes.subarray(e.i[0], e.i[0] + e.i[1]));
        const s = new Int16Array(raw.buffer), b = new Int8Array(raw.buffer), u = new Uint16Array(raw.buffer);
        const n = e.count;
        const position = new Int16Array(n * 4), slide = new Float32Array(n), normal = new Int8Array(n * 4), finish = new Uint8Array(n * 4);
        const extra = kind === 'decals' ? new Uint16Array(n * 2) : new Uint8Array(n * 4);
        for (let i = 0; i < n; i++) {
          const o = i * STRIDE;
          position.set(s.subarray(o / 2, o / 2 + 3), i * 4);
          slide[i] = s[o / 2 + 3] / 32767;
          normal.set(b.subarray(o + 8, o + 11), i * 4);
          if (kind === 'decals') extra.set(u.subarray(o / 2 + 6, o / 2 + 8), i * 2); else extra.set(raw.subarray(o + 12, o + 16), i * 4);
          finish.set([raw[o + 16], raw[o + 17], raw[o + 18], b[o + 11] ? 255 : 0], i * 4);
        }
        g = new BufferGeometry();
        g.setAttribute('position', new BufferAttribute(position, 4, true));
        g.setAttribute('normal', new BufferAttribute(normal, 4, true));
        g.setAttribute('slide', new BufferAttribute(slide, 1));
        g.setAttribute('finish', new BufferAttribute(finish, 4, true));
        if (kind === 'decals') g.setAttribute('uv', new BufferAttribute(extra, 2, true)); else g.setAttribute('color', new BufferAttribute(extra, 4, true));
        g.setIndex(new BufferAttribute(new Uint32Array(index.buffer), 1));
        g.computeBoundingSphere();
      }
      this.shapes.set(key, g);
    }
    return this.shapes.get(key);
  }

  /** @param {number} car place in the formation */
  make(car) {
    return new LightCar(this, car, (kind) => this.#shape(car, kind));
  }

  /** Forget the far trains of the last frame. */
  clear() {
    for (const m of this.far.children) m.count = 0;
  }

  putFar(car, matrix) {
    const m = this.far.children[car];
    if (m.count < FAR_ROOM) m.setMatrixAt(m.count++, matrix);
    m.instanceMatrix.needsUpdate = true;
  }
}

const UNSEEN = new ShaderMaterial({ vertexShader: 'void main() { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); }', fragmentShader: 'void main() { discard; }', colorWrite: false, depthWrite: false });
const SHADE = new MeshDepthMaterial({ side: DoubleSide });

/** One car of a train that passes by. */
export class LightCar {
  constructor(stock, index, shape) {
    this.stock = stock;
    this.index = index;
    this.root = new Group();
    this.uniforms = { uOpen: { value: new Vector2() }, uTilt: { value: 0 }, uGlow: { value: Array.from({ length: 5 }, () => new Color(0, 0, 0)) } };
    this.uniforms.uGlow.value[3].setScalar(0.05);
    for (const kind of ['solid', 'glass', 'decals']) {
      const g = shape(kind);
      if (!g) continue;
      const m = new Mesh(g, dress(stock.materials[kind].clone(), this.uniforms, stock.reach));
      m.scale.setScalar(stock.reach);
      m.castShadow = kind === 'solid';
      m.receiveShadow = true;
      if (kind !== 'solid') m.renderOrder = kind === 'glass' ? 1 : 2;
      this[kind] = m;
      this.root.add(m);
    }
    this.signs = stock.cars[index].signs.map((s) => {
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(new Float32Array(s.p), 3));
      g.setAttribute('normal', new BufferAttribute(new Float32Array(s.n), 3));
      g.setAttribute('uv', new BufferAttribute(new Float32Array(s.uv), 2));
      g.setIndex(s.i);
      const m = new Mesh(g);
      m.name = s.name;
      this.root.add(m);
      return m;
    });
  }

  /** The shape of this car as a thrower of shadows only: nothing of it is seen. */
  shade() {
    const m = new Mesh(this.solid.geometry, UNSEEN);
    m.customDepthMaterial = SHADE;
    m.scale.copy(this.solid.scale);
    m.castShadow = true;
    return m;
  }

  /** @param {import('../../vendor/k20/vehicle/index.js').DisplaySet} displays @param {string} side kind of its side display */
  show(displays, side) {
    for (const m of this.signs) displays.attach(m, m.name.startsWith('display_side') ? side : 'front');
  }

  open(left, right) {
    this.uniforms.uOpen.value.set(left, right);
    this.uniforms.uGlow.value[4].copy(GLOW.side).multiplyScalar(left > 0 || right > 0 ? 1 : 0);
  }

  lamps(head, tail) {
    this.uniforms.uGlow.value[1].copy(GLOW.head).multiplyScalar(head ? 1 : 0);
    this.uniforms.uGlow.value[2].copy(GLOW.tail).multiplyScalar(tail ? 1 : 0);
  }

  tilt(angle) {
    this.uniforms.uTilt.value = angle;
  }

  dispose() {
    this.root.removeFromParent();
    for (const m of [this.solid, this.glass, this.decals]) m?.material.dispose();
    for (const m of this.signs) m.geometry.dispose();
  }
}
