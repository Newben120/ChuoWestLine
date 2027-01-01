import { left } from '../line/track.js';

// The way over a platform round benches, columns and stairs, on a grid along the track (s) and across it (off).

const COARSE = 0.4;

/** @param {{line: Line, edge: (s: number) => [number, number], blocks: number[][], room: number, from: number[], to: number[], use: number[], grid?: number}} q edge: least and largest off a visitor may reach; places as [s, off] @returns {number[][]} corners of the way as [s, off], empty if there is none */
export function way({ edge, blocks, room, from, to, use, grid: GRID = COARSE }) {
  const free = (s, o) => !blocks.some(([s0, s1, o0, o1]) => s > s0 - room && s < s1 + room && o > o0 - room && o < o1 + room);
  const clear = ([s, o], [t, p]) => {
    const n = Math.ceil(Math.hypot(t - s, p - o) / 0.15);
    for (let i = 1; i <= n; i++) if (!free(s + (t - s) * i / n, o + (p - o) * i / n)) return false;
    return true;
  };
  if (clear(from, to)) return [to];
  const a = Math.max(use[0], Math.min(from[0], to[0]) - 14), b = Math.min(use[1], Math.max(from[0], to[0]) + 14);
  const rows = Math.max(2, Math.ceil((b - a) / GRID) + 1), ends = Array.from({ length: rows }, (_, i) => edge(a + i * GRID));
  const low = Math.min(...ends.map((e) => e[0])), cols = Math.ceil((Math.max(...ends.map((e) => e[1])) - low) / GRID) + 1;
  const place = (k) => [a + Math.floor(k / cols) * GRID, low + (k % cols) * GRID];
  const open = new Uint8Array(rows * cols);
  for (let k = 0; k < open.length; k++) { const [s, o] = place(k), e = ends[Math.floor(k / cols)]; open[k] = o >= e[0] && o <= e[1] && free(s, o) ? 1 : 0; }
  const nearest = ([s, o]) => {
    let best = -1, least = 2.5;
    for (let k = 0; k < open.length; k++) if (open[k]) { const [t, p] = place(k), d = Math.hypot(t - s, p - o); if (d < least) { least = d; best = k; } }
    return best;
  };
  const start = nearest(from), goal = nearest(to);
  if (start < 0 || goal < 0) return [];
  const [gs, go] = place(goal), cost = new Float32Array(open.length).fill(Infinity), back = new Int32Array(open.length).fill(-1), ask = [];
  const put = (k, c) => { const [s, o] = place(k), f = c + Math.hypot(s - gs, o - go); let i = ask.length; ask.push([f, k]); while (i && ask[(i - 1) >> 1][0] > f) { ask[i] = ask[(i - 1) >> 1]; i = (i - 1) >> 1; } ask[i] = [f, k]; };
  const take = () => {
    const top = ask[0], end = ask.pop();
    if (!ask.length) return top;
    let i = 0;
    for (;;) { let c = i * 2 + 1; if (c >= ask.length) break; if (c + 1 < ask.length && ask[c + 1][0] < ask[c][0]) c += 1; if (ask[c][0] >= end[0]) break; ask[i] = ask[c]; i = c; }
    ask[i] = end;
    return top;
  };
  cost[start] = 0;
  put(start, 0);
  while (ask.length) {
    const [, k] = take();
    if (k === goal) break;
    const r = Math.floor(k / cols), c = k % cols;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const u = r + i, v = c + j, n = u * cols + v;
      if ((!i && !j) || u < 0 || v < 0 || u >= rows || v >= cols || !open[n]) continue;
      if (i && j && (!open[u * cols + c] || !open[r * cols + v])) continue;
      const next = cost[k] + Math.hypot(i, j) * GRID;
      if (next < cost[n] - 1e-6) { cost[n] = next; back[n] = k; put(n, next); }
    }
  }
  if (cost[goal] === Infinity) return [];
  const list = [free(...to) ? to : place(goal)];
  for (let k = goal; k >= 0; k = back[k]) list.unshift(place(k));
  const out = [];
  let here = from, i = 0;
  while (i < list.length) {                                                 // as straight as the things in the way allow
    let k = list.length - 1;
    while (k > i && !clear(here, list[k])) k -= 1;
    here = list[k];
    out.push(here);
    i = k + 1;
  }
  return out;
}

/** A place on the line as the distance along the track and the distance to its left. @param {Track} main @param {number} near place along the track round which to look */
export function across(main, x, z, near) {
  let { s } = main.nearest(x, z, near - 90, near + 90), c;
  for (let i = 0; i < 3; i++) {                                             // `nearest` is good to a few centimetres only
    c = main.at(s);
    s += ((x - c.x) * c.tx + (z - c.z) * c.tz) / (c.tx * c.tx + c.tz * c.tz);
  }
  c = main.at(s);
  const [lx, lz] = left(c);
  return [s, (x - c.x) * lx + (z - c.z) * lz];
}
