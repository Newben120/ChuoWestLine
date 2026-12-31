import { Matrix4, Quaternion, Vector3 } from 'three';

// Hanging straps as damped pendulums. A strap turns freely about its bar; along the bar only the belt twists a little.

const G = 9.81;
const LENGTH = 0.175;                   // from the bar to the centre of gravity of the ring
const LIMIT = 0.75;                     // radians; the belt meets the bar

const Y = new Vector3(0, 1, 0);
const ACROSS = new Quaternion();                                              // bar along x
const ALONG = new Quaternion().setFromAxisAngle(Y, Math.PI / 2);              // bar along z

export class StrapSway {
  /** @param {{at: Vector3, across: boolean}[]} straps places on the bars, in the frame of the car */
  constructor(straps) {
    this.straps = straps.map((s, i) => {
      const r = (k) => { const v = Math.sin((i + 1) * k) * 43758.5453; return v - Math.floor(v); };
      return {
        ...s,
        rest: (r(12.9898) - 0.5) * 0.02,                     // belts never hang quite alike
        twist: (r(78.233) - 0.5) * 0.14,
        rate: Math.sqrt(G / LENGTH) * (0.94 + 0.12 * r(39.425)),
        damping: 0.055 + 0.04 * r(93.989),
        a: 0, va: 0, b: 0, vb: 0,                            // swing about the bar, sideways tilt along it
      };
    });
    this.moving = false;
    this.m = new Matrix4();
    this.q = new Quaternion();
    this.p = new Quaternion();
    this.axis = { x: new Vector3(1, 0, 0), z: new Vector3(0, 0, 1) };
    this.one = new Vector3(1, 1, 1);
  }

  /**
   * @param {number} dt seconds
   * @param {{lateral?: number, longitudinal?: number, vertical?: number}} motion acceleration of the car in m/s²: +x, +z, +y
   * @returns {boolean} true while something moves
   */
  update(dt, { lateral = 0, longitudinal = 0, vertical = 0 } = {}) {
    const pushed = Math.abs(lateral) + Math.abs(longitudinal) + Math.abs(vertical) > 1e-3;
    if (!pushed && !this.moving) return false;
    const steps = Math.max(1, Math.ceil(dt / 0.008));
    const h = dt / steps;
    let energy = 0;
    for (const s of this.straps) {
      const swing = s.across ? -longitudinal : -lateral;      // push across the bar, in the frame of the strap
      const tilt = s.across ? lateral : -longitudinal;
      const g = (1 + vertical / G) * s.rate * s.rate;
      for (let i = 0; i < steps; i++) {
        s.va += (-g * Math.sin(s.a) - (swing / LENGTH) * Math.cos(s.a) - 2 * s.damping * s.rate * s.va) * h;
        s.a += s.va * h;
        if (Math.abs(s.a) > LIMIT) { s.a = Math.sign(s.a) * LIMIT; s.va *= -0.3; }
        const k = s.rate * 2.1;                               // the flat belt is stiff in its own plane
        s.vb += (-k * k * s.b - (tilt / LENGTH) * 0.6 - 2 * 0.16 * k * s.vb) * h;
        s.b += s.vb * h;
      }
      energy = Math.max(energy, Math.abs(s.a) + Math.abs(s.va) * 0.1 + Math.abs(s.b) + Math.abs(s.vb) * 0.05);
    }
    this.moving = pushed || energy > 0.0015;
    return true;
  }

  matrix(i) {
    const s = this.straps[i];
    this.q.copy(s.across ? ACROSS : ALONG);
    this.q.multiply(this.p.setFromAxisAngle(this.axis.x, s.a + s.rest));
    this.q.multiply(this.p.setFromAxisAngle(this.axis.z, s.b));
    this.q.multiply(this.p.setFromAxisAngle(Y, s.twist * 0.3));
    return this.m.compose(s.at, this.q, this.one);
  }
}
