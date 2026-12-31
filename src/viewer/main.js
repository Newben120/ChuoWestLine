import { Group, NeutralToneMapping, PCFShadowMap, PerspectiveCamera, Scene, Vector3, WebGLRenderer } from 'three';
import route from '../../data/route.json';
import section from '../../data/section.json';
import operation from '../../data/operation.json';
import trackSpec from '../../data/track.json';
import catenary from '../../data/catenary.json';
import signalData from '../../data/signals.json';
import structures from '../../data/structures.json';
import timetable from '../../data/timetable.json';
import formationData from '../../vendor/k20/data/formation.json';
import displays from '../../vendor/k20/data/displays.json';
import dimensions from '../../vendor/k20/data/dimensions.json';
import interior from '../../vendor/k20/data/interior.json';
import { loadFormation, loadSaloon } from '../../vendor/k20/vehicle/index.js';
import { Ground } from '../line/ground.js';
import { Town } from '../line/town.js';
import { Yards } from '../line/yards.js';
import { blow, gust, wind } from '../line/wind.js';
import { forgetImage, forgetShapes, lean, restSigns } from '../line/lean.js';
import { Line } from '../line/line.js';
import { Parts } from '../line/parts.js';
import { Catenary } from '../line/catenary.js';
import { Rails } from '../line/rails.js';
import { Scenery } from '../line/scenery.js';
import { Signage } from '../line/signage.js';
import { Boards } from '../line/boards.js';
import { Pits } from '../line/pits.js';
import { Structures } from '../line/structures.js';
import { Signals } from '../train/signals.js';
import { Conductor, Driver } from '../train/crew.js';
import { Fleet, Hero } from '../train/fleet.js';
import { Stock } from '../train/stock.js';
import { plans, seconds } from '../train/timetable.js';
import { Surroundings } from './ambience.js';
import { Cameras } from './cameras.js';
import { Mark } from './mark.js';
import { Memo } from './memo.js';
import { Panel } from './panel.js';
import { Sky } from './sky.js';
import { distance, Sound } from './sound.js';
import { Walker } from './walker.js';

const BASE = import.meta.env.BASE_URL;
const INSIDE = { lamp: 0.18, day: [0.165, 0.175, 0.19] };
const EXPOSURE = { out: 1.0, saloon: 1.5, cab: 1.2 };
const CAB_BOOST = 1.9;
const DIAL = { speed: 140, pressure: 1000 };
const NOTCHES = 5, BRAKES = 9;
const RECENTRE = 600;
const DOORWAY = 3;                       // metres from which one can step into the train

const $ = (id) => document.getElementById(id);
const query = new URLSearchParams(location.search);

/** Small parts throw no shadow of their own: each would have to be drawn once more. */
function shadowsOfLargeParts(root, least = 1.2) {
  root.traverse((o) => {
    if (!o.isMesh || !o.castShadow) return;
    o.geometry.computeBoundingSphere();
    if (o.geometry.boundingSphere.radius < least) o.castShadow = false;
  });
}

/** Lowers the number of pixels while the pictures come too slowly and raises it again when there is time to spare. */
class Pace {
  constructor(renderer, most) {
    Object.assign(this, { renderer, steps: [1, 0.85, 0.72, 0.6].map((k) => Math.max(1, most * k)), at: 0, sum: 0, n: 0, calm: 0, tries: 0 });
  }

  /** @param {number} ms since the last picture @returns {boolean} the size has changed */
  tick(ms) {
    if (ms > 250) return false;                                              // the page was asleep or something was loaded
    this.sum += ms;
    this.n += 1;
    if (this.sum < 1500) return false;
    const mean = this.sum / this.n;
    this.sum = this.n = 0;
    this.calm = mean < 17.6 ? this.calm + 1 : 0;
    const old = this.at;
    if (mean > 21 && this.at < this.steps.length - 1) { this.at += 1; this.calm = 0; } else if (this.calm > 8 && this.at > 0 && this.tries < 3) { this.at -= 1; this.tries += 1; this.calm = 0; }
    if (old === this.at || this.steps[old] === this.steps[this.at]) return false;
    this.renderer.setPixelRatio(this.steps[this.at]);
    return true;
  }
}

