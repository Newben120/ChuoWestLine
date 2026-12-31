// Pneumatic sliding doors: opening and closing follow curves read from video (data/interior.json, doorway.motion).

const LINE = { open: [[0, 0], [2, 1]], close: [[0, 1], [2, 0]], doorOffset: { range: [0, 0.1] } };

/** Smooth curve through points that never overshoots them (monotone cubic). */
function curve(points) {
  const n = points.length;
  const d = points.slice(1).map((p, i) => (p[1] - points[i][1]) / (p[0] - points[i][0]));
  const m = points.map((_, i) => {
    if (i === 0) return d[0] * 0.3;                          // air has to build up first
    if (i === n - 1) return 0;
    return d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]);
  });
  const at = (t) => {
    if (t <= points[0][0]) return points[0][1];
    if (t >= points[n - 1][0]) return points[n - 1][1];
    const i = points.findIndex((p) => p[0] > t) - 1;
    const [t0, y0] = points[i];
    const [t1, y1] = points[i + 1];
    const h = t1 - t0;
    const s = (t - t0) / h;
    return y0 * (1 + 2 * s) * (1 - s) ** 2 + m[i] * h * s * (1 - s) ** 2 + y1 * s * s * (3 - 2 * s) + m[i + 1] * h * s * s * (s - 1);
  };
  return { at, duration: points[n - 1][0] };
}

/**
 * Moves the doors of a set of cars.
 * Listeners get (type, detail): 'door:start' and 'door:end' with {carId, side, door, action: 'open' | 'close'},
 * 'doors:allClosed' with {side} when the last open door of that side has shut. No sound is played here; for that there is
 * 'door:signal' with {..., wait, at} when a door is told to move (it does so after `wait` seconds, from the place `at` seconds
 * into its movement), and 'door:cancel' when it is held where it is.
 */
export class DoorDriver {
  constructor(cars, motion = LINE) {
    this.cars = cars;
    this.curves = { open: curve(motion.open), close: curve(motion.close) };
    this.offset = motion.doorOffset?.range ?? LINE.doorOffset.range;
    this.lead = { open: motion.sound?.open.lead ?? 0, close: motion.sound?.close.lead ?? 0 };     // the chime comes first
    this.moves = new Map();              // 'carId/L1' -> movement
    this.cutout = { L: false, R: false };
    this.listeners = new Set();
  }

  /** @param {(type: string, detail: object) => void} listener @returns {() => void} call to stop listening */
  listen(listener) {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  #tell(type, detail) {
    for (const l of this.listeners) l(type, detail);
  }

  open(side, { centreOnly = false } = {}) {
    this.#cutout(side, centreOnly);
    this.#start(side, 'open', (door) => !centreOnly || door === 2);
  }

  close(side) {
    this.#start(side, 'close', () => true);
    if (this.closed(side) && !this.#moving(side)) this.#cutout(side, false);
  }

  /** Position without movement, for looking at a door half way. */
  set(side, open) {
    for (const [id, m] of [...this.moves]) if (m.side === side) this.#cancel(id);
    for (const car of this.cars) car.setDoors(side, open);
    this.#cutout(side, false);
  }

  #moving(side) {
    return [...this.moves.values()].some((m) => m.side === side);
  }

  #cancel(id) {
    const { car, side, door, action } = this.moves.get(id);
    this.moves.delete(id);
    this.#tell('door:cancel', { carId: car.id, side, door, action });
  }

  #cutout(side, on) {
    this.cutout[side] = on;
    this.showCutout();
  }

  /** The lamps, also of a saloon that was loaded since. */
  showCutout() {
    for (const side of ['L', 'R']) for (const car of this.cars) car.saloon?.setCutout(side, this.cutout[side]);
  }

  #start(side, action, takesPart) {
    const goal = action === 'open' ? 1 : 0;
    for (const car of this.cars) for (const [key, now] of car.opening) {
      const door = Number(key[1]);
      const id = `${car.id}/${key}`;
      if (key[0] !== side || !takesPart(door)) continue;
      const under = this.moves.get(id);
      if (under?.action === action) continue;
      if (now === goal) {                // there already, or called back before it moved
        if (under) this.#cancel(id);
        continue;
      }
      // Each door answers a moment later than another, differently every time and mostly by very little.
      const [a, b] = this.offset;
      const wait = a + (b - a) * Math.random() ** 2 + (under ? 0 : this.lead[action]);
      const at = this.#timeAt(action, now);
      this.moves.set(id, { car, side, door, action, wait, t: at });
      this.#tell('door:signal', { carId: car.id, side, door, action, wait, at });
    }
  }

  /** Where on the curve a door stands that turns back half way. */
  #timeAt(action, now) {
    const { at, duration } = this.curves[action];
    const rising = action === 'open';
    let t = 0;
    while (t < duration && (rising ? at(t) < now - 1e-4 : at(t) > now + 1e-4)) t += 0.01;
    return t;
  }

  /** @returns {boolean} true while a door moves */
  update(dt) {
    if (!this.moves.size) return false;
    for (const [id, m] of [...this.moves]) {
      let step = dt;
      if (m.wait > 0) {
        step = dt - m.wait;
        m.wait -= dt;
        if (step <= 0) continue;
      }
      const detail = { carId: m.car.id, side: m.side, door: m.door, action: m.action };
      if (!m.started) {
        m.started = true;
        this.#tell('door:start', detail);
      }
      m.t += step;
      const { at, duration } = this.curves[m.action];
      m.car.setDoor(m.side, m.door, at(m.t));
      if (m.t < duration) continue;
      this.moves.delete(id);
      this.#tell('door:end', detail);
      if (m.action === 'close' && this.closed(m.side)) {
        this.#cutout(m.side, false);
        this.#tell('doors:allClosed', { side: m.side });
      }
    }
    return true;
  }

  /** How far the widest open door of the side stands open, 0..1. */
  widest(side) {
    return Math.max(0, ...this.cars.flatMap((car) => [...car.opening].filter(([key]) => key[0] === side).map(([, v]) => v)));
  }

  /** @returns {boolean} all doors of the side are shut */
  closed(side) {
    return this.cars.every((car) => [...car.opening].every(([key, v]) => key[0] !== side || v === 0));
  }
}
