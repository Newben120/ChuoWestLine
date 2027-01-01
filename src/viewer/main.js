import { Group, NeutralToneMapping, PCFShadowMap, PerspectiveCamera, Scene, Vector3, WebGLRenderer } from 'three';
import route from '../../data/route.json';
import section from '../../data/section.json';
import operation from '../../data/operation.json';
import trackSpec from '../../data/track.json';
import catenary from '../../data/catenary.json';
import signalData from '../../data/signals.json';
import crossingData from '../../data/crossings.json';
import powerData from '../../data/power.json';
import structures from '../../data/structures.json';
import timetable from '../../data/timetable.json';
import formationData from '../../vendor/k20/data/formation.json';
import displays from '../../vendor/k20/data/displays.json';
import dimensions from '../../vendor/k20/data/dimensions.json';
import depot from '../../data/depot.json';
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
import { Crossings } from '../train/crossings.js';
import { CrossingView } from '../line/crossings.js';
import { Power } from '../line/power.js';
import { Conductor, Driver } from '../train/crew.js';
import { Fleet, Hero } from '../train/fleet.js';
import { Parked } from '../train/parked.js';
import { Stock } from '../train/stock.js';
import { clock, plans, seconds } from '../train/timetable.js';
import { Surroundings } from './ambience.js';
import { Cameras } from './cameras.js';
import { Gate } from './gate.js';
import { Mark } from './mark.js';
import { Memo } from './memo.js';
import { Panel } from './panel.js';
import { chosen, detail, keep } from './quality.js';
import { Rider } from './rider.js';
import { Sky } from './sky.js';
import { distance, Sound } from './sound.js';
import { Store } from './store.js';
import { Walker } from './walker.js';

const BASE = import.meta.env.BASE_URL;
const INSIDE = { lamp: 0.18, day: [0.165, 0.175, 0.19] };
const EXPOSURE = { out: 1.0, saloon: 1.5, cab: 1.2 };
const CAB_BOOST = 1.9;
const DIAL = { speed: 140, pressure: 1000 };
const NOTCHES = 5, BRAKES = 9;
const RECENTRE = 600;
const JUMP = 250;                        // metres between two pictures: the visitor has been put somewhere else
const CORE = /^(k20\/[^/]*\d\.glb|parts\/.*glb|trains\/.*bin|world\/[a-z]*\.bin|sets\/index)/;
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

  /** @param {number} ms since the last picture @returns {boolean} the size or the distances have to change */
  tick(ms) {
    if (ms > 250) return false;                                              // the page was asleep or something was loaded
    this.sum += ms;
    this.n += 1;
    if (this.sum < 1500) return false;
    const mean = this.sum / this.n;
    this.sum = this.n = 0;
    this.calm = mean < 17.6 ? this.calm + 1 : 0;
    const old = this.at;
    if (mean > 21 && this.at === this.steps.length - 1 && !this.slow) return this.slow = true;     // fewer pixels are not enough: shorter distances
    if (mean > 21 && this.at < this.steps.length - 1) { this.at += 1; this.calm = 0; } else if (this.calm > 8 && this.at > 0 && this.tries < 3) { this.at -= 1; this.tries += 1; this.calm = 0; }
    if (old === this.at || this.steps[old] === this.steps[this.at]) return false;
    this.renderer.setPixelRatio(this.steps[this.at]);
    return true;
  }
}