class App {
  constructor() {
    this.coarse = matchMedia('(pointer: coarse)').matches;
    this.renderer = new WebGLRenderer({ canvas: $('view'), antialias: true, stencil: true, powerPreference: 'high-performance' });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    const pixels = Math.min(devicePixelRatio, Number(query.get('pixels')) || 2);
    this.renderer.setPixelRatio(pixels);
    this.rate = query.has('pixels') || query.has('still') ? null : new Pace(this.renderer, pixels);
    this.scene = new Scene();
    this.world = new Group();                    // everything on the line; moved so that the camera stays near the middle of the numbers
    this.scene.add(this.world);
    this.origin = new Vector3();
    this.camera = new PerspectiveCamera(50, 1, 0.3, 40000);
    this.sky = new Sky(this.renderer, this.scene, this.coarse ? 2048 : 4096);
    this.sound = new Sound(BASE);
    this.pace = 1;
    this.memo = new Memo(this);
    const { found } = location.search ? {} : this.memo;
    this.found = found;
    this.day = (query.get('day') ?? found?.day) === 'holiday' ? 'holiday' : 'weekday';
    $('view').addEventListener('webglcontextlost', (e) => {                    // shapes and pictures are not kept, so the page starts again where it was
      e.preventDefault();
      if (this.memo.again < 3) location.reload();
    });
    this.saloons = new Map();
    this.line = new Line(route, section, operation, structures);
    addEventListener('resize', () => this.#resize());
    this.#resize();
  }

  async load() {
    const progress = (v) => { $('load').querySelector('progress').value = v; };
    forgetShapes();
    await lean(this.renderer, BASE, this.coarse || query.has('astc'));
    const [{ formation, errors }, ground, parts, scenery, town, ...stocks] = await Promise.all([
      loadFormation({
        formation: formationData, displays, dimensions, interior, lampLights: false, resolveUrl: (def) => `${BASE}k20/${def.id}.glb`,
        onProgress: ({ loaded, total }) => progress(total ? 0.8 * loaded / total : 0.1),
      }),
      Ground.load(`${BASE}world/`, this.coarse),
      Parts.load(`${BASE}parts/`, ['track', 'catenary']),
      Scenery.load(`${BASE}sets/`, this.coarse),
      Town.load(BASE, this.coarse),
      Stock.load(`${BASE}trains/`, 'k20'),
      Stock.load(`${BASE}trains/`, 'a4'),
    ]);
    if (errors.length) console.warn(...errors);
    this.formation = formation;
    restSigns(formation.displays);
    this.ground = ground;
    ground.send = (t) => this.renderer.initTexture(t);
    this.rails = new Rails([...this.line.tracks.values()], parts, trackSpec, this.coarse ? { fine: 14, stones: 8 } : { fine: 24, stones: 14 }, this.line.decks, this.line.slabs);
    this.scenery = scenery;
    this.town = town;
    this.yards = await Yards.load(BASE, town.looks, ground, (x, z, r) => this.line.near(x, z, r), this.coarse);
    ground.things = (cx, cz) => ({ houses: town.houses(cx, cz), trees: this.yards.trees(cx, cz) });
    this.structures = new Structures(this.line);
    this.catenary = new Catenary(this.line, parts, catenary);
    this.signals = new Signals(this.line, signalData.made.signals);
    this.signage = await Signage.load(BASE, signalData, this.line, this.signals, this.coarse);
    formation.cars.forEach((c) => shadowsOfLargeParts(c.root));
    this.hero = new Hero(formation);
    this.fleet = new Fleet({
      line: this.line, signals: this.signals, stocks: new Map(stocks.map((s) => [s.id, s])), hero: this.hero, displays, motion: interior.doorway.motion,
      plans: plans(this.line, timetable, this.day), light: this.coarse ? 300 : 450,
    });
    this.fleet.heard = (type, detail, service) => this.#heard(type, detail, service);
    this.boards = new Boards(scenery.sets);
    this.pits = new Pits(scenery.sets, ground.group);
    this.world.add(this.boards.group, this.pits.group, ground.group, town.group, this.yards.group, this.rails.group, this.structures.group, scenery.group, this.catenary.group, this.signage.group, this.fleet.group);
    this.crew = { front: [new Driver(), new Conductor()], rear: [new Driver(), new Conductor()] };
    this.walker = new Walker(this.structures, this.line, scenery.sets);
    this.walker.stepped = (step) => this.sound.step(step);
    this.walker.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.mark = new Mark(this.walker);
    this.world.add(this.mark.mesh);
    this.round = new Surroundings(town, this.yards);
    this.cameras = new Cameras(this, $('view'));
    this.panel = new Panel(this);
    this.#begin();
    this.still = query.has('still');
    wind.windTime.value = Number(query.get('wind') ?? 40);
    this.renderer.setAnimationLoop((t) => this.frame(t));
    progress(1);
    $('load').classList.add('done');
  }

  /** Where the visit starts; the address can say so for checks and for pictures: ?t=13:25&at=千種&view=walk, ?train=143M&view=cab&u=5000&v=60 */
  #begin() {
    const { found } = this;
    this.setTime(found?.now ?? seconds(query.get('t') ?? '13:24:50'));
    const at = query.get('at'), no = query.get('train');
    if (found) this.walker.resume(found);
    else this.walker.stand(at ?? '千種', query.get('platform') ?? undefined, query.has('s') ? Number(query.get('s')) : undefined);
    if (query.has('yaw')) this.walker.look.yaw = Number(query.get('yaw'));
    this.cameras.use('walk');
    if (query.has('eye')) {                                                    // ?eye=4395,22,-7&to=4425,0,-1: along the down track, to the left, above rail level
      const place = (text) => {
        const [s, off, up] = text.split(',').map(Number), p = this.line.main.at(s), l = Math.hypot(p.tx, p.tz);
        return new Vector3(p.x + p.tz / l * off, p.y + up, p.z - p.tx / l * off);
      };
      this.cameras.fixed = { eye: place(query.get('eye')), to: place(query.get('to')), fov: Number(query.get('fov') ?? 50) };
    }
    if (!no && !query.has('view')) return;
    const service = this.fleet.services.find((s) => s.run.no === no) ?? this.fleet.services.find((s) => s.run.stock === 'k20');
    if (service && query.has('u')) service.put(Number(query.get('u')), Number(query.get('v') ?? 80));
    if (service) this.follow(service, query.get('view') ?? 'out');
    if (query.get('view') === 'walk') this.view('walk');
  }

