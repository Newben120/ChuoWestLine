// Movement of a train and the driver (an NPC) who works its handles.
// Everything runs in the direction of travel: u grows as the train goes. Speeds in km/h, accelerations in km/h/s.

import { toward } from './signals.js';

const KMH = 3.6;
const GRADE = 1 / 31;                    // km/h/s per permille
const STEP = 1 / 30;
const PLAN = 1.9;                        // slowing down for a curve
const AHEAD = 10;                        // metres between two entries of the speed table

const mix = (a, b, f) => a + (b - a) * f;

/** Running resistance on level track, estimated. */
const resistance = (v) => (1.9 + 0.012 * v + 0.00035 * v * v) / 31;

export class Train {
  /** @param {object} operation data/operation.json @param {{random?: () => number, skill?: number}} options skill 1 = stops in one go, 0 = has to brake again and again */
  constructor(operation, { vehicle = '211-5000', random = Math.random, skill = 1 } = {}) {
    this.pressure = Object.values(operation.brake.bcPressure['211-5000'].steps);
    this.slowing = Object.values(operation.brake.decelerationPerStep.steps);
    this.traction = operation.traction.vehicles?.[vehicle] ?? operation.traction;
    this.random = random;
    this.skill = skill;
    this.speed = 0;
    this.notch = 0;                      // 0..5
    this.brake = 3;                      // 0 = released, 1..7, 8 = emergency
    this.bc = this.pressure[3];
    this.pull = 0;
    this.acceleration = 0;
    this.u = 0;
    this.rest = 0;
    this.since = 9;                      // since a handle was moved last
    this.wish = null;
    this.guess = 0;
    this.cap = Infinity;                 // slower than allowed, not to be early
  }

  /**
   * @param {{limit: (u: number) => number, grade: (u: number) => number, length: number}} way in the direction of travel, u of the leading end
   */
  run(way) {
    this.way = way;
    const n = Math.ceil(way.length / AHEAD) + 1;
    const top = Array.from({ length: n }, (_, i) => way.limit(i * AHEAD));
    for (let i = n - 2; i >= 0; i--) top[i] = Math.min(top[i], Math.sqrt(top[i + 1] ** 2 + 2 * PLAN * KMH * AHEAD));
    this.top = top;
  }

  ceiling(u) {
    const k = Math.min(Math.max(u / AHEAD, 0), this.top.length - 1.001);
    const i = Math.floor(k);
    return mix(this.top[i], this.top[i + 1], k - i);
  }

  /** Go to the next stop. @param {number} stop u of the leading end */
  depart(stop) {
    this.stop = stop;
    this.going = true;
    this.braking = false;
    this.guess = 0;
  }

  update(dt) {
    this.rest += dt;
    while (this.rest >= STEP) {
      this.rest -= STEP;
      this.#drive();
      this.#move(STEP);
    }
  }

