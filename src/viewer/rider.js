import { MathUtils, Quaternion, Vector3 } from 'three';
import { saloonSpace } from '../../vendor/k20/vehicle/index.js';
import { Feet } from './feet.js';
import { way } from './route.js';

// The visitor in a 211系: on foot through the saloon, over into the next car, into the cab, on a seat, and out again by an open door.
// Places are in the frame of the car: +x is its L side, +z the Nakatsugawa end. Where one can stand comes from data/interior.json.

const STAND = 1.6, SIT = 1.16;
const BODY = 0.2;                                     // half the width of a visitor
const COUPLING = 10;                                  // from the middle of a car to where it meets the next
const SKIN = 1.42, SILL = [1.4, 1.62];                // the inner face of the side; from the floor of the car to the platform
const OUT = 1.86;                                     // here the platform begins
const OPEN = 0.75;                                    // doors this far open can be gone through
const LEAF = { reach: 0.75, leave: 1.5, time: 0.8 };  // doors between the cars: metres at which they are opened and let go, seconds
const CUSHION = 1.58, BACK = [1.2, 1.96];             // seats: height, face and top of the back

const UP = new Vector3(0, 1, 0);
const TURN = new Quaternion();
const heading = (q) => { const v = new Vector3(0, 0, 1).applyQuaternion(q); return Math.atan2(v.x, v.z); };
const near = (v, [a, b]) => Math.max(a, Math.min(b, v));

export class Rider extends Feet {
  /** @param {object} interior data/interior.json of the vehicle @param {{doorCentres: number[], doorOpening: number}} side of its data/dimensions.json */
  constructor(interior, side) {
    super();
    Object.assign(this, { interior, side });
    this.free = side.doorOpening / 2 - 0.03 - BODY;    // to either side in a doorway
    this.most = 2.8;
    this.patience = 1.8;
    this.spaces = new Map();
    this.at = { x: 0, z: 0 };
    this.car = null;
    this.seat = null;
    this.leaves = new Map();                          // doors between cars and to the cabs, by the place in the unit: 0 = behind the first car
    this.people = () => [];                           // who else stands in the car, [x0, x1, z0, z1]
    this.sides = () => null;                          // the side with the platform and its height, while the doors are open there
    this.eye = new Vector3();
  }

  /** @param {object} car of a consist */
  space(car = this.car) {
    if (!this.spaces.has(car.id)) this.spaces.set(car.id, saloonSpace(this.interior, car.id, this.side));
    return this.spaces.get(car.id);
  }

  /** @param {object} car @param {{x: number, z: number, yaw: number, pitch?: number, zoom?: number, seat?: number}} place yaw in the frame of the car */
  enter(car, { x, z, yaw, pitch = -0.03, zoom = 1, seat = -1 }) {
    if (this.car?.unit !== car.unit) this.leaves.clear();
    this.car = car;
    Object.assign(this.at, { x, z });
    Object.assign(this.look, { yaw, pitch, zoom });
    this.seat = this.space().seats[seat] ?? null;
    this.goal = this.next = null;
    this.slip.set(0, 0, 0);
    this.rest();
    if (!this.seat && Math.abs(x) < SKIN) this.#push();
  }

