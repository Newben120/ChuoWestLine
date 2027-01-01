// Runs in a browser (tools/light_trains.mjs): turns the full models of the vehicles into light ones for the other trains of the line.
import { Color, MeshBasicMaterial, OrthographicCamera, Scene, SRGBColorSpace, Texture, Vector2, Vector3, WebGLRenderer, WebGLRenderTarget } from 'three';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { Car } from '../../vendor/k20/vehicle/index.js';
import { loadCarModel } from '../../vendor/k20/vehicle/glb.js';
import k20 from '../../vendor/k20/data/formation.json';

const REACH = 12;                       // metres that 1.0 stands for in the positions
const ATLAS = 2048;
const FAR = [1024, 128];
const END = [1.6 * 2 / 0.7272, 256];              // metres across the picture of an end, and its columns
// FAR: picture of one side of a car seen from afar

const SETS = {
  k20: {
    cars: k20.cars.map((def) => ({ id: def.id, url: `/k20/${def.id}.glb`, def, length: 20, bogies: [6.9, -6.9] })),
    skip: /^(decal_mark_atspt|crew_door_._glass)$/,
    sign: /^display_(side_[LR]|front_(front|rear))$/,
    lamps: [[/^headlight/, 1], [/^taillight/, 2], [/^side_lamp_[LR]/, 4]],
    rough: /^(bogie|uf_|axle|coupler|roof_air|interior)/,
    textured: (m) => /decal/.test(m.name),
  },
  a4: {
    // doors: middle, width and the way the leaf slides, from site/a/layout.js of 383-Tokai
    cars: [
      ['383-4_kuro_nagano', 22.215, 6.7425, -7.6575, [[-7.28, 0.755, 1]]],
      ['383-4_moha', 21.3, 7.2, -7.2, [[7.77, 0.96, 1], [-9.59, 0.755, 1]]],
      ['383-4_saha', 21.3, 7.2, -7.2, [[9.61, 0.755, -1]]],
      ['383-104_moha', 21.3, 7.2, -7.2, [[9.61, 0.755, -1]]],
      ['383-104_saha', 21.3, 7.2, -7.2, [[9.61, 0.755, -1], [-7.65, 0.755, -1]]],
      ['383-4_kumoha_nagoya', 21.45, 7.275, -7.125, [[9.685, 0.755, -1], [-7.52, 0.755, -1]]],
    ].map(([id, length, a, b, doors]) => ({ id, url: `/383/${id}_web.glb`, length, bogies: [a, b], doors })),
    turn: true,
    skip: /^(C\.pair_hi\.C\.(seat-pedestal|foot)|C\.outfit\.(tag|led)|C\.bulkhead)|local-weld-ring|weathered-fastener/,
    lamps: [[/head-(spill|recessed)|gate-(head|round)|upper-(filament|exit)/, 1], [/tail-/, 2]],
    rough: /^(rail_|C\.)|B\/383/,
    rail: /^rail_/,
    doors: /^A\/slider/,
    textured: (m) => Boolean(m.map) && /decal|stencil|roll-film|reservation/.test(m.name),
  },
};

const box = document.createElement('canvas');
const readable = new Map();

/** Pixels of a texture, made small: enough for the colour of a vertex. */
function pixels(texture) {
  if (!readable.has(texture)) {
    const n = 64;
    box.width = box.height = n;
    const c = box.getContext('2d', { willReadFrequently: true });
    c.clearRect(0, 0, n, n);
    c.drawImage(texture.image, 0, 0, n, n);
    readable.set(texture, { n, data: c.getImageData(0, 0, n, n).data });
  }
  return readable.get(texture);
}

const linear = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const display = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);

const means = new Map();
/** Mean of one channel of a picture (1 = green, 2 = blue), for surfaces whose gloss stands in a picture. */
function mean(map, channel) {
  if (!map?.image) return 1;
  const key = `${map.source.uuid}${channel}`;
  if (!means.has(key)) {
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }), x = c.getContext('2d');
    x.drawImage(map.image, 0, 0, 64, 64);
    const d = x.getImageData(0, 0, 64, 64).data;
    let s = 0;
    for (let i = channel; i < d.length; i += 4) s += d[i];
    means.set(key, s / 4096 / 255);
  }
  return means.get(key);
}

