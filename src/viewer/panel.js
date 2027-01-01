import { clock, seconds } from '../train/timetable.js';
import { QUALITIES } from './quality.js';

const $ = (id) => document.getElementById(id);
const SETS = { '211K0': '211系', '211K100': '211系', '313B0': '313系', '313B100': '313系', '313B200': '313系', '313B400': '313系', '313B500': '313系', 383: '383系' };

const NOTE = {
  auto: 'この端末に合わせます。動きが重いときは自動で軽くします。',
  middle: '軽くします。電池を長もちさせたいときにも。',
  best: '簡易モデルは、見分けがつかない遠くでだけ使います。重いので、動きが遅くなることがあります。',
};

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
      const b = button(v.label, () => { app.view(id); this.#pick(false); }, false);
      $('views').append(b);
      return [id, b];
    });
    app.cameras.changed = (id) => this.views.forEach(([k, b]) => b.setAttribute('aria-pressed', k === id));
    $('open').addEventListener('click', () => this.open());
    $('pick').addEventListener('click', () => this.#pick(!document.body.classList.contains('pick')));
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
    this.qualities = QUALITIES.map(([id, label]) => {
      const b = button(label, () => { $('menu').close(); app.setQuality(id); }, app.quality === id);
      $('qualities').append(b);
      return [id, b];
    });
    this.sound = button('', () => { app.sound.setOn(!app.sound.on); this.fill(); });
    $('sounds').append(this.sound);
    $('copy').append(button('コピー', async (b) => {
      const field = $('spot');
      field.focus();
      field.setSelectionRange(0, field.value.length);
      const done = await navigator.clipboard?.writeText(field.value).then(() => true, () => false) || document.execCommand('copy');
      b.textContent = done ? 'コピーしました' : '長押しでコピー';
      setTimeout(() => b.textContent = 'コピー', 3000);
    }));
    $('bare').addEventListener('click', () => $('bare').textContent = document.body.classList.toggle('bare') ? '表示を戻す' : '表示を隠す');
    $('head').addEventListener('click', () => $('head').setAttribute('aria-expanded', document.body.classList.toggle('more')));
  }

  /** On a phone the points of view are shown only while one is being chosen. */
  #pick(on) {
    document.body.classList.toggle('pick', on);
    $('pick').setAttribute('aria-expanded', on);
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
    this.qualities.forEach(([id, b]) => b.setAttribute('aria-pressed', id === app.quality));
    $('quality').textContent = NOTE[app.quality];
    $('spot').value = app.spot();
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

  /** What one can do in a train, shown once. */
  #teach() {
    $('hint').textContent = '座席をタップで座る・奥の扉をタップで隣の車両へ';
    $('hint').classList.remove('done');
    this.told = setTimeout(() => $('hint').classList.add('done'), 6000);
  }

  /** @param {string} line said once at the foot of the view */
  tell(line) {
    $('hint').textContent = line;
    $('hint').classList.remove('done');
    clearTimeout(this.told);
    this.told = setTimeout(() => $('hint').classList.add('done'), 8000);
  }

  #where(s) {
    if (s.phase !== 'running') return `${s.stops[s.at].name}に停車中`;
    const from = s.stops[s.at]?.name, to = s.stops[s.at + 1]?.name;
    return from && to ? `${from}〜${to}` : to ? `まもなく${to}` : `${from}を出た`;
  }

  /** Next trains from the platform the visitor stands on. */
  #board() {
    const { app } = this;
    const { station, p } = app.walker.place;
    const { now } = app.fleet;
    const moment = `${station}${p.id}${Math.floor(now)}`;
    if (moment === this.moment) return;
    this.moment = moment;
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
    document.body.classList.toggle('riding', cameras.id === 'window');
    document.body.classList.toggle('feet', cameras.onFoot);
    if (cameras.id === 'window' && !this.taught) { this.taught = 1; this.#teach(); }
    text('clock', `${clock(fleet.now, true)}`);
    text('day', app.day === 'weekday' ? '平日' : '土休日');
    if (walking) {
      if (walker.pace > 0.5 && !this.taught) $('hint').classList.add('done');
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
    $('pick').hidden = !service;
    for (const [id, b] of this.views) b.hidden = !service || ['cab', 'desk', 'window'].includes(id) && !app.inside;
    this.wait = ((this.wait ?? 0) + 1) % 8;
    if (this.wait) return;
    const offers = app.offers(), key = offers.map((o) => o.label).join();
    this.offers = offers;
    if (key === this.offered) return;
    this.offered = key;
    document.body.classList.toggle('offering', offers.length > 0);
    $('board').replaceChildren(...offers.map((o, i) => button(o.label, () => this.offers[i]?.act())));
  }
}
