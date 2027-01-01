import { MathUtils, Vector3 } from 'three';

// What walking on a platform and walking in a train have in common: keys and stick, pace, steps, the way to a place that was tapped.

const PACE = 1.7, HURRY = 4;
const START = 0.13, STOP = 0.09;                     // seconds to reach a speed and to lose it
const keys = new Set();

addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, dialog')) return;
  if (!/^(Arrow|Key[WASDQE]$|Shift)/.test(e.code) || e.ctrlKey || e.metaKey || e.altKey) return;
  keys.add(e.code);
  if (Feet.walking && e.code.startsWith('Arrow')) e.preventDefault();
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());

const held = (...codes) => codes.some((c) => keys.has(c));

export class Feet {
  static walking = false;                             // somebody is on foot
  static stick = [0, 0];                              // right, ahead: up to 1 for walking, beyond that for running

  constructor() {
    this.most = HURRY;
    this.speed = [0, 0];                              // along x and z of the ground walked on
    this.wish = [0, 0];
    this.phase = 0;                                   // in steps
    this.pace = 0;                                    // metres per second made good
    this.path = [];                                   // corners of the way to the place that was tapped
    this.patience = 0.9;                              // seconds of standing still on the way before it is given up
    this.slip = new Vector3();                        // what is left of a jump of the eye, which fades away
    this.fade = 0.14;
    this.stepped = () => {};
    this.look = { yaw: 0, pitch: 0, zoom: 1 };
  }

  rest() {
    this.speed = [0, 0];
    this.wish = [0, 0];
    this.pace = 0;
    this.path = [];
  }

  /** Is there a push on the stick or a key? */
  get pushed() {
    return Math.hypot(...Feet.stick) > 0.1 || held('KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown');
  }

  /** Turn by the keys and work out where the visitor wants to go. @param {number} x @param {number} z where he is @param {(corner: number[]) => [number, number]} place of a corner of the way
   * @returns {[number, number]} wished speed; (sin yaw, cos yaw) is ahead */
  steer(dt, x, z, place) {
    const { look } = this;
    const turn = (held('ArrowLeft', 'KeyQ') ? 1 : 0) - (held('ArrowRight', 'KeyE') ? 1 : 0);
    this.turn = (this.turn ?? 0) + (turn * 1.9 - (this.turn ?? 0)) * (1 - Math.exp(-dt / 0.08));
    look.yaw += this.turn * dt / look.zoom;
    this.slip.multiplyScalar(Math.exp(-dt / this.fade));
    let [right, ahead] = Feet.stick, pace = 0, wish = [0, 0];
    const push = Math.hypot(right, ahead);
    right += (held('KeyD') ? 1 : 0) - (held('KeyA') ? 1 : 0);
    ahead += (held('KeyW', 'ArrowUp') ? 1 : 0) - (held('KeyS', 'ArrowDown') ? 1 : 0);
    const l = Math.hypot(right, ahead);
    if (l > 0.1) {
      this.path = [];
      const p = push ? l : 1;
      pace = held('ShiftLeft', 'ShiftRight') ? this.most : p < 1 ? MathUtils.lerp(0.35, PACE, (p - 0.1) / 0.9) : MathUtils.lerp(PACE, this.most, MathUtils.clamp((p - 1.15) / 0.35, 0, 1));
      const { yaw } = look;
      wish = [(Math.sin(yaw) * ahead - Math.cos(yaw) * right) / l * pace, (Math.cos(yaw) * ahead + Math.sin(yaw) * right) / l * pace];
    } else if (this.path.length) {
      const [tx, tz] = place(this.path[0]), dx = tx - x, dz = tz - z, d = Math.hypot(dx, dz);
      let rest = d;
      for (let i = 1; i < this.path.length; i++) rest += Math.hypot(this.path[i][0] - this.path[i - 1][0], this.path[i][1] - this.path[i - 1][1]);
      pace = MathUtils.clamp(0.7 + rest * 0.55, 0.7, rest > 14 ? Math.min(3, this.most) : PACE);
      this.stall = this.pace < 0.25 ? (this.stall ?? 0) + dt : 0;
      if (d < (this.path.length > 1 ? 0.3 : 0.12)) this.path.shift(); else if (this.stall > this.patience) this.path = []; else wish = [dx / d * pace, dz / d * pace];
    }
    this.wish = wish;
    const ease = 1 - Math.exp(-dt / (pace ? START : STOP));
    this.speed = this.speed.map((v, i) => v + (wish[i] - v) * ease);
    if (Math.hypot(...this.speed) < 0.04) {
      this.speed = [0, 0];
      this.pace = 0;
      if (!pace) this.phase = Math.floor(this.phase) + 0.55;
    }
    return this.speed;
  }

  /** Count the steps. @param {number} way metres made good */
  tread(dt, way) {
    const v = way / dt, before = Math.floor(this.phase);
    this.pace += (v - this.pace) * Math.min(1, dt / 0.1);
    this.phase += way / (0.43 + 0.205 * v);
    if (Math.floor(this.phase) > before && v > 0.15) this.stepped({ ground: this.ground, pace: this.pace, foot: before % 2 ? 1 : -1 });
  }

  /** The head goes up and down with the steps. @returns {number} metres */
  get bob() {
    return this.calm ? 0 : Math.min(1, this.pace / 1.2) * (0.008 + 0.0035 * this.pace) * (Math.abs(Math.sin(this.phase * Math.PI)) - 0.5);
  }
}
