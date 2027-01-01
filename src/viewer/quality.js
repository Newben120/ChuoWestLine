// The three qualities of the picture. All distances are metres from the eye up to which the detailed shape is drawn;
// beyond them the simpler one takes over.
//   auto    suits the machine, and gives way a little while the pictures come too slowly
//   middle  light: for weak machines, or to save the battery
//   best    the simpler shape takes over only where the difference is smaller than a pixel or so. (Every house and every tree of the section in
//           full would be thousands of millions of triangles: more than any machine holds.)

export const QUALITIES = [['auto', '自動'], ['middle', '中'], ['best', '最高']];
const KEY = 'chuo-west-line-quality';

const LARGE = {
  pixels: 2, shadow: 4096,
  rails: { fine: 24, stones: 14, sleepers: 260, plain: 420, room: [1600, 500] },
  sets: { reach: [3600, 5000], scale: 1 },
  town: { sight: 2300, full: 330, real: 58, room: 9000 },
  yards: { things: 430, trees: 1150, near: 48, mid: 150, weeds: 46, hard: 5000, soft: 26000 },
  ground: { steps: [700, Infinity], full: 900, picture: 1700 },
  catenary: 85, signs: 1, power: { near: 220, reach: 3200, room: 12 }, trains: 450, parked: { near: 52, most: 8 }, saloon: 17,
};
const SMALL = {
  pixels: 2, shadow: 2048,
  rails: { fine: 14, stones: 8, sleepers: 260, plain: 420, room: [1600, 500] },
  sets: { reach: [2000, 2700], scale: 1 },
  town: { sight: 2300, full: 190, real: 32, room: 3000 },
  yards: { things: 260, trees: 700, near: 26, mid: 80, weeds: 24, hard: 2200, soft: 9000 },
  ground: { steps: [250, 700], full: 900, picture: 1700 },
  catenary: 85, signs: 0.7, power: { near: 130, reach: 2200, room: 12 }, trains: 300, parked: { near: 30, most: 3 }, saloon: 17,
};
const TABLE = {
  auto: { large: LARGE, small: SMALL },
  middle: {
    large: { ...SMALL, pixels: 1.25, shadow: 2048 },
    small: {
      ...SMALL, pixels: 1.5,
      rails: { ...SMALL.rails, fine: 10, stones: 6, sleepers: 200 },
      town: { ...SMALL.town, sight: 1800, full: 130, real: 22 },
      yards: { ...SMALL.yards, things: 200, trees: 520, near: 18, mid: 55, weeds: 18 },
      ground: { ...SMALL.ground, steps: [150, 450] },
      catenary: 60, trains: 220, parked: { near: 22, most: 2 },
    },
  },
  best: {
    large: {
      pixels: 3, shadow: 6144, shade: 1.35,
      rails: { fine: 100, stones: 60, sleepers: 900, plain: 1300, room: [12000, 6000] },
      sets: { reach: [4500, 6000], scale: 12 },
      town: { sight: 3200, full: 1800, real: 320, room: 64000 },
      yards: { things: 1500, trees: 2400, near: 300, mid: 1400, weeds: 90, hard: 28000, soft: 120000 },
      ground: { steps: [Infinity, Infinity], full: 1700, picture: 2300 },
      catenary: 350, signs: 5, power: { near: 1200, reach: 6000, room: 80 }, trains: 3000, parked: { near: 300, most: 60 }, saloon: 45,
    },
    small: {
      pixels: 2.5, shadow: 3072, shade: 1.2,
      rails: { fine: 60, stones: 36, sleepers: 600, plain: 800, room: [6000, 3000] },
      sets: { reach: [2600, 3400], scale: 4 },
      town: { sight: 2600, full: 700, real: 130, room: 24000 },
      yards: { things: 700, trees: 1700, near: 110, mid: 450, weeds: 55, hard: 11000, soft: 52000 },
      ground: { steps: [600, 1500], full: 1100, picture: 1800 },
      catenary: 200, signs: 2, power: { near: 500, reach: 3600, room: 40 }, trains: 1500, parked: { near: 110, most: 16 }, saloon: 25,
    },
  },
};

/** @param {'auto'|'middle'|'best'} id @param {boolean} small a phone or tablet @param {number} [k] shortens the distances */
export function detail(id, small, k = 1) {
  const d = TABLE[id][small ? 'small' : 'large'];
  if (k === 1) return d;
  const { things, trees, near, mid, weeds } = d.yards;
  return {
    ...d, signs: d.signs * k, trains: d.trains * k, sets: { ...d.sets, scale: d.sets.scale * k },
    rails: { ...d.rails, fine: d.rails.fine * k, stones: d.rails.stones * k }, town: { ...d.town, full: d.town.full * k, real: d.town.real * k },
    yards: { ...d.yards, things: things * k, trees: trees * k, near: near * k, mid: mid * k, weeds: weeds * k },
  };
}

const known = (id) => QUALITIES.some(([q]) => q === id);
export const chosen = (asked) => {
  if (known(asked)) return asked;
  try { const id = localStorage.getItem(KEY); return known(id) ? id : 'auto'; } catch { return 'auto'; }
};
export const keep = (id) => { try { localStorage.setItem(KEY, id); } catch { /* asked again next time */ } };
