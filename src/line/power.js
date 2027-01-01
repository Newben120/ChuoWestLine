import { Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { Parts } from './parts.js';
import { ribbons, wireMaterial } from './wires.js';
import { Pool } from './yards.js';

// Transmission lines over the country: places from data/power.json (tools/build_power.py), towers from blender/parts/pylons.py. A tower close by is
// solid steel; farther away its bars are ribbons, which stay fine lines at any distance.

const CELL = 1200, SAG = 1 / 9500;                                          // sag of a span: its square times this, metres
const TINT = { line: [0.2, 0.21, 0.215], bar: [0.3, 0.32, 0.33], brace: [0.25, 0.265, 0.275], red: [0.5, 0.06, 0.03], white: [0.62, 0.62, 0.6], insulator: [0.33, 0.33, 0.34] };

/** Bars as ribbons: see ribbons() in wires.js. */
function skeleton({ bars, high }, painted) {
  const list = [];
  for (const [ax, ay, az, bx, by, bz, r, kind] of bars) {
    const a = new Vector3(ax, ay, az), b = new Vector3(bx, by, bz);
    const n = painted && kind < 2 ? Math.max(1, Math.round(Math.abs(by - ay) / 5)) : 1;
    for (let i = 0; i < n; i++) {
      const u = a.clone().lerp(b, i / n), v = a.clone().lerp(b, (i + 1) / n);
      list.push([u, v, r * 1.3, kind === 2 ? 'insulator' : painted ? (Math.min(6, Math.floor(((u.y + v.y) / 2 / high) * 7)) % 2 ? 'white' : 'red') : kind ? 'brace' : 'bar']);
    }
  }
  return ribbons(list.map(([a, b]) => ['line', a, b]), new Vector3(), { line: 0 }, list.map(([, , r, c]) => [r, TINT[c]]));
}

export class Power {
  static async load(base, data, detail) { return new Power(await Parts.load(`${base}parts/`, ['pylons']), data, detail); }

  constructor(parts, { towers, lines, made }, detail) {
    this.group = new Group();
    this.group.name = 'power';
    this.reach = detail.reach;
    this.edge = { value: detail.near };
    const stand = ([x, y, z, turn, high, kind]) => {
      const k = high / made[kind].high;
      return new Matrix4().makeRotationY(turn).scale(new Vector3(k, k, k)).setPosition(x, y, z);
    };
    this.towers = towers.map((t) => ({ kind: t[5], x: t[0], z: t[2], matrix: stand(t), id: -1 }));
    this.bars = wireMaterial(this.edge);
    this.wire = wireMaterial();
    for (const kind of Object.keys(made)) {
      const own = this.towers.filter((t) => t.kind === kind);
      if (!own.length) continue;
      const mesh = new InstancedMesh(skeleton(made[kind], kind === 'red'), this.bars, own.length);
      own.forEach((t, i) => mesh.setMatrixAt(i, t.matrix));
      Object.assign(mesh, { frustumCulled: false, renderOrder: 2 });
      this.group.add(mesh);
    }
    this.pool = new Pool(new Map(Object.keys(made).map((k) => [k, parts.merged(`${k}_near`)])), new MeshStandardMaterial({ vertexColors: true, roughness: 0.6, metalness: 0.2 }), detail.room);
    this.group.add(this.pool.mesh);
    this.#string(lines, made);
  }

  #string(lines, made) {
    const cells = new Map(), point = (t, x, y) => new Vector3(x, y, 0).applyMatrix4(t.matrix);
    for (const line of lines) {
      for (let i = 1; i < line.length; i++) {
        const a = this.towers[line[i - 1]], b = this.towers[line[i]];
        const A = made[a.kind], B = made[b.kind];
        const ax = new Vector3().setFromMatrixColumn(a.matrix, 0), bx = new Vector3().setFromMatrixColumn(b.matrix, 0);
        const flip = ax.dot(bx) < 0 ? -1 : 1;                                 // no wire crosses to the other circuit
        const wires = [[point(a, 0, A.peak), point(b, 0, B.peak)], ...A.hang.map(([x, y], k) => [point(a, x, y), point(b, B.hang[k][0] * flip, B.hang[k][1])])];
        const far = Math.hypot(a.x - b.x, a.z - b.z), n = Math.min(14, Math.max(3, Math.round(far / 24)));
        const key = `${Math.floor((a.x + b.x) / 2 / CELL)},${Math.floor((a.z + b.z) / 2 / CELL)}`;
        if (!cells.has(key)) cells.set(key, []);
        for (const [p, q] of wires) {
          const at = (t) => { const v = p.clone().lerp(q, t); v.y -= 4 * t * (1 - t) * far * far * SAG; return v; };
          for (let k = 0; k < n; k++) cells.get(key).push(['line', at(k / n), at((k + 1) / n)]);
        }
      }
    }
    this.cells = [...cells.values()].map((wires) => {
      const at = wires[0][1].clone();
      const mesh = new Mesh(ribbons(wires, at, { line: 0.017 }, wires.map(() => [0.017, TINT.line])), this.wire);
      mesh.position.copy(at);
      mesh.renderOrder = 2;
      mesh.geometry.computeBoundingSphere();
      this.group.add(mesh);
      return mesh;
    });
  }

  tune(detail) {
    this.pool.grow(detail.room);
    this.reach = detail.reach;
    this.edge.value = detail.near;
    this.last = null;
  }

  update(eye) {
    if (this.last && this.last.distanceTo(eye) < 5) return;
    (this.last ??= new Vector3()).copy(eye);
    for (const m of this.cells) m.visible = m.position.distanceTo(eye) - m.geometry.boundingSphere.radius < this.reach;
    for (const t of this.towers) {
      const close = Math.hypot(t.x - eye.x, t.z - eye.z) < this.edge.value + 12;
      if (close === t.id >= 0) continue;
      if (close) t.id = this.pool.add(t.kind, t.matrix);
      else { this.pool.drop(t.id); t.id = -1; }
    }
  }
}
