import { Train } from './driver.js';

// One journey: the driver runs from stop to stop, the conductor works the doors and gives the signal to start.

const PAUSE = { open: 1.4, close: 1.2, buzz: 1.6, start: 1.3 };
const DWELL = 20;

export class Service {
  /**
   * @param {Line} line @param {TrainSet} set
   * @param {{path: string, dir?: 1 | -1, vehicle: string, skill?: number}} options
   */
  constructor(line, set, { path, dir = 1, vehicle, skill = 1 }) {
    Object.assign(this, { line, set, dir, skill });
    this.path = line.paths.get(path);
    this.way = line.way(this.path, dir, set.total, vehicle);
    const stops = line.stops(this.path);
    // Middle of the train at the middle of the platform until the stop marks are known.
    this.stops = (dir > 0 ? stops : stops.reverse()).map((s) => ({ ...s, u: this.way.place(s.d) + set.total / 2 }));
    this.train = new Train(line.operation, { skill });
    this.train.run(this.way);
    this.listeners = new Set();
    this.jump(0);
  }

  listen(f) {
    this.listeners.add(f);
  }

  #tell(type, detail) {
    this.listeners.forEach((f) => f(type, detail));
  }

  /** Stand at a stop with the doors open. */
  jump(index) {
    const { train, set } = this;
    this.at = index;
    Object.assign(train, { u: this.stops[index].u, speed: 0, notch: 0, brake: 3, bc: train.pressure[3], pull: 0, going: false, braking: false });
    set.formation.setDoors('both', 0);
    set.formation.setDoors(this.stops[index].side, 1);
    this.phase = 'boarding';
    this.clock = DWELL - 8;
    this.place();
    this.#tell('stop', this.stops[index]);
  }

  /** The stop the train stands at or runs to. */
  get next() {
    return this.stops[this.phase === 'running' ? this.at + 1 : this.at];
  }

  /** Place of the end on the Nakatsugawa side. */
  get front() {
    return this.dir > 0 ? this.train.u : this.way.place(this.train.u) + this.set.total;
  }

  place() {
    this.set.place(this.path, this.front);
  }

  update(dt) {
    const { train, set } = this;
    const { formation } = set;
    train.update(dt);
    this.clock -= dt;
    const side = this.stops[this.at].side;
    switch (this.phase) {
      case 'running':
        if (!train.going) {
          this.at += 1;
          this.#to('arrived', PAUSE.open);
          this.#tell('stop', this.stops[this.at]);
        }
        break;
      case 'arrived':
        if (this.clock < 0) {
          formation.openDoors(side);
          this.#to('boarding', DWELL);
        }
        break;
      case 'boarding':
        if (this.clock < 0) {
          if (this.at === this.stops.length - 1) {
            this.#tell('end');
            this.#to('ended', Infinity);
          } else {
            formation.closeDoors(side);
            this.#to('closing', 1);
          }
        }
        break;
      case 'closing':
        if (this.clock < 0 && formation.doors.closed(side)) this.#to('checking', PAUSE.close);
        break;
      case 'checking':                                   // the conductor looks along the train
        if (this.clock < 0) {
          this.#tell('buzzer');
          this.#to('buzzer', PAUSE.buzz);
        }
        break;
      case 'buzzer':
        if (this.clock < 0) {
          train.depart(this.stops[this.at + 1].u);
          this.#to('running', 0);
        }
        break;
      default:
    }
    this.place();
    const speed = (train.speed / 3.6) * this.dir;
    return formation.update(dt, { speed, motion: { longitudinal: (train.acceleration / 3.6) * this.dir, lateral: this.#lateral(), vertical: 0 } });
  }

  /** What is felt of a curve beyond the cant, m/s² to the left. */
  #lateral() {
    const d = this.front - this.set.total / 2;
    const v = this.train.speed / 3.6;
    if (v < 1) return 0;
    const p = this.path.at(d);
    return -this.path.curvature(d) * v * v - p.roll * 9.8;
  }

  #to(phase, clock) {
    this.phase = phase;
    this.clock = clock;
  }

  /** Text for the display. */
  get status() {
    const { phase, train, at, stops } = this;
    if (phase === 'running') return train.braking ? '停車ブレーキ' : train.notch ? '力行' : train.brake ? '減速' : '惰行';
    if (phase === 'ended') return '終点';
    if (phase === 'boarding') return '停車中・扉開';
    if (phase === 'buzzer') return '発車合図';
    return at === stops.length - 1 ? '到着' : '停車中';
  }
}
