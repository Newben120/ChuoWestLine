// Where the trains of the timetable come to a stand: station, track, direction, number of cars, place of the leading end on the track.
// node tools/stops.mjs   (used by tools/build_signals.py)
import { readFileSync } from 'node:fs';
import { Line } from '../src/line/line.js';
import { Consist } from '../src/train/consist.js';
import { plans } from '../src/train/timetable.js';

const json = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url)));
const line = new Line(json('data/route.json'), json('data/section.json'), json('data/operation.json'));
const stocks = new Map(['k20', 'a4'].map((id) => [id, { cars: json(`public/trains/${id}.json`).cars }]));
const { motion } = json('vendor/k20/data/interior.json').doorway;
const all = new Map();
for (const day of ['weekday', 'holiday']) for (const plan of plans(line, json('data/timetable.json'), day)) {
  const { total, cars } = new Consist(plan.units, stocks, motion), path = line.paths.get(plan.path);
  for (const s of plan.stops) {
    if (s.pass) continue;
    const p = path.at(s.d + (plan.dir * total) / 2), t = line.tracks.get(s.track);
    const row = { station: s.name, track: s.track, dir: plan.dir, cars: cars.length, express: plan.vehicle === '383', own: +t.nearest(p.x, p.z).s.toFixed(1), side: s.side };
    all.set(JSON.stringify([s.name, s.track, plan.dir, cars.length, plan.vehicle]), row);
  }
}
console.log(JSON.stringify([...all.values()]));
