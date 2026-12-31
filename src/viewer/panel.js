import { clock, seconds } from '../train/timetable.js';

const $ = (id) => document.getElementById(id);
const SETS = { '211K0': '211系', '211K100': '211系', '313B0': '313系', '313B100': '313系', '313B200': '313系', '313B400': '313系', '313B500': '313系', 383: '383系' };

const button = (label, act, pressed) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = label;
  if (pressed !== undefined) b.setAttribute('aria-pressed', pressed);
  b.addEventListener('click', () => act(b));
  return b;
};
const text = (id, value) => { if ($(id).textContent !== value) $(id).textContent = value; };
const title = (run) => (run.type === '特急' ? `特急 ${run.name ?? 'しなの'}` : run.type === 'ホームライナー' ? run.name ?? run.type : run.type);
const series = (run) => [...new Set(run.sets.map((s) => SETS[s.split('/')[0]] ?? s))].join('+');

/** Everything the visitor reads and presses. */
export class Panel {
  constructor(app) {
    this.app = app;
    const { views } = app.cameras;
    this.views = Object.entries(views).map(([id, v]) => {
      const b = button(v.label, () => app.view(id), false);
      $('views').append(b);
      return [id, b];
    });
    app.cameras.changed = (id) => this.views.forEach(([k, b]) => b.setAttribute('aria-pressed', k === id));
    $('open').addEventListener('click', () => this.open());
    $('close').addEventListener('click', () => $('menu').close());
    $('menu').addEventListener('click', (e) => { if (e.target === $('menu')) $('menu').close(); });
    for (const station of app.line.section.stations) {
      const li = document.createElement('li');
      const name = document.createElement('strong');
      name.textContent = station.name;
      li.append(name, ...station.platforms.map((p) => button(p.label ?? p.id, () => { app.go(station.name, p.id); $('menu').close(); })));
      $('stations').append(li);
    }
    $('time').addEventListener('change', () => { if ($('time').value) app.setTime(seconds($('time').value)); });
    for (const [label, by] of [['−10分', -600], ['−1分', -60], ['+1分', 60], ['+10分', 600]]) $('shift').append(button(label, () => { app.setTime(app.fleet.now + by); this.fill(); }));
    this.days = [['weekday', '平日'], ['holiday', '土休日']].map(([id, label]) => {
      const b = button(label, () => { app.setDay(id); this.fill(); }, app.day === id);
      $('days').append(b);
      return [id, b];
    });
    this.paces = [1, 4, 10].map((n) => {
      const b = button(`×${n}`, () => { app.pace = n; this.fill(); }, app.pace === n);
      $('paces').append(b);
      return [n, b];
    });
    this.sound = button('', () => { app.sound.setOn(!app.sound.on); this.fill(); });
    $('sounds').append(this.sound);
    $('bare').addEventListener('click', () => $('bare').textContent = document.body.classList.toggle('bare') ? '表示を戻す' : '表示を隠す');
    $('board').addEventListener('click', () => app.step());
    this.#joystick();
  }

  open() {
    this.fill();
    $('menu').showModal();
  }

  fill() {
    const { app } = this;
    $('time').value = clock(app.fleet.now).padStart(5, '0');
    this.days.forEach(([id, b]) => b.setAttribute('aria-pressed', id === app.day));
    this.paces.forEach(([n, b]) => b.setAttribute('aria-pressed', n === app.pace));
    this.sound.textContent = app.sound.on ? '音を切る' : '音を出す';
    $('trains').replaceChildren(...app.fleet.services.filter((s) => s.phase !== 'waiting').sort((a, b) => (a.run.dir + a.run.no).localeCompare(b.run.dir + b.run.no)).map((s) => {
      const li = document.createElement('li');
      const b = button('', () => { app.follow(s); $('menu').close(); });
      const name = document.createElement('strong'), where = document.createElement('span');
      name.textContent = `${title(s.run)} ${s.run.to}行`;
      where.textContent = `${s.run.no} ${s.run.cars}両 ${this.#where(s)}`;
      b.append(name, where);
      li.append(b);
      return li;
    }));
  }

