import { Group, Matrix4, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { Lamps } from './lamps.js';
import { Parts } from './parts.js';
import { Pool } from './yards.js';

// What stands and moves at the level crossings (data/crossings.json, blender/parts/crossings.py): alarms with their lamps, barriers,
// detectors, cabinets. The ways over the tracks are sets (blender/sets/crossings.py); when they close says src/train/crossings.js.

const NEAR = 45, FAR = 420, TINY = 150, UP = 84 * Math.PI / 180;
const RED = [1, 0.03, 0.015];
const ARMS = [['arm2', 2.5], ['arm3', 3.3], ['arm4', 4.4], ['arm5', 5.5], ['arm8', 8.7]];
const Y = new Vector3(0, 1, 0), T = new Matrix4(), R = new Matrix4();

export class CrossingView {
  static async load(base, line, crossings, made, scale) {
    return new CrossingView(await Parts.load(`${base}parts/`, ['crossings']), line, crossings, made, scale);
  }

  constructor(parts, line, crossings, made, scale) {
    Object.assign(this, { crossings, made, parts });
    this.scale = scale;
    this.down = line.tracks.get('down');
    this.up = line.tracks.get('up');
    this.group = new Group();
    this.group.name = 'crossings';
    this.wear = new MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.05 });
    const all = new Map();
    for (const name of ['alarm', 'machine', 'cabinet', 'detector', 'warning']) for (const l of ['near', 'far']) all.set(`${name}_${l}`, parts.merged(`${name}_${l}`));
    this.items = [];
    this.lamps = [];
    this.arms = [];
    for (const c of crossings.list) this.#build(c);
    this.pool = new Pool(all, this.wear, this.items.length + 4);
    this.lights = new Lamps(this.lamps);
    this.group.add(this.pool.mesh, this.lights.mesh);
  }

  /** A place beside the crossing: x to the right of those who come, z away from the tracks. @param {1 | -1} side 1 = north */
  #frame(c, off, q, up, side) {
    const p = this.down.at(c.s + c.skew * off + q), l = Math.hypot(p.tx, p.tz);
    const z = new Vector3(p.tz / l, 0, -p.tx / l).multiplyScalar(side), x = new Vector3().crossVectors(Y, z);
    return new Matrix4().makeBasis(x, Y, z).setPosition(p.x + (p.tz / l) * off, p.y + up, p.z - (p.tx / l) * off);
  }

  #add(c, part, matrix) { this.items.push({ c, part, matrix, x: matrix.elements[12], z: matrix.elements[14], level: null, id: -1 }); }

  #build(c) {
    const W = c.width / 2, two = c.width > 6, big = c.kind !== 'foot';
    this.made.gates[c.id].forEach(([gate, way, low, high], i) => {
      const side = i === 0 ? 1 : -1;
      // to the right of those who come from the north lies Nagoya: q runs against x there
      const at = (x, z, up) => this.#frame(c, gate + z * side, -x * side - c.skew * z * side, up, side);
      const ground = (x) => ((x * side < 0) ? high : low);
      const yaw = Math.atan2(-c.skew, 1);
      const alarm = (x) => {
        const m = at(x, 0.5, way - 0.12).multiply(T.makeRotationY(yaw));
        this.#add(c, 'alarm', m);
        const left = new Vector3().setFromMatrixColumn(m, 0);
        const lamp = (kind, [lx, ly, lz, r, face, which]) => {
          if (face < 0 && !big) return;
          this.lamps.push({ c, kind, which: kind === 'arrows' ? which * side : which, p: new Vector3(lx, ly, lz).applyMatrix4(m), r, left: left.clone().multiplyScalar(-face), colour: RED });
        };
        for (const l of this.made.lamps.alarm) lamp('alarm', l);
        for (const l of this.made.lamps.arrows) lamp('arrows', l);
      };
      const barrier = (x, turn) => {
        const m = at(x, 0, way - 0.1), need = (two ? W : c.width) + 0.35;
        this.#add(c, 'machine', m);
        const [name] = ARMS.find(([, l]) => l > need - 0.25) ?? ARMS.at(-1);
        const mesh = new Mesh(this.parts.merged(`${name}_near`), this.wear);
        Object.assign(mesh, { matrixAutoUpdate: false, castShadow: true, receiveShadow: true, visible: false });
        const base = m.clone().multiply(T.makeRotationY(turn ? Math.PI : 0)).multiply(R.makeTranslation(0, 0.92, 0.3));
        this.arms.push({ c, mesh, base, late: turn, name, shown: null });
        this.group.add(mesh);
      };
      barrier(-W - 0.35, false);
      alarm(-W - 0.95);
      if (two) barrier(W + 0.35, true);
      if (c.kind === 'road') alarm(W + 0.95);
      if (i === 0) this.#add(c, 'cabinet', at(W + 2.6, 0.3, ground(1)));
      if (big) for (const x of [-W - 0.45, W + 0.45]) this.#add(c, 'detector', at(x, c.kind === 'road' ? -0.75 : -1.5, ground(x)).multiply(T.makeRotationY(Math.PI)));
    });
    if (!big) return;
    for (const [track, dir] of [[this.down, 1], [this.up, -1]]) {        // for the drivers
      const own = track.nearest(c.x, c.z).s, p = track.at(own), d = this.down.at(c.s), along = p.tx * d.tx + p.tz * d.tz > 0 ? 1 : -1;
      const q = track.at(own - dir * along * (W + 14)), l = Math.hypot(q.tx, q.tz);
      const z = new Vector3(q.tx / l, 0, q.tz / l).multiplyScalar(-dir * along), x = new Vector3().crossVectors(Y, z);
      this.#add(c, 'warning', new Matrix4().makeBasis(x, Y, z).setPosition(q.x - x.x * 2.95, q.y - 0.76, q.z - x.z * 2.95));
    }
  }

  tune(scale) { this.scale = scale; this.last = null; }

  /** @param {Vector3} eye in the frame of the line @param {Renderer} renderer @param {number} now seconds */
  update(eye, renderer, now) {
    this.lights.update(renderer);
    const beat = Math.floor(now / this.crossings.timing.flash) % 2;
    this.lamps.forEach((l, i) => this.lights.set(i, l.c.rings && (l.kind === 'alarm' ? l.which === beat : l.c.from[l.which > 0 ? 'down' : 'up'])));
    for (const a of this.arms) {
      const d = Math.hypot(a.c.x - eye.x, a.c.z - eye.z) / this.scale, arm = a.late ? a.c.late : a.c.arm;
      a.mesh.visible = d < FAR + 60;
      if (!a.mesh.visible) continue;
      const level = d < NEAR + 25 ? 'near' : 'far';
      if (level !== a.level) { a.level = level; a.mesh.geometry = this.parts.merged(`${a.name}_${level}`); }
      if (arm === a.shown) continue;
      a.shown = arm;
      const ease = arm * arm * (3 - 2 * arm);
      a.mesh.matrix.multiplyMatrices(a.base, T.makeRotationZ(UP * ease));
      a.mesh.matrixWorldNeedsUpdate = true;
    }
    if (this.last && this.last.distanceTo(eye) < 4) return;
    (this.last ??= new Vector3()).copy(eye);
    for (const o of this.items) {
      const d = Math.hypot(o.x - eye.x, o.z - eye.z) / this.scale;
      const level = d < NEAR ? 'near' : d < (o.part === 'detector' ? TINY : FAR) ? 'far' : null;
      if (level === o.level) continue;
      if (!level) { this.pool.drop(o.id); o.id = -1; } else if (o.id >= 0) this.pool.swap(o.id, `${o.part}_${level}`);
      else o.id = this.pool.add(`${o.part}_${level}`, o.matrix);
      o.level = o.id < 0 ? null : level;
    }
  }
}
