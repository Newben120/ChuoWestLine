import { Group, Vector3 } from 'three';
import { Consist } from './consist.js';
import { Plates } from './plates.js';
import { Service } from './service.js';
import { weld } from './weld.js';

// All trains of the section at a time of day, and what they look like from where the visitor is: the nearest 211系 unit gets the
// full model, others near by the light ones of stock.js, the rest painted boxes.

const DESTINATIONS = { 名古屋: 'nagoya', 神領: 'jinryo', 高蔵寺: 'kozoji', 多治見: 'tajimi', 土岐市: 'tokishi', 瑞浪: 'mizunami', 釜戸: 'mizunami', 中津川: 'nakatsugawa', 南木曽: 'nakatsugawa' };
const TYPES = { 普通: 'local', 快速: 'rapid', 回送: 'deadhead' };
const shown = (run) => {
  const to = DESTINATIONS[run.to];
  return to && TYPES[run.type] ? { type: TYPES[run.type], to } : { type: 'deadhead' };
};
const ENTER = 78;                        // km/h at the ends of the section
const DISPLAY = { roll: 0.12, led: 1.3 };
const SIDE_SIGN = ['roll-narrow', 'roll-narrow', 'led-3color', 'roll-large'];

const EYE = new Vector3();

/** The full model of K20; it stands in for one unit at a time. */
export class Hero {
  constructor(formation) {
    this.formation = formation;
    this.unit = null;
    formation.setPantograph(1);
    formation.setEmission({ ...DISPLAY, cabin: 0.05 });
    formation.cars.forEach((c) => weld(c.root));
    this.group = new Group();                                                // light models for the cars farther off
    this.group.name = 'hero_far';
    this.far = null;
    this.full = [];
    this.drop();
  }

  /** @param {DisplaySet} signs for the light models */
  wear(unit, service, signs) {
    const { formation } = this;
    if (!this.far) {
      this.far = formation.cars.map((c) => unit.stock.make(c.def.index - 1));
      this.far.forEach((c) => this.group.add(c.root));
      formation.cars.forEach((car, i) => {                                     // the shadow comes from the light model: one draw instead of dozens
        car.root.traverse((o) => { o.castShadow = false; });
        car.root.add(this.far[i].shade());
      });
    }
    this.far.forEach((c) => { c.root.visible = false; if (c.signs.length) c.show(signs, SIDE_SIGN[c.index]); });
    this.signs = signs;
    this.unit = unit;
    this.service = service;
    unit.body = this;
    formation.cars.forEach((car) => { car.root.visible = false; });
    this.full = [];
    const { type, to } = shown(service.run);
    formation.setServiceType(type, { animate: false });
    if (to) formation.setDestination(to, { animate: false });
    unit.cars.forEach((c) => { c.doors.changed = true; });
    this.lamps();
  }

  lamps() {
    const { unit, service } = this;
    const { cars } = service.consist;
    const first = unit.cars[0] === cars[0], last = unit.cars.at(-1) === cars.at(-1), up = service.dir > 0;
    this.formation.setHeadlights({ front: first && up, rear: last && !up });
    this.formation.setTaillights({ front: first && !up, rear: last && up });
    for (const c of unit.cars) {
      const lead = c === (up ? cars[0] : cars.at(-1)), tail = c === (up ? cars.at(-1) : cars[0]);
      this.far[c.index].lamps(lead, tail);
    }
  }

  drop() {
    if (this.unit) this.unit.body = null;
    this.unit = null;
    this.formation.cars.forEach((c) => { c.root.visible = false; });
    this.far?.forEach((c) => { c.root.visible = false; });
  }

  /** @param {number} index place in the unit's formation */
  car(index) {
    return this.formation.cars.find((c) => c.def.index === index + 1);
  }

  /** @param {Vector3} eye @param {number} reach metres to the middle of a car within which it is the full model */
  update(dt, eye, reach) {
    const { unit, service, formation } = this;
    if (!unit) return;
    let moved = false;
    for (const c of unit.cars) {
      const car = this.car(c.index), light = this.far[c.index];
      const full = c.position.distanceTo(eye) < reach + (this.full[c.index] ? 2 : 0);
      this.full[c.index] = full;
      car.root.visible = full;
      light.root.visible = !full;
      if (!full) {
        light.root.position.copy(c.position);
        light.root.quaternion.copy(c.quaternion);
        light.open(c.doors.widest('L'), c.doors.widest('R'));
        continue;                                                              // the full model catches up when it is wanted again
      }
      car.root.position.copy(c.position);
      car.root.quaternion.copy(c.quaternion);
      car.setBogieYaw(1, c.yaw[0]);
      car.setBogieYaw(2, c.yaw[1]);
      if (c.doors.changed) {
        for (const [key, v] of c.doors.opening) car.setDoor(key[0], Number(key[1]), v);
        c.doors.changed = false;
        moved = true;
      }
      car.root.updateMatrixWorld(true);
      if (car.saloon?.root.visible) {
        car.saloon.uniforms.carInverse.value.copy(car.root.matrixWorld).invert();
        for (const zone of Object.values(car.saloon.zones)) zone.probeTurn?.value.setFromMatrix4(car.root.matrixWorld);
      }
    }
    if (moved) formation.showDoorState();
    formation.update(dt, { speed: (service.train.speed / 3.6) * service.dir, motion: service.motion() });
  }
}

