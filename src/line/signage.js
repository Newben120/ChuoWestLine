import {
  AddEquation, BufferAttribute, BufferGeometry, CustomBlending, DoubleSide, Group, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh,
  MeshStandardMaterial, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, SRGBColorSpace, TextureLoader, Vector2, Vector3,
} from 'three';
import { Parts } from './parts.js';
import { Pool } from './yards.js';

// Signals, repeaters, stopping marks, signs and beacons of data/signals.json (tools/build_signals.py, blender/parts/signals.py):
// all bodies in one draw call, all lettering in another, all lamps in a third. What the lamps show comes from src/train/signals.js.

const FAR = { signal: 1100, sign: 230, small: 90 }, NEAR = { signal: 100, sign: 42, small: 26 };
const COLOURS = { G: [0.03, 0.88, 0.40], Y: [1, 0.46, 0.02], R: [1, 0.018, 0.012], W: [1, 0.93, 0.78], F: [1, 0.02, 0.015], A: [1, 0.02, 0.015] };
const LAMPS = { 2: { Y: [0], R: [1] }, 3: { G: [0], Y: [1], R: [2] }, 4: { Y: [3], G: [1], R: [2] }, 5: { Y: [3], G: [4], R: [2] } };
const PATTERN = { G: 'V', Y: 'D', R: 'H' };
const CELL = 800;
const M = new Matrix4(), T = new Matrix4(), X = new Vector3(), Y = new Vector3(0, 1, 0), Z = new Vector3(), P = new Vector3();
const RAD = Math.PI / 180;

export class Signage {
  /** @param {string} base @param {object} data data/signals.json @param {Line} line @param {Signals} signals */
  static async load(base, data, line, signals, coarse) {
    const [parts, map] = await Promise.all([Parts.load(`${base}parts/`, ['signals']), new TextureLoader().loadAsync(`${base}${data.made.atlas.image}`)]);
    return new Signage(parts, map, data.made, line, signals, coarse);
  }