  setTime(now) {
    const { service } = this;
    this.fleet.setTime(((now % 86400) + 86400) % 86400);
    if (!service) return;
    const same = this.fleet.services.find((s) => s.run.no === service.run.no);
    if (same) this.service = same; else this.#leave();
  }

  setDay(day) {
    this.day = day;
    this.fleet.plans = plans(this.line, timetable, day);
    this.service = null;
    this.setTime(this.fleet.now);
    this.view('walk');
  }

  /** Stand on a platform. */
  go(station, platform) {
    this.walker.stand(station, platform);
    this.view('walk');
  }

  /** Look at a train or ride in it. */
  follow(service, view) {
    this.service = service;
    this.board = null;
    const now = this.cameras.id;
    this.view(view ?? (now === 'walk' || !now ? 'out' : now));
  }

  view(id) {
    if (id !== 'walk' && !this.service) return;
    if (['cab', 'desk', 'window'].includes(id) && !this.inside) id = 'out';
    if (id === 'walk' && this.service && this.cameras.id && this.cameras.id !== 'walk') this.#stepOut();
    this.cameras.use(id);
  }

  /** The visitor who leaves a train stands on the platform nearest to it. */
  #stepOut() {
    const p = this.service.consist.middle();
    const s = this.line.main.nearest(p.x, p.z).s;
    const near = this.walker.places.map((q) => [Math.abs((q.p.use[0] + q.p.use[1]) / 2 - s), q]).sort((a, b) => a[0] - b[0])[0][1];
    const { phase, at, stops } = this.service;
    if (phase !== 'running' && at >= 0 && stops[at].name === near.station) this.walker.beside(this.board ? this.board.position : p, near.station);
    else this.walker.stand(near.station, near.p.id);
  }

  #leave() {
    this.cameras.use('walk');
    this.service = null;
  }

  /** Only the 211系 has rooms that can be entered so far. */
  get inside() {
    return this.service?.consist.units[0].kind === 'k20';
  }

  /** Car with the driver, as the camera needs it. */
  get lead() {
    const { consist, dir } = this.service;
    return { pose: dir > 0 ? consist.cars[0] : consist.cars.at(-1), back: dir < 0 };
  }

  /** Car the visitor sits in. */
  get seat() {
    return { pose: this.board ?? this.lead.pose, back: this.service.dir < 0 };
  }

  /** What one can do at an open door. */
  offer() {
    const { cameras, walker, service } = this;
    if (cameras.id === 'walk') {
      let best = null;
      for (const s of this.fleet.services) {
        if (s.phase !== 'boarding' || s.consist.units[0].kind !== 'k20') continue;
        const stop = s.stops[s.at];
        if (stop.name !== walker.place.station || (stop.dep === undefined && !s.plan.next)) continue;
        for (const c of s.consist.cars) {
          const local = walker.eye.clone().sub(c.position).applyQuaternion(c.quaternion.clone().invert());
          if (Math.sign(local.x) !== (stop.side === 'L' ? 1 : -1) || Math.abs(local.x) > 1.5 + DOORWAY) continue;
          const d = Math.min(...[6.5, 0, -6.5].map((z) => Math.abs(z - local.z)));
          if (d < 1.6 && (!best || d < best.d)) best = { d, s, c };
        }
      }
      return best && { label: 'この列車に乗る', act: () => { this.follow(best.s, 'window'); this.board = best.c; } };
    }
    if (service && service.phase === 'boarding' && this.board && cameras.id === 'window') return { label: `${service.stops[service.at].name}で降りる`, act: () => this.view('walk') };
    return null;
  }

  step() {
    this.offer()?.act();
  }

  saloon(car) {
    if (!this.saloons.has(car.id)) {
      const { cab, interior: { z } } = interior.cars[car.id];
      const wall = interior.cabRoom.frontWallZ.value;
      const rooms = { saloon: z, ...(cab && { cab: cab === 'front' ? [z[1], wall] : [-wall, z[0]] }) };
      this.saloons.set(car.id, loadSaloon(car, { base: `${BASE}k20/`, rooms }).then((s) => {
        shadowsOfLargeParts(s.root, Infinity);
        car.setSaloon(s);
        for (const { texture } of Object.values(s.pictures.tiles)) texture.onUpdate = forgetImage;
        s.setLevel(INSIDE);
        s.setLamps(true);
        s.setCabBoost(CAB_BOOST);
        this.formation.showDoorState();
        return s;
      }));
    }
    return this.saloons.get(car.id);
  }

  #resize() {
    const { innerWidth: w, innerHeight: h } = window;
    this.renderer.setSize(w, h, false);
    for (const w of [this.catenary?.wire, this.yards?.wire]) if (w) this.renderer.getDrawingBufferSize(w.userData.size.value);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  frame(time) {
    if (this.last && this.rate?.tick(time - this.last)) this.#resize();
    const dt = Math.min((time - (this.last ?? time)) / 1000, 0.1);
    this.last = time;
    const { cameras, hero } = this;
    const room = cameras.room;
    const pose = room === 'cab' ? this.lead.pose : room === 'saloon' ? this.seat.pose : null;
    const ride = pose && { service: this.service, unit: pose.unit };
    const steps = this.still ? 1 : this.pace;
    for (let i = 0; i < steps; i++) this.fleet.update(this.still ? 0 : dt, cameras.eye, ride);
    cameras.enter(pose ? hero.car(pose.index) : null);
    this.#cab(dt);
    const { eye } = cameras.update(dt);
    if (eye.distanceTo(this.origin) > RECENTRE) {
      this.origin.copy(eye).round();
      this.world.position.copy(this.origin).negate();
      this.world.updateMatrixWorld(true);
    }
    this.camera.position.copy(eye).sub(this.origin);
    this.camera.updateMatrixWorld();
    let ready = true;
    for (const c of hero.unit?.cars ?? []) {
      const car = hero.car(c.index);
      const d = distance(c.position, eye);
      const near = d < (room === 'out' ? 17 : 34);
      if (near) this.saloon(car);
      if (near && !car.saloon) ready = false;
      if (!car.saloon) continue;
      if (near !== car.saloon.root.visible) car.showSaloon(near);
      if (near) car.saloon.thin(car.root.worldToLocal(eye.clone().sub(this.origin)).z, 1, d < 12);
    }
    this.rails.update(eye, this.still ? 40 : 3);
    this.structures.update(eye);
    this.pits.update(eye);
    this.boards.update(this.fleet.plans, this.fleet.now, eye);
    this.signage.update(eye, this.renderer);
    const strung = this.catenary.update(eye, this.still ? 60 : 1);
    const built = this.scenery.update(eye) && strung;
    const housed = this.town.update(eye, this.still ? 60 : 1) & this.yards.update(eye, this.still ? 60 : 1);
    this.settled = this.ground.update(eye) && built && housed;
    blow(this.still ? 0 : dt * steps, this.#passing(eye), this.camera.position);
    this.sky.follow(cameras.shade.clone().sub(this.origin));
    this.sky.reach(cameras.reach);
    this.renderer.toneMappingExposure = EXPOSURE[room];
    this.#noise(eye, room);
    this.#air(dt, eye, room);
    this.mark.update(dt);
    this.memo.update(dt);
    this.panel.update();
    if (this.still && !(this.settled && ready)) return;                      // pictures for checks: only the finished one
    this.renderer.render(this.scene, this.camera);
    this.drawn = (this.drawn ?? 0) + 1;
  }

  /** The nearest moving train, for the plants beside the line. */
  #passing(eye) {
    let best = null, least = 130;
    for (const s of this.fleet.services) {
      const v = s.train.speed / 3.6;
      if (v < 2) continue;
      const d = s.consist.distance(eye);
      if (d < least) { least = d; best = { s, v }; }
    }
    if (!best) return null;
    const { cars } = best.s.consist, [a, b] = [cars[0], cars.at(-1)].map((c) => c.position.clone().sub(this.origin));
    return { a, b, speed: best.v };
  }

  /** The loudest train. */
  #noise(eye, room) {
    if (room !== 'out') { this.sound.run(this.service.train.speed, 0, true); return; }
    let best = [0, 1e4], loud = -1;
    for (const s of this.fleet.services) {
      const d = s.consist.distance(eye);
      const l = (s.train.speed / 90) ** 1.3 * 8 / (8 + d);
      if (l > loud) { loud = l; best = [s.train.speed, d]; }
    }
    this.sound.run(...best, false);
  }

  /** The air round the visitor: quiet behind closed doors; a train at rest hums. */
  #air(dt, eye, room) {
    let idle = 0, open = 1;
    for (const s of this.fleet.services) {
      const d = s.consist.distance(eye);
      if (d < 60) idle = Math.max(idle, (1 - Math.min(1, s.train.speed / 25)) * 3.5 / (3.5 + d));
    }
    if (room !== 'out') {
      const { doors } = this.seat.pose;
      open = room === 'saloon' ? 0.06 + 0.6 * Math.max(doors.widest('L'), doors.widest('R')) : 0.06;
      idle = Math.max(idle, 0.35);
    }
    const { walker, id } = this.cameras.id === 'walk' ? { walker: this.walker, id: 'walk' } : { id: this.cameras.id };
    this.sound.around(dt, this.round.look(dt, eye), { gust: gust(this.camera.position), yaw: id === 'walk' ? walker.look.yaw : 0, open, idle });
  }

  /** Driver and conductor of the train that is shown in full, and the handles and gauges of its cab. */
  #cab(dt) {
    const { unit, service } = this.hero;
    const cars = service?.consist.cars ?? [];
    const lead = service && (service.dir > 0 ? cars[0] : cars.at(-1)), tail = service && (service.dir > 0 ? cars.at(-1) : cars[0]);
    for (const [end, index] of [['front', 0], ['rear', 3]]) {
      const [driver, conductor] = this.crew[end];
      const car = this.hero.car(index);
      const own = unit?.cars.find((c) => c.index === index);
      for (const [who, there] of [[driver, own && own === lead], [conductor, own && own === tail]]) if ((who.car === car) !== Boolean(there)) who.board(there ? car : null);
      if (driver.car) {
        const { train } = service;
        driver.update(dt, { master_controller: train.notch / NOTCHES, brake_valve: train.brake / BRAKES });
        car.setCabPart('gauge_speed', train.speed / DIAL.speed);
        car.setCabPart('gauge_pressure_brake', train.bc / DIAL.pressure);
      }
      if (conductor.car && service.next) conductor.side(service.next.side);
    }
  }

  #heard(type, detail, service) {
    if (type === 'door:signal') this.#door(detail, service);
    if (type === 'follow' && this.service === detail.from) this.service = service;
    if (type === 'left' && this.service === service) this.#leave();
    if (type === 'buzzer') {
      const { eye, room } = this.cameras;
      const cab = service.dir > 0 ? service.consist.cars[0] : service.consist.cars.at(-1);
      const inCab = room === 'cab' && this.service === service;
      this.sound.play('buzzer', inCab ? 1 : distance(cab.position, eye), { walls: inCab ? 0 : 0.7, gain: 1.6 });
    }
  }

  #door({ carId, side, door, action, at, wait }, service) {
    const car = service.consist.cars.find((c) => c.doors.id === carId);
    const { eye, room } = this.cameras;
    if (distance(car.position, eye) > 60) return;
    const place = new Vector3(side === 'L' ? 1.4 : -1.4, 2.2, [6.5, 0, -6.5][door - 1]).applyQuaternion(car.quaternion).add(car.position);
    const { lead } = interior.doorway.motion.sound[action];
    this.sound.play(action, distance(place, eye), { walls: room === 'cab' ? 0.8 : 0, delay: Math.max(wait - lead, 0), from: at, gain: 0.7 });
  }
}

const app = window.app = new App();
app.load().catch((error) => {
  console.error(error);
  $('load').querySelector('p').textContent = '読み込めませんでした。ページを開き直してください。';
});
