import { Group, NeutralToneMapping, PCFShadowMap, PerspectiveCamera, Scene, Vector3, WebGLRenderer } from 'three';
import route from '../../data/route.json';
import section from '../../data/section.json';
import operation from '../../data/operation.json';
import trackSpec from '../../data/track.json';
import timetable from '../../data/timetable.json';
import formationData from '../../vendor/k20/data/formation.json';
import displays from '../../vendor/k20/data/displays.json';
import dimensions from '../../vendor/k20/data/dimensions.json';
import interior from '../../vendor/k20/data/interior.json';
import { loadFormation, loadSaloon } from '../../vendor/k20/vehicle/index.js';
import { Ground } from '../line/ground.js';
import { Line } from '../line/line.js';
import { Parts } from '../line/parts.js';
import { Rails } from '../line/rails.js';
import { Structures } from '../line/structures.js';
import { Conductor, Driver } from '../train/crew.js';
import { Service } from '../train/service.js';
import { TrainSet } from '../train/set.js';
import { Cameras } from './cameras.js';
import { Sky } from './sky.js';
import { distance, Sound } from './sound.js';

const BASE = import.meta.env.BASE_URL;
const INSIDE = { lamp: 0.18, day: [0.165, 0.175, 0.19] };
const EXPOSURE = { out: 1.0, saloon: 1.5, cab: 1.2 };
const CAB_BOOST = 1.9;
const DIAL = { speed: 140, pressure: 1000 };
const NOTCHES = 5, BRAKES = 9;
const RECENTRE = 600;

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