  constructor(parts, map, made, line, signals, coarse) {
    Object.assign(this, { made, line, signals });
    this.scale = coarse ? 0.7 : 1;
    this.group = new Group();
    this.group.name = 'signage';
    const wear = new MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0.05 });
    const all = new Map();
    for (const name of Object.keys(made.parts)) for (const l of ['near', 'far']) all.set(`${name}_${l}`, parts.merged(`${name}_${l}`));
    this.pool = new Pool(all, wear, 900);
    this.group.add(this.pool.mesh);
    this.items = [];
    this.lamps = [];
    this.cells = new Map();
    for (const q of [...made.signals, ...made.repeaters]) this.#place(q, 'signal');
    for (const q of made.signs) this.#place(q, q.k === '地上子' || q.k === '車両接触限界標' ? 'small' : 'sign');
    this.#letters(Object.assign(map, { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter }));
    this.#lights();
  }

  /** The frame of an entry: x to the left as the train sees it, z ahead. */
  #frame({ track, own, turn }) {
    const p = this.line.tracks.get(track).at(own), l = Math.hypot(p.tx, p.tz);
    Z.set((p.tx / l) * turn, 0, (p.tz / l) * turn);
    return new Matrix4().makeBasis(X.set(Z.z, 0, -Z.x), Y, Z).setPosition(p.x, p.y, p.z);
  }

  #place(q, size) {
    const frame = this.#frame(q);
    const spot = (x, y, z, yaw = 0, tilt = 0) => new Matrix4().multiplyMatrices(frame, M.makeTranslation(x, y, z)).multiply(T.makeRotationY(yaw * RAD)).multiply(T.makeRotationZ(tilt * RAD));
    const add = (part, m) => this.items.push({ part, size, matrix: m, x: m.elements[12], y: m.elements[13], z: m.elements[14], level: null, id: -1 });
    for (const [part, x, y, z, yaw, tilt] of q.pieces) add(part, spot(x, y, z, yaw, tilt));
    for (const head of q.heads ?? []) {
      const m = spot(...head.at);
      add(head.part, m);
      this.#lens(head.part, m, { signal: q.id, head: q.heads.indexOf(head) });
    }
    if (q.of) this.#lens('repeater_head', spot(...q.at), { of: q.of });
    for (const [picture, x, y, z, w, h, yaw, tilt] of q.boards) {
      const m = spot(x, y, z, yaw, tilt), e = m.elements, key = `${Math.floor(e[12] / CELL)},${Math.floor(e[14] / CELL)}`;
      const c = this.cells.get(key) ?? this.cells.set(key, { x: Math.floor(e[12] / CELL) * CELL + CELL / 2, z: Math.floor(e[14] / CELL) * CELL + CELL / 2, boards: [] }).get(key);
      const shift = yaw && Math.abs(yaw) === 90 && tilt !== undefined ? 0.3 : 0;                      // lettering of an arm lies along it, on both of its sides
      if (shift) for (const side of [-1, 1]) c.boards.push({ picture, w, h, m: m.clone().multiply(T.makeTranslation(0.32, 0, side * 0.018)).multiply(M.makeRotationY(side > 0 ? Math.PI : 0)) });
      else c.boards.push({ picture, w, h, m });
    }
  }

  #lens(part, m, of) {
    this.made.parts[part].lamps.forEach(([colour, x, y, z, r], index) => {
      const p = new Vector3(x, y, z).applyMatrix4(m);
      this.lamps.push({ ...of, index, colour, r, p, left: new Vector3().setFromMatrixColumn(m, 0), count: Number(part.at(-1)) || 0 });
    });
  }

  #letters(map) {
    const wear = new MeshStandardMaterial({ map, roughness: 0.42, alphaTest: 0.5, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 });
    const { pictures } = this.made.atlas;
    for (const c of this.cells.values()) {
      const n = c.boards.length, position = new Float32Array(n * 12), normal = new Float32Array(n * 12), uv = new Float32Array(n * 8), index = [];
      c.boards.forEach(({ picture, w, h, m }, i) => {
        const [u0, v0, u1, v1] = pictures[picture];
        Z.setFromMatrixColumn(m, 2).negate();
        [[1, -1, u0, v1], [-1, -1, u1, v1], [-1, 1, u1, v0], [1, 1, u0, v0]].forEach(([a, b, u, v], k) => {
          P.set((a * w) / 2, (b * h) / 2, 0).applyMatrix4(m);
          position.set([P.x - c.x, P.y, P.z - c.z], i * 12 + k * 3);
          normal.set(Z.toArray(), i * 12 + k * 3);
          uv.set([u, v], i * 8 + k * 2);
        });
        index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
      });
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(position, 3)).setAttribute('normal', new BufferAttribute(normal, 3)).setAttribute('uv', new BufferAttribute(uv, 2)).setIndex(index);
      c.mesh = new Mesh(g, wear);
      c.mesh.position.set(c.x, 0, c.z);
      c.mesh.receiveShadow = true;
      c.boards = null;
      this.group.add(c.mesh);
    }
  }

  #lights() {
    const n = this.lamps.length, g = new InstancedBufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)).setIndex([0, 1, 2, 0, 2, 3]);
    const at = new Float32Array(n * 4), left = new Float32Array(n * 3), colour = new Float32Array(n * 3);
    this.lamps.forEach((l, i) => {
      at.set([...l.p.toArray(), l.r], i * 4);
      left.set(l.left.toArray(), i * 3);
      colour.set(COLOURS[l.colour] ?? COLOURS.W, i * 3);
    });
    this.lit = new InstancedBufferAttribute(new Float32Array(n), 1);
    g.setAttribute('at', new InstancedBufferAttribute(at, 4)).setAttribute('left', new InstancedBufferAttribute(left, 3)).setAttribute('colour', new InstancedBufferAttribute(colour, 3)).setAttribute('lit', this.lit);
    g.instanceCount = n;
    this.light = new ShaderMaterial({
      uniforms: { size: { value: new Vector2(1, 1) } },
      side: DoubleSide, transparent: true, depthWrite: false, toneMapped: false, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */ `
        attribute vec4 at; attribute vec3 left, colour; attribute float lit;
        uniform vec2 size;
        varying vec2 vAt; varying vec3 vColour; varying float vPixels, vPower;
        void main() {
          vec4 mid = modelViewMatrix * vec4(at.xyz, 1.0);
          vec3 l = normalize(mat3(modelViewMatrix) * left), u = normalize(mat3(modelViewMatrix) * vec3(0.0, 1.0, 0.0)), face = normalize(cross(u, l));
          float away = length(mid.xyz), front = -dot(face, mid.xyz / away);                              // 1 = shines straight at us
          float px = at.w * projectionMatrix[1][1] * size.y * 0.5 / max(-mid.z, 0.1);
          float grow = max(1.0, 1.25 / px);                                                              // a far lamp keeps a pixel or two: they are bright
          vPixels = px * grow;
          vPower = lit * smoothstep(0.05, 0.5, front) * mix(1.0, 0.82, smoothstep(900.0, 2200.0, away)) * step(away, 2600.0);
          vAt = position.xy * 2.6;
          vColour = colour;
          vec3 p = mid.xyz + (l * vAt.x + u * vAt.y) * at.w * grow + face * 0.012 - mid.xyz * min(0.0015, 0.05 / away);
          gl_Position = vPower > 0.01 ? projectionMatrix * vec4(p, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vAt; varying vec3 vColour; varying float vPixels, vPower;
        void main() {
          float r = length(vAt), edge = 0.9 / vPixels;
          float disc = 1.0 - smoothstep(1.0 - edge, 1.0 + edge * 0.6, r);
          vec2 g = fract(vAt * 6.5) - 0.5;                                                               // the lamps are made of many small ones
          float dots = mix(1.0, 0.55 + 0.75 * (1.0 - smoothstep(0.18, 0.42, length(g))), smoothstep(26.0, 60.0, vPixels));
          vec3 core = mix(vColour, vec3(1.0), 0.10 * (1.0 - 0.8 * r)) * dots * (1.05 - 0.25 * r * r);
          float halo = pow(max(0.0, 1.0 - r / 2.6), 3.0) * 0.55 * (1.0 - disc);
          gl_FragColor = vec4((core * disc + vColour * halo) * vPower, disc * vPower);
          #include <colorspace_fragment>
        }`,
    });
    this.lights = Object.assign(new Mesh(g, this.light), { frustumCulled: false, renderOrder: 5 });
    this.group.add(this.lights);
    this.#show();
  }

  #show() {
    const by = new Map(this.signals.list.map((s) => [s.id, s]));
    this.lamps.forEach((l, i) => {
      let on = false;
      if (l.signal) { const s = by.get(l.signal); on = l.count > 0 && LAMPS[l.count][l.head === s.head ? s.aspect : 'R'].includes(l.index); }
      else if (l.of) on = l.colour === 'C' || l.colour === PATTERN[by.get(l.of).aspect];
      this.lit.setX(i, on ? 1 : 0);
    });
    this.lit.needsUpdate = true;
  }

  /** @param {Vector3} eye in the frame of the line @param {Renderer} renderer */
  update(eye, renderer) {
    renderer.getDrawingBufferSize(this.light.uniforms.size.value);
    if (this.signals.changed.size) {
      this.signals.changed.clear();
      this.#show();
    }
    if (this.last && this.last.distanceTo(eye) < 5) return;
    (this.last ??= new Vector3()).copy(eye);
    for (const o of this.items) {
      const d = Math.hypot(o.x - eye.x, o.z - eye.z, o.y - eye.y) / this.scale;
      const near = NEAR[o.size] * (o.level === 'near' ? 1.12 : 1), far = FAR[o.size] * (o.level ? 1.08 : 1);
      const level = d < near ? 'near' : d < far ? 'far' : null;
      if (level === o.level) continue;
      if (!level) { this.pool.drop(o.id); o.id = -1; } else if (o.id >= 0) this.pool.swap(o.id, `${o.part}_${level}`);
      else o.id = this.pool.add(`${o.part}_${level}`, o.matrix);
      o.level = o.id < 0 ? null : level;
    }
    for (const c of this.cells.values()) c.mesh.visible = Math.hypot(Math.max(0, Math.abs(c.x - eye.x) - CELL / 2), Math.max(0, Math.abs(c.z - eye.z) - CELL / 2)) < 260 * this.scale;
  }
}
