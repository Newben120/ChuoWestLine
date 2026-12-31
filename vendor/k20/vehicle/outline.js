// Turns the outline notation of glyphs.js into canvas paths. Printed characters have slightly rounded corners;
// the rounding is added here so that the glyph data can hold plain corner points.

const CURVE_STEPS = 10;
const MIN_TURN = 0.42; // rad: gentler bends are joints between a line and a curve, not corners

/** One closed outline -> points {x, y, corner}, curves flattened. */
function flatten(text) {
  const nodes = text.trim().split(/\s+/).map((t) => {
    const [x, y] = t.replace('*', '').split(',').map(Number);
    return { x, y, control: t[0] === '*' };
  });
  const out = [];
  nodes.forEach((p, i) => {
    if (!p.control) {
      out.push({ x: p.x, y: p.y, corner: true });
      return;
    }
    const a = nodes.at(i - 1);
    const b = nodes[(i + 1) % nodes.length];
    for (let k = 1; k < CURVE_STEPS; k++) {
      const t = k / CURVE_STEPS;
      const u = 1 - t;
      out.push({ x: u * u * a.x + 2 * u * t * p.x + t * t * b.x, y: u * u * a.y + 2 * u * t * p.y + t * t * b.y, corner: false });
    }
  });
  return out;
}

/** Point at the given distance from p on the way to q. aspect: real width of an x unit in y units. */
function toward(p, q, distance, aspect) {
  const length = Math.hypot((q.x - p.x) * aspect, q.y - p.y);
  const t = Math.min(distance / length, 0.5);
  return [p.x + (q.x - p.x) * t, p.y + (q.y - p.y) * t];
}

function trace(path, points, radius, aspect) {
  points.forEach((p, i) => {
    const a = points.at(i - 1);
    const b = points[(i + 1) % points.length];
    const [ux, uy, vx, vy] = [(p.x - a.x) * aspect, p.y - a.y, (b.x - p.x) * aspect, b.y - p.y];
    const cross = ux * vy - uy * vx;
    const round = p.corner && Math.abs(Math.atan2(cross, ux * vx + uy * vy)) > MIN_TURN;
    const [x, y] = round ? toward(p, a, radius, aspect) : [p.x, p.y];
    if (i === 0) path.moveTo(x, y);
    else path.lineTo(x, y);
    if (round) path.quadraticCurveTo(p.x, p.y, ...toward(p, b, radius, aspect));
  });
  path.closePath();
}

const cache = new Map();

/**
 * Canvas paths of an outline, one per stroke; fill each with the even-odd rule.
 * @param {string} d outline notation of glyphs.js
 * @param {{radius: number, aspect?: number}} options corner radius in outline units; aspect = drawn width / height of a unit square
 * @returns {Path2D[]}
 */
export function outline(d, { radius, aspect = 1 }) {
  if (!cache.has(d)) {
    cache.set(d, d.split('|').map((stroke) => {
      const path = new Path2D();
      for (const loop of stroke.split(';')) trace(path, flatten(loop), radius, aspect);
      return path;
    }));
  }
  return cache.get(d);
}
