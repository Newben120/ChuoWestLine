import { Group } from 'three';
import { Car } from './car.js';
import { DisplaySet } from './displays.js';
import { DoorDriver } from './doors.js';
import { loadCarModel, VehicleLoadError } from './glb.js';

/** Control state handed to `update`. Only `speed` and `motion` are used here; other modules such as sound may read the rest. */
/** @typedef {{lateral?: number, longitudinal?: number, vertical?: number}} Motion acceleration of the cars in m/s² (+x, +z, +y) */
/** @typedef {{speed?: number, step?: number, motion?: Motion, notch?: number, brake?: number, mainCircuit?: unknown}} DriveState */

const ends = (state) => (typeof state === 'object' && state !== null ? state : { front: state, rear: state });

/** A coupled set of cars with synchronised controls. Add `group` to any scene. */
export class Formation {
  /**
   * @param {object} definition contents of data/formation.json
   * @param {Car[]} cars loaded cars; may be fewer than the definition lists
   * @param {DisplaySet} displays
   */
  constructor(definition, cars, displays, { carLength = 20, doorMotion } = {}) {
    this.definition = definition;
    this.cars = cars;
    this.displays = displays;
    this.group = new Group();
    this.group.name = `formation_${definition.set}`;
    const lengths = definition.cars.map((c) => c.length ?? carLength);
    let z = lengths.reduce((a, b) => a + b, 0) / 2;
    definition.cars.forEach((def, i) => {
      const car = cars.find((c) => c.id === def.id);
      if (car) {
        car.root.position.set(0, 0, z - lengths[i] / 2);
        this.group.add(car.root);
      }
      z -= lengths[i];
    });
    for (const car of cars) {
      for (const mesh of car.displays.side) displays.attach(mesh, car.def.sideDisplay);
      for (const mesh of car.displays.front) displays.attach(mesh, 'front');
    }
    this.doors = new DoorDriver(cars, doorMotion);
    const any = (key) => cars.some((c) => c.capabilities[key]);
    this.capabilities = {
      doors: { L: cars.some((c) => c.capabilities.doors.L), R: cars.some((c) => c.capabilities.doors.R) },
      headlights: any('headlights'),
      taillights: any('taillights'),
      pantograph: any('pantograph'),
      wheels: any('wheels'),
      displaySide: any('displaySide'),
      displayFront: any('displayFront'),
    };
  }

  car(id) {
    return this.cars.find((c) => c.id === id) ?? null;
  }

  setDestination(id, options) {
    this.displays.setDestination(id, options);
  }

  setServiceType(id, options) {
    this.displays.setServiceType(id, options);
  }

  setFrontMode(mode, options) {
    this.displays.setFrontMode(mode, options);
  }

  /** @param {boolean | {front?: boolean, rear?: boolean}} state front = 中津川方, rear = 名古屋方; omitted ends keep their state */
  setHeadlights(state) {
    this.#lamps('head', ends(state));
  }

  /** @param {boolean | {front?: boolean, rear?: boolean}} state */
  setTaillights(state) {
    this.#lamps('tail', ends(state));
  }

