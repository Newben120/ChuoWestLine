import { random } from '../textures.js';

// What the houses of the town are like: reads the records of tools/build_town.py and decides where windows, doors and balconies go.
// The outline, the height, the use and the colour of the roof are measured; the rest follows from them by rule, the same every time.

export const FLAT = 0, GABLE = 1, HIP = 2, SHED = 3, LOW = 4;
export const PLAIN = 0, BALCONY = 1, GALLERY = 2;

/** @returns {object[]} the buildings of one square, in metres from its corner */
export function decode(bytes, [, , at, size, count], town) {
  const d = new DataView(bytes, at, size), list = [];
  let o = 0;
  const u8 = () => d.getUint8(o++), u16 = () => { o += 2; return d.getUint16(o - 2, true); };
  for (let k = 0; k < count; k++) {
    const n = u8(), style = town.styles[u8()], roof = u8(), r = u8();
    const b = { style, roof, base: u16() / 100 - 50, eaves: u16() / 100, rise: u16() / 100, storeys: u8(), wall: u8(), cover: u8(), front: u8(), south: u8(), paint: [u8(), u8(), u8()], tiles: [u8(), u8(), u8()], seed: u16() };
    const angle = d.getInt16(o, true) / 10000;
    o += 2;
    const flags = u8();
    Object.assign(b, { u: [Math.cos(angle), Math.sin(angle)], ridge: flags & 1, shop: !!(flags & 2), near: !!(flags & 4), ring: [], rects: [] });
    for (let i = 0; i < n; i++) b.ring.push([u16() / 100 - town.pad, u16() / 100 - town.pad]);
    for (let i = 0; i < r; i++) b.rects.push({ x: u16() / 100 - town.pad, z: u16() / 100 - town.pad, a: u16() / 100, b: u16() / 100 });
    let x = 0, z = 0;
    for (const p of b.ring) { x += p[0] / n; z += p[1] / n; }
    b.x = x;
    b.z = z;
    b.radius = Math.max(...b.ring.map((p) => Math.hypot(p[0] - x, p[1] - z)));
    list.push(b);
  }
  return list;
}

const LIFT = { siding: 0.45, mortar: 0.45, modern: 0.35, apartment: 0.25, mansion: 0.35, office: 0.12, shop: 0.08, factory: 0.1, public: 0.4, shed: 0, open: 0 };
const BAY = { siding: 2.85, mortar: 2.85, modern: 3.0, apartment: 3.3, mansion: 3.25, office: 3.1, shop: 3.0, factory: 4.6, public: 3.2, shed: 3.2, open: 9 };

