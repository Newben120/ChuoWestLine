import { BoxGeometry, BufferAttribute, BufferGeometry, Color, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Vector2, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { left } from './track.js';
import { random, stones } from './textures.js';

// Rails, sleepers and ballast of every track. Heads of rails and ballast are always there; webs, feet and sleepers
// are built near the camera only.

const PIECE = 200;                       // metres of track built at a time
const CELL = 500;                        // tracks of a square this wide are drawn together
const SIGHT = 3400;                      // farther away a track is thinner than a pixel
const NEAR = 100;
const REACH = 260;                       // sleepers are shown up to here
const RAIL = { half: 0.5665, head: 0.0325, foot: 0.0635, height: 0.153, thick: 0.045 };
const SLEEPER = { main: 0.6, side: 0.68, top: -0.158 };
const BALLAST = [[-2.6, -0.8], [-1.72, -0.215], [-1.2, -0.2], [-0.5, -0.205], [0.5, -0.205], [1.2, -0.2], [1.72, -0.215], [2.6, -0.8]];
const DUST = [1, 1, 0.8, 0.86, 0.86, 0.8, 1, 1];          // darkened by brake dust near the rails
const TILE = 1.7;

/** Cross-sections along a track: position, and unit vectors to the left and up, tilted by the cant. */
export function sections(track, a, b, step, origin) {
  const n = Math.max(1, Math.round((b - a) / step));
  return Array.from({ length: n + 1 }, (_, i) => {
    const s = a + (b - a) * i / n;
    const p = track.at(s);
    const [lx, lz] = left(p);
    const c = Math.cos(p.roll), q = Math.sin(p.roll);
    return { s, x: p.x - origin.x, y: p.y - origin.y, z: p.z - origin.z, l: [lx * c, -q, lz * c], u: [lx * q, c, lz * q], t: [p.tx, p.ty, p.tz] };
  });
}

/**
 * Sweeps an open outline along a track. The outline runs so that its outside lies to the right of its direction, seen toward the end.
 * @param {object[]} secs @param {[number, number][]} line points (left, up) @param {{sharp?: boolean, paint?: (k: number, s: number) => number[], tile?: number}} options sharp: an edge at every point
 */
export function sweep(secs, line, { sharp = true, paint, tile = 1 } = {}) {
  const strips = sharp ? line.slice(1).map((p, i) => [line[i], p]) : [line];
  const position = [], normal = [], uv = [], color = [], index = [];
  let k0 = 0;
  for (const strip of strips) {
    const across = [0];
    for (let i = 1; i < strip.length; i++) across.push(across[i - 1] + Math.hypot(strip[i][0] - strip[i - 1][0], strip[i][1] - strip[i - 1][1]));
    const facing = strip.map((_, i) => {
      const p = strip[Math.max(i - 1, 0)], q = strip[Math.min(i + 1, strip.length - 1)];
      const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
      return [(q[1] - p[1]) / l, -(q[0] - p[0]) / l];
    });
    const base = position.length / 3;
    for (const c of secs) strip.forEach(([a, b], i) => {
      position.push(c.x + c.l[0] * a + c.u[0] * b, c.y + c.l[1] * a + c.u[1] * b, c.z + c.l[2] * a + c.u[2] * b);
      const [na, nb] = facing[i];
      normal.push(c.l[0] * na + c.u[0] * nb, c.l[1] * na + c.u[1] * nb, c.l[2] * na + c.u[2] * nb);
      uv.push((sharp ? line[0][0] + across[i] : a) / tile, c.s / tile);
      if (paint) color.push(...paint(k0 + i, c.s));
    });
    const m = strip.length;
    for (let j = 0; j < secs.length - 1; j++) for (let i = 0; i < m - 1; i++) {
      const p = base + j * m + i;
      index.push(p, p + 1, p + m, p + 1, p + m + 1, p + m);
    }
    k0 += m - 1;
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('normal', new BufferAttribute(new Float32Array(normal), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  if (paint) g.setAttribute('color', new BufferAttribute(new Float32Array(color), 3));
  g.setIndex(index);
  return g;
}

const both = (make) => [-1, 1].map((side) => make(side * RAIL.half));
const shift = (line, x) => line.map(([a, b]) => [a + x, b]);

/** Sleeper with the plates and clips of both rails. */
function sleeper(half, width, height, color, rnd) {
  const body = new BoxGeometry(half * 2, height, width, 4, 1, 1);
  const p = body.attributes.position;
  for (let i = 0; i < p.count; i++) if (p.getY(i) > 0) p.setZ(i, p.getZ(i) * 0.82);
  body.translate(0, SLEEPER.top - height / 2, 0);
  const parts = [[body, color]];
  for (const x of [-RAIL.half, RAIL.half]) {
    parts.push([new BoxGeometry(0.2, 0.012, 0.15).translate(x, SLEEPER.top + 0.004, 0), [0.1, 0.09, 0.08]]);
    for (const o of [-0.085, 0.085]) parts.push([new BoxGeometry(0.05, 0.034, 0.075).translate(x + o, SLEEPER.top + 0.02, 0), [0.16, 0.11, 0.075]]);
  }
  return mergeGeometries(parts.map(([g, c]) => {
    const n = g.attributes.position.count;
    const v = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) v.set(c, i * 3);
    g.setAttribute('color', new BufferAttribute(v, 3));
    return g.toNonIndexed();
  }));
}

export class Rails {
  /** @param {Track[]} tracks */
  constructor(tracks) {
    this.group = new Group();
    this.group.name = 'rails';
    this.tracks = tracks;
    const s = stones();
    this.materials = {
      ballast: new MeshStandardMaterial({ map: s.map, normalMap: s.normalMap, normalScale: new Vector2(1, 1), roughness: 0.96, vertexColors: true }),
      head: new MeshStandardMaterial({ color: 0xa9adb0, metalness: 0.9, roughness: 0.28 }),
      rust: new MeshStandardMaterial({ color: 0x5a4030, roughness: 0.85, metalness: 0.1 }),
      sleeper: new MeshStandardMaterial({ roughness: 0.9, vertexColors: true }),
    };
    this.sleepers = {
      main: sleeper(1.0, 0.26, 0.17, [0.46, 0.44, 0.41]),
      side: sleeper(1.05, 0.2, 0.14, [0.13, 0.1, 0.08]),
    };
    this.near = [];
    this.cells = new Map();
    for (const t of tracks) {
      for (let a = 0; a < t.length - 1; a += PIECE) this.#far(t, a, Math.min(a + PIECE, t.length));
      const n = Math.max(1, Math.round(t.length / NEAR));
      for (let i = 0; i < n; i++) {
        const a = t.length * i / n, b = t.length * (i + 1) / n;
        const p = t.at((a + b) / 2);
        this.near.push({ track: t, a, b, at: new Vector3(p.x, p.y, p.z), node: null });
      }
    }
    for (const c of this.cells.values()) {
      c.node = new Group();
      c.node.position.copy(c.origin);
      for (const [name, parts] of Object.entries(c.parts)) {
        const mesh = new Mesh(mergeGeometries(parts), this.materials[name]);
        parts.forEach((g) => g.dispose());
        mesh.receiveShadow = true;
        c.node.add(mesh);
      }
      delete c.parts;
      this.group.add(c.node);
    }
  }

  #far(t, a, b) {
    const m = t.at((a + b) / 2);
    const key = `${Math.floor(m.x / CELL)}_${Math.floor(m.z / CELL)}`;
    if (!this.cells.has(key)) this.cells.set(key, { origin: new Vector3(m.x, m.y, m.z), parts: { ballast: [], head: [], rust: [] } });
    const { origin, parts } = this.cells.get(key);
    const secs = sections(t, a, b, t.kind === 'main' ? 4 : 5, origin);
    const add = (geometry, name) => parts[name].push(geometry);
    const old = t.kind === 'main' ? 1 : 0.86;
    add(sweep(secs, BALLAST.slice().reverse(), {
      sharp: false, tile: TILE,
      paint: (k, d) => {
        const v = DUST[k] * old * (0.93 + 0.07 * Math.sin(d * 0.11 + k));
        return [v, v * (k > 1 && k < 6 ? 0.93 : 0.98), v * (k > 1 && k < 6 ? 0.85 : 0.96)];
      },
    }), 'ballast');
    const { head, thick } = RAIL;
    add(mergeGeometries(both((x) => sweep(secs, shift([[head * 0.86, 0], [-head * 0.86, 0]], x)))), 'head');
    add(mergeGeometries(both((x) => mergeGeometries([
      sweep(secs, shift([[-head * 0.86, 0], [-head, -0.006], [-head, -thick]], x)),
      sweep(secs, shift([[head, -thick], [head, -0.006], [head * 0.86, 0]], x)),
    ]))), 'rust');
  }

  #close(piece) {
    const { track: t, a, b, at } = piece;
    const node = new Group();
    node.position.copy(at);
    const secs = sections(t, a, b, 5, at);
    const { head, thick, foot, height } = RAIL;
    const web = 0.008;
    const rust = new Mesh(mergeGeometries(both((x) => mergeGeometries([
      sweep(secs, shift([[-head, -thick], [-web, -thick - 0.012], [-web, -height + 0.026], [-foot, -height + 0.01], [-foot, -height]], x)),
      sweep(secs, shift([[foot, -height], [foot, -height + 0.01], [web, -height + 0.026], [web, -thick - 0.012], [head, -thick]], x)),
    ]))), this.materials.rust);
    rust.receiveShadow = true;
    node.add(rust);
    const pitch = SLEEPER[t.kind];
    const n = Math.floor((b - a) / pitch);
    const mesh = new InstancedMesh(this.sleepers[t.kind], this.materials.sleeper, n);
    const m = new Matrix4();
    const rnd = random(Math.round(a * 7 + t.length));
    const tint = new Color();
    for (let i = 0; i < n; i++) {
      const [c] = sections(t, a + (i + 0.5) * (b - a) / n, a + (i + 0.5) * (b - a) / n + 0.01, 1, at);
      const skew = t.kind === 'side' ? (rnd() - 0.5) * 0.05 : 0;
      m.makeBasis(new Vector3(...c.l).addScaledVector(new Vector3(...c.t), skew), new Vector3(...c.u), new Vector3(...c.t).addScaledVector(new Vector3(...c.l), -skew));
      m.setPosition(c.x, c.y, c.z);
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, tint.setScalar(0.86 + rnd() * 0.26));
    }
    mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    node.add(mesh);
    this.group.add(node);
    return node;
  }

  /** Show sleepers round the camera; a few pieces are built per call. @param {Vector3} eye in the frame of the line */
  update(eye, budget = 3) {
    for (const c of this.cells.values()) c.node.visible = Math.hypot(c.origin.x - eye.x, c.origin.z - eye.z) < SIGHT;
    for (const p of this.near) {
      const d = Math.hypot(p.at.x - eye.x, p.at.z - eye.z);
      const on = d < REACH && Math.abs(eye.y - p.at.y) < 140;
      if (on && !p.node && budget > 0) {
        p.node = this.#close(p);
        budget -= 1;
      }
      if (p.node) p.node.visible = on;
      if (p.node && d > 1500) {
        p.node.removeFromParent();
        p.node.children[0].geometry.dispose();
        p.node.children[1].dispose();
        p.node = null;
      }
    }
    return budget;
  }
}