  #lamps(kind, state) {
    for (const car of this.cars) {
      const end = car.lamps[kind]?.end;
      if (end && state[end] !== undefined) car.setLamp(kind, state[end]);
    }
  }

  /** Put the doors in a position at once. @param {'L' | 'R' | 'both'} side L = +x, R = -x @param {number} open 0..1 */
  setDoors(side, open) {
    for (const s of side === 'both' ? ['L', 'R'] : [side]) this.doors.set(s, open);
    this.showDoorState();
  }

  /** Door display and pilot lamp in both cabs, lamps over doors that are cut out. Call it after a saloon was loaded. */
  showDoorState() {
    this.doors.showCutout();
    const open = this.cars.filter((car) => [...car.opening.values()].some((v) => v > 0)).map((car) => car.def.index);
    for (const car of this.cars) car.saloon?.cab?.showDoors(open);
  }

  /**
   * Work the doors like the conductor's switch. Events: see DoorDriver.
   * @param {'L' | 'R'} side @param {{centreOnly?: boolean}} [options] centreOnly: 一部締切, only the middle door of each car opens
   */
  openDoors(side, options) {
    this.doors.open(side, options);
  }

  /** @param {'L' | 'R'} side */
  closeDoors(side) {
    this.doors.close(side);
  }

  /** @param {number} raise 0 = folded, 1 = raised */
  setPantograph(raise) {
    for (const car of this.cars) car.setPantograph(raise);
  }

  /** Match emitted light to the scene: sign backlight (emissive strength) and head lamp beam (candela). */
  setEmission({ roll, led, beam, cabin }) {
    this.displays.setBacklight({ roll, led });
    if (beam !== undefined) for (const car of this.cars) car.setBeamPower(beam);
    if (cabin !== undefined) for (const car of this.cars) car.setCabinLight(cabin);
  }

  /**
   * Advance animations.
   * @param {number} dt seconds since the last call
   * @param {DriveState} [state]
   * @returns {{active: boolean, changed: boolean, nextIn: number}} active: call again next frame;
   *   nextIn: seconds until the LED signs change page, Infinity if never
   */
  update(dt, state = {}) {
    const speed = state.speed ?? 0;
    if (speed !== 0) for (const car of this.cars) car.roll(speed * dt);
    const d = this.displays.update(dt);
    const step = state.step ?? Math.min(dt, 0.1);           // time without frames does not count for what moves
    const doors = this.doors.update(step);
    if (doors) this.showDoorState();
    let sway = false;
    for (const car of this.cars) if (car.saloon) sway = car.saloon.update(step, state.motion) || sway;
    return { active: d.active || speed !== 0 || doors || sway, changed: d.changed || speed !== 0 || doors || sway, doors, nextIn: d.nextIn };
  }

  dispose() {
    this.group.removeFromParent();
    for (const car of this.cars) car.dispose();
    this.displays.dispose();
  }
}

/**
 * Load a formation. Cars that fail to load are left out and reported in `errors`.
 * @param {object} options
 * @param {object} options.formation contents of data/formation.json
 * @param {object} options.displays contents of data/displays.json
 * @param {object} [options.dimensions] contents of data/dimensions.json
 * @param {object} [options.interior] contents of data/interior.json; gives the motion of the doors
 * @param {(car: object) => string} options.resolveUrl URL of a car's GLB
 * @param {(p: {loaded: number, total: number, done: number, count: number}) => void} [options.onProgress]
 * @param {AbortSignal} [options.signal]
 * @param {boolean} [options.lampLights] add a SpotLight per head lamp pair (default true)
 * @param {(loader: import('three/addons/loaders/GLTFLoader.js').GLTFLoader) => void} [options.configureLoader]
 * @returns {Promise<{formation: Formation, errors: VehicleLoadError[]}>}
 */
export async function loadFormation({ formation: definition, displays, dimensions, interior, resolveUrl, onProgress, signal, lampLights, configureLoader }) {
  const count = definition.cars.length;
  const sizes = new Map();
  let done = 0;
  const report = () => {
    let loaded = 0;
    let total = 0;
    let known = true;
    for (const s of sizes.values()) {
      loaded += s.loaded;
      total += s.total;
      known &&= s.total > 0;
    }
    onProgress?.({ loaded, total: known && sizes.size === count ? total : 0, done, count });
  };
  const results = await Promise.allSettled(definition.cars.map(async (def) => {
    const track = (p) => {
      sizes.set(def.id, p);
      report();
    };
    try {
      const gltf = await loadCarModel(resolveUrl(def), { carId: def.id, signal, onProgress: track, configureLoader });
      return new Car(def, gltf.scene, { dimensions, lampLights });
    } catch (error) {
      sizes.delete(def.id);
      throw error;
    } finally {
      done++;
      report();
    }
  }));
  const cars = results.filter((r) => r.status === 'fulfilled').map((r) => r.value);
  const errors = results.filter((r) => r.status === 'rejected')
    .map((r) => (r.reason instanceof VehicleLoadError ? r.reason : new VehicleLoadError('invalid', { cause: r.reason })));
  const formation = new Formation(definition, cars, new DisplaySet(displays), {
    carLength: dimensions?.values?.carLength?.value, doorMotion: interior?.doorway?.motion,
  });
  return { formation, errors };
}
