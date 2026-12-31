import {
  BatchedMesh, BufferAttribute, BufferGeometry, CompressedArrayTexture, CompressedTexture, InterleavedBuffer, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping,
  RGBA_ASTC_4x4_Format, RGBA_ASTC_5x5_Format, RGBA_ASTC_6x6_Format, RGBA_ASTC_8x8_Format, Sphere, SRGBColorSpace, StaticDrawUsage, TextureLoader,
} from 'three';

// Keeps the memory small, above all on phones: Safari closes a page that takes too much.
// - Large pictures come in ASTC (tools/pack_astc.py), which stays compressed in the memory of the graphics chip.
// - What the chip has got is not kept in the memory of the page as well.

const FORMATS = { 4: RGBA_ASTC_4x4_Format, 5: RGBA_ASTC_5x5_Format, 6: RGBA_ASTC_6x6_Format, 8: RGBA_ASTC_8x8_Format };
let list = null, root = '';

const inflate = (r) => new Response(r.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();

async function levels(name) {
  const e = list[name];
  const all = new Uint8Array(await inflate(await fetch(`${root}astc/${name.replaceAll('/', '_')}.bin`)));
  let at = 0, [width, height] = e.size;
  return e.levels.map((n) => {
    const level = { data: all.subarray(at, at += n), width, height };
    width = Math.max(1, width >> 1);
    height = Math.max(1, height >> 1);
    return level;
  });
}

const EMPTY = new Uint8Array(0);
const forgetLevels = (t) => { t.mipmaps = t.mipmaps.map(({ width, height }) => ({ width, height, data: EMPTY })); };
/** The picture is not needed any more once the chip has it. */
export const forgetImage = (t) => {
  const { data } = t.source;
  if (!data) return;
  t.source.data = { width: data.width, height: data.height, depth: data.depth };
  if (data.close) data.close(); else if (data.getContext) data.width = data.height = 1;
};

const nameOf = (url) => { const n = String(url).replace(/^.*?((k20|trains|parts|sets|world)\/)/, '$1').replace(/\.webp$/, ''); return list?.[n] ? n : null; };

/** @param {import('three').WebGLRenderer} renderer @param {string} base @param {boolean} wanted use the pictures in ASTC if the chip can read them */
export async function lean(renderer, base, wanted) {
  root = base;
  const ready = wanted && renderer.extensions.has('WEBGL_compressed_texture_astc') && typeof DecompressionStream === 'function';
  if (ready) list = await fetch(`${base}astc/index.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const load = TextureLoader.prototype.load;
  TextureLoader.prototype.load = function (url, done, progress, failed) {
    const name = nameOf(url);
    if (!name || list[name].depth) {
      const t = load.call(this, url, done, progress, failed);
      t.onUpdate = forgetImage;
      return t;
    }
    const e = list[name];
    const t = new CompressedTexture([], ...e.size, FORMATS[e.block]);
    Object.assign(t, { magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, onUpdate: forgetLevels });
    levels(name).then((m) => { t.mipmaps = m; t.needsUpdate = true; done?.(t); }, (error) => { console.warn(name, error); failed?.(error); });
    return t;
  };
}

/** A stack of pictures in ASTC, or null if they have to come from the .webp. @param {string} name without ending */
export async function stack(name, srgb) {
  const e = list?.[name];
  if (!e?.depth) return null;
  const t = new CompressedArrayTexture(await levels(name), ...e.size, e.depth, FORMATS[e.block]);
  return Object.assign(t, { colorSpace: srgb ? SRGBColorSpace : NoColorSpace, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, anisotropy: 8, wrapS: RepeatWrapping, wrapT: RepeatWrapping, needsUpdate: true, onUpdate: forgetLevels });
}

/** Attributes with `kept` are read or written again later. */
const drop = function () { if (!this.kept && this.usage === StaticDrawUsage && !this.isInstancedBufferAttribute) this.array = new this.array.constructor(0); };

/** Shapes: once the chip has got their numbers, the page forgets them. */
export function forgetShapes() {
  BufferAttribute.prototype.onUploadCallback = drop;
  InterleavedBuffer.prototype.onUploadCallback = drop;
  const measure = BufferGeometry.prototype.computeBoundingSphere;
  BufferGeometry.prototype.computeBoundingSphere = function () {             // only shapes that are always drawn are asked so late
    const { position } = this.attributes;
    if (position?.count && position.array?.length === 0) this.boundingSphere ??= new Sphere(undefined, Infinity); else measure.call(this);
  };
  const add = BatchedMesh.prototype.addGeometry;
  BatchedMesh.prototype.addGeometry = function (g, ...more) {               // it would measure them too late
    if (!g.boundingSphere) g.computeBoundingSphere();
    if (!g.boundingBox) g.computeBoundingBox();
    return add.call(this, g, ...more);
  };
}

/** @param {BufferGeometry} geometry @param {string[]} names of attributes that are needed again, or `index` */
export function keep(geometry, names) {
  for (const n of names) (n === 'index' ? geometry.index : geometry.attributes[n]).kept = true;
  return geometry;
}

/** Films of the full model: its canvases are kept only while a film runs. @param {import('../../vendor/k20/vehicle/index.js').DisplaySet} set */
export function restSigns(set) {
  for (const sign of set.signs.values()) {
    if (!sign.cache) continue;                                               // the lamps change their page all the time
    const draw = sign.draw.bind(sign), wipe = (c) => { c.width = c.height = 1; };
    const quiet = () => {
      if (sign.moving) return;
      for (const f of sign.cache.values()) { wipe(f.surface); wipe(f.glow); }
      sign.cache.clear();
    };
    sign.draw = () => {
      for (const c of [sign.canvas, sign.glowCanvas]) if (c.width !== sign.width) Object.assign(c, { width: sign.width, height: sign.height });
      draw();
      quiet();
    };
    for (const [t, c] of [[sign.map, sign.canvas], [sign.glowMap, sign.glowCanvas]]) t.onUpdate = () => { if (!sign.moving) wipe(c); };
    quiet();
  }
}