/** One mesh as plain arrays in the frame of the car. */
function read(mesh, material, opts, root, slide) {
  const g = mesh.geometry;
  const { position: p, normal: nn, uv, uv1, color } = g.attributes;
  const m = root.matrixWorld.clone().invert().multiply(mesh.matrixWorld);
  const turn = m.clone().setPosition(0, 0, 0);
  const flip = m.determinant() < 0;
  const P = new Float32Array(p.count * 3), N = new Float32Array(p.count * 3), C = new Float32Array(p.count * 4);
  const UV = material.map && uv ? new Float32Array(p.count * 2) : null;
  const v = new Vector3(), t = new Vector2();
  const px = material.map ? pixels(material.map) : null;
  const channel = material.map?.channel ? uv1 ?? uv : uv;
  material.map?.updateMatrix();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(m);
    if (opts.turn) v.set(-v.z, v.y, v.x);
    v.toArray(P, i * 3);
    if (nn) v.fromBufferAttribute(nn, i).applyMatrix4(turn).normalize(); else v.set(0, 1, 0);
    if (opts.turn) v.set(-v.z, v.y, v.x);
    v.toArray(N, i * 3);
    let [r, gg, b] = material.color ? [material.color.r, material.color.g, material.color.b] : [1, 1, 1];
    if (color && material.vertexColors) { r *= color.getX(i); gg *= color.getY(i); b *= color.getZ(i); }
    if (px && channel) {
      t.fromBufferAttribute(channel, i);
      t.applyMatrix3(material.map.matrix);
      if (UV) UV.set([t.x, material.map.flipY ? 1 - t.y : t.y], i * 2);
      const x = Math.floor((t.x - Math.floor(t.x)) * px.n) % px.n, y = Math.floor((t.y - Math.floor(t.y)) * px.n) % px.n;
      const k = (y * px.n + x) * 4;
      r *= linear(px.data[k] / 255);
      gg *= linear(px.data[k + 1] / 255);
      b *= linear(px.data[k + 2] / 255);
    }
    C.set([r, gg, b, material.transparent ? material.opacity : 1], i * 4);
  }
  const index = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: p.count }, (_, i) => i);
  if (flip) for (let i = 0; i < index.length; i += 3) [index[i], index[i + 1]] = [index[i + 1], index[i]];
  return { P, N, C, UV, index, metal: (material.metalness ?? 0) * mean(material.metalnessMap, 2), rough: (material.roughness ?? 0.8) * mean(material.roughnessMap, 1), slide, double: material.side === 2, count: p.count };
}

/** Joins vertices at the same place with nearly the same normal and colour, then takes triangles away. */
function thin(part, { error, share }) {
  const { P, N, C, index } = part;
  const seen = new Map(), map = new Uint32Array(part.count), keep = [];
  for (let i = 0; i < part.count; i++) {
    const key = `${Math.round(P[i * 3] * 4000)},${Math.round(P[i * 3 + 1] * 4000)},${Math.round(P[i * 3 + 2] * 4000)},${Math.round(N[i * 3] * 6)},${Math.round(N[i * 3 + 1] * 6)},${Math.round(N[i * 3 + 2] * 6)}`;
    let k = seen.get(key);
    if (k === undefined) { k = keep.length; seen.set(key, k); keep.push(i); }
    map[i] = k;
  }
  const take = (A, n) => { const B = new Float32Array(keep.length * n); keep.forEach((i, k) => B.set(A.subarray(i * n, i * n + n), k * n)); return B; };
  let P2 = take(P, 3), N2 = take(N, 3), C2 = take(C, 4);
  let I = index.map((i) => map[i]);
  const attributes = new Float32Array(keep.length * 6);
  for (let i = 0; i < keep.length; i++) attributes.set([N2[i * 3], N2[i * 3 + 1], N2[i * 3 + 2], C2[i * 4], C2[i * 4 + 1], C2[i * 4 + 2]], i * 6);
  if (I.length > 36) {
    [I] = MeshoptSimplifier.simplifyWithAttributes(I, P2, 3, attributes, 6, [0.03, 0.03, 0.03, 0.05, 0.05, 0.05], null, Math.max(12, Math.floor(I.length / 3 * share) * 3), error, ['ErrorAbsolute', 'Prune', 'Permissive']);
  }
  return { ...part, P: P2, N: N2, C: C2, UV: null, index: I, count: keep.length };
}

