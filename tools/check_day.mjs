// Runs the trains of a day without pictures: do they keep their times, and does any stand or run where another one is?
// node tools/check_day.mjs weekday 5:30 8:00
import { readFileSync } from 'node:fs';
import { Line } from '../src/line/line.js';
import { Consist } from '../src/train/consist.js';
import { Service } from '../src/train/service.js';
import { clock, plans, seconds } from '../src/train/timetable.js';

const json = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url)));
const [day = 'weekday', from = '13:00', to = '14:00'] = process.argv.slice(2);
const line = new Line(json('data/route.json'), json('data/section.json'), json('data/operation.json'));
const { motion } = json('vendor/k20/data/interior.json').doorway;
const stocks = new Map(['k20', 'a4'].map((id) => [id, { cars: json(`public/trains/${id}.json`).cars }]));
const all = plans(line, json('data/timetable.json'), day);
const t0 = seconds(from), t1 = seconds(to), STEP = 0.5;

const start = (plan, consist) => {
  const s = new Service(line, consist ?? new Consist(plan.units, stocks, motion), plan);
  s.plan = plan;
  s.listen((type, stop) => {
    if (type !== 'stop' || stop.arr === undefined || plan.starts && s.at === 0) return;
    late.push([s.now - stop.arr, plan.run.no, stop.name]);
  });
  s.consist.setDoors = () => {};
  return s;
};
const late = [], hits = new Map(), running = [];
const approach = (plan) => {
  const s = new Service(line, new Consist(plan.units, stocks, motion), plan);
  s.enter(0, 78);
  let t = 0;
  while (t < 900) { s.train.update(0.5); t += 0.5; if (!s.train.going || (s.stops[0].pass && s.train.u > s.stops[0].u)) break; }
  return t;
};
const pending = all.map((plan) => ({ plan, at: plan.starts ? plan.since : plan.stops[0].arr - approach(plan) })).filter((p) => p.at >= t0 && p.at < t1).sort((a, b) => a.at - b.at);
const tail = [];
for (let now = t0; now < t1 + 1500 && (now < t1 || running.length); now += STEP) {
  while (pending.length && pending[0].at <= now) {
    const { plan } = pending.shift();
    if (plan.after && all.some((p) => p.run.no === plan.after) && now > t0 + 1500) continue;
    const s = start(plan);
    if (plan.starts) s.stand(0, now); else s.enter(now, 78);
    running.push(s);
  }
  for (const s of [...running]) {
    s.update(STEP, false);
    const over = s.plan.until !== undefined && s.phase === 'boarding' && s.at === s.stops.length - 1 && now >= s.plan.until;
    if (!s.gone && !over) continue;
    running.splice(running.indexOf(s), 1);
    if (s.gone) tail.push(0);
    const next = over && s.plan.next && all.find((p) => p.run.no === s.plan.next);
    if (next) { const f = start(next, s.consist); f.stand(0, now); running.push(f); }
  }
  if (now % 2) continue;
  for (let i = 0; i < running.length; i++) for (let j = i + 1; j < running.length; j++) {
    const a = running[i], b = running[j];
    if (Math.hypot(a.consist.middle().x - b.consist.middle().x, a.consist.middle().z - b.consist.middle().z) > 260) continue;
    for (const c of a.consist.cars) for (const d of b.consist.cars) {
      const dx = d.position.x - c.position.x, dz = d.position.z - c.position.z;
      if (dx * dx + dz * dz > 400) continue;
      const q = c.quaternion, fx = 2 * (q.x * q.z + q.w * q.y), fz = 1 - 2 * (q.x * q.x + q.y * q.y);
      const along = Math.abs(dx * fx + dz * fz), side = Math.abs(dx * fz - dz * fx);
      if (along < 19.5 && side < 2.9 && Math.abs(d.position.y - c.position.y) < 3) {
        const key = `${a.run.no} ${a.next?.name ?? ''}/${b.run.no} ${b.next?.name ?? ''}`;
        const h = hits.get(key) ?? { first: clock(now, true), n: 0, side: 9 };
        h.n++; h.side = Math.min(h.side, side); h.last = clock(now, true);
        hits.set(key, h);
      }
    }
  }
}
late.sort((a, b) => b[0] - a[0]);
const v = late.map((l) => l[0]).sort((a, b) => a - b);
console.log(day, from, to, 'stops', v.length, 'late: median', v[v.length >> 1]?.toFixed(0), '95%', v[Math.floor(v.length * 0.95)]?.toFixed(0), 'worst', late.slice(0, 6).map((l) => `${l[1]} ${l[2]} ${l[0].toFixed(0)}`).join(', '), '| early', late.slice(-2).map((l) => `${l[1]} ${l[2]} ${l[0].toFixed(0)}`).join(', '));
for (const [k, h] of hits) console.log('  overlap', k, JSON.stringify(h));
