import { CanvasTexture, DataArrayTexture, DataTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, RGBAFormat, SRGBColorSpace } from 'three';
import { forgetImage } from './lean.js';

// All surfaces are drawn here by rule; no photographs.

export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function finish(t, colorSpace) {
  return Object.assign(t, { colorSpace, wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true, onUpdate: forgetImage });
}

/** Broken stone: nearest-stone pattern with a height for each, returned as colour and normal picture. */
export function stones(size = 512, count = 1500) {
  const rnd = random(11);
  const grid = Math.floor(Math.sqrt(count));
  const cell = size / grid;
  const seeds = [];
  for (let j = 0; j < grid; j++) for (let i = 0; i < grid; i++) {
    const tone = 0.62 + rnd() * 0.5;
    const warm = rnd();
    seeds.push({ x: (i + rnd()) * cell, y: (j + rnd()) * cell, h: rnd() * 0.8, sx: (rnd() - 0.5) * 0.12, sy: (rnd() - 0.5) * 0.12, r: tone * (1 + 0.1 * warm), g: tone, b: tone * (1 - 0.09 * warm) });
  }
  const height = new Float32Array(size * size);
  const color = new Uint8Array(size * size * 4);
  const wrap = (v) => (v > size / 2 ? v - size : v < -size / 2 ? v + size : v);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const gi = Math.floor(x / cell), gj = Math.floor(y / cell);
    let d1 = 1e9, d2 = 1e9, s = null, ox = 0, oy = 0;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      const q = seeds[((gj + b + grid) % grid) * grid + ((gi + a + grid) % grid)];
      const dx = wrap(x - q.x), dy = wrap(y - q.y), d = Math.hypot(dx, dy) - q.h * 2;
      if (d < d1) { d2 = d1; d1 = d; s = q; ox = dx; oy = dy; } else if (d < d2) d2 = d;
    }
    const edge = Math.min((d2 - d1) / (cell * 0.35), 1);
    const h = s.h + ox * s.sx + oy * s.sy + 0.9 * Math.sqrt(edge);
    height[y * size + x] = h;
    const k = (y * size + x) * 4;
    const t = (0.3 + 0.7 * Math.sqrt(edge)) * (0.86 + 0.16 * s.h) * (0.95 + rnd() * 0.1);
    color.set([Math.min(255, 168 * s.r * t), Math.min(255, 162 * s.g * t), Math.min(255, 155 * s.b * t), 255], k);
  }
  const normal = new Uint8Array(size * size * 4);
  const at = (x, y) => height[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const nx = (at(x - 1, y) - at(x + 1, y)) * 1.1, ny = (at(x, y - 1) - at(x, y + 1)) * 1.1, l = Math.hypot(nx, ny, 1);
    normal.set([(nx / l * 0.5 + 0.5) * 255, (ny / l * 0.5 + 0.5) * 255, (1 / l * 0.5 + 0.5) * 255, 255], (y * size + x) * 4);
  }
  const make = (data, space) => finish(new DataTexture(data, size, size, RGBAFormat), space);
  return { map: make(color, SRGBColorSpace), normalMap: make(normal, NoColorSpace) };
}

/** Grey picture around 1 that breaks up plain surfaces: several sizes of soft spots. */
export function mottle(size = 256, seed = 3, octaves = [4, 9, 23, 61], fine = 0.12) {
  const rnd = random(seed);
  const sum = new Float32Array(size * size);
  octaves.forEach((n, o) => {
    const v = Float32Array.from({ length: n * n }, () => rnd() - 0.5);
    const smooth = (t) => t * t * (3 - 2 * t);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const u = x / size * n, w = y / size * n, i = Math.floor(u), j = Math.floor(w), a = smooth(u - i), b = smooth(w - j);
      const g = (p, q) => v[(q % n) * n + (p % n)];
      sum[y * size + x] += ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b) / (1 + o * 0.35);
    }
  });
  const data = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    const g = Math.min(255, Math.max(0, 128 + 150 * (sum[i] * 0.55 + (rnd() - 0.5) * fine)));
    data.set([g, g, g, 255], i * 4);
  }
  return finish(new DataTexture(data, size, size, RGBAFormat), NoColorSpace);
}

function canvas(w, h, draw, colorSpace = SRGBColorSpace) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  draw(c.getContext('2d'), w, h);
  return Object.assign(finish(new CanvasTexture(c), colorSpace), { onUpdate: forgetImage });
}

/** Reads a picture from public/. */
export async function pixels(url) {
  const bitmap = await createImageBitmap(await fetch(url).then((r) => r.blob()), { colorSpaceConversion: 'none' });
  const c = Object.assign(document.createElement('canvas'), { width: bitmap.width, height: bitmap.height });
  const x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(bitmap, 0, 0);
  bitmap.close();
  return x.getImageData(0, 0, c.width, c.height);
}

/** Cuts a grid of squares into the layers of one texture. */
export function layers(image, size, across, count, colorSpace, edit) {
  const data = new Uint8Array(size * size * 4 * count);
  for (let k = 0; k < count; k++) for (let y = 0; y < size; y++) {
    const from = ((Math.floor(k / across) * size + y) * image.width + (k % across) * size) * 4;
    data.set(image.data.subarray(from, from + size * 4), (k * size + y) * size * 4);
  }
  edit?.(data);
  return Object.assign(new DataArrayTexture(data, size, size, count), { colorSpace, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
}
