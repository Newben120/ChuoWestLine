import { Color, MathUtils, Quaternion, Vector3 } from 'three';

// Driver's cab of an end car: everything in it that turns, and the lamps of the desk. A part that turns carries
// `turn` = [axis x, y, z, first angle, last angle] in degrees and `steps` = number of notches between the two (0 = stops anywhere).
// The sliding door beside the driver stands open in the model and carries `slide` = [x, y, z] instead: its way until it is shut (0 = shut, 1 = open).
// Handles and needles are moved by hand; they neither drive the train nor follow it (CONTRACT.md).

const AMBER = new Color(1, 0.5, 0.09);
const READING = new Color(1, 1, 1);

export class Cab {
  /** @param {import('three').Object3D} node 'cab' of the interior model @param {import('./car.js').Car} car */
  constructor(node, car) {
    this.node = node;
    this.car = car;
    this.parts = new Map();
    this.monitors = [];
    this.closedLamp = [];
    node.traverse((o) => {
      const { turn, slide, steps = 0, start = 0 } = o.userData;
      if (slide) {
        o.traverse((c) => { c.matrixAutoUpdate = true; });
        this.parts.set(o.name, { node: o, steps, value: 1, stand: o.position.clone(), way: new Vector3(...slide).applyQuaternion(o.quaternion) });
      }
      if (turn) {
        const name = o.name.replace(/_in$/, '');
        const part = { node: o, axis: new Vector3(...turn.slice(0, 3)), from: turn[3], to: turn[4], steps, value: start, rest: o.quaternion.clone() };
        // Doors in the shell have an outer face too, which belongs to the body and turns with the inner one.
        part.outer = /^(crew_door|front_gangway_door)/.test(name) ? car.root.getObjectByName(name) : null;
        o.traverse((c) => { c.matrixAutoUpdate = true; });
        this.parts.set(name, part);
      }
      const digit = /^cab_monitor_(\d|open)$/.exec(o.name);
      if (digit) this.monitors.push({ node: o, car: Number(digit[1]) || null });
      if (o.isMesh && (o.name === 'lamp_doors_closed' || o.parent?.name === 'lamp_doors_closed')) this.closedLamp.push(o);
    });
    for (const [name, p] of this.parts) this.set(name, p.value);
    this.showDoors([]);
  }

  /** One of the doors that lead out of the cab stands open. */
  get isOpen() {
    return ['crew_door_L', 'crew_door_R', 'front_gangway_door'].some((name) => this.value(name) > 0);
  }

  value(name) {
    return this.parts.get(name)?.value ?? 0;
  }

  /** The notch of a handle nearest to a value. */
  notch(name, value) {
    const steps = this.parts.get(name)?.steps;
    const v = MathUtils.clamp(value, 0, 1);
    return steps ? Math.round(v * steps) / steps : v;
  }

  /** Where the end of a handle would be, in the scene. @param {string} name @param {number} value 0..1 @param {Vector3} target */
  tip(name, value, target) {
    const p = this.parts.get(name);
    p.tip ??= farthest(p);
    TURN.setFromAxisAngle(p.axis, MathUtils.degToRad(p.from + (p.to - p.from) * value));
    target.copy(p.tip).applyQuaternion(TURN.premultiply(p.rest)).add(p.node.position);
    return p.node.parent.localToWorld(target);
  }

  /** Turn a door, a handle or a needle. @param {string} name @param {number} value 0..1 */
  set(name, value) {
    const p = this.parts.get(name);
    if (!p) return;
    p.value = MathUtils.clamp(value, 0, 1);
    if (p.way) {
      p.node.position.copy(p.stand).addScaledVector(p.way, 1 - p.value);
      return;
    }
    const angle = MathUtils.degToRad(p.from + (p.to - p.from) * p.value);
    p.node.quaternion.copy(p.rest).multiply(TURN.setFromAxisAngle(p.axis, angle));
    if (p.outer) p.outer.rotation.y = angle;                  // the axis of a door is upright in both frames
  }

  /**
   * Door display and pilot lamp (N6, N8): the numbers of the cars with an open door are lit, the lamp when all doors are shut.
   * @param {number[]} open numbers of these cars, 1 = クモハ
   */
  showDoors(open) {
    for (const m of this.monitors) m.node.visible = m.car ? open.includes(m.car) : open.length > 0;
    for (const { material } of this.closedLamp) {
      material.emissive.copy(AMBER);
      material.emissiveIntensity = open.length ? 0 : 1.7;
    }
  }

  /** Displays shine by themselves; by night they are turned down. @param {import('three').Material} material @param {number} level */
  static light(material, level) {
    material.emissive.copy(READING);
    material.emissiveMap = material.map;
    material.emissiveIntensity = level;
  }
}

const TURN = new Quaternion();

/** The point of a part that is farthest from its axis, in the frame of the part. */
function farthest({ node, axis }) {
  const at = new Vector3();
  const best = new Vector3();
  let reach = -1;
  node.updateWorldMatrix(true, true);
  const back = node.matrixWorld.clone().invert();
  node.traverse((o) => {
    const p = o.geometry?.attributes.position;
    for (let i = 0; p && i < p.count; i++) {
      at.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).applyMatrix4(back);
      const r = at.lengthSq() - at.dot(axis) ** 2;
      if (r > reach) {
        reach = r;
        best.copy(at);
      }
    }
  });
  return best;
}