const clampByte = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
const short = (v) => Math.max(-32767, Math.min(32767, Math.round(v * 32767)));

/** Interleaved vertices, 20 bytes: position and slide of a door (Int16 x4), normal and tilt (Int8 x4), colour (Uint8 x4), metal, rough, lamp, side of the door (Uint8 x4). */
function pack(parts, textured) {
  const stride = textured ? 20 : 20;
  const total = parts.reduce((n, p) => n + p.count, 0);
  const buffer = new ArrayBuffer(total * stride);
  const d = new DataView(buffer);
  const index = [];
  let at = 0;
  for (const p of parts) {
    for (let i = 0; i < p.count; i++) {
      const o = (at + i) * stride;
      for (let k = 0; k < 3; k++) d.setInt16(o + k * 2, short(p.P[i * 3 + k] / REACH), true);
      d.setInt16(o + 6, short(p.slide ? p.slide(p.P[i * 3], p.P[i * 3 + 2]) : 0), true);
      for (let k = 0; k < 3; k++) d.setInt8(o + 8 + k, Math.max(-127, Math.min(127, Math.round(p.N[i * 3 + k] * 127))));
      d.setInt8(o + 11, p.rail ? 0 : 127);
      if (textured) {
        d.setUint16(o + 12, Math.max(0, Math.min(65535, Math.round(p.UV[i * 2] * 65535))), true);
        d.setUint16(o + 14, Math.max(0, Math.min(65535, Math.round(p.UV[i * 2 + 1] * 65535))), true);
      } else {
        for (let k = 0; k < 3; k++) d.setUint8(o + 12 + k, clampByte(display(p.C[i * 4 + k])));
        d.setUint8(o + 15, clampByte(p.C[i * 4 + 3]));
      }
      d.setUint8(o + 16, clampByte(p.metal));
      d.setUint8(o + 17, clampByte(p.rough));
      d.setUint8(o + 18, p.lamp ?? 0);
      d.setUint8(o + 19, 0);
    }
    for (const i of p.index) index.push(at + i);
    if (p.double) for (let i = 0; i < p.index.length; i += 3) index.push(at + p.index[i], at + p.index[i + 2], at + p.index[i + 1]);
    at += p.count;
  }
  if (!index.length) return null;
  const [remap, unique] = MeshoptEncoder.reorderMesh(Uint32Array.from(index), true, true);
  const I = Uint32Array.from(index, (i) => remap[i]);
  const bytes = new Uint8Array(unique * stride), from = new Uint8Array(buffer);
  for (let i = 0; i < total; i++) if (remap[i] !== 0xffffffff) bytes.set(from.subarray(i * stride, (i + 1) * stride), remap[i] * stride);
  return { count: unique, size: I.length, v: MeshoptEncoder.encodeVertexBuffer(bytes, unique, stride), i: MeshoptEncoder.encodeIndexBuffer(new Uint8Array(I.buffer), I.length, 4) };
}

class Atlas {
  constructor() {
    this.canvas = document.createElement('canvas');
    this.canvas.width = this.canvas.height = ATLAS;
    this.at = [2, 2];
    this.row = 0;
    this.map = new Map();
  }

  put(texture, tint, name) {
    const key = `${name}|${texture.image.width}x${texture.image.height}|${tint.getHexString()}`;
    if (!this.map.has(key)) {
      const { image } = texture;
      const f = Math.min(1, (/roll-film-side|reservation/.test(name) ? 320 : 640) / Math.max(image.width, image.height));
      const w = Math.max(4, Math.round(image.width * f)), h = Math.max(4, Math.round(image.height * f));
      if (this.at[0] + w + 4 > ATLAS) this.at = [2, this.at[1] + this.row + 4], this.row = 0;
      if (this.at[1] + h + 4 > ATLAS) throw new Error(`the atlas is full: ${[...this.map.keys()]}`);
      const c = this.canvas.getContext('2d');
      c.drawImage(image, ...this.at, w, h);
      if (tint.getHex() !== 0xffffff) {
        c.save();
        c.globalCompositeOperation = 'source-atop';
        c.beginPath();
        c.rect(...this.at, w, h);
        c.clip();
        c.globalCompositeOperation = 'multiply';
        c.fillStyle = `#${tint.getHexString()}`;
        c.fillRect(...this.at, w, h);
        c.globalCompositeOperation = 'destination-in';
        c.drawImage(image, ...this.at, w, h);
        c.restore();
      }
      this.map.set(key, [this.at[0] / ATLAS, this.at[1] / ATLAS, w / ATLAS, h / ATLAS]);
      this.at[0] += w + 4;
      this.row = Math.max(this.row, h);
    }
    return this.map.get(key);
  }
}