  /** Step in from the platform. @param {Vector3} eye on the line @param {{yaw: number, pitch: number, zoom: number}} look on the line */
  board(car, eye, { yaw, pitch, zoom }, inward = false) {
    const p = this.local(eye, car), side = Math.sign(p.x), exit = this.#exit(p.z, car);
    const x = side * Math.min(Math.abs(p.x), OUT - 0.02), z = near(p.z, [exit.z - this.free, exit.z + this.free]);
    this.enter(car, { x, z, yaw: yaw - heading(car.quaternion), pitch, zoom });
    this.slip.set(p.x - x, p.y - this.#height - STAND, p.z - z);
    if (inward) this.path = [[exit.z, side * 0.95], [exit.z + (exit.z > 3 ? -0.5 : 0.5), side * 0.2]];
  }

  /** @param {Vector3} v on the line @returns {Vector3} in the frame of the car */
  local(v, car = this.car) {
    return v.clone().sub(car.position).applyQuaternion(TURN.copy(car.quaternion).invert());
  }

  /** Forget the train; its inner doors fall shut. */
  quit() {
    this.leaves.clear();
    this.car = this.seat = null;
    this.rest();
  }

  get sitting() { return Boolean(this.seat); }

  get inCab() {
    const { cab } = this.space();
    return Boolean(cab) && this.at.z * cab.end > cab.z * cab.end;
  }

  /** 0 in the car, 1 on the platform. */
  get openness() {
    return MathUtils.smoothstep(Math.abs(this.at.x), 1.15, OUT);
  }

  #exit(z, car = this.car) {
    return this.space(car).exits.reduce((a, b) => (Math.abs(b.z - z) < Math.abs(a.z - z) ? b : a));
  }

