import { MathUtils } from 'three';

// Single-arm pantograph. The `pantograph` node carries the link dimensions as glTF extras (written by
// blender/parts/roof.py, metres and radians); the moving parts are its descendants panto_lower, panto_upper,
// panto_rod and panto_head, each turning about its local x axis.
//
//   A  lower arm bearing        K  knee: A + L1 at the lower arm elevation
//   B  control rod bearing      T  rod pin on the upper arm: |K T| = crank, |B T| = rod length

const NUMBERS = {
  l1: 'panto_L1', l2: 'panto_L2', crank: 'panto_crank', crankAngle: 'panto_crank_angle', rod: 'panto_rod_length',
  ay: 'panto_A_y', az: 'panto_A_z', by: 'panto_B_y', bz: 'panto_B_z',
  folded: 'panto_alpha_folded', raised: 'panto_alpha_raised',
};
const PARTS = ['lower', 'upper', 'rod', 'head'];

/** Angles of upper arm and rod for one lower arm elevation, in the (z, y) plane; null when the linkage cannot close. */
function solve(p, alpha) {
  const kz = p.az + p.l1 * Math.cos(alpha);
  const ky = p.ay + p.l1 * Math.sin(alpha);
  const dz = p.bz - kz;
  const dy = p.by - ky;
  const d = Math.hypot(dz, dy);
  const along = (d * d + p.crank ** 2 - p.rod ** 2) / (2 * d);
  const square = p.crank ** 2 - along ** 2;
  if (!(square >= 0)) return null;
  const across = Math.sqrt(square);
  const tz = kz + (dz * along - dy * across) / d;
  const ty = ky + (dy * along + dz * across) / d;
  const upper = Math.PI - (Math.atan2(ty - ky, tz - kz) - p.crankAngle);
  return {
    upper: MathUtils.euclideanModulo(upper + Math.PI, Math.PI * 2) - Math.PI,
    rod: Math.atan2(ty - p.by, tz - p.bz),
  };
}

/** @returns {((raise: number) => void) | null} setter for 0 = folded .. 1 = raised, or null without usable data */
export function readPantograph(node) {
  if (!node) return null;
  const p = Object.fromEntries(Object.entries(NUMBERS).map(([k, name]) => [k, node.userData[name]]));
  if (!Object.values(p).every(Number.isFinite)) return null;
  const part = Object.fromEntries(PARTS.map((k) => [k, node.getObjectByName(`panto_${k}`)]));
  if (!PARTS.every((k) => part[k])) return null;
  if (!solve(p, p.folded) || !solve(p, p.raised)) return null;
  return (raise) => {
    const alpha = MathUtils.lerp(p.folded, p.raised, MathUtils.clamp(raise, 0, 1));
    const angles = solve(p, alpha);
    if (!angles) return;
    part.lower.rotation.x = -alpha;
    part.upper.rotation.x = alpha + angles.upper;
    part.rod.rotation.x = -angles.rod;
    part.head.rotation.x = -angles.upper;
  };
}
