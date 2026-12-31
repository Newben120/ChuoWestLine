import { GLYPHS, LATIN, ROMAJI } from './glyphs.js';
import { outline } from './outline.js';

// Draws the lettering of the roll signs. Boxes and positions are in canvas pixels.

const KANJI_ROUNDING = 14; // corner radius in thousandths of the letter height
const SHARP_ROUNDING = 5;
const ROMAJI_ROUNDING = 10;

const svgPaths = new Map();

/** Outline of a character as {paths, box}, box being the ink rectangle in the units of the paths. */
function shape(char) {
  const glyph = GLYPHS[char];
  if (!glyph) throw new RangeError(`glyphs.js has no outline for ${char}`);
  if (glyph.d) {
    return { paths: outline(glyph.d, { radius: glyph.sharp ? SHARP_ROUNDING : KANJI_ROUNDING, aspect: glyph.wh }), box: [0, 0, 1000, 1000] };
  }
  if (!svgPaths.has(char)) svgPaths.set(char, glyph.paths.map((d) => new Path2D(d)));
  return { paths: svgPaths.get(char), box: glyph.box };
}

/**
 * Fill a kanji so that its ink exactly covers a box.
 * @param {number[]} box [x0, y0, x1, y1]
 * @param {number} [slant] how far the top of the box leans to the right over the bottom
 */
export function drawKanji(ctx, char, [x0, y0, x1, y1], color, slant = 0) {
  const { paths, box: [bx0, by0, bx1, by1] } = shape(char);
  ctx.save();
  ctx.translate(x0, y1);
  ctx.transform(1, 0, -slant / (y1 - y0), 1, 0, 0);
  ctx.scale((x1 - x0 - slant) / (bx1 - bx0), (y1 - y0) / (by1 - by0));
  ctx.translate(-bx0, -by1);
  ctx.fillStyle = color;
  for (const p of paths) ctx.fill(p, 'evenodd');
  ctx.restore();
}

/** Kanji in equal cells centred on (centres[i], y). Each character fills the share of its cell that it has on the film. */
export function drawCells(ctx, text, centres, y, [width, height], color) {
  [...text].forEach((c, i) => {
    const [ew, eh, ox, oy] = GLYPHS[c].em;
    const x = centres[i] + ox * width;
    const v = y + oy * height;
    drawKanji(ctx, c, [x - (ew * width) / 2, v - (eh * height) / 2, x + (ew * width) / 2, v + (eh * height) / 2], color);
  });
}

/** Romaji centred on x with its baseline on y, set with the letter spacing measured for that very word. */
export function drawRomaji(ctx, word, x, y, { capHeight, stretch }, color) {
  const gaps = ROMAJI[word];
  if (!gaps) throw new RangeError(`glyphs.js has no letter spacing for ${word}`);
  const letters = [...word];
  let end = 0;
  const pens = letters.map((c, i) => {
    const pen = i ? end + gaps[i - 1] : 0;
    end = pen + LATIN[c].width;
    return pen;
  });
  ctx.save();
  ctx.translate(x, y - capHeight);
  ctx.scale((capHeight / 1000) * stretch, capHeight / 1000);
  ctx.translate(-end / 2, 0);
  ctx.fillStyle = color;
  letters.forEach((c, i) => {
    ctx.save();
    ctx.translate(pens[i], 0);
    for (const p of outline(LATIN[c].d, { radius: ROMAJI_ROUNDING })) ctx.fill(p, 'evenodd');
    ctx.restore();
  });
  ctx.restore();
}