  #where(s) {
    if (s.phase !== 'running') return `${s.stops[s.at].name}に停車中`;
    const from = s.stops[s.at]?.name, to = s.stops[s.at + 1]?.name;
    return from && to ? `${from}〜${to}` : to ? `まもなく${to}` : `${from}を出た`;
  }

  /** Left foot of the screen: a stick to walk with on a touch screen. */
  #joystick() {
    const pad = $('stick'), knob = pad.firstElementChild;
    const { walker } = this.app;
    const move = (e) => {
      const r = pad.getBoundingClientRect();
      let x = (e.clientX - r.left - r.width / 2) / (r.width * 0.36), y = (e.clientY - r.top - r.height / 2) / (r.height * 0.36);
      const l = Math.max(1, Math.hypot(x, y));
      x /= l;
      y /= l;
      walker.stick = [x, -y];
      knob.style.translate = `${x * r.width * 0.28}px ${y * r.height * 0.28}px`;
    };
    const end = () => { walker.stick = [0, 0]; knob.style.translate = ''; };
    pad.addEventListener('pointerdown', (e) => { pad.setPointerCapture(e.pointerId); move(e); });
    pad.addEventListener('pointermove', (e) => { if (pad.hasPointerCapture(e.pointerId)) move(e); });
    pad.addEventListener('pointerup', end);
    pad.addEventListener('pointercancel', end);
  }

  /** Next trains from the platform the visitor stands on. */
  #board() {
    const { app } = this;
    const { station, p } = app.walker.place;
    const { now } = app.fleet;
    const rows = [];
    for (const plan of app.fleet.plans) {
      const stop = plan.stops.find((s) => s.name === station);
      if (!stop || !Object.keys(p.serves).includes(stop.track)) continue;
      const time = stop.dep ?? stop.arr;
      if (time < now - 20) continue;
      rows.push({ time, plan, stop });
    }
    rows.sort((a, b) => a.time - b.time);
    const key = `${station}${p.id}${rows.slice(0, 5).map((r) => r.plan.run.no)}`;
    if (key === this.shown) return;
    this.shown = key;
    $('next').replaceChildren(...rows.slice(0, 5).map(({ time, plan, stop }) => {
      const tr = document.createElement('tr');
      const { run } = plan;
      for (const v of [clock(time), stop.pass ? '通過' : title(run), run.dir === 'down' ? '下り' : '上り', stop.pass || plan.stops.at(-1) === stop && plan.until ? (stop.pass ? title(run) : '当駅止まり') : run.to, `${run.cars}両`]) {
        const td = document.createElement('td');
        td.textContent = v;
        tr.append(td);
      }
      tr.className = run.type === '普通' ? '' : run.type === '快速' ? 'rapid' : 'express';
      return tr;
    }));
  }

  update() {
    const { app } = this;
    const { fleet, cameras, walker, service } = app;
    const walking = cameras.id === 'walk';
    document.body.classList.toggle('walking', walking);
    text('clock', `${clock(fleet.now, true)}`);
    text('day', app.day === 'weekday' ? '平日' : '土休日');
    if (walking) {
      text('where', `${walker.place.station}  ${walker.place.p.label ?? walker.place.p.id}`);
      text('what', '');
      this.#board();
    } else if (service) {
      const { run, train, next } = service;
      text('where', `${title(run)} ${run.to}行`);
      const left = next && next.u - train.u;
      text('what', `${run.no}  ${series(run)} ${run.cars}両  ${service.phase === 'running' ? (next ? `次は${next.name} ${left > 950 ? `${(left / 1000).toFixed(1)} km` : `${Math.max(0, Math.round(left / 10) * 10)} m`}` : '') : `${next.name} ${service.status}`}`);
      text('speed', String(Math.round(train.speed)));
      text('handle', train.brake ? (train.brake === 8 ? '非常' : `B${train.brake}`) : train.notch ? `P${train.notch}` : 'N');
      text('bc', String(Math.round(train.bc)));
      text('state', service.status);
    }
    for (const [id, b] of this.views) b.hidden = id !== 'walk' && !service || ['cab', 'desk', 'window'].includes(id) && !app.inside;
    const step = app.offer();
    $('board').hidden = !step;
    if (step) text('board', step.label);
  }
}