/** Divides the walls into bays and storeys and gives each field a front: number of the picture + 1, 0 for bare wall. */
export function layOut(b, F) {
  const rnd = random(b.seed * 7 + 1);
  const pick = (...names) => F[names[Math.floor(rnd() * names.length)]];
  const { style, ring, storeys } = b, n = ring.length;
  b.lift = Math.min(LIFT[style], b.eaves * 0.12);
  b.h = (b.eaves - b.lift) / storeys;
  b.walls = ring.map((p, i) => {
    const q = ring[(i + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1e-6;
    const tx = (q[0] - p[0]) / l, tz = (q[1] - p[1]) / l;
    const bays = l < 1.7 ? 0 : Math.min(60, Math.max(1, Math.round(l / BAY[style])));
    return { p, l, tx, tz, nx: -tz, nz: tx, bays, w: bays ? l / bays : l, kind: PLAIN, ids: new Uint8Array(bays * storeys) };
  });
  if (style === 'open') return b;
  const front = b.walls[b.front] ?? b.walls[0], south = b.walls[b.south] ?? b.walls[0];
  const like = (w, o) => w.nx * o.nx + w.nz * o.nz;
  const house = style === 'siding' || style === 'mortar' || style === 'modern';
  const main = style === 'mortar' ? pick('win_silver', 'win_amado', 'win_silver') : style === 'siding' ? pick('win_dark', 'win_shutter', 'win_white', 'win_silver') : style === 'modern' ? pick('win_dark', 'win_slit', 'win_shutter') : F.win_silver;
  const porch = style === 'mortar' && rnd() < 0.5 ? F.door_slide : F.door_house;
  const terrace = style === 'mortar' && rnd() < 0.6 ? F.terrace_old : F.terrace;
  const balcony = style === 'mortar' ? F.balcony_rail : rnd() < 0.75 ? F.balcony_house : F.balcony_rail;
  const office = rnd() < 0.45 ? F.office_ribbon : F.office_window;
  const door = Math.floor(rnd() * Math.max(1, front.bays));
  const bald = rnd();
  const line = (w, i) => { const q = Math.sin(b.seed * 12.9898 + w.l * 7.13 + i * 78.233) * 43758.5453; return q - Math.floor(q); };
  const shut = () => (rnd() < 0.3 ? F.shop_shutter : pick('shop_glass', 'shop_glass', 'shop_red', 'shop_green'));
  let bal = 1 + (rnd() < 0.3 ? 1 : 0);
  for (const w of b.walls) {
    const toFront = like(w, front) > 0.94, toSouth = like(w, south) > 0.94, toNorth = like(w, south) < -0.94;
    const set = (i, j, id) => { w.ids[j * w.bays + i] = id; };
    if (style === 'apartment' || style === 'mansion') {
      if (toSouth && w.l > 4.5) w.kind = BALCONY;
      else if (toNorth && w.l > 5) w.kind = GALLERY;
    }
    for (let j = 0; j < storeys; j++) for (let i = 0; i < w.bays; i++) {
      const r = rnd(), wide = w.w > 2.35, ground = j === 0;
      let id = 0;
      if (house) {
        const small = () => (r < 0.16 ? F.win_high : r < 0.3 ? F.win_slit : r < 0.44 ? F.win_bath : 0);
        if (!wide) id = small();
        else if (ground && w === front && i === door) id = porch;
        else if (ground && w === front && w.bays > 2 && i === (door + 2) % w.bays && bald < 0.24 && w.w > 2.72) id = F.garage;
        else if (ground && toSouth) id = r < 0.74 ? terrace : r < 0.9 ? main : 0;
        else if (!ground && toSouth && bal > 0 && w.w > 2.6 && r < 0.62) { id = balcony; bal -= 1; } else if (toSouth || toFront) id = r < 0.72 ? main : r < 0.84 ? small() : 0;
        else if (toNorth) id = r < 0.5 ? small() : r < 0.62 && ground ? F.win_kitchen : r < 0.74 && ground ? F.wall_gas : r < 0.84 ? main : 0;
        else id = r < 0.34 ? main : r < 0.46 && ground ? F.wall_cooler : r < 0.54 && ground ? F.wall_gas : r < 0.72 ? small() || F.win_high : 0;
      } else if (style === 'apartment' || style === 'mansion') {
        if (w.kind === BALCONY) id = r < 0.36 ? F.flat_wash : r < 0.8 ? F.flat_plain : F.flat_wide;
        else if (w.kind === GALLERY) id = F.flat_door;
        else if (wide) id = line(w, i) < (i === 0 || i === w.bays - 1 ? 0.3 : 0.55) && bald < 0.75 ? F.flat_side : 0;   // one above the other
        if (ground && w === front && i === Math.floor(w.bays / 2) && style === 'mansion') id = F.office_door;
        else if (ground && toFront && b.shop && w.kind !== BALCONY) id = shut();
      } else if (style === 'office') {
        const blank = !toFront && like(w, front) > -0.94 && bald < 0.5;
        if (ground && w === front && i === Math.floor(w.bays / 2)) id = F.office_door;
        else if (ground && toFront && b.shop) id = shut();
        else if (wide && !blank) id = r < 0.93 || office === F.office_ribbon ? office : 0;
      } else if (style === 'shop') {
        if (ground && toFront) id = shut();
        else if (wide) id = toFront || toSouth ? (r < 0.75 ? F.win_silver : 0) : r < 0.2 ? F.win_silver : r < 0.36 && ground ? F.wall_cooler : r < 0.5 ? F.win_bath : 0;
      } else if (style === 'public') {
        if (ground && w === front && i === Math.floor(w.bays / 2)) id = F.office_door;
        else if (wide && (toSouth || toNorth)) id = r < 0.92 ? F.school_window : 0;
        else if (wide) id = r < 0.3 ? F.office_window : 0;
      } else if (style === 'factory') {
        const gate = toFront && ground && b.h > 3.9 && w.w > 3.6;
        if (gate && (i === door % w.bays || (w.bays > 4 && i === (door + 3) % w.bays))) id = F.factory_gate;
        else if (ground && w === front && i === door % w.bays) id = F.garage;
        else if (wide) id = r < (toFront || toSouth ? 0.62 : 0.4) ? F.factory_window : 0;
      } else if (style === 'shed' && w === front && i === 0 && w.w > 2.72 && b.eaves > 2.5) id = F.garage;
      if (id) set(i, j, id);
    }
  }
  return b;
}

/** Ear clipping of a simple ring; triangles face up. */
export function triangles(ring) {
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

export function inside(ring, x, z) {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [c, d] = ring[j];
    if ((b > z) !== (d > z) && x < (c - a) * (z - b) / (d - b) + a) hit = !hit;
  }
  return hit;
}