  #move(dt) {
    const target = this.pressure[this.brake];
    const rate = target > this.bc ? 2.6 : 2.0;
    this.bc += (target - this.bc) * Math.min(1, rate * dt);
    if (Math.abs(target - this.bc) < 0.5) this.bc = target;
    const v = this.speed;
    const { start, constantTo, fieldTo, notches } = this.traction;
    let pull = 0;
    if (this.notch) {
      const { to, part } = notches[this.notch - 1];
      pull = start * part * (v < constantTo ? 1 : v < fieldTo ? constantTo / v : (constantTo * fieldTo) / v ** 2) * Math.min(1, Math.max(0, (to + 3 - v) / 6));
    }
    this.pull += Math.max(-1.6 * dt, Math.min(0.9 * dt, pull - this.pull));
    const drag = resistance(v);
    let a = this.pull - this.way.grade(this.u) * GRADE;
    const hold = this.#slow(this.bc) + (v > 0 ? drag : 0.1);
    if (v < 0.02 && Math.abs(a) <= hold) {
      this.speed = 0;
      a = 0;
    } else {
      a -= hold * Math.sign(v || a);
      this.speed = Math.max(0, v + a * dt);
      if (this.speed === 0) a = 0;
    }
    this.acceleration = a;
    this.u += (this.speed + v) / 2 / KMH * dt;
    this.since += dt;
  }

  #slow(bc) {
    const { pressure: p, slowing: s } = this;
    let i = 1;
    while (i < p.length - 1 && p[i] < bc) i++;
    return mix(s[i - 1], s[i], (bc - p[i - 1]) / (p[i] - p[i - 1]));
  }

  #hand(notch, brake, pause = 0.45) {
    if (this.since < pause || (notch === this.notch && brake === this.brake)) return;
    // one handle after the other, the brake one step at a time when it is released
    if (notch !== this.notch) this.notch += notch < this.notch ? notch - this.notch : 1;
    else this.brake = brake;
    this.since = 0;
  }

  #drive() {
    if (!this.going) {
      this.#hand(0, this.speed > 0 ? this.brake : 3);
      return;
    }
    const v = this.speed;
    const left = this.stop - this.u;
    if (this.braking) {
      this.#halt(v, left);
      return;
    }
    const slope = (this.way.grade(this.u) + this.way.grade(Math.min(this.u + left, this.way.length))) / 2;
    this.help = resistance(v) * 0.6 + slope * GRADE;                         // what slows the train besides the brake; the driver knows the line
    const plan = this.slowing[4] * mix(0.78, 0.86, this.skill) + this.help;
    const need = v * v / (2 * plan * KMH) + v / KMH * 1.1;                  // way to the stop, with the time the brake takes to bite
    if (left < need && !(this.signal?.u < this.stop)) {
      this.braking = true;
      this.#hand(0, 4, 0);
      return;
    }
    const { signal } = this;                                                // set by signals.js: where to stop, and the speed past a signal at caution
    const top = Math.min(this.ceiling(this.u), this.ceiling(this.u + v / KMH * 1.2), this.cap, signal ? Math.min(signal.top, toward(signal.u - this.u - v / KMH * 1.5)) : Infinity);
    if (top < 1 && v < 1) { this.#hand(0, 3); return; }
    if (v > top + 0.8) {
      const n = v > top + 5 ? 4 : v > top + 2.5 ? 3 : 2;
      this.#hand(0, Math.max(this.brake, n));
    } else if (this.brake && v < top - 1) this.#hand(0, this.brake - 1);
    else if (!this.brake || v < 1) {
      const soon = left < need + v / KMH * 9;                                // no more power shortly before the brake
      const again = this.notch || v < 1 ? 1.5 : 11;
      if (this.brake) this.#hand(0, 0, 0.2);
      else if (v > top - again || soon) this.#hand(0, 0);
      else this.#hand(5, 0, this.notch < 2 ? 0.9 : 0.6);
    }
  }

  /** Coming to a stand: a good driver brakes once with step 4 and releases one step at a time. */
  #halt(v, left) {
    if (v === 0) {
      this.going = this.braking = false;
      this.#hand(0, 3, 0);
      this.missed = left;
      return;
    }
    const wrong = 1 + this.guess * (1 - this.skill) * 0.34;
    const help = resistance(v) + this.way.grade(this.u) * GRADE;
    const s = this.slowing.map((b) => b + help);
    const n = this.brake;
    const lag = 0.5;                                                         // the brake follows the handle this much later
    const then = Math.max(v - s[n] * lag, 0);
    const way = Math.max(left * wrong - (v + then) / 2 / KMH * lag, 0.05);
    const a = then * then / (2 * way * KMH);                                 // what it takes to stop there
    const ease = mix(1, n === 2 ? 0.97 : 0.94, this.skill);
    let next = n;
    if (a > s[n] * mix(1.08, 1.25, this.skill) && v > 2) next = Math.min(n + 1 + (a > s[Math.min(n + 1, 7)] * 1.15 ? 1 : 0), 7);
    else if (n > 1 && a <= s[n - 1] * ease) next = n - 1;
    else if (n === 1 && this.skill < 0.6 && a < s[1] * 0.45 && left > 6) next = 0;
    if (next !== n && this.since > mix(1.3, 0.8, this.skill)) {
      this.#hand(0, next, 0);
      this.guess = this.random() * 2 - 1;
    } else if (this.notch) this.#hand(0, n);
  }
}

/** Speed allowed on a curve. @param {[number, number][]} table radius, speed */
export function curveLimit(curvature, table, max, over = 0) {
  const r = 1 / Math.max(Math.abs(curvature), 1e-6);
  const row = table.find(([radius]) => r < radius * 1.06);                  // the radius that comes out of the map is not exact
  if (!row) return max;
  const i = table.indexOf(row);
  return Math.min(max, (i ? table[i - 1][1] : 35) + over);
}
