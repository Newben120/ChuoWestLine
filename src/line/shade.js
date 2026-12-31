import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, Vector2, Vector4 } from 'three';
import { forgetImage } from './lean.js';

// Shade drawn onto the ground when a square is loaded: the shadows houses and trees throw where the moving shadow map does not
// reach (red), and the dim foot of every wall and tree (green). It costs nothing while the picture runs.

export const light = {
  shadeSpot: { value: new Vector4(0, 0, 70, 0) },                          // middle (x, z in the scene) and radius of the shadow map
};
const fall = new Vector2(0.33, -0.3);                                      // where a shadow ends, metres for each metre of height

/** @param {Vector3} toSun */
export function setSun(toSun) { fall.set(-toSun.x / toSun.y, -toSun.z / toSun.y); }

/** @param {number[]} c square @param {{chunk: number, margin: number}} place @param {(cx: number, cz: number) => {houses: object[], trees: number[][]}} things houses in metres from the corner of their square, trees in the frame of the line @param {number} SIZE pixels */
export function drawShade(c, { chunk, margin }, things, SIZE) {
  const canvas = Object.assign(document.createElement('canvas'), { width: SIZE, height: SIZE }), x = canvas.getContext('2d');
  const side = chunk + 2 * margin, k = SIZE / side;
  x.fillStyle = '#ffffff';
  x.fillRect(0, 0, SIZE, SIZE);
  x.globalCompositeOperation = 'multiply';
  x.setTransform(k, 0, 0, k, margin * k, margin * k);
  x.lineJoin = 'round';
  const inside = (px, pz, r) => px > -margin - r && pz > -margin - r && px < chunk + margin + r && pz < chunk + margin + r;
  const path = (points) => { x.beginPath(); points.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.closePath(); };
  for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
    const all = things(c[0] + i, c[1] + j);
    if (!all) continue;
    const ox = i * chunk, oz = j * chunk;
    for (const b of all.houses) {
      const h = b.eaves + b.rise * 0.6;
      if (!inside(b.x + ox, b.z + oz, b.radius + h * 0.6 + 4)) continue;
      const ring = b.ring.map(([p, q]) => [p + ox, q + oz]), dx = fall.x * h, dz = fall.y * h;
      x.fillStyle = x.strokeStyle = '#00ffff';
      x.lineWidth = 0.4;
      ring.forEach(([p, q], n) => {
        const [r, s] = ring[(n + 1) % ring.length];
        path([[p, q], [r, s], [r + dx, s + dz], [p + dx, q + dz]]);
        x.fill();
        x.stroke();
      });
      path(ring.map(([p, q]) => [p + dx, q + dz]));
      x.fill();
      path(ring);
      x.fill();
      for (const [wide, a] of [[5.5, 0.12], [3, 0.16], [1.3, 0.22]]) {
        x.strokeStyle = `rgba(255,0,255,${a})`;
        x.lineWidth = wide;
        x.stroke();
      }
    }
    for (const [tx, tz, r, kind] of all.trees) {
      const p = tx - c[0] * chunk, q = tz - c[1] * chunk, h = kind === 3 ? r * 0.5 : r * 1.5;
      if (!inside(p, q, r + h)) continue;
      const disc = (a, b, s, style) => { x.fillStyle = style; x.beginPath(); x.arc(a, b, s, 0, 6.2832); x.fill(); };
      disc(p + fall.x * h, q + fall.y * h, r * 0.92, 'rgba(0,255,255,0.8)');
      disc(p, q, r * 0.9, 'rgba(255,0,255,0.16)');
      disc(p, q, r * 0.5, 'rgba(255,0,255,0.2)');
    }
  }
  return Object.assign(new CanvasTexture(canvas), { flipY: false, colorSpace: NoColorSpace, anisotropy: 4, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, onUpdate: forgetImage });
}