  /** Can one go through the door of this side? */
  #passable(side, door) {
    return this.sides()?.side === side && (this.car.doors.opening.get((side > 0 ? 'L' : 'R') + door) ?? 0) > OPEN;
  }

  get #height() {
    const { floor } = this.space(), yard = this.sides();
    return yard ? MathUtils.lerp(floor, yard.top, MathUtils.smoothstep(Math.abs(this.at.x), ...SILL)) : floor;
  }

  get ground() {
    const { x, z } = this.at;
    return Math.abs(z) > 9.45 || Math.abs(x) > 1.3 ? 'plate' : 'floor';
  }

  /** Doors inside the car: the key in `leaves`, and what it blocks. */
  #inner() {
    const { doors } = this.space(), k = this.car.unit.cars.indexOf(this.car);
    return Object.entries(doors).map(([end, block]) => ({ end, block, key: end === 'front' ? k - 1 : end === 'rear' ? k : `cab${this.car.index}`, z: (block[2] + block[3]) / 2 }));
  }

  /** The car behind a door, if there is one. */
  #beyond(end) {
    const { cars } = this.car.unit;
    return cars[cars.indexOf(this.car) + (end === 'front' ? -1 : 1)] ?? null;
  }

  /** Inner doors open before the visitor who walks up to them and close behind him. */
  #work(dt) {
    const { at, wish } = this, here = new Set();
    for (const { key, z, block, end } of this.#inner()) {
      if (end !== 'cab' && !this.#beyond(end)) continue;
      const d = Math.abs(at.z - z), side = Math.sign(z - at.z), leaf = this.leaves.get(key) ?? { open: 0, want: false };
      const mid = (block[0] + block[1]) / 2, toward = Math.abs(at.x - mid) < 0.62 && wish[1] * side > 0.3, ahead = d < LEAF.reach && toward;
      if (d < 1.3 && toward && Math.abs(wish[0]) < Math.abs(wish[1])) at.x += MathUtils.clamp(mid - at.x, -dt * 0.9, dt * 0.9);          // the passage is narrow
      if (ahead && !leaf.want) { leaf.want = true; this.slid?.(true); }
      if (leaf.want && d > LEAF.leave && Math.abs(at.z) < COUPLING - 0.6) { leaf.want = false; this.slid?.(false); }
      here.add(key);
      this.leaves.set(key, leaf);
    }
    for (const [key, leaf] of this.leaves) {
      if (!here.has(key)) leaf.want = false;
      leaf.open = MathUtils.clamp(leaf.open + (leaf.want ? dt : -dt) / LEAF.time, 0, 1);
    }
  }

  /** Set the inner doors of the cars as they are drawn. @param {(index: number) => import('../../vendor/k20/vehicle/car.js').Car} model */
  show(model) {
    const ease = (v) => v * v * (3 - 2 * v), { cars } = this.car.unit;
    cars.forEach((c, k) => {
      const car = model(c.index);
      if (!car?.saloon) return;
      for (const [end, key] of [['front', k - 1], ['rear', k]]) car.setGangwayDoor(end, ease(this.leaves.get(key)?.open ?? 0));
      if (this.space(c).cab) car.setCabPart('partition_door', ease(this.leaves.get(`cab${c.index}`)?.open ?? 0));
    });
  }

  #blocks() {
    const space = this.space(), { cab } = space, shut = this.#inner().filter(({ key }) => (this.leaves.get(key)?.open ?? 0) < OPEN).map((q) => q.block);
    const leaves = cab ? [...Object.values(cab.shut), ...((this.leaves.get(`cab${this.car.index}`)?.open ?? 0) > 0.1 ? [cab.leaves.partition_door] : [])] : [];
    return [...space.blocks, ...shut, ...leaves, ...this.people(this.car)];
  }

  /** Keep the visitor out of walls and furniture. @param {number} from x before this step */
  #push(from = this.at.x) {
    const { at } = this, space = this.space(), inner = space.x[1] - BODY;
    if (Math.abs(from) <= inner + 1e-6) {
      for (const [x0, x1, z0, z1] of this.#blocks()) {
        const dx = at.x - near(at.x, [x0, x1]), dz = at.z - near(at.z, [z0, z1]), d = Math.hypot(dx, dz);
        if (d >= BODY) continue;
        if (d > 1e-5) {
          at.x += dx * (BODY / d - 1);
          at.z += dz * (BODY / d - 1);
        } else {                                                               // the middle is inside: out by the nearest edge
          const [x, z] = [[x0 - BODY - at.x, 0], [x1 + BODY - at.x, 0], [0, z0 - BODY - at.z], [0, z1 + BODY - at.z]].reduce((a, b) => (Math.abs(b[0] + b[1]) < Math.abs(a[0] + a[1]) ? b : a));
          at.x += x;
          at.z += z;
        }
      }
      at.z = near(at.z, [space.z[0] + BODY, space.z[1] - BODY]);
    }
    const side = Math.sign(at.x) || 1, x = at.x * side, was = from * side;
    if (x <= inner) return;
    const exit = this.#exit(at.z), free = this.free, open = this.#passable(side, exit.door);
    if (was > inner + 1e-6) at.z = near(at.z, [exit.z - free, exit.z + free]);     // in the doorway
    else if (!open || Math.abs(at.z - exit.z) > free) at.x = inner * side;
  }

  /** Sit down on a seat of the car, or get up with null. */
  sit(seat) {
    const { at } = this, old = this.at.x, was = this.at.z, h = this.#high;
    this.seat = seat;
    if (seat) {
      Object.assign(at, { x: seat.x, z: seat.z });
      this.goal = seat.yaw + Math.PI;
    } else {
      at.x = MathUtils.clamp(at.x, -0.55, 0.55);
      this.goal = null;
      this.#push();
    }
    this.slip.set(old - at.x, h - this.#high, was - at.z);
    this.rest();
    this.next = null;
  }

  get #high() { return this.#height + (this.seat ? SIT : STAND); }

  /** The seat within reach, or null. */
  get chair() {
    if (this.seat || this.inCab) return null;
    let best = null, least = 1.15;
    for (const s of this.space().seats) {
      if (s.room === 'cab') continue;
      const d = Math.hypot(s.x - this.at.x, s.z - this.at.z);
      if (d < least) { least = d; best = s; }
    }
    return best;
  }

  /** Walk to the seat within reach and sit down. */
  goSit() {
    const seat = this.chair;
    if (!seat) return;
    if (!this.#route(Math.sign(seat.x) * 0.5, seat.z)) { this.sit(seat); return; }
    this.next = () => this.sit(seat);
  }

  /** What a look along a ray meets first. @param {Vector3} ray unit vector on the line */
  #aim(ray) {
    const space = this.space(), d = ray.clone().applyQuaternion(TURN.copy(this.car.quaternion).invert()), o = this.#local();
    let best = null;
    const meet = (t, what, test) => {
      if (!(t > 0.05) || (best && t >= best.t)) return;
      const p = o.clone().addScaledVector(d, t);
      if (test(p)) best = { t, p, ...what };
    };
    meet((space.floor - o.y) / d.y, { kind: 'floor' }, (p) => Math.abs(p.x) < SKIN);
    for (const side of [1, -1]) {
      meet((side * SKIN - o.x) / d.x, { kind: 'side', side }, () => true);
      for (const [x, y0, y1] of [[0.83, space.floor, CUSHION], [BACK[0], CUSHION, BACK[1]]]) meet((side * x - o.x) / d.x, { kind: 'seat', side }, (p) => p.y > y0 && p.y < y1 && this.#seat(p, side));
      meet((CUSHION - o.y) / d.y, { kind: 'seat', side }, (p) => p.x * side > 0.83 && p.x * side < 1.4 && this.#seat(p, side));
    }
    for (const { z, block, end } of this.#inner()) meet((z - o.z) / d.z, { kind: 'inner', end, z, x: (block[0] + block[1]) / 2 }, (p) => p.x > block[0] - 0.05 && p.x < block[1] + 0.05 && p.y < 3.06);
    for (const z of space.z) meet((z - o.z) / d.z, { kind: 'wall' }, () => true);
    return best;
  }

  /** The seat at a place. */
  #seat(p, side) {
    let best = null, least = 0.45;
    for (const s of this.space().seats) {
      if (s.room === 'cab' || s.x * side < 0) continue;
      const d = Math.abs(s.z - p.z);
      if (d < least) { least = d; best = s; }
    }
    return best;
  }

  /** Walk to what was tapped: a place on the floor, a seat, a door. @param {Vector3} ray unit vector on the line @returns {Vector3 | null} the place in the frame of the car */
  goTo(ray) {
    const hit = this.#aim(ray);
    if (!hit) return null;
    if (this.seat) {
      const same = hit.kind === 'seat' && this.#seat(hit.p, hit.side) === this.seat;
      if (same || hit.kind === 'side' || hit.kind === 'wall') return null;
      this.sit(null);
    }
    const { floor } = this.space();
    this.next = null;
    if (hit.kind === 'seat') {
      const seat = this.#seat(hit.p, hit.side);
      if (!this.#route(Math.sign(seat.x) * 0.5, seat.z)) return null;
      this.next = () => this.sit(seat);
      return new Vector3(Math.sign(seat.x) * 0.7, floor, seat.z);
    }
    if (hit.kind === 'inner') {
      const way = Math.sign(hit.z - this.at.z), to = this.#route(hit.x, hit.z - way * 0.45);
      if (to) this.path.push([hit.z + way * (hit.end === 'cab' ? 0.55 : 0.75), hit.x]);
      return to && new Vector3(hit.x, floor, hit.z);
    }
    if (hit.kind === 'side') return this.leave(hit);
    if (hit.kind !== 'floor' || !this.#route(hit.p.x, hit.p.z)) return null;
    const [z, x] = this.path.at(-1);
    return new Vector3(x, floor, z);
  }

  /** Walk out by an open door. @param {{p?: Vector3, side?: number}} [by] the door that was pointed at @returns {Vector3 | null} */
  leave({ p = null, side = this.sides()?.side } = {}) {
    if (!side) return null;
    if (this.seat) this.sit(null);
    const doors = this.space().exits.filter((e) => this.#passable(side, e.door) && (!p || Math.abs(e.z - p.z) < 0.7)).sort((a, b) => Math.abs(a.z - this.at.z) - Math.abs(b.z - this.at.z));
    if (!doors.length || !this.#route(side * 0.95, doors[0].z)) return null;
    this.path.push([doors[0].z, side * (OUT + 0.3)]);
    return new Vector3(side * 1.25, this.space().floor, doors[0].z);
  }

  #route(x, z) {
    const { at } = this, space = this.space(), inner = space.x[1] - BODY - 0.01, passed = new Set(this.#inner().map((q) => q.block));
    const blocks = [...this.#blocks()].filter((b) => !passed.has(b)).map(([x0, x1, z0, z1]) => [z0, z1, x0, x1]);
    this.path = way({ edge: () => [-inner, inner], blocks, room: BODY + 0.02, from: [at.z, at.x], to: [z, near(x, [-inner, inner])], use: [space.z[0] + BODY, space.z[1] - BODY], grid: 0.2 });
    this.stall = 0;
    return this.path.length > 0;
  }

  /** @returns {'out' | null} 'out' when the visitor stands on the platform */
  update(dt) {
    if (!dt || !this.car) return null;
    const { at, look } = this;
    if (this.seat && this.pushed && this.seat.room !== 'cab') this.sit(null);
    if (this.pushed) this.next = null;
    this.fade = this.seat ? 0.22 : 0.16;
    const [vx, vz] = this.steer(dt, at.x, at.z, ([z, x]) => [x, z]);
    if (this.goal !== null) {
      const off = Math.atan2(Math.sin(this.goal - look.yaw), Math.cos(this.goal - look.yaw));
      look.yaw += off * (1 - Math.exp(-dt / 0.22));
      if (Math.abs(off) < 0.01) this.goal = null;
    }
    this.#work(dt);
    const inner = this.space().x[1] - BODY, side = Math.sign(at.x) || 1;
    if (Math.abs(at.x) > inner + 1e-6 && !this.#passable(side, this.#exit(at.z).door)) at.x = side * Math.max(inner, Math.abs(at.x) - dt * 2.5);   // the doors close
    if (vx || vz) {
      const { x, z } = at, parts = Math.ceil(Math.hypot(vx, vz) * dt / 0.08);
      for (let i = 0; i < parts; i++) {
        const from = at.x;
        at.x += vx * dt / parts;
        at.z += vz * dt / parts;
        this.#push(from);
      }
      this.tread(dt, Math.hypot(at.x - x, at.z - z));
    }
    if (this.next && !this.path.length && this.pace < 0.9) this.next();
    if (Math.abs(at.x) >= OUT - 1e-3) return 'out';
    if (Math.abs(at.z) > COUPLING + 0.03) this.#over(at.z > 0 ? 'front' : 'rear');
    return null;
  }

  /** Over into the next car. */
  #over(end) {
    const car = this.#beyond(end);
    if (!car) { this.at.z = near(this.at.z, [-COUPLING, COUPLING]); return; }
    const old = this.car, move = (x, z) => this.local(new Vector3(x, 0, z).applyQuaternion(old.quaternion).add(old.position), car), p = move(this.at.x, this.at.z);
    const turn = heading(old.quaternion) - heading(car.quaternion), c = Math.cos(turn), s = Math.sin(turn), [vx, vz] = this.speed;
    this.path = this.path.map(([z, x]) => { const q = move(x, z); return [q.z, q.x]; });
    this.car = car;
    Object.assign(this.at, { x: p.x, z: p.z });
    this.look.yaw += turn;
    this.speed = [vx * c + vz * s, vz * c - vx * s];
  }

  #local() {
    return new Vector3(this.at.x, this.#high + this.bob, this.at.z).add(this.slip);
  }

  /** The eye on the line. */
  place() {
    return this.eye.copy(this.#local()).applyQuaternion(this.car.quaternion).add(this.car.position);
  }

  /** @param {Quaternion} q set to the view */
  face(q) {
    return q.copy(this.car.quaternion).multiply(TURN.setFromAxisAngle(UP, this.look.yaw + Math.PI));
  }

  /** The direction of the view on the line. */
  get yaw() { return this.look.yaw + heading(this.car.quaternion); }
}