class LightBody {
  constructor(unit) {
    this.kind = unit.kind;
    this.cars = unit.cars.map((c) => unit.stock.make(c.index));
    this.key = LightBody.key(unit);
  }

  static key(unit) {
    return `${unit.kind}${unit.cars.map((c) => c.index)}`;
  }

  wear(unit, service, displays) {
    this.signs = displays;
    this.unit = unit;
    unit.body = this;
    const { cars } = service.consist;
    this.cars.forEach((car, i) => {
      const own = unit.cars[i];
      own.doors.changed = true;
      const lead = own === (service.dir > 0 ? cars[0] : cars.at(-1)), tail = own === (service.dir > 0 ? cars.at(-1) : cars[0]);
      car.lamps(lead, tail);
      if (car.signs.length) car.show(displays, SIDE_SIGN[own.index]);
      car.root.visible = true;
    });
  }

  update() {
    this.unit.cars.forEach((c, i) => {
      const car = this.cars[i];
      car.root.position.copy(c.position);
      car.root.quaternion.copy(c.quaternion);
      if (c.lean) car.tilt(c.lean);
      if (c.doors.changed) {
        car.open(c.doors.widest('L'), c.doors.widest('R'));
        c.doors.changed = false;
      }
    });
  }

  drop() {
    this.unit.body = null;
    this.unit = null;
    this.cars.forEach((c) => { c.root.visible = false; });
  }
}

export class Fleet {
  /**
   * @param {{line: Line, stocks: Map<string, import('./stock.js').Stock>, hero: Hero, displays: object, motion: object, plans: object[], light?: number}} options
   *   plans: see timetable.js; light: metres up to which a train is more than a painted box
   */
  constructor({ line, stocks, hero, displays, motion, plans, signals = null, crossings = null, light = 420 }) {
    Object.assign(this, { line, stocks, hero, displays, motion, plans, signals, crossings, light });
    this.group = new Group();
    this.group.name = 'fleet';
    hero.formation.cars.forEach((c) => this.group.add(c.root));
    this.group.add(hero.group);
    for (const s of stocks.values()) this.group.add(s.far);
    this.services = [];
    this.free = [];
    this.signs = new Map();
    this.heard = () => {};
    this.wait = 0;
  }