class App {
  constructor() {
    this.coarse = matchMedia('(pointer: coarse)').matches;
    this.store = new Store(BASE);
    this.gate = new Gate(this, $('load'));
    this.memo = new Memo(this);
    this.quality = chosen(query.get('quality'));
    if (this.quality === 'best' && this.memo.broken) { this.quality = 'auto'; keep('auto'); this.eased = true; }
    this.detail = { ...detail(this.quality, this.coarse), ...JSON.parse(query.get('detail') ?? '{}') };      // ?detail={…}: other distances, for checks
    this.renderer = new WebGLRenderer({ canvas: $('view'), antialias: true, stencil: true, powerPreference: 'high-performance' });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.#pixels();
    this.scene = new Scene();
    this.world = new Group();                    // everything on the line; moved so that the camera stays near the middle of the numbers
    this.scene.add(this.world);
    this.origin = new Vector3();
    this.camera = new PerspectiveCamera(50, 1, 0.3, 40000);
    this.sky = new Sky(this.renderer, this.scene, this.detail.shadow);
    this.sound = new Sound(BASE);
    this.pace = 1;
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
    const { detail: d, store } = this;
    const there = this.gate.files(store, [/^parts\/(signals|crossings|pylons)\.glb/, CORE].map((t) => store.names(t)).flat().filter((n, i, l) => l.indexOf(n) === i).reduce((s, n) => s + store.size(n), 0), 0.6);
    forgetShapes();
    await lean(this.renderer, BASE, this.coarse || query.has('astc'));
    const [{ formation, errors }, ground, parts, scenery, town, ...stocks] = await Promise.all([
      loadFormation({
        formation: formationData, displays, dimensions, interior, lampLights: false, resolveUrl: (def) => `${BASE}k20/${def.id}.glb`,
      }),
      Ground.load(`${BASE}world/`, d.ground),
      Parts.load(`${BASE}parts/`, ['track', 'catenary']),
      Scenery.load(`${BASE}sets/`, d.sets),
      Town.load(BASE, d.town),
      Stock.load(`${BASE}trains/`, 'k20'),
      Stock.load(`${BASE}trains/`, 'a4'),
    ]);
    if (errors.length) console.warn(...errors);
    this.formation = formation;
    restSigns(formation.displays);
    this.ground = ground;
    ground.send = (t) => this.renderer.initTexture(t);
    this.rails = new Rails([...this.line.tracks.values()], this.line.beds, parts, trackSpec, d.rails, this.line.decks, this.line.slabs);
    this.scenery = scenery;
    this.town = town;
    this.yards = await Yards.load(BASE, town.looks, ground, (x, z, r) => this.line.near(x, z, r), d.yards);
    ground.things = (cx, cz) => ({ houses: town.houses(cx, cz), trees: this.yards.trees(cx, cz) });
    this.structures = new Structures(this.line);
    this.catenary = new Catenary(this.line, parts, catenary, d.catenary);
    this.signals = new Signals(this.line, signalData.made.signals);
    this.crossings = new Crossings(this.line, crossingData);
    [this.signage, this.crossingView, this.power] = await Promise.all([
      Signage.load(BASE, signalData, this.line, this.signals, d.signs), CrossingView.load(BASE, this.line, this.crossings, crossingData.made, d.signs),
      Power.load(BASE, powerData, d.power),
    ]);
    formation.cars.forEach((c) => shadowsOfLargeParts(c.root));
    this.hero = new Hero(formation);
    this.fleet = new Fleet({
      line: this.line, signals: this.signals, crossings: this.crossings, stocks: new Map(stocks.map((s) => [s.id, s])), hero: this.hero, displays, motion: interior.doorway.motion,
      plans: plans(this.line, timetable, this.day), light: d.trains,
    });
    this.parked = new Parked(this.line, this.fleet.stocks, depot, interior.doorway.motion, d.parked);
    this.fleet.heard = (type, detail, service) => this.#heard(type, detail, service);
    this.boards = new Boards(scenery.sets);
    this.pits = new Pits(scenery.sets, ground.group);
    this.world.add(this.boards.group, this.pits.group, ground.group, town.group, this.yards.group, this.rails.group, this.structures.group, scenery.group, this.catenary.group, this.signage.group, this.crossingView.group, this.power.group, this.fleet.group, this.parked.group);
    this.crew = { front: [new Driver(), new Conductor()], rear: [new Driver(), new Conductor()] };
    this.walker = new Walker(this.structures, this.line, scenery.sets);
    this.rider = new Rider(interior, dimensions.side);
    for (const feet of [this.walker, this.rider]) {
      feet.stepped = (step) => this.sound.step(step);
      feet.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    }
    this.rider.slid = (open) => this.sound.slide(open);
    this.rider.sides = () => this.#beside();
    this.rider.people = (car) => this.#people(car);
    this.mark = new Mark();
    this.world.add(this.mark.mesh);
    this.round = new Surroundings(town, this.yards);
    this.cameras = new Cameras(this, $('view'));
    this.panel = new Panel(this);
    this.#begin();
    this.still = query.has('still');
    wind.windTime.value = Number(query.get('wind') ?? 40);
    this.renderer.setAnimationLoop((t) => this.frame(t));
    this.gate.opened = () => {
      this.#fill();
      if (this.eased) this.panel.tell('「最高」で止まってしまったので、画質を「自動」に戻しました');
    };
    there();
  }