const base64 = (bytes) => {
  let s = '';
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(s);
};
const picture = async (canvas, type = 'image/webp', quality = 0.9) => base64(new Uint8Array(await (await new Promise((f) => canvas.toBlob(f, type, quality))).arrayBuffer()));

/** Flat colours of one car from both sides, above and its ends: skin of the model that stands far away. */
function portrait(renderer, root, opts, length) {
  const scene = new Scene();
  scene.add(root);
  root.position.set(0, 0, 0);
  root.rotation.set(0, opts.turn ? -Math.PI / 2 : 0, 0);
  root.updateMatrixWorld(true);
  const old = new Map(), flat = new Map();
  root.traverse((o) => {
    if (!o.isMesh) return;
    old.set(o, o.material);
    const m = o.material;
    if (!flat.has(m)) {
      const f = new MeshBasicMaterial({ color: m.color ?? 0xffffff, map: m.map ?? null, transparent: m.transparent, opacity: m.opacity, alphaTest: m.alphaTest, vertexColors: m.vertexColors, side: m.side, toneMapped: false });
      if ((m.metalness ?? 0) > 0.5) f.color.multiplyScalar(0.62).lerp(new Color(0.42, 0.44, 0.46), 0.35);   // metal shows the sky and the ground
      flat.set(m, f);
    }
    o.material = flat.get(m);
  });
  const [w, h] = FAR;
  const views = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, -1]];
  const sheets = views.map((d) => {
    const wide = d[2] ? END[0] : length;
    const cam = new OrthographicCamera(-wide / 2, wide / 2, d[1] ? 1.6 : 4.4, d[1] ? -1.6 : 0, 0.1, 40);
    cam.position.set(d[0] * 20, d[1] * 20, d[2] * 20);
    if (d[1]) cam.up.set(1, 0, 0);
    cam.lookAt(0, 0, 0);
    cam.updateProjectionMatrix();
    const target = new WebGLRenderTarget(w * 2, h * 2, { colorSpace: SRGBColorSpace, samples: 4 });
    renderer.setClearColor(0, 0);
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(scene, cam);
    const data = new Uint8Array(w * h * 16);
    renderer.readRenderTargetPixels(target, 0, 0, w * 2, h * 2, data);
    renderer.setRenderTarget(null);
    target.dispose();
    const c = document.createElement('canvas');
    c.width = w * 2;
    c.height = h * 2;
    const image = c.getContext('2d').createImageData(w * 2, h * 2);
    for (let y = 0; y < h * 2; y++) for (let x = 0; x < w * 2; x++) {
      const a = ((h * 2 - 1 - y) * w * 2 + x) * 4, b = (y * w * 2 + x) * 4, al = data[a + 3] / 255;
      for (let k = 0; k < 3; k++) image.data[b + k] = al ? Math.min(255, data[a + k] / al) : 60;
      image.data[b + 3] = data[a + 3];
    }
    c.getContext('2d').putImageData(image, 0, 0);
    return c;
  });
  for (const [o, m] of old) o.material = m;
  root.removeFromParent();
  root.rotation.set(0, 0, 0);
  root.updateMatrixWorld(true);
  return sheets;
}

