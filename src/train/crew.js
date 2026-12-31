import { CapsuleGeometry, CylinderGeometry, Group, LatheGeometry, Mesh, MeshStandardMaterial, SphereGeometry, Vector2, Vector3 } from 'three';

// Driver and conductor as plain figures. The uniform is a stand-in (KNOWN_ISSUES.md).

const UP = new Vector3(0, 1, 0);
const cloth = new MeshStandardMaterial({ color: 0x232a38, roughness: 0.9 });
const trousers = new MeshStandardMaterial({ color: 0x1b202b, roughness: 0.92 });
const skin = new MeshStandardMaterial({ color: 0xc99877, roughness: 0.65 });
const glove = new MeshStandardMaterial({ color: 0xe9e9e6, roughness: 0.85 });
const dark = new MeshStandardMaterial({ color: 0x14161a, roughness: 0.5 });
const hair = new MeshStandardMaterial({ color: 0x17130f, roughness: 0.95 });

const part = (geometry, material, at) => {
  const m = new Mesh(geometry, material);
  if (at) m.position.set(...at);
  m.castShadow = m.receiveShadow = true;
  return m;
};

/** A limb between two points, thinner toward its end. */
function limb(r0, r1, material) {
  const g = new CylinderGeometry(r1, r0, 1, 14, 1);
  const m = part(g, material);
  m.userData.ball = part(new SphereGeometry(r1 * 1.02, 14, 10), material);
  return m;
}

const D = new Vector3();
function span(m, a, b) {
  D.subVectors(b, a);
  const l = D.length();
  m.position.copy(a).addScaledVector(D, 0.5);
  m.scale.set(1, l, 1);
  m.quaternion.setFromUnitVectors(UP, D.divideScalar(l));
  m.userData.ball.position.copy(b);
}

function head() {
  const g = new Group();
  const face = part(new SphereGeometry(0.098, 24, 18), skin, [0, 0, 0]);
  face.scale.set(0.82, 1.14, 0.96);
  const back = part(new SphereGeometry(0.1, 20, 14), hair, [0, 0.022, -0.016]);
  back.scale.set(0.85, 1.05, 0.95);
  const nose = part(new SphereGeometry(0.014, 10, 8), skin, [0, -0.012, 0.096]);
  nose.scale.set(0.9, 1.5, 1);
  const neck = part(new CylinderGeometry(0.047, 0.055, 0.12, 14), skin, [0, -0.13, -0.012]);
  const cap = part(new LatheGeometry([[0, 0.075], [0.09, 0.073], [0.128, 0.058], [0.118, 0.04], [0.096, 0.024], [0.095, 0]].map((p) => new Vector2(...p)), 28), cloth, [0, 0.058, -0.004]);
  cap.scale.set(0.92, 1, 1.04);
  cap.rotation.x = -0.07;
  const band = part(new CylinderGeometry(0.0965, 0.0965, 0.02, 28, 1, true), dark, [0, 0.066, -0.004]);
  band.scale.set(0.92, 1, 1.04);
  const peak = part(new CylinderGeometry(0.075, 0.08, 0.006, 24, 1, false, -Math.PI / 2, Math.PI), dark, [0, 0.055, 0.052]);
  peak.rotation.x = 0.32;
  for (const x of [-0.078, 0.078]) {
    const ear = part(new SphereGeometry(0.02, 10, 8), skin, [x, -0.005, -0.004]);
    ear.scale.set(0.45, 1.3, 0.85);
    g.add(ear);
  }
  g.add(face, back, nose, neck, cap, band, peak);
  return g;
}

