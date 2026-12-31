import { Train } from './driver.js';

// One train of the timetable: the driver runs from stop to stop, the conductor works the doors and gives the signal to start.
// Times are seconds after midnight. Everything the visitor sees of it is a Consist (consist.js).

const PAUSE = { open: 1.4, close: 1.2, buzz: 1.6 };
const LEAST = 15;                        // the doors stay open this long even when the train is late
const LEAVE = 12;                        // from the first closing door to the first turn of the wheels

/** @typedef {{name: string, d: number, side: 'L' | 'R', arr?: number, dep?: number, pass?: boolean}} Stop d: place on the path of the middle of the train */

export class Service {
  /**
   * @param {Line} line @param {Consist} consist
   * @param {{run: object, path: string, dir: 1 | -1, vehicle: string, skill?: number, stops: Stop[], random?: () => number}} plan
   */
  constructor(line, consist, { run, path, dir, vehicle, skill = 1, stops, random = Math.random }) {
    Object.assign(this, { line, consist, run, dir, vehicle });
    this.path = line.paths.get(path);
    this.pathId = path;
    this.way = line.way(this.path, dir, consist.total, vehicle);
    this.stops = stops.map((s) => ({ ...s, u: this.way.place(s.d) + consist.total / 2 }));
    this.train = new Train(line.operation, { vehicle, skill, random });
    this.train.run(this.way);
    this.listeners = new Set();
    this.at = -1;                        // the stop left last
    this.now = 0;
    this.phase = 'waiting';
  }

  listen(f) {
    this.listeners.add(f);
    return () => this.listeners.delete(f);
  }

  #tell(type, detail) {
    this.listeners.forEach((f) => f(type, detail, this));
  }

  /** Stand at a stop with the doors open. */
  stand(index, now) {
    const { train, consist } = this;
    this.now = now;
    this.at = index;
    Object.assign(train, { u: this.stops[index].u, speed: 0, notch: 0, brake: 3, bc: train.pressure[3], pull: 0, going: false, braking: false });
    consist.setDoors('both', 0);
    consist.setDoors(this.stops[index].side, 1);
    this.#to('boarding');
    this.since = now - LEAST;
    this.place();
    this.#tell('stop', this.stops[index]);
  }

  /** Come in at the end of the line, already running. */
  enter(now, speed) {
    const { train } = this;
    this.now = now;
    Object.assign(train, { u: this.consist.total, speed: Math.min(speed, train.ceiling(this.consist.total)), brake: 0, bc: 0, notch: 0, pull: 0 });
    this.#run(0);
    this.place();
  }

  /** Put the running train somewhere. @param {number} u place of its leading end @param {number} speed km/h */
  put(u, speed) {
    const next = this.stops.findIndex((s) => s.u > u);
    this.at = next < 0 ? this.stops.length - 1 : next - 1;
    this.consist.setDoors('both', 0);
    Object.assign(this.train, { u, speed, brake: 0, bc: 0, notch: 0, pull: 0 });
    this.#run(this.at + 1);
    this.place();
  }

  /** Runs to the next place where it stops, or out of the picture. */
  #run(from) {
    let k = from;
    while (this.stops[k]?.pass) k++;
    this.goal = k;
    const stop = this.stops[k];
    this.train.cap = this.run.caps?.[k] ?? Infinity;
    this.train.depart(stop ? stop.u : this.way.length + 400);
    this.#to('running');
  }

  /** The stop the train stands at or runs to. */
  get next() {
    return this.stops[this.phase === 'running' ? this.goal : this.at] ?? null;
  }

  /** Place of the end on the Nakatsugawa side. */
  get front() {
    return this.dir > 0 ? this.train.u : this.way.place(this.train.u) + this.consist.total;
  }

  /** The whole train has left the section. */
  get gone() {
    return this.phase === 'running' && this.goal >= this.stops.length && this.train.u >= this.way.length;
  }

  place(dt = 0) {
    this.consist.place(this.path, this.front, this.train.speed / 3.6, dt);
  }

  /** @param {number} dt seconds @param {boolean} [seen] false: nobody looks, the doors need not move */
  update(dt, seen = true) {
    const { train, consist } = this;
    this.now += dt;
    train.update(dt);
    this.clock += dt;
    const stop = this.stops[this.at];
    switch (this.phase) {
      case 'running':
        while (this.stops[this.at + 1]?.pass && train.u > this.stops[this.at + 1].u) this.at += 1;
        if (!train.going && this.goal < this.stops.length) {
          this.at = this.goal;
          this.#to('arrived');
          this.#tell('stop', this.stops[this.at]);
        }
        break;
      case 'arrived':
        if (this.clock > PAUSE.open) {
          if (seen) consist.openDoors(stop.side); else consist.setDoors(stop.side, 1);
          this.since = this.now;
          this.#to('boarding');
        }
        break;
      case 'boarding':
        if (stop.dep !== undefined && this.now >= stop.dep - LEAVE + 4 && this.now > this.since + LEAST) {
          if (seen) consist.closeDoors(stop.side); else consist.setDoors(stop.side, 0);
          this.#to('closing');
        }
        break;
      case 'closing':
        if (this.clock > 1 && consist.doors.closed(stop.side)) this.#to('checking');
        break;
      case 'checking':                                   // the conductor looks along the train
        if (this.clock > PAUSE.close && !this.held) {                      // held: the signal is at stop (signals.js)
          this.#tell('buzzer');
          this.#to('buzzer');
        }
        break;
      case 'buzzer':
        if (this.clock > PAUSE.buzz) this.#run(this.at + 1);
        break;
      default:
    }
    consist.doors.update(dt);
    this.place(dt);
  }

  /** Let time pass without a picture. */
  skip(seconds) {
    for (let left = seconds; left > 0 && !this.gone; left -= 0.5) this.update(Math.min(0.5, left), false);
  }

  /** What is felt in the train, m/s²: along it, and in curves beyond the cant. */
  motion() {
    const d = this.front - this.consist.total / 2;
    const v = this.train.speed / 3.6;
    const lateral = v < 1 ? 0 : -this.path.curvature(d) * v * v - this.path.at(d).roll * 9.8;
    return { longitudinal: (this.train.acceleration / 3.6) * this.dir, lateral, vertical: 0 };
  }

  #to(phase) {
    this.phase = phase;
    this.clock = 0;
  }

  /** Text for the display. */
  get status() {
    const { phase, train } = this;
    if (phase === 'running') return train.braking ? '停車ブレーキ' : train.notch ? '力行' : train.brake ? '減速' : '惰行';
    if (phase === 'boarding') return '停車中・扉開';
    if (phase === 'closing') return '扉を閉める';
    if (phase === 'buzzer') return '発車合図';
    return '停車中';
  }
}