  /** What is still missing for the rest of the line comes in quietly: nothing has to be waited for on the way. */
  #fill() {
    this.gate.opened = null;
    const { store, scenery } = this, { eye } = this.cameras, by = (list) => list.sort((a, b) => a.at.distanceTo(eye) - b.at.distanceTo(eye)), skins = this.coarse || query.has('astc');
    store.fill([...(skins ? store.names(/^astc\/k20_interior/) : []), ...store.names(/^k20\/.*interior\.glb/), ...by([...scenery.sets]).flatMap((s) => [`sets/${s.name}.glb`, ...(skins ? [`astc/sets_${s.name}.bin`] : [])]), ...store.names(/^world\/cover/)]);
  }

  #pixels() {
    const most = Math.min(devicePixelRatio, Number(query.get('pixels')) || this.detail.pixels);
    this.renderer.setPixelRatio(most);
    this.rate = query.has('pixels') || query.has('still') || this.quality !== 'auto' ? null : new Pace(this.renderer, most);
  }

  /** @param {'auto'|'middle'|'best'} id see quality.js */
  setQuality(id) {
    if (id === this.quality) return;
    this.quality = id;
    keep(id);
    this.#pixels();
    this.#resize();
    this.tune(detail(id, this.coarse));
    this.gate.close();
  }

  /** Takes the distances at which the simpler shapes begin. */
  tune(d) {
    this.detail = d;
    this.sky.size(Math.min(d.shadow, this.renderer.capabilities.maxTextureSize));
    for (const k of ['rails', 'town', 'yards', 'ground', 'catenary', 'power']) this[k].tune(d[k]);
    this.scenery.tune(d.sets);
    this.signage.tune(d.signs);
    this.crossingView.tune(d.signs);
    this.fleet.light = d.trains;
    this.parked.sight = d.parked;
  }

  /** Where the visit starts; the address can say so for checks and for pictures: ?t=13:25&at=千種&view=walk, ?train=143M&view=cab&u=5000&v=60 */
  #begin() {
    const { found } = this;
    this.setTime(found?.now ?? seconds(query.get('t') ?? '13:24:50'));
    const at = query.get('at'), no = query.get('train');
    if (found) {
      this.walker.resume(found);
      const { ride } = found, service = ride && this.fleet.services.find((s) => s.run.no === ride.no), car = service?.consist.cars[ride.car];
      if (car?.unit.kind === 'k20') { this.service = service; this.rider.enter(car, ride); this.view('window'); return; }
    }
    else this.walker.stand(at ?? '千種', query.get('platform') ?? undefined, query.has('s') ? Number(query.get('s')) : undefined);
    if (query.has('yaw')) this.walker.look.yaw = Number(query.get('yaw'));
    this.cameras.use('walk');
    if (query.has('eye')) this.look(query.get('eye'), query.get('to'), Number(query.get('fov') ?? 50));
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
    const same = this.fleet.services.find((s) => s.run.no === service.run.no), { rider } = this;
    if (rider.car) {
      const { at, look, seat } = rider, car = same?.consist.cars[service.consist.cars.indexOf(rider.car)];
      if (car) rider.enter(car, { ...at, ...look, seat: rider.space().seats.indexOf(seat) }); else rider.quit();
    }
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
    const now = this.cameras.id;
    this.view(view ?? (now === 'walk' || !now ? 'out' : now));
  }

  view(id) {
    if (id !== 'walk' && !this.service) return;
    if (['cab', 'desk', 'window'].includes(id) && !this.inside) id = 'out';
    if (id === 'walk' && this.service && this.cameras.id && this.cameras.id !== 'walk') this.#stepOut();
    const { rider, service } = this;
    if (id === 'walk') rider.quit();
    else if (!service.consist.cars.includes(rider.car)) {
      rider.quit();
      if (id === 'window') { const { pose, back } = this.lead; rider.enter(pose, { x: back ? 0.1 : -0.1, z: back ? 4.6 : -4.6, yaw: (back ? Math.PI : 0) + 0.5 }); }
    }
    this.cameras.use(id);
  }

  /** Step into a train that stands at the platform. @param {boolean} inward walk on into the car */
  board(service, car, inward = false) {
    const { walker, rider } = this, eye = walker.eye.clone().add(walker.slip);
    this.service = service;
    rider.board(car, eye, walker.look, inward);
    this.cameras.use('window');
  }

  /** From the train to the platform, by the door the visitor has just gone through. */
  alight() {
    const { walker, rider, service } = this, { yaw } = rider, { pitch, zoom } = rider.look, { speed } = rider;
    walker.alight(rider.place().clone(), service.stops[service.at].name, { yaw, pitch, zoom });
    const turn = yaw - rider.look.yaw, c = Math.cos(turn), s = Math.sin(turn);
    walker.speed = [speed[0] * c + speed[1] * s, speed[1] * c - speed[0] * s];
    const { car, at, pushed } = rider, side = Math.sign(at.x);
    rider.quit();
    this.cameras.use('walk');
    if (!pushed) walker.goBeside(new Vector3(side * 3.1, 0, at.z).applyQuaternion(car.quaternion).add(car.position));     // a little away from the train
  }

  /** Side and height of the platform at the train the visitor is in, while its doors are open. */
  #beside() {
    const { service, rider: { car } } = this;
    if (!car || service?.phase !== 'boarding') return null;
    const stop = service.stops[service.at], side = stop.side === 'L' ? 1 : -1, key = `${service.run.no}${service.at}${car.middle}`;
    if (this.shore?.key !== key) {
      const at = new Vector3(side * 1.6, 0, 0).applyQuaternion(car.quaternion).add(car.position);
      this.shore = { key, side, top: this.walker.level(at, stop.name) - car.position.y };
    }
    return this.shore;
  }

  /** Crew in the way. */
  #people(car) {
    const { unit } = this.hero;
    if (unit !== car.unit) return [];
    return Object.values(this.crew).map(([, conductor]) => conductor).filter((c) => c.car && c.car === this.hero.car(car.index)).map(({ root: { position: p } }) => [p.x - 0.16, p.x + 0.16, p.z - 0.16, p.z + 0.16]);
  }

  /** Cars with open doors at the platform the visitor stands on. */
  *#open() {
    const { walker } = this;
    for (const s of this.fleet.services) {
      if (s.phase !== 'boarding' || s.consist.units[0].kind !== 'k20') continue;
      const stop = s.stops[s.at];
      if (stop.name !== walker.place.station || (stop.dep === undefined && !s.plan.next)) continue;
      const side = stop.side === 'L' ? 1 : -1;
      for (const c of s.consist.cars) {
        if (c.position.distanceTo(walker.eye) > 60) continue;
        const local = this.rider.local(walker.eye, c);
        if (local.x * side > 0) yield { s, c, side, local, exits: this.rider.space(c).exits.filter((e) => c.doors.opening.get(stop.side + e.door) > 0.75) };
      }
    }
  }

  /** The visitor who walks up to an open door goes in. */
  #through() {
    const { walker } = this, [wx, wz] = walker.wish, l = Math.hypot(wx, wz), goal = this.bound;
    if (goal && !walker.path.length) this.bound = null;
    if (l < 0.3 && !goal) return;
    for (const { s, c, side, local, exits } of this.#open()) {
      if (Math.abs(local.x) > 2.45) continue;
      const door = exits.find((e) => Math.abs(e.z - local.z) < 0.6);
      if (!door) continue;
      const toward = -new Vector3(wx, 0, wz).applyQuaternion(c.quaternion.clone().invert()).x * side;
      const sent = goal?.c === c && Math.abs(goal.z - local.z) < 0.35;
      if (!sent && (walker.path.length || toward < 0.55 * l)) continue;
      this.bound = null;
      this.board(s, c, sent);
      return;
    }
  }

  /** A door of a train was pointed at: walk there and in. @param {Vector3} ray @returns {Vector3 | null} */
  aimAtDoor(ray) {
    const { walker } = this;
    this.bound = null;
    for (const { c, side, local, exits } of this.#open()) {
      const d = ray.clone().applyQuaternion(c.quaternion.clone().invert()), t = (side * 1.45 - local.x) / d.x, p = local.clone().addScaledVector(d, t);
      const door = t > 0 && t < 40 && p.y > 1 && p.y < 3.05 && exits.find((e) => Math.abs(e.z - p.z) < 0.66);
      if (!door) continue;
      const place = walker.goBeside(new Vector3(side * 1.95, 0, door.z).applyQuaternion(c.quaternion).add(c.position));
      if (place) this.bound = { c, z: door.z };
      return place;
    }
    return null;
  }

  /** The visitor who leaves a train stands on the platform nearest to it. */
  #stepOut() {
    const p = this.service.consist.middle();
    const s = this.line.main.nearest(p.x, p.z).s;
    const near = this.walker.places.map((q) => [Math.abs((q.p.use[0] + q.p.use[1]) / 2 - s), q]).sort((a, b) => a[0] - b[0])[0][1];
    const { phase, at, stops } = this.service;
    if (phase !== 'running' && at >= 0 && stops[at].name === near.station) this.walker.beside(this.rider.car ? this.rider.place() : p, near.station);
    else this.walker.stand(near.station, near.p.id);
  }

  #leave() {
    if (this.cameras.id !== 'walk') this.view('walk');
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

  /** A fixed camera for pictures: '4395,22,-7' = along the down track, to the left, above rail level. */
  look(eye, to, fov = 50) {
    const place = (text) => {
      const [s, off, up] = text.split(',').map(Number), p = this.line.main.at(s), l = Math.hypot(p.tx, p.tz);
      return new Vector3(p.x + p.tz / l * off, p.y + up, p.z - p.tx / l * off);
    };
    this.cameras.fixed = { eye: place(eye), to: place(to), fov };
  }

  /** The view of this moment in words that bring it back, also in tools/photo.mjs. */
  spot() {
    const { cameras, camera, service, line, fleet, walker } = this;
    const place = (v) => {
      const { s } = line.main.nearest(v.x, v.z), p = line.main.at(s), l = Math.hypot(p.tx, p.tz);
      return [s, ((v.x - p.x) * p.tz - (v.z - p.z) * p.tx) / l, v.y - p.y].map((n) => n.toFixed(3)).join();
    };
    const to = camera.getWorldDirection(new Vector3()).multiplyScalar(20).add(cameras.eye), aboard = service && cameras.id !== 'walk';
    const ride = aboard ? [`train=${service.run.no}`, `view=${cameras.id}`, ...(service.phase === 'running' ? [`u=${service.train.u.toFixed(2)}`, `v=${service.train.speed.toFixed(1)}`] : [])] : [];
    const words = [`t=${clock(fleet.now, true)}`, `day=${this.day}`, ...ride, `eye=${place(cameras.eye)}`, `to=${place(to)}`, `fov=${camera.fov.toFixed(1)}`, `shape=${camera.aspect.toFixed(3)}`];
    return `${aboard ? `${service.run.no}の${cameras.views[cameras.id].label}` : walker.place.station} ?${words.join('&')}`;
  }

  /** What one can do here. @returns {{label: string, act: () => void}[]} */
  offers() {
    const { cameras, walker, rider, service } = this;
    if (cameras.id === 'walk') {
      let best = null;
      for (const q of this.#open()) {
        if (Math.abs(q.local.x) > 1.5 + DOORWAY) continue;
        for (const e of q.exits) { const d = Math.abs(e.z - q.local.z); if (d < 1.6 && (!best || d < best.d)) best = { d, q, e }; }
      }
      return best ? [{ label: 'この列車に乗る', act: () => {
        const { q: { s, c, side }, e } = best, place = walker.goBeside(new Vector3(side * 1.95, 0, e.z).applyQuaternion(c.quaternion).add(c.position));
        if (place) this.bound = { c, z: e.z }; else this.board(s, c, true);
      } }] : [];
    }
    if (cameras.id !== 'window') return [];
    const list = [];
    if (rider.sitting) list.push({ label: '立つ', act: () => rider.sit(null) });
    else if (rider.chair) list.push({ label: '座る', act: () => rider.goSit() });
    if (service.phase === 'boarding' && !rider.inCab) list.push({ label: `${service.stops[service.at].name}で降りる`, act: () => rider.leave() ?? this.view('walk') });
    return list;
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
    for (const w of [this.catenary?.wire, this.yards?.wire, this.power?.wire, this.power?.bars]) if (w) this.renderer.getDrawingBufferSize(w.userData.size.value);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  frame(time) {
    const covered = this.gate.on;
    if (this.last && !covered && this.rate?.tick(time - this.last)) { this.#resize(); if (this.rate.slow) this.tune(detail('auto', this.coarse, 0.7)); }
    const dt = covered ? 0 : Math.min((time - (this.last ?? time)) / 1000, 0.1), many = this.still ? 60 : covered ? 4 : 1;
    this.last = time;
    const { cameras, hero } = this;
    const inside = () => (cameras.id === 'window' ? this.rider.car : cameras.room === 'cab' ? this.lead.pose : null);
    const pose = inside();
    const ride = pose && { service: this.service, unit: pose.unit };
    const steps = this.still ? 1 : this.pace;
    for (let i = 0; i < steps; i++) this.fleet.update(this.still ? 0 : dt, cameras.eye, ride);
    this.parked.update(this.still ? 1 : dt, cameras.eye);
    this.#cab(dt);
    if (cameras.id === 'walk') this.#through();
    const { eye } = cameras.update(dt), now = inside();
    cameras.enter(now ? hero.car(now.index) : null);
    if (this.rider.car && hero.unit === this.rider.car.unit) this.rider.show((i) => hero.car(i));
    const open = cameras.id === 'window' ? this.rider.openness : 0;
    const moved = this.stood && this.stood.distanceTo(eye) > JUMP;
    (this.stood ??= new Vector3()).copy(eye);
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
      const near = d < (now ? Math.max(34, this.detail.saloon) : this.detail.saloon);
      if (near) this.saloon(car);
      if (near && !car.saloon) ready = false;
      if (!car.saloon) continue;
      if (near !== car.saloon.root.visible) car.showSaloon(near);
      if (near) car.saloon.thin(car.root.worldToLocal(eye.clone().sub(this.origin)).z, 1, d < 12);
    }
    this.rails.update(eye, this.still ? 40 : covered ? 8 : 3);
    this.structures.update(eye);
    this.pits.update(eye);
    this.boards.update(this.fleet.plans, this.fleet.now, eye);
    this.signage.update(eye, this.renderer);
    this.crossingView.update(eye, this.renderer, this.fleet.now);
    this.power.update(eye);
    const strung = this.catenary.update(eye, many);
    const built = this.scenery.update(eye) && strung;
    const housed = this.town.update(eye, many) & this.yards.update(eye, many);
    this.settled = this.ground.update(eye) && built && housed;
    blow(this.still ? 0 : dt * steps, this.#passing(eye), this.camera.position);
    this.sky.follow(cameras.shade.clone().sub(this.origin));
    this.sky.reach(cameras.reach * (this.detail.shade ?? 1));
    const { room } = cameras;
    this.renderer.toneMappingExposure = EXPOSURE[room] + (EXPOSURE.out - EXPOSURE[room]) * open;
    this.#noise(eye, room);
    this.#air(dt, eye, room);
    this.mark.update(dt);
    this.memo.update();
    this.panel.update();
    if (moved && !covered && !this.still && !this.settled) this.gate.close();
    if (this.gate.on && this.gate.tick([this.rails, this.catenary, this.scenery, this.town, this.yards, this.ground].reduce((s, o) => s + o.left, ready ? 0 : 1), this.settled && ready)) return;
    if (this.word) { this.panel.tell(this.word); this.word = null; }         // once the cover is off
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
      const { doors } = this.rider.car ?? this.lead.pose;
      open = room === 'saloon' ? 0.06 + 0.6 * Math.max(doors.widest('L'), doors.widest('R')) : 0.06;
      if (this.cameras.id === 'window') open += (1 - open) * this.rider.openness;
      idle = Math.max(idle, 0.35);
    }
    const { id } = this.cameras;
    this.sound.around(dt, this.round.look(dt, eye), { gust: gust(this.camera.position), yaw: id === 'walk' ? this.walker.look.yaw : id === 'window' ? this.rider.yaw : 0, open, idle });
    this.sound.crossings(dt, this.crossings.list, eye, this.camera, open);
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
    if (type === 'left' && this.service === service) {
      const ended = service.phase !== 'running', inside = this.cameras.id !== 'walk';
      this.#leave();
      if (inside) this.word = `${ended ? 'この列車はここまでです' : 'この先の線路はまだ作っていません'}。${this.walker.place.station}駅のホームに移りました`;
    }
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
  app.gate.fail();
});