/** Figure in the frame of a car; it looks along +z of `root`. */
export class Person {
  /** @param {{hip: number[], sitting: boolean, feet: number}} pose hip in the frame of root */
  constructor({ hip, sitting, feet }) {
    this.root = new Group();
    this.hip = new Vector3(...hip);
    const lean = sitting ? 0.02 : 0;
    const chest = this.hip.clone().add(new Vector3(0, 0.33, lean));
    const torso = part(new CapsuleGeometry(0.135, 0.27, 8, 20), cloth, [chest.x, chest.y - 0.03, chest.z]);
    torso.scale.set(1.22, 1.06, 0.82);
    const seat = part(new SphereGeometry(0.15, 18, 12), trousers, [this.hip.x, this.hip.y, this.hip.z]);
    seat.scale.set(1.12, 0.75, 0.95);
    this.head = head();
    this.head.position.copy(this.hip).add(new Vector3(0, 0.74, lean + 0.02));
    this.root.add(torso, seat, this.head);
    this.arms = [1, -1].map((side) => {
      const shoulder = this.hip.clone().add(new Vector3(side * 0.185, 0.47, lean));
      const a = { side, shoulder, upper: limb(0.055, 0.043, cloth), lower: limb(0.043, 0.032, cloth), hand: part(new SphereGeometry(0.042, 14, 10), glove) };
      a.hand.scale.set(0.85, 0.75, 1.15);
      const cap = part(new SphereGeometry(0.062, 14, 10), cloth, shoulder.toArray());
      this.root.add(cap, a.upper, a.upper.userData.ball, a.lower, a.lower.userData.ball, a.hand);
      this.reach(a, shoulder.clone().add(new Vector3(side * 0.05, -0.5, 0.05)));
      return a;
    });
    for (const side of [1, -1]) {
      const hipJoint = this.hip.clone().add(new Vector3(side * 0.09, -0.02, 0));
      const knee = sitting ? hipJoint.clone().add(new Vector3(side * 0.03, 0.03, 0.42)) : hipJoint.clone().add(new Vector3(0, (feet - hipJoint.y) / 2, 0.015));
      const foot = new Vector3(knee.x, feet + 0.07, sitting ? knee.z + 0.06 : knee.z - 0.02);
      const upper = limb(0.08, 0.058, trousers), lower = limb(0.057, 0.042, trousers);
      span(upper, hipJoint, knee);
      span(lower, knee, foot);
      const shoe = part(new CapsuleGeometry(0.042, 0.16, 6, 12), dark, [foot.x, feet + 0.04, foot.z + 0.06]);
      shoe.rotation.x = Math.PI / 2;
      this.root.add(upper, upper.userData.ball, lower, lower.userData.ball, shoe);
    }
  }

  /** Put a hand somewhere; the elbow hangs down and outward. @param {object} arm @param {Vector3} to in the frame of root */
  reach(arm, to) {
    const A = 0.285, B = 0.27;
    const d = to.clone().sub(arm.shoulder);
    const l = Math.min(d.length(), A + B - 0.01);
    d.normalize();
    const end = arm.shoulder.clone().addScaledVector(d, l);
    const along = (A * A - B * B + l * l) / (2 * l);
    const out = Math.sqrt(Math.max(A * A - along * along, 0));
    const pole = new Vector3(arm.side * 0.45, -1, -0.15);
    pole.addScaledVector(d, -pole.dot(d)).normalize();
    const elbow = arm.shoulder.clone().addScaledVector(d, along).addScaledVector(pole, out);
    span(arm.upper, arm.shoulder, elbow);
    span(arm.lower, elbow, end);
    arm.hand.position.copy(end).addScaledVector(d, 0.02);
  }
}

/** The driver sits at the desk of the leading cab with a hand on each handle. */
export class Driver extends Person {
  constructor() {
    super({ hip: [0.9, 2.06, 8.62], sitting: true, feet: 1.49 });
    this.at = {};
    this.root.name = 'driver';
  }

  /** Take the seat in a cab, or leave with null. */
  board(car) {
    this.car = car;
    if (!car) { this.root.removeFromParent(); return; }
    car.root.add(this.root);
    this.root.rotation.y = car.def.cab === 'rear' ? Math.PI : 0;
    this.root.updateMatrixWorld(true);
  }

  /** @param {{master_controller: number, brake_valve: number}} handles 0..1 */
  update(dt, handles) {
    const { cab } = this.car?.saloon ?? {};
    if (!cab) return;
    const v = new Vector3();
    const work = (arm, name) => {
      const at = this.at[name] = (this.at[name] ?? handles[name]) + (handles[name] - (this.at[name] ?? handles[name])) * Math.min(1, dt * 9);
      cab.set(name, at);
      cab.tip(name, at, v);
      this.reach(arm, this.root.worldToLocal(v.clone()).add(new Vector3(0, 0.02, -0.02)));
    };
    const [left, right] = this.arms;
    work(left, 'master_controller');
    work(right, 'brake_valve');
  }
}

/** The conductor stands at the side window of the rear cab. */
export class Conductor extends Person {
  constructor() {
    super({ hip: [0, 2.02, 0], sitting: false, feet: 1.18 });
    this.root.name = 'conductor';
  }

  board(car) {
    this.car = car;
    if (car) car.root.add(this.root); else this.root.removeFromParent();
  }

  /** @param {'L' | 'R'} side of the car where the platform is */
  side(side) {
    if (!this.car) return;
    const end = this.car.def.cab === 'front' ? 1 : -1;
    const s = side === 'L' ? 1 : -1;
    this.root.position.set(s * 0.95, 0, end * 8.86);
    this.root.rotation.y = s * Math.PI / 2;
  }
}
