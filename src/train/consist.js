import { Matrix4, Quaternion, Vector3 } from 'three';
import { DoorDriver } from '../../vendor/k20/vehicle/index.js';

// A train as it stands in the timetable: units coupled one behind the other, each made of cars of one kind of vehicle.
// Whether a unit is shown by the full model, the light one or a mere box is decided by the fleet (fleet.js).

const FROM = new Matrix4(), X = new Vector3(), Y = new Vector3(), Z = new Vector3(), ONE = new Vector3(1, 1, 1);
const TURN = new Quaternion();
const TILT = { a4: { most: 5 * Math.PI / 180, lag: 0.9 } };                // 383系: the body leans into the curve

/** Doors of one car, as the driver of the doors sees them. */
class Doors {
  constructor(id, layout) {
    this.id = id;
    this.opening = new Map(layout.map((k) => [k, 0]));
    this.changed = true;
  }

  setDoor(side, number, open) {
    this.opening.set(side + number, open);
    this.changed = true;
  }

  setDoors(side, open) {
    for (const k of this.opening.keys()) if (k[0] === side) this.setDoor(side, k[1], open);
  }

  widest(side) {
    let w = 0;
    for (const [k, v] of this.opening) if (k[0] === side) w = Math.max(w, v);
    return w;
  }
}

const LAYOUT = { k20: ['L1', 'L2', 'L3', 'R1', 'R2', 'R3'], a4: ['L1', 'R1'] };

export class Consist {
  /**
   * @param {{stock: string, cars: number[]}[]} units from the Nakatsugawa end
   * @param {Map<string, import('./stock.js').Stock>} stocks @param {object} motion of the doors
   */
  constructor(units, stocks, motion) {
    let at = 0;
    this.cars = [];
    this.units = units.map(({ stock, cars }, n) => {
      const unit = { stock: stocks.get(stock), kind: stock, cars: [], body: null, first: at };
      for (const index of cars) {
        const { id, length, bogies } = unit.stock.cars[index];
        const car = {
          unit, index, id, length, bogies, middle: at + length / 2, position: new Vector3(), quaternion: new Quaternion(), matrix: new Matrix4(), yaw: [0, 0], lean: 0,
          doors: new Doors(`${n}/${id}`, LAYOUT[stock]),
        };
        unit.cars.push(car);
        this.cars.push(car);
        at += length;
      }
      unit.length = at - unit.first;
      return unit;
    });
    this.total = at;
    this.doors = new DoorDriver(this.cars.map((c) => c.doors), motion);
  }

  /** @param {Path} path @param {number} front place of the end on the Nakatsugawa side, metres along the path @param {number} speed m/s, to lean @param {number} dt */
  place(path, front, speed = 0, dt = 0) {
    this.path = path;
    this.front = front;
    for (const car of this.cars) {
      const mid = front - car.middle;
      const a = path.at(mid + car.bogies[0]), b = path.at(mid + car.bogies[1]);
      const roll = (a.roll + b.roll) / 2;
      const w = -car.bogies[1] / (car.bogies[0] - car.bogies[1]);                // the middle of the car is not always half way
      Z.set(a.x - b.x, a.y - b.y, a.z - b.z).normalize();
      X.set(Z.z, 0, -Z.x).normalize();
      Y.crossVectors(Z, X);
      const yaw = Math.atan2(Z.x, Z.z);
      car.quaternion.setFromRotationMatrix(FROM.makeBasis(X, Y, Z)).premultiply(TURN.setFromAxisAngle(Z, -roll));   // positive roll raises the right side
      car.position.set(a.x * w + b.x * (1 - w), a.y * w + b.y * (1 - w), a.z * w + b.z * (1 - w));
      car.matrix.compose(car.position, car.quaternion, ONE);
      [a, b].forEach((p, i) => {
        const turn = Math.atan2(p.tx, p.tz) - yaw;
        car.yaw[i] = Math.atan2(Math.sin(turn), Math.cos(turn));
      });
      const tilt = TILT[car.unit.kind];
      if (tilt) {
        const felt = path.curvature(mid) * speed * speed / 9.8 + roll;            // + = pushed to the left
        const goal = Math.max(-tilt.most, Math.min(tilt.most, felt * 0.9));
        car.lean += (goal - car.lean) * (dt ? Math.min(1, dt / tilt.lag) : 1);
      }
    }
  }

  /** Middle of the train on the ground of the line. */
  middle(out = {}) {
    return this.path.at(this.front - this.total / 2, out);
  }

  distance(eye) {
    let d = Infinity;
    for (const c of this.cars) d = Math.min(d, c.position.distanceTo(eye));
    return d;
  }

  openDoors(side) { this.doors.open(side); }

  closeDoors(side) { this.doors.close(side); }

  setDoors(side, open) {
    for (const s of side === 'both' ? ['L', 'R'] : [side]) this.doors.set(s, open);
  }
}

const CARS = { 4: [0, 1, 2, 3], 3: [0, 1, 3], 2: [0, 3] };                  // 3両 = K100 formation; 2両 stands for the 313系1300番台

/** Units shown for a train until its own vehicles are made. @param {{stock: string, sets?: string[]}} run of data/timetable.json */
export function substitute(run) {
  if (run.stock === 'a4') return [{ stock: 'a4', cars: [0, 1, 2, 3, 4, 5] }];
  return run.sets.map((s) => ({ stock: 'k20', cars: CARS[s.split('/')[1]] }));
}
