// Runs the trains of a day without pictures: do they keep their times, and does any stand or run where another one is?
// node tools/check_day.mjs weekday 5:30 8:00        SHUT=12327: when this crossing is closed
import { readFileSync } from 'node:fs';
import { Line } from '../src/line/line.js';
import { Consist } from '../src/train/consist.js';
import { Service } from '../src/train/service.js';
import { Signals } from '../src/train/signals.js';
import { Crossings } from '../src/train/crossings.js';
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
const signals = process.argv[5] === 'free' ? null : new Signals(line, json('data/signals.json').made.signals);
const crossings = new Crossings(line, json('data/crossings.json'));
const shut = crossings.list.map((c) => ({ c, closed: [], lead: Infinity, slow: 0, bad: 0 }));
const waits = new Map();
const late = [], hits = new Map(), running = [];
const approach = (plan) => {
  const s = new Service(line, new Consist(plan.units, stocks, motion), plan);
  s.enter(0, 78);
  let t = 0;
  while (t < 900) { s.train.update(0.5); t += 0.5; if (!s.train.going || (s.stops[0].pass && s.train.u > s.stops[0].u)) break; }
  return t;
};
const pending = all.map((plan) => ({ plan, at: plan.starts ? plan.since : plan.stops[0].arr - approach(plan) })).filter((p) => p.at >= t0 && p.at < t1).sort((a, b) => a.at - b.at);
const tail = [], begun = new Set();
for (let now = t0; now < t1 + 1500 && (now < t1 || running.length); now += STEP) {
  while (pending.length && pending[0].at <= now) {
    const { plan } = pending.shift();
    if (plan.after && begun.has(plan.after)) continue;                   // the train that arrived goes on as this one
    begun.add(plan.run.no);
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
    if (next) { const f = start(next, s.consist); f.stand(0, now); running.push(f); begun.add(next.run.no); }
  }
  signals?.update(running, now);
  crossings.update(running, now, STEP);
  for (const q of shut) {                                                 // are the arms down before a train comes, and for how long?
    const { c } = q;
    if (Math.max(c.arm, c.late) > 0) q.down = null; else q.down ??= now;
    if (c.rings) q.from ??= now; else if (q.from) { q.closed.push(now - q.from); if (process.env.SHUT === c.id) console.log(c.id, clock(q.from, true), clock(now, true)); q.from = null; }
    for (const s of running) {
      const u = s.crossings?.[crossings.list.indexOf(c)], half = c.width / 2;
      if (u == null || s.train.u < u - half || s.train.u - s.consist.total > u + half) continue;
      if (q.down === null) { q.bad += 1; continue; }
      if ((q.met ??= new Set()).has(s)) continue;
      q.met.add(s);
      const lead = now - q.down;
      if (q.closed.length + (q.from ? 1 : 0) > 1) q.lead = Math.min(q.lead, lead);
    }
  }
  for (const s of running) if (s.held && s.phase === 'checking' || s.phase === 'running' && s.train.speed < 1 && s.train.going && s.train.u < s.signalWay?.on[s.given]?.u && s.train.u > s.signalWay.on[s.given].u - 60) { const k = `${s.run.no} ${s.signalWay.on[s.given].sig.id}`; waits.set(k, (waits.get(k) ?? 0) + STEP); }
  if (process.env.TRACE && now % 10 === 0 && now < t0 + 60 * Number(process.env.TRACE)) console.log(clock(now, true), running.map((s) => `${s.run.no} ${s.dir > 0 ? '+' : '-'}${s.pathId.split('+').slice(1)} u${s.train.u.toFixed(0)} v${s.train.speed.toFixed(0)} ${s.phase.slice(0, 5)} stop${s.next?.u.toFixed(0)} sig ${s.signalWay?.on[s.given]?.sig.id}${s.held ? ' held' : ''}${s.waitsFor ? ` for ${s.waitsFor.run.no}` : ''}`).join(' | '));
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
console.log('  stood before a signal at stop (s):', [...waits].filter(([, t]) => t > 2).map(([k, t]) => `${k} ${t.toFixed(0)}`).join(', ') || 'none');
for (const { c, closed, lead, bad } of shut) console.log(`踏切 ${c.id}: ${closed.length}回、平均 ${Math.round(closed.reduce((a, b) => a + b, 0) / closed.length)}秒、最長 ${Math.round(Math.max(...closed))}秒、閉まってから列車まで最短 ${Math.round(lead)}秒${bad ? `、開いたまま ${bad}` : ''}`);