class App {
  constructor() {
    this.coarse = matchMedia('(pointer: coarse)').matches;
    this.renderer = new WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' });
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, Number(query.get('pixels')) || 2));
    this.scene = new Scene();
    this.world = new Group();                    // everything on the line; moved so that the camera stays near the middle of the numbers
    this.scene.add(this.world);
    this.origin = new Vector3();
    this.camera = new PerspectiveCamera(50, 1, 0.3, 40000);
    this.sky = new Sky(this.renderer, this.scene, this.coarse ? 2048 : 4096);
    this.sound = new Sound(BASE);
    this.pace = 1;
    this.saloons = new Map();
    this.line = new Line(route, section, operation);
    addEventListener('resize', () => this.#resize());
    this.#resize();
  }

  async load() {
    const progress = (v) => { $('load').querySelector('progress').value = v; };
    const [{ formation, errors }, ground, parts] = await Promise.all([
      loadFormation({
        formation: formationData, displays, dimensions, interior, lampLights: false, resolveUrl: (def) => `${BASE}k20/${def.id}.glb`,
        onProgress: ({ loaded, total }) => progress(total ? 0.8 * loaded / total : 0.1),
      }),
      Ground.load(`${BASE}world/`),
      Parts.load(`${BASE}parts/`, ['track']),
    ]);
    if (errors.length) console.warn(...errors);
    this.formation = formation;
    this.ground = ground;
    this.rails = new Rails([...this.line.tracks.values()], parts, trackSpec, this.coarse ? { fine: 14, stones: 8 } : { fine: 24, stones: 14 });
    this.structures = new Structures(this.line);
    this.world.add(ground.group, this.rails.group, this.structures.group, ...formation.cars.map((c) => c.root));
    formation.cars.forEach((c) => shadowsOfLargeParts(c.root));
    this.set = new TrainSet(formation);
    this.run = timetable.solo4car.weekday.find((t) => t.no === '143M');
    formation.setServiceType('local', { immediate: true });
    formation.setDestination('kozoji', { immediate: true });
    formation.setHeadlights({ front: true, rear: false });
    formation.setTaillights({ front: false, rear: true });
    formation.setPantograph(1);
    formation.setEmission({ roll: 0.12, led: 1.3, cabin: 0.05 });
    this.service = new Service(this.line, this.set, { path: 'downKozoji5', vehicle: '211-5000', skill: query.get('skill') ? Number(query.get('skill')) : 1 });
    this.service.listen((type, detail) => this.#heard(type, detail));
    formation.doors.listen((type, detail) => this.#door(type, detail));
    this.lead = formation.cars.find((c) => c.def.cab === 'front');
    this.tail = formation.cars.find((c) => c.def.cab === 'rear');
    this.driver = new Driver(this.lead);
    this.conductor = new Conductor(this.tail);
    this.cameras = new Cameras(this, $('view'));
    this.#panel();
    if (query.has('stop')) this.service.jump(Number(query.get('stop')));
    if (query.has('u')) this.place(Number(query.get('u')), Number(query.get('v') ?? 80));
    this.cameras.use(query.get('view') ?? 'out');
    this.still = query.has('still');
    this.renderer.setAnimationLoop((t) => this.frame(t));
    progress(1);
    $('load').classList.add('done');
    await this.saloon(this.lead);
  }

  /** For checks: put the running train somewhere. @param {number} u place of its leading end @param {number} speed km/h */
  place(u, speed) {
    const { service } = this;
    const next = service.stops.findIndex((s) => s.u > u);
    service.jump(Math.max(next - 1, 0));
    this.formation.setDoors('both', 0);
    Object.assign(service.train, { u, speed, brake: 0, bc: 0 });
    service.train.depart(service.stops[Math.max(next, 1)].u);
    service.phase = 'running';
    service.place();
  }

  saloon(car) {
    if (!this.saloons.has(car.id)) {
      const { cab, interior: { z } } = interior.cars[car.id];
      const wall = interior.cabRoom.frontWallZ.value;
      const rooms = { saloon: z, ...(cab && { cab: cab === 'front' ? [z[1], wall] : [-wall, z[0]] }) };
      this.saloons.set(car.id, loadSaloon(car, { base: `${BASE}k20/`, rooms }).then((s) => {
        shadowsOfLargeParts(s.root, Infinity);
        car.setSaloon(s);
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
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  frame(time) {
    const dt = Math.min((time - (this.last ?? time)) / 1000, 0.1);
    this.last = time;
    if (!this.still) for (let i = 0; i < this.pace; i++) this.service.update(dt);
    this.#cab(dt);
    const { eye } = this.cameras.update(dt);
    if (eye.distanceTo(this.origin) > RECENTRE) {
      this.origin.copy(eye).round();
      this.world.position.copy(this.origin).negate();
      this.world.updateMatrixWorld(true);
    }
    this.camera.position.copy(eye).sub(this.origin);
    this.camera.updateMatrixWorld();
    for (const car of this.formation.cars) {
      if (!car.saloon) continue;
      const d = distance(car.root.position, eye);
      const near = d < (car === this.lead ? 34 : 22);
      if (near !== car.saloon.root.visible) car.showSaloon(near);
      if (near) car.saloon.thin(car.root.worldToLocal(eye.clone().sub(this.origin)).z, 1, d < 12);
    }
    this.set.place(this.set.path, this.set.front);
    this.rails.update(eye, this.still ? 40 : 3);
    this.settled = this.ground.update(eye, this.still ? 40 : 1);
    this.sky.follow(this.cameras.shade.clone().sub(this.origin));
    this.sky.reach(this.cameras.reach);
    this.renderer.toneMappingExposure = EXPOSURE[this.cameras.room];
    this.sound.run(this.service.train.speed, this.cameras.room === 'out' ? this.#away(eye) : 0, this.cameras.room !== 'out');
    this.#show();
    if (this.still && !(this.settled && this.lead.saloon)) return;          // pictures for checks: only the finished one
    this.renderer.render(this.scene, this.camera);
  }

  #away(eye) {
    return Math.min(...this.formation.cars.map((c) => distance(c.root.position, eye)));
  }

  #cab(dt) {
    const { train } = this.service;
    this.driver.update(dt, { master_controller: train.notch / NOTCHES, brake_valve: train.brake / BRAKES });
    this.lead.setCabPart('gauge_speed', train.speed / DIAL.speed);
    this.lead.setCabPart('gauge_pressure_brake', train.bc / DIAL.pressure);
    this.conductor.side(this.service.next.side);
  }

  #heard(type) {
    if (type === 'buzzer') {
      const { eye, room, car } = this.cameras;
      const cab = this.lead.root.position;
      const inCab = room === 'cab';
      this.sound.play('buzzer', inCab ? 1 : distance(cab, eye), { walls: inCab ? 0 : car === this.lead ? 0.7 : 1, gain: 1.6 });
    }
  }

  #door(type, { carId, side, door, action, at, wait } = {}) {
    if (type !== 'door:signal') return;
    const car = this.formation.car(carId);
    const place = car.doorway(side, door).add(this.origin).sub(this.world.position).sub(this.origin);
    const d = distance(place, this.cameras.eye);
    const lead = interior.doorway.motion.sound[action].lead;
    this.sound.play(action, d, { walls: this.cameras.room === 'cab' ? 0.8 : 0, delay: Math.max(wait - lead, 0), from: at, gain: 0.7 });
  }

  #panel() {
    const button = (parent, label, act, pressed) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      if (pressed !== undefined) b.setAttribute('aria-pressed', pressed);
      b.addEventListener('click', () => act(b));
      parent.append(b);
      return b;
    };
    const { views } = this.cameras;
    this.viewButtons = Object.entries(views).map(([id, v]) => [id, button($('views'), v.label, () => this.cameras.use(id), false)]);
    this.cameras.changed = (id) => this.viewButtons.forEach(([k, b]) => b.setAttribute('aria-pressed', k === id));
    this.stopItems = this.service.stops.map((s, i) => {
      const li = document.createElement('li');
      button(li, s.name, () => this.service.jump(i)).title = `${s.name}へ移る`;
      $('stops').append(li);
      return li;
    });
    const pace = button($('tools'), '速さ ×1', () => {
      this.pace = this.pace === 1 ? 4 : this.pace === 4 ? 10 : 1;
      pace.textContent = `速さ ×${this.pace}`;
    });
    const skill = button($('tools'), '', () => {
      const { train } = this.service;
      train.skill = train.skill > 0.5 ? 0.2 : 1;
      name();
    });
    const name = () => { skill.textContent = `運転士: ${this.service.train.skill > 0.5 ? '上手' : '不慣れ'}`; };
    name();
    const sound = button($('tools'), '音 入', () => {
      this.sound.setOn(!this.sound.on);
      sound.textContent = `音 ${this.sound.on ? '入' : '切'}`;
    });
    const bare = button($('tools'), '表示を隠す', () => {
      const on = document.body.classList.toggle('bare');
      bare.textContent = on ? '表示を戻す' : '表示を隠す';
    });
    $('train').textContent = `${this.run.no} ${this.run.type} ${this.run.to}行  211系K20編成 4両`;
  }

  #show() {
    const { service } = this;
    const { train } = service;
    const set = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };
    const running = service.phase === 'running';
    const left = service.next.u - train.u;
    set('next', running ? `次は ${service.next.name}  ${left > 950 ? `${(left / 1000).toFixed(1)} km` : `${Math.max(0, Math.round(left / 10) * 10)} m`}` : service.next.name);
    set('speed', String(Math.round(train.speed)));
    set('handle', train.brake ? (train.brake === 8 ? '非常' : `B${train.brake}`) : train.notch ? `P${train.notch}` : 'N');
    set('bc', String(Math.round(train.bc)));
    set('state', service.status);
    this.stopItems.forEach((li, i) => li.classList.toggle('now', service.stops[i] === service.next));
  }
}

const app = window.app = new App();
app.load().catch((error) => {
  console.error(error);
  $('load').querySelector('p').textContent = '読み込めませんでした。ページを開き直してください。';
});
