import { substitute } from './consist.js';

/** "13:16" or "13:16:30" as seconds after midnight. */
export const seconds = (text) => text.split(':').reduce((t, v, i) => t + Number(v) * [3600, 60, 1][i], 0);

/** Seconds after midnight as "13:16" or "13:16:05". */
export const clock = (t, exact = false) => {
  const s = Math.floor(((t % 86400) + 86400) % 86400);
  const two = (v) => String(v).padStart(2, '0');
  return `${Math.floor(s / 3600)}:${two(Math.floor(s / 60) % 60)}${exact ? `:${two(s % 60)}` : ''}`;
};

const noise = (text) => {                                                    // the same train always has the same driver
  let h = 7;
  for (const c of text) h = (h * 31 + c.charCodeAt(0)) | 0;
  return Math.abs(Math.sin(h) * 43758.5453) % 1;
};

/**
 * What the fleet needs to know of each train of a day.
 * @param {Line} line @param {{runs: {weekday: object[], holiday: object[]}}} timetable data/timetable.json @param {'weekday' | 'holiday'} day
 */
export function plans(line, timetable, day) {
  const list = timetable.runs[day].map((run) => {
    const dir = run.dir === 'down' ? 1 : -1;
    const path = line.compose(run.dir, run.via ?? []);
    const at = new Map(run.at.map(([name, arr, dep]) => [name, { arr, dep }]));
    const all = line.stops(line.paths.get(path));
    const stops = (dir > 0 ? all : all.reverse()).filter((s) => at.has(s.name)).map((s) => {
      const { arr, dep } = at.get(s.name);
      const pass = dep === undefined && arr !== undefined && String(arr).startsWith('=');
      const time = (v) => (v ? seconds(String(v).replace('=', '')) : undefined);
      return pass ? { ...s, pass, arr: time(arr), dep: time(arr) } : { ...s, arr: time(arr) ?? time(dep), dep: time(dep) };
    });
    const starts = Boolean(run.starts), ends = Boolean(run.ends);
    return {
      run, path, dir, stops, starts, vehicle: run.stock === 'a4' ? '383' : '211-5000', units: substitute(run),
      skill: 0.35 + 0.65 * noise(run.no) ** 0.6, random: Math.random,
      since: starts ? seconds(run.since ?? '0:00') : undefined, until: ends ? seconds(run.until) : undefined, next: run.next, after: run.after,
    };
  });
  for (const p of list) {                                                // a set that has turned stands there as its next train from then on
    const before = p.after && list.find((q) => q.run.no === p.after);
    if (before?.until !== undefined && p.since !== undefined) p.since = Math.min(p.since, before.until);
  }
  return list;
}
