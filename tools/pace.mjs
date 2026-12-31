// Speeds that make each train of data/timetable.json run as long between two stops as its times say.
import { readFileSync, writeFileSync } from 'node:fs';
import { Line } from '../src/line/line.js';
import { Train } from '../src/train/driver.js';
import { plans } from '../src/train/timetable.js';

const json = (p) => JSON.parse(readFileSync(new URL(`../data/${p}.json`, import.meta.url)));
const line = new Line(json('route'), json('section'), json('operation'));
const file = new URL('../data/timetable.json', import.meta.url);
const timetable = JSON.parse(readFileSync(file));
const LEAVE = 8;                         // from the time of departure to the first turn of the wheels
const ENTER = 78;
const LOW = 40;

const ways = new Map();
function way(path, dir, total, vehicle) {
  const key = [path, dir, total, vehicle].join();
  if (!ways.has(key)) {
    const w = line.way(line.paths.get(path), dir, total, vehicle);
    const train = new Train(line.operation, { vehicle, skill: 1, random: () => 0.5 });
    train.run(w);
    ways.set(key, { w, top: train.top });
  }
  return ways.get(key);
}

/** Seconds from `from` (standing, or running when null) to `to`; `mark` starts the clock on the way. */
function run({ w, top }, vehicle, total, from, to, cap, mark, until) {
  const t = new Train(line.operation, { vehicle, skill: 1, random: () => 0.5 });
  t.way = w;
  t.top = top;
  t.cap = cap;
  if (from === null) Object.assign(t, { u: total, speed: Math.min(ENTER, t.ceiling(total)), brake: 0, bc: 0 });
  else t.u = from;
  t.depart(to);
  let time = 0, zero = mark === undefined ? 0 : null;
  while (t.going && time < 1500) {
    t.update(0.25);
    time += 0.25;
    if (zero === null && t.u >= mark) zero = time;
    if (until !== undefined && t.u >= until) break;
  }
  return time - (zero ?? 0);
}

const memo = new Map();
let worst = 0, late = [];
for (const day of ['weekday', 'holiday']) for (const plan of plans(line, timetable, day)) {
  const { stops, run: r, path, dir, vehicle } = plan;
  const total = vehicle === '383' ? 128.865 : r.cars * 20;
  const own = way(path, dir, total, vehicle);
  const u = stops.map((s) => own.w.place(s.d) + total / 2);
  const caps = Array(stops.length + 1).fill(null);
  let from = -1;
  for (let k = 0; k <= stops.length; k++) {
    if (stops[k]?.pass) continue;
    const between = [];
    for (let i = from + 1; i < k; i++) between.push(i);
    let mark, until, want;
    if (from < 0) {
      if (!between.length) { from = k; continue; }                                    // comes in when it has to
      mark = u[between[0]];
      want = stops[k].arr - stops[between[0]].arr;
    } else {
      const last = stops[k] ?? stops[between.at(-1)];
      if (!last) break;
      if (!stops[k]) until = u[between.at(-1)];
      want = last.arr - stops[from].dep - LEAVE;
    }
    const goal = stops[k] ? u[k] : own.w.length + 400;
    const key = [path, dir, total, from, k, Math.round(want / 4)].join();
    if (!memo.has(key)) {
      const time = (cap) => run(own, vehicle, total, from < 0 ? null : u[from], goal, cap, mark, until);
      let lo = LOW, hi = 135;
      const quick = time(Infinity);
      if (quick >= want) memo.set(key, [null, quick - want]);
      else {
        for (let i = 0; i < 7; i++) { const m = (lo + hi) / 2; if (time(m) > want) lo = m; else hi = m; }
        memo.set(key, [Math.round(hi * 10) / 10, time(hi) - want]);
      }
    }
    const [cap, miss] = memo.get(key);
    caps[k] = cap;
    if (miss > worst) worst = miss;
    if (miss > 12) late.push(`${r.no} ${stops[from]?.name ?? '入'}-${stops[k]?.name ?? '出'} +${miss.toFixed(0)}`);
    from = k;
  }
  while (caps.length && caps.at(-1) === null) caps.pop();
  if (caps.length) r.caps = caps; else delete r.caps;
}
console.log('legs', memo.size, 'worst', worst.toFixed(1), 'late', late.length, late.slice(0, 12).join(' | '));
const list = [...memo].map(([k, [c]]) => c).filter(Boolean).sort((a, b) => a - b);
console.log('caps', list[0], list[Math.floor(list.length / 2)], list.at(-1));
const { runs, ...head } = timetable;
writeFileSync(file, `${JSON.stringify(head).slice(0, -1)},\n"runs":{${Object.entries(runs).map(([d, l]) => `"${d}":[\n${l.map((x) => JSON.stringify(x)).join(',\n')}\n]`).join(',\n')}}}\n`);