  #start(plan) {
    const consist = plan.consist ?? new Consist(plan.units, this.stocks, this.motion);
    const service = new Service(this.line, consist, plan);
    service.plan = plan;
    service.listen((...a) => this.heard(...a));
    consist.doors.listeners.clear();
    consist.doors.listen((type, detail) => this.heard(type, detail, service));
    return service;
  }

  /** Seconds from the end of the section to the first stop. */
  #approach(plan) {
    if (plan.approach === undefined) {
      const s = this.#start({ ...plan, units: plan.units });
      s.enter(0, ENTER);
      let t = 0;
      while (s.phase === 'running' && t < 900) {
        s.train.update(0.5);
        t += 0.5;
        if (!s.train.going || (s.stops[0].pass && s.train.u > s.stops[0].u)) break;
      }
      plan.approach = t;
    }
    return plan.approach;
  }

  /** Everything as it is at a time of day. @param {number} now seconds after midnight */
  setTime(now) {
    for (const s of this.services) this.#remove(s);
    this.services = [];
    this.now = now;
    this.pending = [];
    for (const plan of this.plans) {
      const { stops } = plan;
      const end = stops.at(-1).dep ?? plan.until;
      if (end + 600 < now) continue;
      const begin = plan.starts ? plan.since : stops[0].arr - this.#approach(plan);
      if (begin > now) {
        this.pending.push({ at: begin, plan });
        continue;
      }
      const last = stops.findLastIndex((s) => (s.dep ?? Infinity) <= now && !s.pass);
      const service = this.#start(plan);
      if (last >= 0 && stops[last].dep !== undefined) {
        service.stand(last, stops[last].dep - 5);
        service.skip(now - stops[last].dep + 5);
      } else if (plan.starts) service.stand(0, now);
      else {
        service.enter(begin, ENTER);
        service.skip(now - begin);
      }
      if (!service.gone && !(plan.until !== undefined && now > plan.until)) this.services.push(service);
    }
    this.pending.sort((a, b) => a.at - b.at);
    this.signals?.reset();
    this.signals?.update(this.services, now);
    this.crossings?.reset();
    this.crossings?.update(this.services, now, 0);
    this.wait = 0;
  }

  #remove(service) {
    for (const u of service.consist.units) this.#undress(u);
  }

  #undress(unit) {
    const { body } = unit;
    if (!body) return;
    body.drop();
    if (body !== this.hero) this.free.push(body);
  }

  #light(unit, service) {
    const key = LightBody.key(unit);
    const at = this.free.findIndex((b) => b.key === key);
    const body = at >= 0 ? this.free.splice(at, 1)[0] : new LightBody(unit);
    if (at < 0) body.cars.forEach((c) => this.group.add(c.root));
    body.wear(unit, service, unit.kind === 'k20' ? this.#signs(service.run) : null);
  }

  #signs(run) {
    const { type, to } = shown(run);
    const key = `${type}/${to}`;
    if (!this.signs.has(key)) {
      this.#clearSigns();
      this.signs.set(key, new Plates(this.displays, type, to, DISPLAY));
    }
    return this.signs.get(key);
  }

  /** Signs of trains that are gone. */
  #clearSigns() {
    if (this.signs.size < 5) return;
    const used = new Set(this.services.flatMap((s) => s.consist.units.map((u) => u.body?.signs)));
    for (const [key, set] of this.signs) if (!used.has(set)) { set.dispose(); this.signs.delete(key); }
  }

  /** @param {Vector3} eye on the line @param {{service: Service, index: number} | null} ride car that has to be the full model */
  update(dt, eye, ride = null) {
    this.now += dt;
    while (this.pending?.length && this.pending[0].at <= this.now) {
      const { plan } = this.pending.shift();
      if (plan.consist === undefined && plan.after) continue;             // the train that arrived as another one goes on with it
      const service = this.#start(plan);
      if (plan.starts) service.stand(0, this.now); else service.enter(this.now, ENTER);
      this.services.push(service);
    }
    for (const s of [...this.services]) {
      s.update(dt, s.near !== false);
      const over = s.plan.until !== undefined && s.phase === 'boarding' && s.at === s.stops.length - 1 && this.now >= s.plan.until;
      if (!s.gone && !over) continue;
      const next = over && s.plan.next && this.plans.find((p) => p.run.no === s.plan.next);
      this.services.splice(this.services.indexOf(s), 1);
      if (next) {
        const follow = this.#start({ ...next, consist: s.consist });
        follow.stand(0, this.now);
        s.consist.units.forEach((u) => this.#undress(u));
        this.services.push(follow);
        this.heard('follow', { from: s }, follow);
      } else {
        this.#remove(s);
        this.heard('left', {}, s);
      }
    }
    this.signals?.update(this.services, this.now);
    this.crossings?.update(this.services, this.now, dt);
    this.wait -= dt || 1;
    EYE.copy(eye);
    if (this.wait <= 0 || ride?.service !== this.ride?.service) {
      this.wait = 0.25;
      this.#dress(eye, ride);
    }
    this.ride = ride;
    for (const s of this.stocks.values()) s.clear();
    for (const s of this.services) for (const u of s.consist.units) {
      if (u.body) u.body.update(dt, eye, ride ? 34 : 25);
      else if (u.seen) u.cars.forEach((c) => u.stock.putFar(c.index, c.matrix));
    }
    for (const set of this.signs.values()) set.update(dt);
  }

  /** Who is shown how. */
  #dress(eye, ride) {
    const list = [];
    for (const s of this.services) {
      s.near = false;
      for (const u of s.consist.units) {
        const d = Math.min(...u.cars.map((c) => c.position.distanceTo(eye)));
        u.seen = d < 6000;
        if (d < 500) s.near = true;
        list.push({ s, u, d });
      }
    }
    const want = ride ? list.find((q) => q.u === ride.unit) : null;
    const { hero } = this;
    let star = want ?? list.filter((q) => q.u.kind === 'k20').sort((a, b) => a.d - b.d)[0];
    if (!want && hero.unit) {                                                  // no change to and fro between two trains
      const old = list.find((q) => q.u === hero.unit);
      if (old && star && old.d < star.d + 12) star = old;
    }
    if (star && (want || star.d < 160)) {
      if (hero.unit !== star.u) {
        if (hero.unit) hero.drop();
        this.#undress(star.u);
        hero.wear(star.u, star.s, this.#signs(star.s.run));
      }
    } else if (hero.unit) hero.drop();
    for (const { s, u, d } of list) {
      if (u.body === hero) continue;
      if (!u.body && d < this.light) this.#light(u, s);
      else if (u.body && d > this.light * 1.12) this.#undress(u);
    }
  }
}