window.bake = async (name, { error = 0.006, coarse = 0.018, share = 0.02 } = {}) => {
  await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
  const opts = SETS[name];
  const renderer = new WebGLRenderer({ antialias: true, alpha: true });
  const atlas = new Atlas();
  const out = { cars: [], blobs: [] };
  const far = document.createElement('canvas');
  far.width = FAR[0];
  far.height = FAR[1] * 4 * opts.cars.length;
  const put = (e) => {
    if (!e) return null;
    const at = out.blobs.reduce((n, b) => n + b.length, 0);
    out.blobs.push(e.v, e.i);
    return { count: e.count, size: e.size, v: [at, e.v.length], i: [at + e.v.length, e.i.length] };
  };
  const tell = [];
  for (const [n, def] of opts.cars.entries()) {
    const gltf = await loadCarModel(def.url, { carId: def.id });
    let root = gltf.scene;
    let doors = [];
    if (def.def) {
      const car = new Car(def.def, gltf.scene, { lampLights: false });
      car.setPantograph(1);
      ({ root, doors } = car);
    }
    root.updateMatrixWorld(true);
    portrait(renderer, root, opts, def.length).forEach((c, k) => {
      const ctx = far.getContext('2d');
      ctx.imageSmoothingQuality = 'high';
      if (k < 3) ctx.drawImage(c, 0, (n * 4 + k) * FAR[1], ...FAR); else ctx.drawImage(c, (k - 3) * END[1], (n * 4 + 3) * FAR[1], END[1], FAR[1]);
    });
    root.updateMatrixWorld(true);
    const solid = [], glass = [], decals = [], signs = [];
    let before = 0, after = 0;
    root.traverse((o) => {
      if (!o.isMesh || !o.visible) return;
      const path = [];
      for (let q = o; q && q !== root; q = q.parent) path.push(q.userData.name ?? q.name);
      const label = path.join('|');
      const own = path[0];
      if (path.some((q) => opts.skip.test(q))) return;
      const m = o.material;
      if (opts.sign && path.some((q) => opts.sign.test(q))) {
        const { P, N, index } = read(o, m, opts, root);
        const { uv } = o.geometry.attributes;
        signs.push({ name: path.find((q) => opts.sign.test(q)), p: [...P].map((v) => +v.toFixed(4)), n: [...N].map((v) => +v.toFixed(3)), uv: [...uv.array].map((v) => +v.toFixed(4)), i: [...index] });
        return;
      }
      const leaf = doors.find((d) => path.includes(d.name));
      let slide = leaf ? () => leaf.direction * 0.62 : null;
      if (opts.doors?.test(own)) slide = 'later';
      const part = read(o, m, opts, root, slide);
      part.rail = Boolean(opts.rail && path.some((q) => opts.rail.test(q))) || (!opts.rail);
      part.lamp = opts.lamps.find(([r]) => path.some((q) => r.test(q)) || r.test(m.name))?.[1] ?? (/interior|^C\./.test(m.name) ? 3 : 0);
      before += part.index.length / 3;
      if (opts.textured(m) && part.UV) {
        const [x, y, w, h] = atlas.put(m.map, new Color(m.color.r, m.color.g, m.color.b), m.name.startsWith('mat_') ? `${def.id}${m.name}` : /screen|stencil/.test(m.name) ? m.name : `${/pane|reserv/.test(m.name) ? '' : def.id}${m.name}`);
        for (let i = 0; i < part.count; i++) {
          part.UV[i * 2] = x + Math.max(0, Math.min(1, part.UV[i * 2])) * w;
          part.UV[i * 2 + 1] = y + Math.max(0, Math.min(1, part.UV[i * 2 + 1])) * h;
        }
        if (slide === 'later') part.slide = null, part.leaf = true;
        decals.push(part);
        after += part.index.length / 3;
        return;
      }
      const rough = path.some((q) => opts.rough.test(q)) || opts.rough.test(m.name);
      const t = thin(part, { error: rough ? coarse : error, share });
      if (!t.index.length) return;
      after += t.index.length / 3;
      (m.transparent && m.opacity < 0.97 ? glass : solid).push(t);
    });
    for (const p of [...solid, ...glass, ...decals]) if (p.slide === 'later' || p.leaf) p.slide = (x, z) => {
      const leaf = def.doors.find(([at, w]) => Math.abs(z - at) < w / 2 + 0.06);
      return leaf ? leaf[2] * (leaf[1] + 0.03) : 0;
    };
    tell.push([def.id, Math.round(before), Math.round(after), solid.length, glass.length, decals.length, signs.length]);
    out.cars.push({ id: def.id, length: def.length, bogies: def.bogies, solid: put(pack(solid)), glass: put(pack(glass)), decals: put(pack(decals, true)), signs });
  }
  const bytes = new Uint8Array(out.blobs.reduce((n, b) => n + b.length, 0));
  let at = 0;
  for (const b of out.blobs) { bytes.set(b, at); at += b.length; }
  return {
    json: JSON.stringify({ reach: REACH, far: FAR, cars: out.cars }), bin: base64(bytes),
    atlas: await picture(atlas.canvas, 'image/webp', 0.92), far: await picture(far, 'image/webp', 0.9), tell,
  };
};
window.ready = true;
